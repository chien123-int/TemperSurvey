"""Thí nghiệm phụ (TV4): bình phương tối thiểu nhiều biến cho bài toán dự báo.

Dùng dạng tổng quát ở slide 84: T(t0 + h) ~ A_0 + A_1 f_1 + ... + A_m f_m, với
các f_i lấy từ dữ liệu đã biết đến mốc phát t0. Mỗi tầm dự báo h có một bộ hệ
số riêng, học trên tập phát triển và giữ nguyên khi đánh giá.

Hai phiên bản so sánh trên cùng các mốc:
  - "chi_nhiet_do": nhiệt độ tại t0, t0-1, t0-2 và cùng giờ hôm trước của giờ
    đích (t0 + h - 24).
  - "co_thoi_tiet": như trên, thêm mưa, độ che phủ mây và độ ẩm tại t0.

Mọi đặc trưng có chỉ số <= t0, nên không dùng thông tin tương lai.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Sequence

from .least_squares import solve_least_squares

MIN_HISTORY = 24   # cần đủ 24 giờ trước mốc phát


def temperature_lags(horizon: int) -> list[int]:
    """Các độ trễ (giờ trước t0) của nhiệt độ dùng làm đặc trưng.

    24 - h là "cùng giờ hôm trước" của giờ đích. Khi h = 24 nó trùng với độ
    trễ 0 nên bỏ bớt, tránh hai cột giống hệt nhau làm hệ suy biến.
    """
    if not 1 <= horizon <= 24:
        raise ValueError("Tầm dự báo phải nằm trong 1..24 giờ.")
    return sorted({0, 1, 2, 24 - horizon})


def feature_names(horizon: int, use_weather: bool) -> list[str]:
    names = [f"nhiet_do(t0-{k})" if k else "nhiet_do(t0)" for k in temperature_lags(horizon)]
    if use_weather:
        names += ["mua(t0)", "may(t0)", "do_am(t0)"]
    return names


def make_features(temp, rain, cloud, rh, origin_idx: int, horizon: int,
                  use_weather: bool) -> list[float]:
    """Vector đặc trưng tại mốc phát origin_idx (chỉ đọc chỉ số <= origin_idx)."""
    if origin_idx < MIN_HISTORY:
        raise ValueError(f"Mốc phát cần ít nhất {MIN_HISTORY} giờ lịch sử.")
    f = [float(temp[origin_idx - k]) for k in temperature_lags(horizon)]
    if use_weather:
        f += [float(rain[origin_idx]), float(cloud[origin_idx]), float(rh[origin_idx])]
    return f


@dataclass
class MultivariateLS:
    horizon: int
    use_weather: bool
    mean: list[float]
    std: list[float]
    coeffs: list[float]          # coeffs[0] là hệ số tự do

    def predict(self, temp, rain, cloud, rh, origin_idx: int) -> float:
        x = make_features(temp, rain, cloud, rh, origin_idx, self.horizon, self.use_weather)
        z = [(v - m) / s for v, m, s in zip(x, self.mean, self.std)]
        return self.coeffs[0] + sum(a * v for a, v in zip(self.coeffs[1:], z))


def fit_multivariate(temp: Sequence[float], rain: Sequence[float],
                     cloud: Sequence[float], rh: Sequence[float],
                     horizon: int, use_weather: bool) -> MultivariateLS:
    """Học hệ số trên một chuỗi liên tục (ví dụ tập phát triển).

    Mẫu học: mọi mốc t0 có đủ 24 giờ lịch sử và có giá trị thật tại t0 + h.
    Đặc trưng được chuẩn hoá (trừ trung bình, chia độ lệch chuẩn) trước khi
    dựng hệ phương trình chuẩn, vì mưa (mm), mây (%) và độ ẩm (%) khác thang đo.
    """
    origins = range(MIN_HISTORY, len(temp) - horizon)
    X = [make_features(temp, rain, cloud, rh, t, horizon, use_weather) for t in origins]
    y = [float(temp[t + horizon]) for t in origins]
    m = len(X[0])
    mean = [sum(r[j] for r in X) / len(X) for j in range(m)]
    std = [math.sqrt(sum((r[j] - mean[j]) ** 2 for r in X) / len(X)) or 1.0 for j in range(m)]
    rows = [[1.0] + [(r[j] - mean[j]) / std[j] for j in range(m)] for r in X]
    return MultivariateLS(horizon, use_weather, mean, std, solve_least_squares(rows, y))
