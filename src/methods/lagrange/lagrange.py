"""Lagrange polynomial interpolation/extrapolation for TV1 (Week 3)."""
from __future__ import annotations
from typing import Sequence


def lagrange_interpolate(x_nodes: Sequence[float], y_nodes: Sequence[float], x: float) -> float:
    """Evaluate the Lagrange polynomial through the supplied nodes at x.



    Args:
        x_nodes: Distinct interpolation abscissas.
        y_nodes: Values at corresponding x_nodes.
        x: Query point (may be outside the node interval for extrapolation).

    Returns:
        Interpolated or extrapolated value.
    """
    if len(x_nodes) != len(y_nodes):
        raise ValueError("x_nodes and y_nodes must have the same length")
    if not x_nodes:
        raise ValueError("At least one interpolation node is required")
    if len(set(x_nodes)) != len(x_nodes):
        raise ValueError("x_nodes must be distinct")

    result = 0.0
    n = len(x_nodes)
    for i in range(n):
        basis = 1.0
        for j in range(n):
            if i == j:
                continue
            basis *= (x - x_nodes[j]) / (x_nodes[i] - x_nodes[j])
        result += y_nodes[i] * basis
    return result


def restore_three_hour_gap(temperatures: Sequence[float], start_index: int, node_count: int = 6) -> list[float]:
    """Restore 3 consecutive values using nodes on both sides of the gap.



    temperatures is a complete hourly series. Values at start_index..start_index+2
    are treated as missing. node_count is the number of known nodes used in total.
    """
    if start_index < 0 or start_index + 2 >= len(temperatures):
        raise ValueError("start_index must point to a valid 3-hour segment")
    left_count = node_count // 2
    right_count = node_count - left_count
    left_indices = list(range(max(0, start_index - left_count), start_index))
    right_indices = list(range(start_index + 3, min(len(temperatures), start_index + 3 + right_count)))
    indices = left_indices + right_indices
    if len(indices) < 2:
        raise ValueError("Not enough surrounding known nodes")
    return [lagrange_interpolate(indices, [temperatures[k] for k in indices], x)
            for x in range(start_index, start_index + 3)]


def forecast_next_hour(temperatures: Sequence[float], node_count: int = 6) -> float:
    """Extrapolate the next hour from the latest node_count hourly samples."""
    if len(temperatures) < 2:
        raise ValueError("At least two temperature samples are required")
    count = min(node_count, len(temperatures))
    start = len(temperatures) - count
    x_nodes = list(range(start, len(temperatures)))
    y_nodes = list(temperatures[start:])
    return lagrange_interpolate(x_nodes, y_nodes, len(temperatures))
