"""Run TV1's Week 4 sparse-point reconstruction experiment."""

from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np
import pandas as pd

from src.methods.lagrange.lagrange import lagrange_interpolate
from src.methods.spline import noi_suy_spline
from src.methods.tv2_newton.newton import newton_interpolate


NODE_COUNTS = (2, 3, 4, 5, 6, 8, 10, 12, 16, 20, 24)
LS_DEGREES = (1, 2, 3)
LS_N_SIDE = (1, 2, 3, 4, 6, 8, 12)
METHODS = ("Lagrange", "Newton", "Natural cubic spline", "Polynomial least squares")
TIME_FORMAT = "%d/%m/%Y %H:%M"


def read_masked_case(path: Path) -> tuple[pd.DataFrame, np.ndarray, np.ndarray]:
    frame = pd.read_csv(path, sep=";")
    timestamps = pd.to_datetime(frame["Date"] + " " + frame["Time"], format=TIME_FORMAT)
    if len(frame) < 2 or not np.all(np.diff(timestamps) == pd.Timedelta(hours=1)):
        raise ValueError(f"Mốc giờ bị thiếu, trùng hoặc sai thứ tự: {path}")

    mask_values = frame["mask"].astype(str).str.upper().map({"TRUE": True, "FALSE": False})
    if mask_values.isna().any():
        raise ValueError(f"Giá trị mask không hợp lệ: {path}")
    mask = mask_values.to_numpy(dtype=bool)
    observed = pd.to_numeric(frame["Temperature_2m"], errors="coerce").to_numpy(dtype=float)
    if not np.array_equal(mask, np.isnan(observed)):
        raise ValueError(f"Ô nhiệt độ trống không khớp mask: {path}")
    masked_indices = np.flatnonzero(mask)
    if mask.sum() != 48 or (masked_indices.size > 1 and np.any(np.diff(masked_indices) == 1)):
        raise ValueError(f"M1_sparse cần đúng 48 điểm thiếu rời rạc: {path}")
    return frame.assign(timestamp=timestamps), observed, mask


def read_scoring_truth(path: Path, expected_timestamps: pd.Series, mask: np.ndarray) -> np.ndarray:
    """Load scoring values separately; callers pass them only to metric code."""
    frame = pd.read_csv(path, sep=";")
    timestamps = pd.to_datetime(frame["Date"] + " " + frame["Time"], format=TIME_FORMAT)
    if not np.array_equal(timestamps.to_numpy(), pd.DatetimeIndex(expected_timestamps).to_numpy()):
        raise ValueError(f"Thời gian của dữ liệu chấm điểm không khớp: {path}")
    truth = pd.to_numeric(frame["Temperature_2m"], errors="coerce").to_numpy(dtype=float)
    if truth.size != mask.size or not np.isfinite(truth[mask]).all():
        raise ValueError(f"Thiếu nhiệt độ gốc tại vị trí mask: {path}")
    return truth[mask]


def local_node_indices(observed: np.ndarray, query: int, count: int) -> np.ndarray:
    known = np.flatnonzero(np.isfinite(observed))
    left = known[known < query]
    right = known[known > query]
    n_left = (count + 1) // 2
    n_right = count // 2
    if left.size < n_left:
        n_right += n_left - left.size
        n_left = left.size
    if right.size < n_right:
        n_left += n_right - right.size
        n_right = right.size
    if left.size < n_left or right.size < n_right or n_left + n_right != count:
        raise ValueError(f"Không đủ nút hai phía cho query index {query} (k={count})")
    return np.concatenate((left[-n_left:] if n_left else np.array([], dtype=int),
                           right[:n_right] if n_right else np.array([], dtype=int)))


def predict_polynomial_interpolants(observed: np.ndarray, queries: np.ndarray, count: int):
    lagrange_predictions = []
    newton_predictions = []
    for query in queries:
        nodes = local_node_indices(observed, int(query), count)
        x = (nodes - nodes[0]).astype(float)
        y = observed[nodes]
        target = float(query - nodes[0])
        lagrange_predictions.append(lagrange_interpolate(x.tolist(), y.tolist(), target))
        newton_predictions.append(float(newton_interpolate(x, y, target)))
    return np.asarray(lagrange_predictions), np.asarray(newton_predictions)


