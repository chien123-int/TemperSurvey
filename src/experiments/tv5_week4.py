"""Chạy lại các thực nghiệm Tuần 4 và xuất kết quả chung của TemperSurvey."""

import argparse
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from src.experiments import tv1_week4, tv3_forecast, tv4_week4


ROOT = Path(__file__).resolve().parents[2]
SCENARIOS = ("M1_sparse", "M2_3h", "M3_6h", "M4_12h")
HORIZONS = (1, 6, 24)
METHODS = tuple(tv4_week4.METHOD_ORDER[:4])
FORECAST_METHODS = tuple(tv4_week4.METHOD_ORDER)
COLORS = ("#3569A7", "#DA7F35", "#3E8A68", "#815DA5", "#526173", "#9A7864")
SOURCE = "Nguồn: TemperSurvey · Tập kiểm tra 12–31/07/2026 · Giờ Việt Nam (UTC+7)"


def generate_predictions(scratch):
    """Gọi runner của từng thành viên, lưu đầu vào của TV4 ở riêng thư mục tạm."""
    tv1 = scratch / "tv1"
    tv1_week4.run_test(ROOT / "data", tv1)

    tv2 = scratch / "tv2"
    env = {**os.environ, "MPLBACKEND": "Agg", "PYTHONIOENCODING": "utf-8"}
    reconstruction_run = subprocess.run(
        [sys.executable, str(ROOT / "run_week4_reconstruction.py"), "--out-dir", str(tv2)],
        cwd=ROOT, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, encoding="utf-8",
    )
    if reconstruction_run.returncode:
        raise RuntimeError(f"Chạy khôi phục TV2 thất bại:\n{reconstruction_run.stdout}")

    history, first_hour = tv3_forecast.doc_chuoi_nhiet_do()
    temps = history["Temperature_2m"].to_numpy(dtype=float)
    valid = tv3_forecast.doc_mau_du_bao("valid", history, first_hour)
    settings = tv3_forecast.chon_tham_so_tren_valid(valid, temps)
    test = tv3_forecast.doc_mau_du_bao("test", history, first_hour)
    predictions = tv3_forecast.chay_du_bao_test(test, temps, *settings)
    tv3 = scratch / "forecast.csv"
    predictions.to_csv(tv3, index=False, encoding="utf-8-sig")
    return tv1 / "m1_predictions.csv", tv2 / "point_predictions.csv", tv3


def require_prediction_rows(frame, columns, name):
    if frame.duplicated(columns).any():
        raise ValueError(f"{name}: có mốc dự đoán trùng cho cùng phương pháp")
    if not np.isfinite(frame[["actual", "pred"]].to_numpy(float)).all():
        raise ValueError(f"{name}: có giá trị thật hoặc dự đoán bị thiếu hoặc vô hạn")


def validate_predictions(rec, forecast):
    """Kiểm tra đúng các khóa chấm và đủ phương pháp trước khi tổng hợp."""
    data = ROOT / "data"
    targets = {
        (scenario, method, timestamp)
        for scenario in SCENARIOS
        for method in METHODS
        for timestamp in tv4_week4.load_mask_runs(data, scenario)["timestamp"]
    }
    keys = ["scenario", "method", "timestamp"]
    require_prediction_rows(rec, keys, "Khôi phục")
    if set(rec[keys].itertuples(index=False, name=None)) != targets:
        raise ValueError("Khôi phục: thiếu hoặc thừa kịch bản, phương pháp hay mốc bị che")

    samples = tv4_week4.load_forecast_samples(data)
    keys = ["method", "origin", "target", "horizon"]
    forecast_keys = {
        (method, origin, target, horizon)
        for method in FORECAST_METHODS
        for origin, target, horizon in samples[["origin", "target", "horizon"]]
        .itertuples(index=False, name=None)
    }
    require_prediction_rows(forecast, keys, "Dự báo")
    if set(forecast[keys].itertuples(index=False, name=None)) != forecast_keys:
        raise ValueError("Dự báo: thiếu hoặc thừa phương pháp, mốc phát hoặc mốc đích")

    truth = tv4_week4.load_truth_series(data)
    rec_checks = tv4_week4.check_reconstruction(rec, data, truth)
    forecast_checks = tv4_week4.check_forecast(forecast, data, truth)
    if not rec_checks["gia_tri_goc_khop_data"].all():
        raise ValueError("Nhiệt độ gốc trong bảng khôi phục không khớp dữ liệu")
    if not forecast_checks[["gia_tri_that_khop_data", "dich_bang_phat_cong_h"]].all().all():
        raise ValueError("Nhiệt độ hoặc mốc đích trong bảng dự báo không khớp dữ liệu")
    baselines = forecast_checks["dung_dinh_nghia_doi_chieu"].dropna()
    if len(baselines) != 2 or not baselines.all():
        raise ValueError("Hai cách dự báo đối chiếu không khớp định nghĩa")


def error_chart(frame, group, order, labels, methods, title, destination):
    fig, axes = plt.subplots(1, 2, figsize=(11.6, 5.1), sharey=True)
    x = np.arange(len(order))
    width = 0.76 / len(methods)
    for ax, metric in zip(axes, ("MAE", "RMSE"), strict=True):
        grid = frame.pivot(index=group, columns="phuong_phap", values=metric)
        for i, method in enumerate(methods):
            offset = (i - (len(methods) - 1) / 2) * width
            ax.bar(x + offset, grid.loc[list(order), method], width,
                   color=COLORS[i], label=method)
        ax.set_xticks(x, labels)
        ax.set_ylabel(f"{metric} (°C)")
        ax.grid(axis="y", color="#DCE3EA", linewidth=0.7)
        ax.set_axisbelow(True)
        ax.spines[["top", "right"]].set_visible(False)
    handles, legend = axes[0].get_legend_handles_labels()
    fig.suptitle(title, fontweight="bold", y=0.98)
    fig.legend(handles, legend, loc="lower center", bbox_to_anchor=(0.5, 0.065),
               ncol=min(3, len(methods)), frameon=False)
    fig.text(0.5, 0.025, SOURCE, ha="center", fontsize=9, color="#42546A")
    fig.subplots_adjust(left=0.085, right=0.98, top=0.88, bottom=0.28, wspace=0.24)
    fig.savefig(destination, dpi=180, facecolor="white")
    plt.close(fig)


