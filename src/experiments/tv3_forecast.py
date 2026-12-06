import sys
from pathlib import Path

import numpy as np
import pandas as pd

# Thêm đường dẫn để gọi đúng 4 phương pháp trong src/methods/
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src" / "methods"))
sys.path.insert(0, str(ROOT / "src" / "methods" / "lagrange"))
sys.path.insert(0, str(ROOT / "src" / "methods" / "tv2_newton"))
sys.path.insert(0, str(ROOT / "src" / "methods" / "tv4"))

from lagrange import lagrange_interpolate
from least_squares import least_squares_predict
from newton import newton_interpolate
from spline import noi_suy_spline

DATA_DIR = ROOT / "data"
OUT_CSV = ROOT / "reports" / "tv3_forecast_results.csv"
HORIZONS = (1, 6, 24)
TIME_FMT = "%d/%m/%Y %H:%M"


def doc_chuoi_nhiet_do():
    # Ghép clean.csv của train, valid, test thành chuỗi lịch sử liên tục theo giờ
    parts = []
    for split in ("train", "valid", "test"):
        df = pd.read_csv(DATA_DIR / "reconstruction" / split / "clean.csv", sep=";")
        parts.append(df)
    full = pd.concat(parts, ignore_index=True)
    full["timestamp"] = pd.to_datetime(full["Date"] + " " + full["Time"], format=TIME_FMT)
    t0 = full["timestamp"].iloc[0]
    full["hour"] = ((full["timestamp"] - t0) / pd.Timedelta(hours=1)).astype(int)
    assert (full["hour"].diff().dropna() == 1).all(), "Chuỗi giờ không liên tục"
    return full, t0


def doc_mau_du_bao(split, full, t0):
    # Đọc danh sách mốc phát và mốc đích, đổi sang chỉ số giờ để tránh sai lệch
    df = pd.read_csv(DATA_DIR / "forecasting" / split / "forecast_samples.csv", sep=";")
    df["origin_ts"] = pd.to_datetime(df["forecast_origin"], format=TIME_FMT)
    df["target_ts"] = pd.to_datetime(df["target_timestamp"], format=TIME_FMT)
    df["origin_hour"] = ((df["origin_ts"] - t0) / pd.Timedelta(hours=1)).astype(int)
    df["target_hour"] = ((df["target_ts"] - t0) / pd.Timedelta(hours=1)).astype(int)
    df["truth"] = df["target_temperature_scoring_only"].astype(float)

    temps = full["Temperature_2m"].to_numpy(dtype=float)
    assert np.allclose(temps[df["origin_hour"]], df["temperature_at_origin"]), "Lệch nhiệt độ mốc phát"
    assert ((df["target_hour"] - df["origin_hour"]) == df["horizon_hours"]).all(), "Lệch khoảng dự báo"
    return df


def lay_nut_lich_su(origin_hour, k, stride):
    # Lấy k mốc quá khứ lùi từ mốc phát theo bước stride (không dùng dữ liệu tương lai)
    nodes = origin_hour - stride * np.arange(k)[::-1]
    if nodes[0] < 0:
        return None
    assert nodes.max() <= origin_hour, "Rò rỉ dữ liệu tương lai"
    return nodes


def du_bao_mot_phuong_phap(temps, origins, horizon, method, k, stride, degree=None):
    preds = np.full(len(origins), np.nan, dtype=float)
    for i, o in enumerate(origins):
        nodes = lay_nut_lich_su(int(o), k, stride)
        if nodes is None:
            continue
        x_nodes = nodes.astype(float)
        y_nodes = temps[nodes]
        x_target = float(o + horizon)

        if method == "lagrange":
            preds[i] = lagrange_interpolate(x_nodes.tolist(), y_nodes.tolist(), x_target)
        elif method == "newton":
            preds[i] = float(newton_interpolate(x_nodes, y_nodes, x_target))
        elif method == "spline":
            preds[i] = float(noi_suy_spline(x_nodes, y_nodes, x_target))
        elif method == "ls":
            preds[i] = float(least_squares_predict(x_nodes.tolist(), y_nodes.tolist(), [x_target], degree=degree)[0])
    return preds


