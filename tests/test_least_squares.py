"""Kiểm thử cho phương pháp bình phương tối thiểu (TV4).

Chạy từ gốc repo:  python -m pytest tests -q
hoặc:              python tests/test_least_squares.py
"""

import math
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src.methods.tv4.least_squares import (  # noqa: E402
    fit_basis, fit_polynomial, forecast_from_origin, gauss_solve,
    least_squares_predict, masked_runs, polynomial_predictor, reconstruct_gaps,
)
from src.methods.tv4.least_squares_multivariate import (  # noqa: E402
    fit_multivariate, temperature_lags,
)


def close(a, b, tol=1e-4):
    return all(abs(x - y) <= tol for x, y in zip(a, b)) and len(a) == len(b)


# --- Ví dụ trong bài giảng Chương 5 -----------------------------------------

def test_slide_vd1_bac_nhat():
    x = [1, 1, 2, 2, 2, 3, 3, 4, 5, 6]
    y = [1, 2, 2, 3, 4, 4, 5, 5, 6, 7]
    A, B = fit_basis(x, y, [lambda t: 1.0, lambda t: t])
    assert close([A, B], [0.7671, 1.0803])


def test_slide_vd2_luong_giac():
    x = [10, 20, 30, 40, 50]
    y = [1.45, 1.12, 0.83, 1.26, 1.14]
    assert close(fit_basis(x, y, [math.cos, math.sin]), [-0.1633, 0.0151])


def test_slide_vd3_hon_hop():
    x = [1.3, 1.5, 1.8, 2.0, 2.4, 2.6, 2.7]
    y = [2.7, 1.8, 3.51, 3.1, 3.78, 3.9, 4.32]
    assert close(fit_basis(x, y, [lambda t: t * t, math.sin]), [0.4867, 1.4657])


def test_slide_vd4_bac_hai():
    # Slide chỉ dựng hệ 7A + 19B + 65C = 61.70, ...; nghiệm tính lại.
    x = [1, 1, 2, 3, 3, 4, 5]
    y = [4.12, 4.18, 6.23, 8.34, 8.38, 12.13, 18.32]
    coeffs = fit_basis(x, y, [lambda t: 1.0, lambda t: t, lambda t: t * t])
    assert close(coeffs, [4.2979, -0.7064, 0.6929])
    # Đa thức dời gốc/co giãn phải cho cùng đường cong.
    p = fit_polynomial(x, y, 2)
    direct = [coeffs[0] + coeffs[1] * t + coeffs[2] * t * t for t in x]
    assert close(p(x), direct, 1e-9)


# --- Tính đúng của lõi tính toán --------------------------------------------

def test_gauss_solve():
    A = [[2, 1, -1], [-3, -1, 2], [-2, 1, 2]]
    b = [8, -11, -3]
    assert close(gauss_solve(A, b), [2, 3, -1], 1e-12)


def test_gauss_can_doi_hang():
    # Phần tử a11 = 0: cần chọn phần tử trội mới giải được.
    assert close(gauss_solve([[0, 1], [1, 0]], [3, 5]), [5, 3], 1e-12)


def test_tai_tao_dung_da_thuc():
    # Dữ liệu nằm đúng trên đa thức bậc 3 thì xấp xỉ bậc 3 phải khớp tuyệt đối,
    # kể cả khi t là giờ tuyệt đối rất lớn.
    t = [10000 + k for k in range(8)]
    f = lambda s: 0.5 - 0.2 * (s - 10003) + 0.03 * (s - 10003) ** 2 - 0.001 * (s - 10003) ** 3
    y = [f(s) for s in t]
    q = [10000.5, 10008, 10010]
    assert close(least_squares_predict(t, y, q, degree=3), [f(s) for s in q], 1e-8)


def test_doi_chieu_numpy():
    np = __import__("numpy")
    rng = random.Random(0)
    for degree in (1, 2, 3):
        t = sorted(rng.uniform(0, 24) for _ in range(15))
        y = [rng.gauss(28, 3) for _ in t]
        ref = np.polyval(np.polyfit(t, y, degree), [3.3, 12.0, 23.5])
        assert close(least_squares_predict(t, y, [3.3, 12.0, 23.5], degree), list(ref), 1e-8)


def test_bao_loi_khi_thieu_diem():
    try:
        fit_polynomial([1, 2], [3, 4], 2)
    except ValueError:
        return
    raise AssertionError("Phải báo lỗi khi số mốc < bậc + 1")


# --- Quy tắc chọn dữ liệu ----------------------------------------------------

def test_masked_runs():
    m = [True, False, True, True, False, False, True]
    assert masked_runs(m) == [(0, 0), (2, 3), (6, 6)]


def test_khoi_phuc_khong_doc_gio_bi_che():
    t = list(range(20))
    y = [0.1 * k * k for k in t]
    mask = [9 <= k <= 11 for k in t]
    poisoned = [1e9 if m else v for v, m in zip(y, mask)]   # giá trị rác ở giờ bị che
    filled, info = reconstruct_gaps(t, poisoned, mask, polynomial_predictor(2), n_side=3)
    assert close(filled[9:12], y[9:12], 1e-8)
    assert info[0]["n_left"] == 3 and info[0]["n_right"] == 3


def test_khoi_phuc_doan_o_bien():
    t = list(range(10))
    y = [2.0 * k + 1 for k in t]
    mask = [k < 2 for k in t]
    filled, info = reconstruct_gaps(t, y, mask, polynomial_predictor(1), n_side=3)
    assert info[0]["n_left"] == 0 and close(filled[:2], [1.0, 3.0], 1e-9)


def test_du_bao_khong_lo_tuong_lai():
    t = list(range(48))
    y = [28 + 3 * math.sin(2 * math.pi * k / 24) for k in t]
    origin = 30
    a = forecast_from_origin(t, y, origin, [1, 6, 24], polynomial_predictor(2), window=6)
    y2 = y[:origin + 1] + [999.0] * (len(y) - origin - 1)   # đổi toàn bộ tương lai
    b = forecast_from_origin(t, y2, origin, [1, 6, 24], polynomial_predictor(2), window=6)
    assert a == b


def test_nhieu_bien_lags_va_khop():
    assert temperature_lags(1) == [0, 1, 2, 23]
    assert temperature_lags(24) == [0, 1, 2]
    rng = random.Random(1)
    n = 200
    temp = [28 + 3 * math.sin(2 * math.pi * k / 24) + rng.gauss(0, 0.3) for k in range(n)]
    rain = [max(0.0, rng.gauss(0, 1)) for _ in range(n)]
    cloud = [rng.uniform(0, 100) for _ in range(n)]
    rh = [rng.uniform(50, 100) for _ in range(n)]
    for h in (1, 6, 24):
        for w in (False, True):
            model = fit_multivariate(temp, rain, cloud, rh, h, w)
            err = [abs(model.predict(temp, rain, cloud, rh, t) - temp[t + h])
                   for t in range(24, n - h)]
            assert sum(err) / len(err) < 1.0


if __name__ == "__main__":
    tests = [v for k, v in dict(globals()).items() if k.startswith("test_")]
    for fn in tests:
        fn()
        print("OK ", fn.__name__)
    print(f"Đạt {len(tests)}/{len(tests)} phép kiểm tra.")
