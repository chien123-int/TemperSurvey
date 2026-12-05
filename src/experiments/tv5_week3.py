"""Tích hợp bốn phương pháp và chọn cấu hình trên tập valid của TemperSurvey."""

from dataclasses import asdict, dataclass
import json
from pathlib import Path

import numpy as np
import pandas as pd

from src.methods.lagrange.lagrange import lagrange_interpolate
from src.methods.spline import noi_suy_spline
from src.methods.tv2_newton.newton import newton_interpolate
from src.methods.tv4.least_squares import least_squares_predict


MASKS = ("M1_sparse", "M2_3h", "M3_6h", "M4_12h")
HORIZONS = (1, 6, 24)
METHODS = ("Lagrange", "Newton", "Spline", "LeastSquares")
NODE_GRID = (4, 6, 8)
FORECAST_STRIDES = (1, 24)
DEGREES = (1, 2, 3)
TEMP = "Temperature_2m"
DEMO_ORIGIN = pd.Timestamp("2026-07-05 12:00")


@dataclass(frozen=True)
class Settings:
    nodes: int
    stride: int = 1
    degree: int | None = None


@dataclass(frozen=True)
class Case:
    name: str
    observed: np.ndarray
    query: np.ndarray
    truth: np.ndarray
    target_times: pd.DatetimeIndex
    origins: np.ndarray | None = None
    origin_times: pd.DatetimeIndex | None = None

    def nodes_for(self, settings):
        if self.origins is not None:
            offsets = settings.stride * np.arange(settings.nodes - 1, -1, -1)
            nodes = self.origins[:, None] - offsets
            if (nodes < 0).any():
                raise ValueError(f"{self.name}: không đủ dữ liệu quá khứ cho cửa sổ")
            return nodes

        known = np.flatnonzero(np.isfinite(self.observed))
        if known.size < settings.nodes:
            raise ValueError(f"{self.name}: không đủ nút đã biết")
        # Cố gắng lấy đều hai phía. Nếu sát biên, bù từ phía còn đủ nút.
        starts = np.searchsorted(known, self.query) - settings.nodes // 2
        starts = np.clip(starts, 0, known.size - settings.nodes)
        nodes = known[starts[:, None] + np.arange(settings.nodes)]
        if not np.all((nodes[:, 0] < self.query) & (self.query < nodes[:, -1])):
            raise ValueError(f"{self.name}: có điểm khôi phục thiếu dữ liệu ở một phía")
        return nodes


def read_reconstruction(path):
    frame = pd.read_csv(path, sep=";")
    frame.index = pd.to_datetime(frame["Date"] + " " + frame["Time"], format="%d/%m/%Y %H:%M")
    if not np.all(np.diff(frame.index) == np.timedelta64(1, "h")):
        raise ValueError(f"Mốc giờ bị thiếu, trùng hoặc sai thứ tự: {path}")
    return frame


def load_validation_cases(data_root):
    reconstruction = Path(data_root) / "reconstruction"
    train = read_reconstruction(reconstruction / "train" / "clean.csv")
    valid = read_reconstruction(reconstruction / "valid" / "clean.csv")
    cases = {}
    for name in MASKS:
        frame = read_reconstruction(reconstruction / "valid" / f"{name}.csv")
        observed = frame[TEMP].to_numpy(dtype=float)
        mask = frame["mask"].astype(str).str.lower().map({"true": True, "false": False})
        if (not frame.index.equals(valid.index) or mask.isna().any()
                or not np.array_equal(mask.to_numpy(), np.isnan(observed))):
            raise ValueError(f"{name}: thời gian, cột mask hoặc ô bị che không khớp")
        query = np.flatnonzero(mask.to_numpy())
        truth = valid[TEMP].to_numpy(dtype=float)[query]
        if not np.array_equal(truth, frame["temperature_original_scoring_only"].to_numpy()[query]):
            raise ValueError(f"{name}: giá trị chấm điểm khác tập valid gốc")
        cases[name] = Case(name, observed, query, truth, frame.index[query])

    # Train bổ sung các giờ lịch sử ở trước valid, phục vụ cửa sổ cách nhau 24 giờ.
    history = pd.concat([train[TEMP], valid[TEMP]])
    if not np.all(np.diff(history.index) == np.timedelta64(1, "h")):
        raise ValueError("Hai tập train và valid không tạo thành chuỗi giờ liên tục")
    forecasts = pd.read_csv(Path(data_root) / "forecasting" / "valid" / "forecast_samples.csv", sep=";")
    for horizon in HORIZONS:
        rows = forecasts[forecasts["horizon_hours"] == horizon]
        origins_at = pd.DatetimeIndex(pd.to_datetime(rows["forecast_origin"], format="%d/%m/%Y %H:%M"))
        targets_at = pd.DatetimeIndex(pd.to_datetime(rows["target_timestamp"], format="%d/%m/%Y %H:%M"))
        origins = history.index.get_indexer(origins_at)
        query = history.index.get_indexer(targets_at)
        truth = rows["target_temperature_scoring_only"].to_numpy(dtype=float)
        observed = history.to_numpy(dtype=float)
        if (np.any(origins < len(train)) or np.any(query < len(train))
                or not np.all(query - origins == horizon)
                or not np.array_equal(truth, observed[query]) or not query.size):
            raise ValueError(f"H{horizon}: mốc phát, mốc đích hoặc nhiệt độ chấm điểm không hợp lệ")
        name = f"H{horizon}"
        cases[name] = Case(name, observed, query, truth, targets_at, origins, origins_at)
    return cases