def predict_spline(observed: np.ndarray, queries: np.ndarray) -> np.ndarray:
    nodes = np.flatnonzero(np.isfinite(observed))
    if nodes.size < 3:
        raise ValueError("Spline bậc ba cần ít nhất 3 nút đã biết")
    return np.asarray(
        noi_suy_spline(nodes.astype(float), observed[nodes], queries.astype(float)),
        dtype=float,
    )


def predict_least_squares(observed: np.ndarray, mask: np.ndarray, queries: np.ndarray,
                          degree: int, n_side: int) -> np.ndarray:
    times = np.arange(observed.size, dtype=float)
    filled, _ = least_squares_predictor(degree, n_side, times, observed, mask)
    return np.asarray(filled, dtype=float)[queries]


def least_squares_predictor(degree: int, n_side: int, times: np.ndarray,
                            observed: np.ndarray, mask: np.ndarray):
    from src.methods.tv4.least_squares import polynomial_predictor, reconstruct_gaps

    return reconstruct_gaps(times.tolist(), observed.tolist(), mask.tolist(),
                            polynomial_predictor(degree), n_side)


def mae_rmse(truth: np.ndarray, predicted: np.ndarray) -> tuple[float, float]:
    error = np.asarray(predicted, dtype=float) - np.asarray(truth, dtype=float)
    return float(np.mean(np.abs(error))), float(np.sqrt(np.mean(error**2)))


def tune_validation(data_root: Path) -> tuple[dict, pd.DataFrame]:
    case_path = data_root / "reconstruction" / "valid" / "M1_sparse.csv"
    clean_path = data_root / "reconstruction" / "valid" / "clean.csv"
    frame, observed, mask = read_masked_case(case_path)
    truth = read_scoring_truth(clean_path, frame["timestamp"], mask)
    queries = np.flatnonzero(mask)

    rows = []
    shared_node_scores = []
    for count in NODE_COUNTS:
        lagrange, newton = predict_polynomial_interpolants(observed, queries, count)
        lagrange_mae, lagrange_rmse = mae_rmse(truth, lagrange)
        newton_mae, newton_rmse = mae_rmse(truth, newton)
        shared_mae = (lagrange_mae + newton_mae) / 2
        shared_node_scores.append((shared_mae, count))
        rows.extend([
            {"method": "Lagrange", "node_count": count, "validation_mae_c": lagrange_mae,
             "validation_rmse_c": lagrange_rmse, "shared_lagrange_newton_mae_c": shared_mae},
            {"method": "Newton", "node_count": count, "validation_mae_c": newton_mae,
             "validation_rmse_c": newton_rmse, "shared_lagrange_newton_mae_c": shared_mae},
        ])
    selected_nodes = min(shared_node_scores, key=lambda item: (round(item[0], 12), item[1]))[1]

    spline = predict_spline(observed, queries)
    spline_mae, spline_rmse = mae_rmse(truth, spline)
    rows.append({"method": "Natural cubic spline", "node_count": np.nan,
                 "validation_mae_c": spline_mae, "validation_rmse_c": spline_rmse,
                 "shared_lagrange_newton_mae_c": np.nan})

    ls_candidates = []
    for degree in LS_DEGREES:
        for n_side in LS_N_SIDE:
            predicted = predict_least_squares(observed, mask, queries, degree, n_side)
            mae, rmse = mae_rmse(truth, predicted)
            ls_candidates.append((mae, degree, n_side, rmse))
            rows.append({"method": "Polynomial least squares", "degree": degree,
                         "n_side": n_side, "validation_mae_c": mae,
                         "validation_rmse_c": rmse,
                         "shared_lagrange_newton_mae_c": np.nan})
    _, selected_degree, selected_n_side, _ = min(
        ls_candidates, key=lambda item: (round(item[0], 12), item[1], item[2])
    )

    selected = {
        "node_count": selected_nodes,
        "least_squares_degree": selected_degree,
        "least_squares_n_side": selected_n_side,
    }
    tuning = pd.DataFrame(rows)
    tuning["selected"] = False
    tuning.loc[(tuning["method"].isin(["Lagrange", "Newton"]))
               & (tuning["node_count"] == selected_nodes), "selected"] = True
    tuning.loc[tuning["method"] == "Natural cubic spline", "selected"] = True
    tuning.loc[(tuning["method"] == "Polynomial least squares")
               & (tuning["degree"] == selected_degree)
               & (tuning["n_side"] == selected_n_side), "selected"] = True
    return selected, tuning


