"""Xấp xỉ bình phương tối thiểu (TV4) - Chương 5, mục 5.5.

Cài đặt theo cách trong bài giảng: viết tổng bình phương sai số
    g(A_1, ..., A_m) = sum_k (A_1 f_1(x_k) + ... + A_m f_m(x_k) - y_k)^2,
cho các đạo hàm riêng bằng 0 để được hệ phương trình chuẩn (slide 76, 84),
rồi giải hệ bằng khử Gauss. Phần tính toán chính không dùng numpy.

Hàm chính để TV5 tích hợp (cùng giao diện với ba phương pháp còn lại):

    least_squares_predict(t_known, y_known, t_query, degree=2) -> list[float]

Hai hàm dùng chung quy tắc chọn dữ liệu cho hai bài toán:

    reconstruct_gaps(times, values, mask, predict_fn, n_side)   # khôi phục
    forecast_from_origin(times, values, origin_idx, horizons,
                         predict_fn, window)                    # dự báo

predict_fn là bất kỳ hàm nào có dạng predict_fn(t_known, y_known, t_query),
nên Lagrange, Newton và spline cũng dùng được hai hàm này.
"""

from __future__ import annotations

import bisect
import math
from dataclasses import dataclass
from typing import Callable, Sequence

Predictor = Callable[[Sequence[float], Sequence[float], Sequence[float]], list]


# ---------------------------------------------------------------------------
# 1. Giải hệ phương trình tuyến tính và hệ phương trình chuẩn
# ---------------------------------------------------------------------------

def gauss_solve(A: Sequence[Sequence[float]], b: Sequence[float]) -> list[float]:
    """Giải A x = b bằng khử Gauss có chọn phần tử trội theo cột."""
    n = len(A)
    if n == 0 or any(len(row) != n for row in A) or len(b) != n:
        raise ValueError("A phải là ma trận vuông n x n và b có n phần tử.")
    M = [[float(v) for v in row] + [float(bi)] for row, bi in zip(A, b)]
    scale = max(abs(v) for row in M for v in row[:n]) or 1.0

    for k in range(n):
        p = max(range(k, n), key=lambda i: abs(M[i][k]))
        if abs(M[p][k]) <= 1e-12 * scale:
            raise ValueError("Hệ suy biến: các hàm cơ sở phụ thuộc tuyến tính "
                             "trên tập điểm đã cho (ví dụ quá ít mốc khác nhau).")
        M[k], M[p] = M[p], M[k]
        for i in range(k + 1, n):
            f = M[i][k] / M[k][k]
            if f:
                for j in range(k, n + 1):
                    M[i][j] -= f * M[k][j]

    x = [0.0] * n
    for i in range(n - 1, -1, -1):
        s = M[i][n] - sum(M[i][j] * x[j] for j in range(i + 1, n))
        x[i] = s / M[i][i]
    return x


def normal_equations(rows: Sequence[Sequence[float]], y: Sequence[float]):
    """Dựng hệ phương trình chuẩn G A = c từ các hàng đặc trưng.

    rows[k] = (f_1(x_k), ..., f_m(x_k)). Khi đó
        G[i][j] = sum_k f_i(x_k) f_j(x_k),   c[i] = sum_k y_k f_i(x_k)
    đúng như hệ ở slide 76 (m = 2) và slide 84 (m = 3).
    """
    if len(rows) != len(y):
        raise ValueError("Số hàng đặc trưng phải bằng số giá trị y.")
    m = len(rows[0])
    G = [[0.0] * m for _ in range(m)]
    c = [0.0] * m
    for r, yk in zip(rows, y):
        for i in range(m):
            c[i] += r[i] * yk
            for j in range(i, m):
                G[i][j] += r[i] * r[j]
    for i in range(m):
        for j in range(i):
            G[i][j] = G[j][i]
    return G, c


def solve_least_squares(rows: Sequence[Sequence[float]], y: Sequence[float]) -> list[float]:
    """Tìm hệ số A_1..A_m cực tiểu tổng bình phương sai số."""
    if not rows:
        raise ValueError("Cần ít nhất một điểm dữ liệu.")
    if len(rows) < len(rows[0]):
        raise ValueError(f"Cần ít nhất {len(rows[0])} điểm để xác định "
                         f"{len(rows[0])} hệ số, hiện có {len(rows)}.")
    G, c = normal_equations(rows, y)
    return gauss_solve(G, c)


def fit_basis(x: Sequence[float], y: Sequence[float],
              basis: Sequence[Callable[[float], float]]) -> list[float]:
    """Xấp xỉ f(x) = A_1 f_1(x) + ... + A_m f_m(x) với hệ hàm cơ sở cho trước.

    Ví dụ basis = [math.cos, math.sin] cho bài toán A cos x + B sin x (slide 80).
    """
    rows = [[f(xk) for f in basis] for xk in x]
    return solve_least_squares(rows, y)


# ---------------------------------------------------------------------------
# 2. Xấp xỉ bằng đa thức bậc 1-3
# ---------------------------------------------------------------------------

@dataclass
class PolynomialLS:
    """Đa thức xấp xỉ p(t) = sum_i a_i u^i với u = (t - center) / scale.

    Dời gốc và co giãn biến về khoảng [-1, 1] trước khi dựng hệ để tránh các
    tổng sum t^6 quá lớn (hệ điều kiện kém) khi t là giờ tuyệt đối.
    """

    coeffs: list[float]
    center: float
    scale: float

    @property
    def degree(self) -> int:
        return len(self.coeffs) - 1

    def __call__(self, t: Sequence[float]) -> list[float]:
        out = []
        for tk in t:
            u = (tk - self.center) / self.scale
            v = 0.0
            for a in reversed(self.coeffs):   # sơ đồ Horner
                v = v * u + a
            out.append(v)
        return out


