from __future__ import annotations

import os
from pathlib import Path

import numpy as np
import pandas as pd

from newton import newton_interpolate

SCENARIOS = {
    "M1_sparse": "Thiếu điểm rời rạc (10%)",
    "M2_3h": "Thiếu liên tiếp 3 giờ",
    "M3_6h": "Thiếu liên tiếp 6 giờ",
    "M4_12h": "Thiếu liên tiếp 12 giờ",
}
SPLITS = ("train", "valid", "test")
HORIZONS = (1, 6, 24)
TEMP_COL = "Temperature_2m"
TIME_FMT = "%d/%m/%Y %H:%M"

def find_data_root(start: str | os.PathLike | None = None) -> Path:
    cands = []
    if start:
        cands.append(Path(start))
    if os.environ.get("TEMPERSURVEY_DATA"):
        cands.append(Path(os.environ["TEMPERSURVEY_DATA"]))
    cands += [Path("data"), Path("../data"), Path("."), Path("..")]
    for c in cands:
        if (c / "reconstruction").is_dir() and (c / "forecasting").is_dir():
            return c.resolve()
    raise FileNotFoundError(
        "Không tìm thấy dữ liệu. Truyền đường dẫn thư mục chứa reconstruction/ và forecasting/ "
        "(find_data_root(start=...) hoặc --data-root) hoặc đặt biến môi trường TEMPERSURVEY_DATA."
    )


def _read(path: Path) -> pd.DataFrame:
    return pd.read_csv(path, sep=";")


def _add_hour_index(df: pd.DataFrame, origin: pd.Timestamp | None = None) -> pd.DataFrame:
    df = df.copy()
    df["timestamp"] = pd.to_datetime(df["Date"] + " " + df["Time"], format=TIME_FMT)
    if origin is None:
        origin = df["timestamp"].iloc[0]
    df["hour"] = ((df["timestamp"] - origin) / pd.Timedelta(hours=1)).astype(int)
    return df


def load_full_history(data_root: Path) -> pd.DataFrame:
    """Ghép clean.csv của train+valid+test thành một chuỗi liền mạch theo giờ."""
    parts = [_read(data_root / "reconstruction" / s / "clean.csv") for s in SPLITS]
    df = pd.concat(parts, ignore_index=True)
    df = _add_hour_index(df)
    if not (df["hour"].diff().dropna() == 1).all():
        raise ValueError("Chuỗi clean.csv không liên tục theo giờ (thiếu/trùng mốc).")
    return df


def load_masked(data_root: Path, split: str, scenario: str) -> pd.DataFrame:
    """
    Đọc file che dữ liệu. Trả về DataFrame có:
      hour, timestamp, observed (NaN tại mask), mask (bool), truth (chỉ để chấm điểm).
    """
    df = _read(data_root / "reconstruction" / split / f"{scenario}.csv")
    df = _add_hour_index(df)
    df["mask"] = df["mask"].astype(str).str.upper().eq("TRUE")
    df["observed"] = df[TEMP_COL].astype(float)
    if df.loc[df["mask"], "observed"].notna().any():
        raise ValueError(f"{split}/{scenario}: điểm bị che vẫn có giá trị nhiệt độ — kiểm tra lại file.")
    df["truth"] = df["temperature_original_scoring_only"].astype(float)
    return df[["hour", "timestamp", "observed", "mask", "truth"]]


def load_forecast_samples(data_root: Path, split: str, history: pd.DataFrame) -> pd.DataFrame:
    """Đọc mẫu dự báo và đổi mốc thời gian sang chỉ số giờ của `history`."""
    f = _read(data_root / "forecasting" / split / "forecast_samples.csv")
    t0 = history["timestamp"].iloc[0]
    f["origin_ts"] = pd.to_datetime(f["forecast_origin"], format=TIME_FMT)
    f["target_ts"] = pd.to_datetime(f["target_timestamp"], format=TIME_FMT)
    f["origin_hour"] = ((f["origin_ts"] - t0) / pd.Timedelta(hours=1)).astype(int)
    f["target_hour"] = ((f["target_ts"] - t0) / pd.Timedelta(hours=1)).astype(int)
    f["truth"] = f["target_temperature_scoring_only"].astype(float)
    # Nhất quán với chuỗi lịch sử: nhiệt độ tại mốc phát hành phải khớp clean.csv.
    temps = history.set_index("hour")[TEMP_COL]
    if not np.allclose(temps.loc[f["origin_hour"]].to_numpy(), f["temperature_at_origin"].to_numpy()):
        raise ValueError(f"{split}: temperature_at_origin không khớp clean.csv.")
    if not ((f["target_hour"] - f["origin_hour"]) == f["horizon_hours"]).all():
        raise ValueError(f"{split}: target_timestamp không khớp horizon_hours.")
    return f