def tinh_mae(y_pred, y_true):
    ok = np.isfinite(y_pred) & np.isfinite(y_true)
    if not np.any(ok):
        return np.inf
    return float(np.mean(np.abs(y_pred[ok] - y_true[ok])))


def tinh_rmse(y_pred, y_true):
    ok = np.isfinite(y_pred) & np.isfinite(y_true)
    if not np.any(ok):
        return np.inf
    return float(np.sqrt(np.mean((y_pred[ok] - y_true[ok]) ** 2)))


def chon_tham_so_tren_valid(df_valid, temps):
    # Chốt bộ tham số tối ưu theo MAE trên tập valid (tuyệt đối không đụng tập test)
    best_poly = {}    # dùng chung tập nút cho Lagrange và Newton theo quy ước nhóm
    best_spline = {}
    best_ls = {}

    strides = (1, 3, 6, 12, 24)
    k_poly_grid = (2, 3, 4, 5, 6)
    k_spline_grid = (3, 4, 6, 8, 12, 24)
    k_ls_grid = (4, 6, 8, 12, 24)
    deg_grid = (1, 2, 3)

    for h in HORIZONS:
        sub = df_valid[df_valid["horizon_hours"] == h]
        origins = sub["origin_hour"].to_numpy()
        truth = sub["truth"].to_numpy()

        # 1. Lagrange & Newton (cùng tập nút)
        best = None
        for stride in strides:
            for k in k_poly_grid:
                pred = du_bao_mot_phuong_phap(temps, origins, h, "newton", k, stride)
                score = tinh_mae(pred, truth)
                if best is None or score < best[0]:
                    best = (score, k, stride)
        best_poly[h] = {"k": best[1], "stride": best[2], "valid_mae": best[0]}

        # 2. Spline bậc ba tự nhiên (cần >= 3 nút)
        best = None
        for stride in strides:
            for k in k_spline_grid:
                pred = du_bao_mot_phuong_phap(temps, origins, h, "spline", k, stride)
                score = tinh_mae(pred, truth)
                if best is None or score < best[0]:
                    best = (score, k, stride)
        best_spline[h] = {"k": best[1], "stride": best[2], "valid_mae": best[0]}

        # 3. Bình phương tối thiểu (thử đa thức bậc 1-3)
        best = None
        for degree in deg_grid:
            for stride in strides:
                for k in k_ls_grid:
                    if k < degree + 1:
                        continue
                    pred = du_bao_mot_phuong_phap(temps, origins, h, "ls", k, stride, degree=degree)
                    score = tinh_mae(pred, truth)
                    if best is None or score < best[0]:
                        best = (score, degree, k, stride)
        best_ls[h] = {"degree": best[1], "k": best[2], "stride": best[3], "valid_mae": best[0]}

    return best_poly, best_spline, best_ls


def chay_du_bao_test(df_test, temps, best_poly, best_spline, best_ls):
    ket_qua = pd.DataFrame({
        "moc_phat": df_test["origin_ts"].dt.strftime("%Y-%m-%d %H:%M:%S"),
        "moc_dich": df_test["target_ts"].dt.strftime("%Y-%m-%d %H:%M:%S"),
        "khoang_du_bao": df_test["horizon_hours"].astype(str) + "h",
        "gia_tri_that": df_test["truth"].to_numpy(),
        "du_bao_lagrange": np.nan,
        "du_bao_newton": np.nan,
        "du_bao_spline": np.nan,
        "du_bao_binh_phuong_toi_thieu": np.nan,
        "doi_chieu_giu_nguyen": df_test["temperature_at_origin"].to_numpy(dtype=float),
        "doi_chieu_cung_gio_hom_truoc": np.nan,
    })

    # Đối chiếu 2: nhiệt độ cùng giờ hôm trước (target_hour - 24 <= origin_hour)
    prev_day_hours = df_test["target_hour"].to_numpy() - 24
    assert (prev_day_hours >= 0).all(), "Thiếu dữ liệu cùng giờ hôm trước"
    assert (prev_day_hours <= df_test["origin_hour"].to_numpy()).all(), "Rò rỉ dữ liệu đối chiếu"
    ket_qua["doi_chieu_cung_gio_hom_truoc"] = temps[prev_day_hours]

    # Chạy 4 phương pháp theo từng khoảng dự báo với tham số đã chốt trên valid
    for h in HORIZONS:
        mask = (df_test["horizon_hours"] == h).to_numpy()
        origins = df_test.loc[mask, "origin_hour"].to_numpy()

        p_cfg = best_poly[h]
        s_cfg = best_spline[h]
        l_cfg = best_ls[h]

        ket_qua.loc[mask, "du_bao_lagrange"] = du_bao_mot_phuong_phap(
            temps, origins, h, "lagrange", p_cfg["k"], p_cfg["stride"]
        )
        ket_qua.loc[mask, "du_bao_newton"] = du_bao_mot_phuong_phap(
            temps, origins, h, "newton", p_cfg["k"], p_cfg["stride"]
        )
        ket_qua.loc[mask, "du_bao_spline"] = du_bao_mot_phuong_phap(
            temps, origins, h, "spline", s_cfg["k"], s_cfg["stride"]
        )
        ket_qua.loc[mask, "du_bao_binh_phuong_toi_thieu"] = du_bao_mot_phuong_phap(
            temps, origins, h, "ls", l_cfg["k"], l_cfg["stride"], degree=l_cfg["degree"]
        )

    return ket_qua