def predict(method, case, settings, selection=slice(None)):
    node_indices = case.nodes_for(settings)[selection]
    queries = case.query[selection]
    predictions = []
    for nodes, query in zip(node_indices, queries, strict=True):
        # Dùng đơn vị giờ và dời gốc về nút đầu, chung cho cả bốn thuật toán.
        x = (nodes - nodes[0]).tolist()
        y = case.observed[nodes].tolist()
        t = int(query - nodes[0])
        if method == "Lagrange":
            value = lagrange_interpolate(x, y, t)
        elif method == "Newton":
            value = newton_interpolate(x, y, t)
        elif method == "Spline":
            value = noi_suy_spline(x, y, t)
        elif method == "LeastSquares":
            value = least_squares_predict(x, y, [t], degree=settings.degree)[0]
        else:
            raise ValueError(f"Phương pháp không hợp lệ: {method}")
        predictions.append(float(value))
    predictions = np.asarray(predictions)
    if not np.isfinite(predictions).all():
        raise ValueError(f"{case.name}/{method}: kết quả không hữu hạn")
    return predictions


def metrics(truth, predicted):
    error = predicted - truth
    return {"n": error.size, "mae_c": float(np.mean(np.abs(error))),
            "rmse_c": float(np.sqrt(np.mean(error**2)))}


def candidate_settings(method, forecast):
    for nodes in NODE_GRID:
        for stride in FORECAST_STRIDES if forecast else (1,):
            if method == "LeastSquares":
                for degree in DEGREES:
                    # Giữ nhiều quan sát hơn số hệ số để đây là bài toán xấp xỉ.
                    if degree + 1 < nodes:
                        yield Settings(nodes, stride, degree)
            else:
                yield Settings(nodes, stride)


def tune(cases):
    chosen, rows = {}, []
    for name, case in cases.items():
        chosen[name] = {}
        for method in METHODS:
            scores = {}
            for candidate in candidate_settings(method, case.origins is not None):
                score = metrics(case.truth, predict(method, case, candidate))
                scores[candidate] = score["mae_c"]
                rows.append({"scenario": name, "method": method, **asdict(candidate), **score})
            if method == "Newton":
                # Hai cách biểu diễn cùng một đa thức phải dùng cùng các nút.
                selected = chosen[name]["Lagrange"]
                np.testing.assert_allclose(
                    predict("Lagrange", case, selected), predict("Newton", case, selected),
                    rtol=1e-10, atol=1e-8,
                )
            else:
                selected = min(scores, key=lambda s: (round(scores[s], 10), s.nodes, s.stride, s.degree or 0))
            chosen[name][method] = selected
    validation = pd.DataFrame(rows)
    validation["degree"] = validation["degree"].astype("Int64")
    return chosen, validation


def run_demos(cases, chosen):
    gap = cases["M2_3h"]
    forecast = cases["H1"]
    gap_pick = np.arange(3)
    forecast_pick = np.flatnonzero(forecast.origin_times == DEMO_ORIGIN)
    if not np.all(np.diff(gap.query[gap_pick]) == 1) or forecast_pick.size != 1:
        raise ValueError("Không tìm thấy đoạn thiếu 3 giờ hoặc mốc dự báo minh họa")
    rows, scores = [], []
    for case, pick in ((gap, gap_pick), (forecast, forecast_pick)):
        for method in METHODS:
            settings = chosen[case.name][method]
            predicted = predict(method, case, settings, pick)
            scores.append({"scenario": case.name, "method": method,
                           **metrics(case.truth[pick], predicted)})
            for i, value in zip(pick, predicted, strict=True):
                rows.append({
                    "scenario": case.name, "method": method,
                    "origin": None if case.origin_times is None else case.origin_times[i],
                    "target": case.target_times[i], "truth_c": case.truth[i],
                    "prediction_c": value, "absolute_error_c": abs(value - case.truth[i]),
                })
    return pd.DataFrame(rows), pd.DataFrame(scores)


def run_week3(repo_root, output_dir=None):
    root = Path(repo_root)
    output = Path(output_dir) if output_dir is not None else root / "reports" / "tv5_week3"
    cases = load_validation_cases(root / "data")
    chosen, validation_scores = tune(cases)
    demo_predictions, demo_metrics = run_demos(cases, chosen)
    config = {
        "selection_split": "valid",
        "selection_metric": "MAE (°C)",
        "selection_rule": "Một cấu hình cho mỗi kịch bản và phương pháp. Newton dùng cấu hình Lagrange.",
        "grid": {"nodes": NODE_GRID, "forecast_stride_hours": FORECAST_STRIDES,
                 "least_squares_degree": DEGREES},
        "scenarios": {name: {method: asdict(settings) for method, settings in methods.items()}
                      for name, methods in chosen.items()},
    }
    output.mkdir(parents=True, exist_ok=True)
    (output / "config.json").write_text(json.dumps(config, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    for name, frame in (("validation_scores", validation_scores), ("demo_predictions", demo_predictions),
                        ("demo_metrics", demo_metrics)):
        frame.to_csv(output / f"{name}.csv", index=False, float_format="%.10g", lineterminator="\n")
    return config, validation_scores, demo_predictions, demo_metrics