# --------------------------------------------------------------------------- #
# Khôi phục bằng Newton
# --------------------------------------------------------------------------- #
def _runs(mask: np.ndarray):
    """Các đoạn thiếu liên tiếp, trả về danh sách (i_start, i_end) bao gồm cả hai đầu."""
    idx = np.flatnonzero(mask)
    if idx.size == 0:
        return []
    breaks = np.flatnonzero(np.diff(idx) > 1)
    starts = np.r_[idx[0], idx[breaks + 1]]
    ends = np.r_[idx[breaks], idx[-1]]
    return list(zip(starts, ends))


def reconstruct_newton(hours, observed, k: int) -> np.ndarray:
    """
    Điền các giá trị NaN của `observed` bằng đa thức Newton cục bộ.

    Với mỗi đoạn thiếu liên tiếp, lấy `k` nút đã biết gần đoạn đó nhất:
    ceil(k/2) nút bên trái và floor(k/2) nút bên phải. Nếu một phía không đủ nút
    (đoạn thiếu sát đầu/cuối file) thì lấy bù phía còn lại; khi đó là ngoại suy.
    Một đa thức bậc k-1 được dùng chung cho cả đoạn thiếu.

    Trả về mảng cùng độ dài với `observed`, mọi giá trị đã biết được giữ nguyên.
    """
    hours = np.asarray(hours, dtype=float)
    out = np.asarray(observed, dtype=float).copy()
    miss = np.isnan(out)
    known = np.flatnonzero(~miss)
    if known.size < 2:
        raise ValueError("Cần ít nhất 2 điểm đã biết để nội suy.")
    k = min(k, known.size)
    for a, b in _runs(miss):
        left = known[known < a]
        right = known[known > b]
        n_left, n_right = (k + 1) // 2, k // 2
        if left.size < n_left:
            n_left, n_right = left.size, k - left.size
        if right.size < n_right:
            n_right, n_left = right.size, k - right.size
        sel = np.r_[left[left.size - n_left:], right[:n_right]]
        out[a:b + 1] = newton_interpolate(hours[sel], observed[sel], hours[a:b + 1])
    return out


# --------------------------------------------------------------------------- #
# Dự báo bằng Newton
# --------------------------------------------------------------------------- #
def forecast_newton(temps: np.ndarray, origin_hour, horizon, k: int, stride: int = 1) -> np.ndarray:
    """
    Dự báo nhiệt độ tại origin + horizon, CHỈ dùng dữ liệu tại các giờ <= origin.

    Nút: k mốc lùi từ origin theo bước `stride` giờ:
        origin, origin - stride, ..., origin - (k-1)*stride
    Đa thức Newton đi qua các nút đó rồi được tính tại mốc đích (ngoại suy).

    `temps` là mảng nhiệt độ theo chỉ số giờ (temps[h] = nhiệt độ ở giờ h).
    Trả về NaN nếu không đủ lịch sử (nút rơi ra trước đầu chuỗi).
    """
    origin_hour = np.atleast_1d(origin_hour).astype(int)
    horizon = np.atleast_1d(horizon).astype(int)
    preds = np.full(origin_hour.size, np.nan)
    for i, (o, h) in enumerate(zip(origin_hour, horizon)):
        nodes = o - stride * np.arange(k)[::-1]
        if nodes[0] < 0:
            continue
        assert nodes.max() <= o, "Rò rỉ dữ liệu tương lai"
        preds[i] = newton_interpolate(nodes, temps[nodes], o + h)
    return preds


# --------------------------------------------------------------------------- #
# Chỉ số
# --------------------------------------------------------------------------- #
def mae(err) -> float:
    return float(np.mean(np.abs(err)))


def rmse(err) -> float:
    return float(np.sqrt(np.mean(np.square(err))))


def summarize(err: np.ndarray, groups: np.ndarray) -> dict:
    """MAE, RMSE và độ biến động: độ lệch chuẩn của MAE theo từng nhóm (ngày)."""
    err = np.asarray(err, dtype=float)
    ok = np.isfinite(err)
    err, groups = err[ok], np.asarray(groups)[ok]
    if err.size == 0:  # không có điểm hợp lệ (ví dụ thiếu lịch sử cho cấu hình này)
        nan = float("nan")
        return {"n": 0, "MAE": nan, "RMSE": nan, "MAE_std_theo_ngay": nan, "MAE_ngay_xau_nhat": nan}
    per_group = pd.Series(np.abs(err)).groupby(groups).mean()
    return {
        "n": int(err.size),
        "MAE": mae(err),
        "RMSE": rmse(err),
        "MAE_std_theo_ngay": float(per_group.std(ddof=1)) if per_group.size > 1 else float("nan"),
        "MAE_ngay_xau_nhat": float(per_group.max()),
    }


