"""
Phương pháp nội suy Newton (sai phân chia) — lõi tính toán.

    newton_interpolate(x_nodes, y_nodes, x_query) -> y_query

    x_nodes : các mốc giờ đã biết (số thực, đơn vị giờ)
    y_nodes : nhiệt độ (°C) tại các mốc đó
    x_query : các mốc giờ cần ước lượng
"""

from __future__ import annotations

import numpy as np

__all__ = [
    "divided_differences",
    "newton_eval",
    "newton_interpolate",
    "lagrange_interpolate",
    "compare_with_lagrange",
]


def _prepare_nodes(x_nodes, y_nodes):
    x = np.asarray(x_nodes, dtype=float).ravel()
    y = np.asarray(y_nodes, dtype=float).ravel()
    if x.size != y.size:
        raise ValueError(f"x_nodes ({x.size}) và y_nodes ({y.size}) phải cùng độ dài.")
    if x.size == 0:
        raise ValueError("Cần ít nhất 1 nút nội suy.")
    if not (np.all(np.isfinite(x)) and np.all(np.isfinite(y))):
        raise ValueError("Nút nội suy chứa NaN/inf; hãy loại các điểm thiếu trước khi gọi.")
    order = np.argsort(x, kind="stable")
    x, y = x[order], y[order]
    if x.size > 1 and np.any(np.diff(x) == 0):
        raise ValueError("Các mốc x của nút phải khác nhau đôi một.")
    return x, y


def _normalize(x_nodes: np.ndarray):
    c = 0.5 * (x_nodes.min() + x_nodes.max())
    s = 0.5 * (x_nodes.max() - x_nodes.min())
    if s == 0:  # chỉ có 1 nút
        s = 1.0
    return c, s


def divided_differences(x_nodes, y_nodes) -> np.ndarray:
    x = np.asarray(x_nodes, dtype=float).ravel()
    coef = np.asarray(y_nodes, dtype=float).ravel().copy()
    n = x.size
    if coef.size != n:
        raise ValueError("x_nodes và y_nodes phải cùng độ dài.")
    for j in range(1, n):
        coef[j:] = (coef[j:] - coef[j - 1:-1]) / (x[j:] - x[: n - j])
    return coef


def newton_eval(x_nodes, coef, x_query) -> np.ndarray:
    x = np.asarray(x_nodes, dtype=float).ravel()
    xq = np.asarray(x_query, dtype=float)
    p = np.full_like(xq, coef[-1], dtype=float)
    for i in range(len(coef) - 2, -1, -1):
        p = p * (xq - x[i]) + coef[i]
    return p


def newton_interpolate(x_nodes, y_nodes, x_query) -> np.ndarray:
    x, y = _prepare_nodes(x_nodes, y_nodes)
    c, s = _normalize(x)
    t = (x - c) / s
    coef = divided_differences(t, y)
    xq = np.asarray(x_query, dtype=float)
    out = newton_eval(t, coef, (xq - c) / s)
    return out


def lagrange_interpolate(x_nodes, y_nodes, x_query) -> np.ndarray:
    x, y = _prepare_nodes(x_nodes, y_nodes)
    c, s = _normalize(x)
    t = (x - c) / s
    tq = (np.asarray(x_query, dtype=float) - c) / s
    total = np.zeros_like(tq, dtype=float)
    for i in range(t.size):
        basis = np.ones_like(tq, dtype=float)
        for j in range(t.size):
            if j != i:
                basis = basis * (tq - t[j]) / (t[i] - t[j])
        total = total + y[i] * basis
    return total


def compare_with_lagrange(x_nodes, y_nodes, x_query) -> dict:
    pn = newton_interpolate(x_nodes, y_nodes, x_query)
    pl = lagrange_interpolate(x_nodes, y_nodes, x_query)
    diff = np.abs(pn - pl)
    return {"max_abs_diff": float(np.max(diff)), "mean_abs_diff": float(np.mean(diff))}


if __name__ == "__main__":
    f = lambda x: 2 * x**3 - x**2 + 0.5 * x + 3
    xs = np.array([0.0, 1.0, 2.0, 4.0])
    q = np.array([0.5, 3.0, 7.0])
    assert np.allclose(newton_interpolate(xs, f(xs), q), f(q))
    print("OK:", compare_with_lagrange(xs, f(xs), q))