def run_test(data_root: Path, output_dir: Path) -> tuple[pd.DataFrame, pd.DataFrame, dict]:
    selected, tuning = tune_validation(data_root)
    case_path = data_root / "reconstruction" / "test" / "M1_sparse.csv"
    clean_path = data_root / "reconstruction" / "test" / "clean.csv"
    frame, observed, mask = read_masked_case(case_path)
    queries = np.flatnonzero(mask)

    # Generate every prediction from masked inputs before loading scoring truth.
    lagrange, newton = predict_polynomial_interpolants(observed, queries, selected["node_count"])
    spline = predict_spline(observed, queries)
    least_squares = predict_least_squares(
        observed, mask, queries, selected["least_squares_degree"], selected["least_squares_n_side"]
    )
    predictions = {
        "lagrange": lagrange,
        "newton": newton,
        "spline": spline,
        "least_squares": least_squares,
    }
    if any(values.size != 48 or not np.isfinite(values).all() for values in predictions.values()):
        raise ValueError("Mỗi phương pháp phải trả đúng 48 dự đoán hữu hạn")
    np.testing.assert_allclose(lagrange, newton, rtol=1e-10, atol=1e-8)

    truth = read_scoring_truth(clean_path, frame["timestamp"], mask)
    result = pd.DataFrame({"timestamp": frame.loc[mask, "timestamp"].to_numpy(),
                           "actual_C": truth, **predictions})
    expected_columns = ["timestamp", "actual_C", "lagrange", "newton", "spline", "least_squares"]
    if result.columns.tolist() != expected_columns:
        raise ValueError(f"Schema CSV không hợp lệ: {result.columns.tolist()}")
    if len(result) != 48 or result.isna().any().any():
        raise ValueError("CSV kết quả phải có đúng 48 hàng không thiếu dữ liệu")

    metric_rows = []
    for column, method in zip(predictions, METHODS, strict=True):
        mae, rmse = mae_rmse(truth, result[column].to_numpy(dtype=float))
        metric_rows.append({"method": method, "n_masked": len(truth), "mae_c": mae, "rmse_c": rmse})
    metrics = pd.DataFrame(metric_rows)

    output_dir.mkdir(parents=True, exist_ok=True)
    tuning.to_csv(output_dir / "m1_sparse_validation_tuning.csv", index=False,
                  float_format="%.10g", lineterminator="\n")
    result.to_csv(output_dir / "m1_predictions.csv", index=False,
                  float_format="%.10g", lineterminator="\n")
    metrics.to_csv(output_dir / "m1_sparse_test_metrics.csv", index=False,
                   float_format="%.10g", lineterminator="\n")
    return result, metrics, selected


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data-root", type=Path, default=None)
    parser.add_argument("--out-dir", type=Path, default=None)
    args = parser.parse_args()

    repo_root = Path(__file__).resolve().parents[2]
    data_root = args.data_root or repo_root / "data"
    output_dir = args.out_dir or repo_root / "reports" / "tv1_week4"
    result, metrics, selected = run_test(data_root, output_dir)
    print("Validation parameters:", selected)
    print("Test metrics:")
    print(metrics.to_string(index=False))
    print(f"Saved {len(result)} masked test predictions to {output_dir}")


if __name__ == "__main__":
    main()