# --------------------------------------------------------------------------- #
# Chạy thực nghiệm
# --------------------------------------------------------------------------- #
K_GRID_RECON = tuple(range(2, 17)) + (20, 24)
K_GRID_FORECAST = tuple(range(2, 9))
STRIDE_GRID_FORECAST = (1, 3, 6, 12, 24)


def recon_errors(df: pd.DataFrame, k: int):
    """Sai số (dự đoán - thực) tại các giờ bị che, kèm ngày của từng điểm."""
    filled = reconstruct_newton(df["hour"].to_numpy(), df["observed"].to_numpy(), k)
    m = df["mask"].to_numpy()
    err = filled[m] - df["truth"].to_numpy()[m]
    days = df["timestamp"].dt.date.to_numpy()[m]
    return err, days, filled


def tune_reconstruction(data_root: Path, k_grid=K_GRID_RECON) -> pd.DataFrame:
    """Quét k trên tập valid cho từng kịch bản."""
    rows = []
    for sc in SCENARIOS:
        df = load_masked(data_root, "valid", sc)
        for k in k_grid:
            err, days, _ = recon_errors(df, k)
            rows.append({"kich_ban": sc, "k": k, "bac": k - 1, **summarize(err, days)})
    return pd.DataFrame(rows)


def best_by_scenario(tune: pd.DataFrame, group_cols, metric="MAE") -> pd.DataFrame:
    idx = tune.groupby(group_cols)[metric].idxmin()
    return tune.loc[idx].reset_index(drop=True)