def plot_worst_gap(rec, summary, output):
    gaps = summary.dropna(subset=["MAE_doan_te_nhat"])
    worst = gaps.loc[gaps["MAE_doan_te_nhat"].idxmax()]
    scenario = worst["kich_ban"]
    start = pd.Timestamp(worst["doan_te_nhat"])
    masks = tv4_week4.load_mask_runs(ROOT / "data", scenario)
    segment = masks.loc[masks["timestamp"].eq(start), "segment"].item()
    times = masks.loc[masks["segment"].eq(segment), "timestamp"]
    end = times.max()
    points = rec.loc[rec["scenario"].eq(scenario) & rec["timestamp"].isin(times)]
    actual = points.drop_duplicates("timestamp").sort_values("timestamp")

    data = tv4_week4._read_semicolon(ROOT / "data" / "reconstruction" / "test" / f"{scenario}.csv")
    hour = pd.Timedelta(hours=1)
    context = data.loc[data["timestamp"].between(start - 2 * hour, end + 2 * hour)]
    observed = context.loc[context["Temperature_2m"].notna()]
    fig, ax = plt.subplots(figsize=(11.6, 5.4))
    ax.axvspan(start - hour / 2, end + hour / 2, color="#E9EFF6")
    ax.plot(actual["timestamp"], actual["actual"], color="#1D2633", linewidth=2.2,
            marker="o", markersize=4, label="Nhiệt độ gốc trong đoạn che")
    ax.scatter(observed["timestamp"], observed["Temperature_2m"], color="#1D2633",
               marker="s", s=36, label="Điểm còn quan sát ở hai phía")
    by_method = points.pivot(index="timestamp", columns="method", values="pred").sort_index()
    same_poly = np.allclose(by_method["Lagrange"], by_method["Newton"], atol=1e-8, rtol=0)
    for i, method in enumerate(METHODS):
        if method == "Newton" and same_poly:
            continue
        label = "Lagrange và Newton" if method == "Lagrange" and same_poly else method
        ax.plot(by_method.index, by_method[method], color=COLORS[i], linewidth=1.9,
                marker=".", label=label)
    ax.set_title(
        f"Đoạn khôi phục có MAE lớn nhất · {scenario}\n"
        f"{start:%d/%m/%Y %H:%M} đến {end:%H:%M} · {worst['phuong_phap']} "
        f"MAE {worst['MAE_doan_te_nhat']:.2f} °C",
        loc="left", fontweight="bold", pad=13,
    )
    ax.set_ylabel("Nhiệt độ (°C)")
    ax.set_xlabel("Giờ trong ngày (UTC+7)")
    ax.xaxis.set_major_locator(mdates.HourLocator(interval=2))
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%H:%M"))
    ax.spines[["top", "right"]].set_visible(False)
    ax.grid(axis="y", color="#DCE3EA", linewidth=0.7)
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.17), ncol=3, frameon=False)
    fig.text(0.5, 0.025, SOURCE, ha="center", fontsize=9, color="#42546A")
    fig.subplots_adjust(left=0.09, right=0.98, top=0.82, bottom=0.28)
    fig.savefig(output / "doan_sai_so_lon_nhat.png", dpi=180, facecolor="white")
    plt.close(fig)
    points[["scenario", "timestamp", "method", "actual", "pred"]].sort_values(
        ["timestamp", "method"]
    ).to_csv(output / "doan_sai_so_lon_nhat.csv", index=False, float_format="%.10g")


def run_week4(output_dir=None):
    output = Path(output_dir) if output_dir is not None else ROOT / "reports" / "tv5_week4"
    output.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(prefix="tv5_week4_", dir=output.parent) as tmp:
        tv1, tv2, tv3 = generate_predictions(Path(tmp))
        rec = pd.concat([
            tv4_week4.read_reconstruction(tv1, "M1_sparse"),
            tv4_week4.read_reconstruction(tv2),
        ], ignore_index=True)
        forecast = tv4_week4.read_forecast(tv3)
        validate_predictions(rec, forecast)
        result = tv4_week4.run(ROOT, tv1, tv2, tv3, output)

    error_chart(
        result["bang_khoi_phuc"], "kich_ban", SCENARIOS,
        ["Rời rạc\n10%", "Thiếu\n3 giờ", "Thiếu\n6 giờ", "Thiếu\n12 giờ"],
        METHODS, "Sai số khôi phục nhiệt độ trên tập kiểm tra", output / "sai_so_khoi_phuc.png",
    )
    error_chart(
        result["bang_du_bao"], "tam_du_bao_gio", HORIZONS, ["1 giờ", "6 giờ", "24 giờ"],
        FORECAST_METHODS, "Sai số dự báo nhiệt độ trên tập kiểm tra", output / "sai_so_du_bao.png",
    )
    plot_worst_gap(rec, result["bang_khoi_phuc"], output)
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out-dir", type=Path, default=None)
    args = parser.parse_args()
    run_week4(args.out_dir)
    print("Hoàn tất TV5 Tuần 4.")