def fit_polynomial(t: Sequence[float], y: Sequence[float], degree: int) -> PolynomialLS:
    """Khớp đa thức bậc `degree` theo bình phương tối thiểu."""
    if len(t) != len(y):
        raise ValueError("t và y phải có cùng số phần tử.")
    if degree < 0:
        raise ValueError("Bậc đa thức phải không âm.")
    if any(not math.isfinite(v) for v in list(t) + list(y)):
        raise ValueError("t và y không được chứa giá trị trống (NaN) hoặc vô hạn.")
    if len(set(t)) < degree + 1:
        raise ValueError(f"Đa thức bậc {degree} cần ít nhất {degree + 1} mốc khác "
                         f"nhau, hiện có {len(set(t))}.")
    center = sum(t) / len(t)
    scale = max(abs(tk - center) for tk in t) or 1.0
    rows = [[((tk - center) / scale) ** p for p in range(degree + 1)] for tk in t]
    return PolynomialLS(solve_least_squares(rows, y), center, scale)


def least_squares_predict(t_known: Sequence[float], y_known: Sequence[float],
                          t_query: Sequence[float], degree: int = 2) -> list[float]:
    """Giao diện chung: khớp trên (t_known, y_known), trả giá trị tại t_query."""
    return fit_polynomial(t_known, y_known, degree)(t_query)


def polynomial_predictor(degree: int, lower_if_needed: bool = True) -> Predictor:
    """Tạo predict_fn bậc cố định để truyền vào reconstruct_gaps/forecast_from_origin.

    Nếu lower_if_needed=True và cửa sổ có ít mốc hơn degree + 1 (thường ở biên
    tập), hạ bậc xuống mức cao nhất có thể thay vì báo lỗi.
    """
    def predict(t_known, y_known, t_query):
        d = degree
        if lower_if_needed:
            d = min(degree, len(set(t_known)) - 1)
        return least_squares_predict(t_known, y_known, t_query, d)
    predict.__name__ = f"ls_deg{degree}"
    return predict


# ---------------------------------------------------------------------------
# 3. Quy tắc chọn dữ liệu cho hai bài toán (dùng được cho mọi phương pháp)
# ---------------------------------------------------------------------------

def masked_runs(mask: Sequence[bool]) -> list[tuple[int, int]]:
    """Các đoạn bị che liên tục, dạng (chỉ số đầu, chỉ số cuối) tính cả hai đầu."""
    runs, start = [], None
    for i, m in enumerate(mask):
        if m and start is None:
            start = i
        elif not m and start is not None:
            runs.append((start, i - 1))
            start = None
    if start is not None:
        runs.append((start, len(mask) - 1))
    return runs


def reconstruct_gaps(times: Sequence[float], values: Sequence[float],
                     mask: Sequence[bool], predict_fn: Predictor, n_side: int):
    """Khôi phục mọi đoạn bị che.

    Với mỗi đoạn che liên tục, lấy tối đa `n_side` giờ đã biết gần nhất ở bên
    trái và `n_side` giờ đã biết gần nhất ở bên phải (bỏ qua các giờ bị che
    khác), khớp một lần rồi tính tại mọi giờ trong đoạn. Không bao giờ đọc giá
    trị tại giờ bị che.

    Trả về (filled, runs_info): filled là chuỗi đã điền; runs_info ghi cho mỗi
    đoạn số điểm dùng ở hai phía, để phát hiện đoạn chỉ có dữ liệu một phía.
    """
    if not (len(times) == len(values) == len(mask)):
        raise ValueError("times, values và mask phải dài bằng nhau.")
    if n_side < 1:
        raise ValueError("n_side phải >= 1.")
    known = [i for i, m in enumerate(mask)
             if not m and values[i] is not None and math.isfinite(values[i])]
    filled = [None if m else values[i] for i, m in enumerate(mask)]
    info = []
    for a, b in masked_runs(mask):
        pos = bisect.bisect_left(known, a)
        left = known[max(0, pos - n_side):pos]
        right = known[pos:pos + n_side]           # mọi chỉ số ở đây đều > b
        idx = left + right
        if not idx:
            raise ValueError("Không còn giờ nào đã biết để khôi phục.")
        t_q = [times[i] for i in range(a, b + 1)]
        pred = predict_fn([times[i] for i in idx], [values[i] for i in idx], t_q)
        for i, v in zip(range(a, b + 1), pred):
            filled[i] = v
        info.append({"start": a, "end": b, "length": b - a + 1,
                     "n_left": len(left), "n_right": len(right)})
    return filled, info


def forecast_from_origin(times: Sequence[float], values: Sequence[float],
                         origin_idx: int, horizons: Sequence[int],
                         predict_fn: Predictor, window: int) -> list[float]:
    """Dự báo tại các giờ times[origin_idx] + h.

    Chỉ dùng `window` giờ gần nhất tính đến mốc phát (gồm cả mốc phát). Hàm
    không đọc phần tử nào sau origin_idx, nên không thể lộ dữ liệu tương lai.
    """
    if window < 1:
        raise ValueError("window phải >= 1.")
    lo = max(0, origin_idx - window + 1)
    t_hist = list(times[lo:origin_idx + 1])
    y_hist = list(values[lo:origin_idx + 1])
    t_q = [times[origin_idx] + h for h in horizons]
    return predict_fn(t_hist, y_hist, t_q)