def eval_reconstruction(data_root: Path, split: str, best_k: dict) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Chấm điểm trên `split` với k đã chọn. Trả về (bảng tóm tắt, dự đoán từng điểm bị che)."""
    rows, preds = [], []
    for sc in SCENARIOS:
        df = load_masked(data_root, split, sc)
        err, days, filled = recon_errors(df, best_k[sc])
        rows.append({"tap": split, "kich_ban": sc, "k": best_k[sc], **summarize(err, days)})
        m = df["mask"].to_numpy()
        preds.append(pd.DataFrame({
            "tap": split, "kich_ban": sc, "timestamp": df["timestamp"][m].to_numpy(),
            "du_doan_newton": filled[m], "thuc_te": df["truth"].to_numpy()[m],
        }))
    return pd.DataFrame(rows), pd.concat(preds, ignore_index=True)


def baseline_predictions(f: pd.DataFrame, temps: np.ndarray) -> pd.DataFrame:
    """Hai phương pháp đối chiếu: giữ nguyên nhiệt độ hiện tại và nhiệt độ cùng giờ hôm trước."""
    out = pd.DataFrame(index=f.index)
    out["giu_nguyen"] = f["temperature_at_origin"].to_numpy()
    # Cùng giờ hôm trước: giờ đích - 24. Luôn <= origin vì horizon <= 24.
    out["hom_truoc"] = temps[(f["target_hour"] - 24).to_numpy()]
    assert ((f["target_hour"] - 24) <= f["origin_hour"]).all()
    return out


def tune_forecast(f_valid: pd.DataFrame, temps: np.ndarray,
                  k_grid=K_GRID_FORECAST, stride_grid=STRIDE_GRID_FORECAST) -> pd.DataFrame:
    rows = []
    for h in HORIZONS:
        sub = f_valid[f_valid["horizon_hours"] == h]
        days = sub["origin_ts"].dt.date.to_numpy()
        for stride in stride_grid:
            for k in k_grid:
                p = forecast_newton(temps, sub["origin_hour"].to_numpy(), sub["horizon_hours"].to_numpy(), k, stride)
                rows.append({"horizon": h, "k": k, "stride": stride, "bac": k - 1,
                             **summarize(p - sub["truth"].to_numpy(), days)})
    return pd.DataFrame(rows)


def eval_forecast(f: pd.DataFrame, temps: np.ndarray, best_cfg: dict, split: str):
    """
    Chấm điểm dự báo trên `split`. `best_cfg[h] = (k, stride)`.
    Trả về (bảng tóm tắt gồm Newton + 2 đường cơ sở, dự đoán từng mẫu).
    """
    base = baseline_predictions(f, temps)
    f = f.copy()
    f["newton"] = np.nan
    for h in HORIZONS:
        m = (f["horizon_hours"] == h).to_numpy()
        k, stride = best_cfg[h]
        f.loc[m, "newton"] = forecast_newton(
            temps, f.loc[m, "origin_hour"].to_numpy(), f.loc[m, "horizon_hours"].to_numpy(), k, stride)
    f = f.join(base)
    rows = []
    for h in HORIZONS:
        sub = f[f["horizon_hours"] == h]
        days = sub["origin_ts"].dt.date.to_numpy()
        for name in ("newton", "giu_nguyen", "hom_truoc"):
            cfg = best_cfg[h] if name == "newton" else (None, None)
            rows.append({"tap": split, "horizon": h, "phuong_phap": name,
                         "k": cfg[0], "stride": cfg[1],
                         **summarize(sub[name].to_numpy() - sub["truth"].to_numpy(), days)})
    keep = ["origin_ts", "target_ts", "horizon_hours", "newton", "giu_nguyen", "hom_truoc", "truth"]
    return pd.DataFrame(rows), f[keep].rename(columns={"truth": "thuc_te"})


def save_table(df: pd.DataFrame, path: str | os.PathLike, data_root: str | os.PathLike | None = None) -> Path:
    """Ghi bảng kết quả; từ chối nếu đường dẫn nằm trong thư mục dữ liệu gốc."""
    path = Path(path).resolve()
    if data_root is not None:
        root = Path(data_root).resolve()
        if path == root or root in path.parents:
            raise PermissionError(f"Không được ghi vào thư mục dữ liệu gốc: {path}")
    path.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(path, index=False, encoding="utf-8-sig")
    return path


def run_all(data_root: Path, out_dir: Path, verbose: bool = True) -> dict:
    """Chạy toàn bộ: chọn tham số trên valid, báo cáo trên test, lưu CSV vào out_dir."""
    history = load_full_history(data_root)
    temps = history[TEMP_COL].to_numpy(dtype=float)

    # Khôi phục
    tune_r = tune_reconstruction(data_root)
    best_r = best_by_scenario(tune_r, ["kich_ban"])
    best_k = dict(zip(best_r["kich_ban"], best_r["k"]))
    res_valid_r, _ = eval_reconstruction(data_root, "valid", best_k)
    res_test_r, pred_test_r = eval_reconstruction(data_root, "test", best_k)

    # Dự báo
    f_valid = load_forecast_samples(data_root, "valid", history)
    f_test = load_forecast_samples(data_root, "test", history)
    tune_f = tune_forecast(f_valid, temps)
    best_f = best_by_scenario(tune_f, ["horizon"])
    best_cfg = {int(r.horizon): (int(r.k), int(r.stride)) for r in best_f.itertuples()}
    res_valid_f, _ = eval_forecast(f_valid, temps, best_cfg, "valid")
    res_test_f, pred_test_f = eval_forecast(f_test, temps, best_cfg, "test")

    for name, df in {
        "recon_tune_valid.csv": tune_r, "recon_ket_qua.csv": pd.concat([res_valid_r, res_test_r]),
        "recon_du_doan_test.csv": pred_test_r,
        "forecast_tune_valid.csv": tune_f, "forecast_ket_qua.csv": pd.concat([res_valid_f, res_test_f]),
        "forecast_du_doan_test.csv": pred_test_f,
    }.items():
        save_table(df, Path(out_dir) / name, data_root)

    if verbose:
        print("k tốt nhất (valid) - khôi phục:", best_k)
        print("(k, stride) tốt nhất (valid) - dự báo:", best_cfg)
        print("\nKHÔI PHỤC - test\n", res_test_r.round(3).to_string(index=False))
        print("\nDỰ BÁO - test\n", res_test_f.round(3).to_string(index=False))
    return dict(tune_r=tune_r, best_k=best_k, res_valid_r=res_valid_r, res_test_r=res_test_r,
                pred_test_r=pred_test_r, tune_f=tune_f, best_cfg=best_cfg, res_valid_f=res_valid_f,
                res_test_f=res_test_f, pred_test_f=pred_test_f, history=history)


if __name__ == "__main__":
    import argparse

    ap = argparse.ArgumentParser(description="Thực nghiệm Newton: khôi phục + dự báo nhiệt độ Hà Nội")
    ap.add_argument("--data-root", default=None, help="Thư mục chứa reconstruction/ và forecasting/")
    ap.add_argument("--out-dir", default="reports/newton", help="Nơi lưu kết quả (KHÔNG phải thư mục dữ liệu)")
    a = ap.parse_args()
    root = find_data_root(a.data_root)
    run_all(root, Path(a.out_dir))
    print(f"\nĐã lưu kết quả vào: {Path(a.out_dir).resolve()}")