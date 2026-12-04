import pytest
from lagrange import lagrange_interpolate, restore_three_hour_gap, forecast_next_hour


def test_interpolation_at_nodes():
    x = [0, 1, 2]
    y = [1, 3, 5]  # y = 2x + 1
    assert [lagrange_interpolate(x, y, xi) for xi in x] == pytest.approx(y)


def test_extrapolation_linear_example():
    assert lagrange_interpolate([0, 1, 2], [1, 3, 5], 3) == pytest.approx(7)



def test_reject_duplicate_nodes():
    with pytest.raises(ValueError):
        lagrange_interpolate([0, 1, 1], [1, 2, 3], 2)


def test_reject_mismatched_lengths():
    with pytest.raises(ValueError):
        lagrange_interpolate([0, 1], [1], 0.5)


def test_restore_three_hour_gap_on_polynomial():
    values = [2 * i + 5 for i in range(20)]
    restored = restore_three_hour_gap(values, start_index=8, node_count=6)
    assert restored == pytest.approx(values[8:11])


def test_forecast_next_hour_linear():
    values = [2 * i + 5 for i in range(10)]
    assert forecast_next_hour(values, node_count=5) == pytest.approx(25)