def in_kiem_tra(ket_qua, best_poly, best_spline, best_ls):
    print("=== BO THAM SO CHOT TREN TAP VALID ===")
    for h in HORIZONS:
        p, s, l = best_poly[h], best_spline[h], best_ls[h]
        print(
            f"  {h}h | Lagrange & Newton: k={p['k']}, stride={p['stride']}h (MAE valid={p['valid_mae']:.4f})"
            f" | Spline: k={s['k']}, stride={s['stride']}h (MAE valid={s['valid_mae']:.4f})"
            f" | LS: bac={l['degree']}, k={l['k']}, stride={l['stride']}h (MAE valid={l['valid_mae']:.4f})"
        )

    pred_cols = [
        "du_bao_lagrange",
        "du_bao_newton",
        "du_bao_spline",
        "du_bao_binh_phuong_toi_thieu",
        "doi_chieu_giu_nguyen",
        "doi_chieu_cung_gio_hom_truoc",
    ]

    print("\n=== KIEM TRA SO LUONG MAU VA MOC THIEU (TAP TEST) ===")
    for h in HORIZONS:
        tag = f"{h}h"
        sub = ket_qua[ket_qua["khoang_du_bao"] == tag]
        thieu = int(sub[pred_cols].isna().any(axis=1).sum())
        max_diff_ln = float(np.max(np.abs(sub["du_bao_lagrange"] - sub["du_bao_newton"])))
        print(f"  Khoang {tag}: {len(sub)} mau | So moc thieu (NaN): {thieu} | Max |Lagrange - Newton|: {max_diff_ln:.2e}")

    print(f"  Tong cong: {len(ket_qua)} mau | Tong moc thieu: {int(ket_qua[pred_cols].isna().any(axis=1).sum())}")

    print("\n=== TOM TAT NHANH MAE / RMSE TREN TAP TEST (°C) ===")
    for h in HORIZONS:
        tag = f"{h}h"
        sub = ket_qua[ket_qua["khoang_du_bao"] == tag]
        y_true = sub["gia_tri_that"].to_numpy()
        print(f"  [{tag}]")
        for col in pred_cols:
            y_pred = sub[col].to_numpy()
            print(f"    {col:<30s} MAE={tinh_mae(y_pred, y_true):.4f}  RMSE={tinh_rmse(y_pred, y_true):.4f}")


def main():
    full, t0 = doc_chuoi_nhiet_do()
    temps = full["Temperature_2m"].to_numpy(dtype=float)
    df_valid = doc_mau_du_bao("valid", full, t0)
    df_test = doc_mau_du_bao("test", full, t0)

    best_poly, best_spline, best_ls = chon_tham_so_tren_valid(df_valid, temps)
    ket_qua = chay_du_bao_test(df_test, temps, best_poly, best_spline, best_ls)

    OUT_CSV.parent.mkdir(parents=True, exist_ok=True)
    ket_qua.to_csv(OUT_CSV, index=False, encoding="utf-8-sig")
    print(f"Da luu ket qua tai: {OUT_CSV}\n")
    in_kiem_tra(ket_qua, best_poly, best_spline, best_ls)


if __name__ == "__main__":
    main()
