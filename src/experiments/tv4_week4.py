"""TV4 – Tuần 4: tính sai số, độ ổn định và đối chiếu Lagrange với Newton.

Đọc kết quả chi tiết TV1–TV3 bàn giao, kiểm tra lại với dữ liệu trong data/,
rồi xuất các bảng dùng chung cho báo cáo vào reports/tv4_week4/.

Chạy từ gốc repo:

    python src/experiments/tv4_week4.py

Đầu vào mặc định (đổi được bằng tham số dòng lệnh):
  - TV1, khôi phục M1:   reports/tv1_week4/m1_predictions.csv   (chưa có thì bỏ qua M1)
  - TV2, khôi phục M2–M4: reports/tv2_week4/point_predictions.csv
  - TV3, dự báo:          reports/tv3_forecast_results.csv

Kết quả khôi phục nhận một trong hai dạng:
  - dạng dài: các cột scenario (tuỳ chọn), method, timestamp, actual_C, predicted_C
    (đúng dạng của TV2);
  - dạng rộng: một cột thời gian, một cột nhiệt độ gốc và mỗi phương pháp một cột.

Quy ước:
  - Sai số = dự đoán - giá trị thật, đơn vị °C.
  - Độ ổn định = độ lệch chuẩn mẫu (ddof=1) của MAE tính trên từng đơn vị:
    từng đoạn che (khôi phục) và từng ngày phát dự báo (dự báo); kèm MAE của
    đơn vị tốt nhất và tệ nhất.
  - Mọi phương pháp được chấm trên cùng tập mốc; mốc nào thiếu dự đoán được
    đếm và ghi lại, không bị bỏ qua lặng lẽ.
"""

from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np
import pandas as pd

SCENARIOS = ["M1_sparse", "M2_3h", "M3_6h", "M4_12h"]
HORIZONS = [1, 6, 24]
DDOF = 1

METHOD_NAMES = {
    # TV2
    "Newton": "Newton", "Lagrange": "Lagrange",
    "Natural cubic spline": "Spline bậc ba", "Polynomial least squares": "Bình phương tối thiểu",
    # TV3
    "du_bao_lagrange": "Lagrange", "du_bao_newton": "Newton", "du_bao_spline": "Spline bậc ba",
    "du_bao_binh_phuong_toi_thieu": "Bình phương tối thiểu",
    "doi_chieu_giu_nguyen": "Đối chiếu: giữ nguyên",
    "doi_chieu_cung_gio_hom_truoc": "Đối chiếu: cùng giờ hôm trước",
    # tên thường gặp khác
    "lagrange": "Lagrange", "newton": "Newton", "spline": "Spline bậc ba",
    "least_squares": "Bình phương tối thiểu", "binh_phuong_toi_thieu": "Bình phương tối thiểu",
}
METHOD_ORDER = ["Lagrange", "Newton", "Spline bậc ba", "Bình phương tối thiểu",
                "Đối chiếu: giữ nguyên", "Đối chiếu: cùng giờ hôm trước"]
TIME_COLS = ["timestamp", "time", "gio", "gio_bi_che", "thoi_gian", "moc"]
TRUTH_COLS = ["actual_C", "gia_tri_that", "nhiet_do_goc", "truth", "temperature_original_scoring_only"]


# ---------------------------------------------------------------------------
# Dữ liệu tham chiếu trong data/
# ---------------------------------------------------------------------------

def _read_semicolon(path: Path) -> pd.DataFrame:
    d = pd.read_csv(path, sep=";")
    d["timestamp"] = pd.to_datetime(d["Date"] + " " + d["Time"], format="%d/%m/%Y %H:%M")
    return d


def load_truth_series(data: Path) -> pd.Series:
    parts = [_read_semicolon(data / "reconstruction" / s / "clean.csv") for s in ["train", "valid", "test"]]
    d = pd.concat(parts, ignore_index=True)
    return d.set_index("timestamp").iloc[:, 2].astype(float)     # cột thứ 3 là nhiệt độ


def load_mask_runs(data: Path, scenario: str, split: str = "test") -> pd.DataFrame:
    """Các giờ bị che của một kịch bản, kèm mã đoạn che liên tục."""
    d = _read_semicolon(data / "reconstruction" / split / f"{scenario}.csv")
    mask = d["mask"].astype(str).str.strip().str.upper().eq("TRUE").to_numpy()
    seg = np.cumsum(np.r_[mask[0], mask[1:] & ~mask[:-1]])
    out = pd.DataFrame({"timestamp": d["timestamp"], "segment": seg, "mask": mask})
    return out[out["mask"]].drop(columns="mask").reset_index(drop=True)


def load_forecast_samples(data: Path, split: str = "test") -> pd.DataFrame:
    f = pd.read_csv(data / "forecasting" / split / "forecast_samples.csv", sep=";")
    return pd.DataFrame({
        "origin": pd.to_datetime(f["forecast_origin"], format="%d/%m/%Y %H:%M"),
        "target": pd.to_datetime(f["target_timestamp"], format="%d/%m/%Y %H:%M"),
        "horizon": f["horizon_hours"].astype(int),
    })


# ---------------------------------------------------------------------------
# Đọc kết quả của các thành viên về một dạng chung
# ---------------------------------------------------------------------------

def _first(cols, candidates):
    for c in candidates:
        if c in cols:
            return c
    return None


def read_reconstruction(path: Path, scenario: str | None = None) -> pd.DataFrame:
    """Trả về bảng dài: scenario, method, timestamp, actual, pred."""
    d = pd.read_csv(path, encoding="utf-8-sig")
    if {"method", "predicted_C"} <= set(d.columns):
        tcol, acol = _first(d.columns, TIME_COLS), _first(d.columns, TRUTH_COLS)
        long = d.rename(columns={tcol: "timestamp", acol: "actual", "predicted_C": "pred"})
        if "scenario" not in long:
            long["scenario"] = scenario
    else:
        tcol, acol = _first(d.columns, TIME_COLS), _first(d.columns, TRUTH_COLS)
        if tcol is None or acol is None:
            raise ValueError(f"{path}: không nhận ra cột thời gian hoặc cột nhiệt độ gốc. "
                             f"Các cột hiện có: {list(d.columns)}")
        keep = [c for c in d.columns if c not in (tcol, acol, "scenario")
                and pd.api.types.is_numeric_dtype(d[c])]
        long = d.melt(id_vars=[c for c in (tcol, acol, "scenario") if c in d],
                      value_vars=keep, var_name="method", value_name="pred")
        long = long.rename(columns={tcol: "timestamp", acol: "actual"})
        if "scenario" not in long:
            long["scenario"] = scenario
    long["timestamp"] = pd.to_datetime(long["timestamp"])
    long["method"] = long["method"].map(lambda m: METHOD_NAMES.get(m, m))
    return long[["scenario", "method", "timestamp", "actual", "pred"]]


def read_forecast(path: Path) -> pd.DataFrame:
    """Trả về bảng dài: origin, target, horizon, method, actual, pred (dạng của TV3)."""
    d = pd.read_csv(path, encoding="utf-8-sig")
    d["horizon"] = d["khoang_du_bao"].astype(str).str.replace("h", "", regex=False).astype(int)
    methods = [c for c in d.columns if c.startswith(("du_bao_", "doi_chieu_"))]
    long = d.melt(id_vars=["moc_phat", "moc_dich", "horizon", "gia_tri_that"],
                  value_vars=methods, var_name="method", value_name="pred")
    long = long.rename(columns={"moc_phat": "origin", "moc_dich": "target", "gia_tri_that": "actual"})
    long["origin"] = pd.to_datetime(long["origin"])
    long["target"] = pd.to_datetime(long["target"])
    long["method"] = long["method"].map(lambda m: METHOD_NAMES.get(m, m))
    return long[["origin", "target", "horizon", "method", "actual", "pred"]]


# ---------------------------------------------------------------------------
# Kiểm tra đầu vào
# ---------------------------------------------------------------------------

def check_reconstruction(long: pd.DataFrame, data: Path, truth: pd.Series) -> pd.DataFrame:
    """Đối chiếu từng (kịch bản, phương pháp) với mặt nạ trong data/."""
    rows = []
    for sc, g_sc in long.groupby("scenario"):
        expected = set(load_mask_runs(data, sc)["timestamp"])
        for m, g in g_sc.groupby("method"):
            got = set(g["timestamp"])
            rows.append({
                "kich_ban": sc, "phuong_phap": m,
                "so_moc_can_cham": len(expected),
                "so_moc_co_du_doan": int(g["pred"].notna().sum()),
                "so_moc_thieu": len(expected - got) + int(g["pred"].isna().sum()),
                "so_moc_thua": len(got - expected),
                "gia_tri_goc_khop_data": bool(np.allclose(g["actual"], truth.reindex(g["timestamp"]).values)),
            })
    return pd.DataFrame(rows)


def check_forecast(long: pd.DataFrame, data: Path, truth: pd.Series) -> pd.DataFrame:
    samples = load_forecast_samples(data)
    key = lambda d: set(zip(d["origin"], d["horizon"]))
    rows = []
    for m, g in long.groupby("method"):
        exp, got = key(samples), key(g)
        rows.append({
            "phuong_phap": m, "so_moc_can_cham": len(exp),
            "so_moc_co_du_doan": int(g["pred"].notna().sum()),
            "so_moc_thieu": len(exp - got) + int(g["pred"].isna().sum()),
            "so_moc_thua": len(got - exp),
            "gia_tri_that_khop_data": bool(np.allclose(g["actual"], truth.reindex(g["target"]).values)),
            "dich_bang_phat_cong_h": bool((g["target"] - g["origin"] == pd.to_timedelta(g["horizon"], unit="h")).all()),
        })
    out = pd.DataFrame(rows)
    # Hai cách đối chiếu phải đúng định nghĩa trong docs/DU_AN.md
    for name, ref in [("Đối chiếu: giữ nguyên", lambda g: truth.reindex(g["origin"]).values),
                      ("Đối chiếu: cùng giờ hôm trước",
                       lambda g: truth.reindex(g["target"] - pd.Timedelta(hours=24)).values)]:
        g = long[long["method"] == name]
        if len(g):
            out.loc[out["phuong_phap"] == name, "dung_dinh_nghia_doi_chieu"] = bool(np.allclose(g["pred"], ref(g)))
    return out


# ---------------------------------------------------------------------------
# Sai số và độ ổn định
# ---------------------------------------------------------------------------

def _unit_stats(err: pd.Series, unit: pd.Series, prefix: str) -> dict:
    per = err.abs().groupby(unit.values).mean()
    return {f"so_{prefix}": int(len(per)),
            f"do_lech_chuan_MAE_theo_{prefix}": float(per.std(ddof=DDOF)) if len(per) > 1 else np.nan,
            f"MAE_{prefix}_tot_nhat": float(per.min()),
            f"MAE_{prefix}_te_nhat": float(per.max()),
            f"{prefix}_te_nhat": per.idxmax()}


def reconstruction_table(long: pd.DataFrame, data: Path) -> pd.DataFrame:
    rows = []
    for sc, g_sc in long.groupby("scenario"):
        seg = load_mask_runs(data, sc).set_index("timestamp")["segment"]
        for m, g in g_sc.groupby("method"):
            g = g.dropna(subset=["pred"])
            err = g["pred"] - g["actual"]
            ts = g["timestamp"]
            row = {"kich_ban": sc, "phuong_phap": m, "so_mau": len(g),
                   "MAE": err.abs().mean(), "RMSE": float(np.sqrt((err ** 2).mean())),
                   "MaxAE": err.abs().max()}
            if sc != "M1_sparse":      # điểm rời rạc thì mỗi "đoạn" chỉ có một giờ
                s = _unit_stats(err.reset_index(drop=True), seg.reindex(ts).reset_index(drop=True), "doan")
                first_ts = ts.groupby(seg.reindex(ts).values).min()
                s["doan_te_nhat"] = str(first_ts[s["doan_te_nhat"]])
                row.update(s)
            row.update(_unit_stats(err.reset_index(drop=True), ts.dt.date.astype(str).reset_index(drop=True), "ngay"))
            rows.append(row)
    t = pd.DataFrame(rows)
    t["_o"] = t["phuong_phap"].map({m: i for i, m in enumerate(METHOD_ORDER)})
    t = t.sort_values(["kich_ban", "_o"]).drop(columns="_o").reset_index(drop=True)
    # Thứ tự cột cố định, không phụ thuộc kịch bản nào được đọc trước (M1 không có cột theo đoạn)
    cols = ["kich_ban", "phuong_phap", "so_mau", "MAE", "RMSE", "MaxAE",
            "so_doan", "do_lech_chuan_MAE_theo_doan", "MAE_doan_tot_nhat", "MAE_doan_te_nhat", "doan_te_nhat",
            "so_ngay", "do_lech_chuan_MAE_theo_ngay", "MAE_ngay_tot_nhat", "MAE_ngay_te_nhat", "ngay_te_nhat"]
    return t.reindex(columns=cols)


def forecast_table(long: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for (h, m), g in long.groupby(["horizon", "method"]):
        g = g.dropna(subset=["pred"])
        err = g["pred"] - g["actual"]
        row = {"tam_du_bao_gio": h, "phuong_phap": m, "so_mau": len(g),
               "MAE": err.abs().mean(), "RMSE": float(np.sqrt((err ** 2).mean())), "MaxAE": err.abs().max()}
        row.update(_unit_stats(err.reset_index(drop=True),
                               g["origin"].dt.date.astype(str).reset_index(drop=True), "ngay"))
        rows.append(row)
    t = pd.DataFrame(rows)
    t["_o"] = t["phuong_phap"].map({m: i for i, m in enumerate(METHOD_ORDER)})
    return t.sort_values(["tam_du_bao_gio", "_o"]).drop(columns="_o").reset_index(drop=True)


def lagrange_vs_newton(long: pd.DataFrame, by: list[str], task: str) -> pd.DataFrame:
    w = long[long["method"].isin(["Lagrange", "Newton"])]
    key = by + (["timestamp"] if "timestamp" in long else ["origin"])
    p = w.pivot_table(index=key, columns="method", values="pred").dropna()
    a = w.pivot_table(index=key, columns="method", values="actual").mean(axis=1)
    diff = (p["Lagrange"] - p["Newton"]).abs()
    mae = lambda c: (p[c] - a.reindex(p.index)).abs()
    out = pd.DataFrame({
        "so_moc_chung": diff.groupby(level=by).size(),
        "chenh_lech_lon_nhat_C": diff.groupby(level=by).max(),
        "chenh_lech_trung_binh_C": diff.groupby(level=by).mean(),
        "MAE_Lagrange": mae("Lagrange").groupby(level=by).mean(),
        "MAE_Newton": mae("Newton").groupby(level=by).mean(),
    }).reset_index()
    ca = out.pop(by[0]).astype(str)
    out.insert(0, "ca", ca + (" giờ" if by[0] == "horizon" else ""))
    out.insert(0, "bai_toan", task)
    return out


# ---------------------------------------------------------------------------
# Ghi chú độ ổn định (sinh từ số liệu để không lệch với bảng)
# ---------------------------------------------------------------------------

def _ties(g: pd.DataFrame, col: str, best: str = "min", tol: float = 1e-9) -> str:
    """Tên mọi phương pháp đạt giá trị tốt nhất (bằng nhau trong sai số làm tròn)."""
    v = g[col].min() if best == "min" else g[col].max()
    names = g.loc[(g[col] - v).abs() <= tol, "phuong_phap"].tolist()
    return " = ".join(names)


def stability_notes(rec: pd.DataFrame | None, fc: pd.DataFrame | None, ln: pd.DataFrame) -> str:
    L = ["# Ghi chú về độ ổn định (TV4, Tuần 4)", "",
         "Độ ổn định đo bằng độ lệch chuẩn mẫu (ddof=1) của MAE tính trên từng đơn vị: "
         "từng **đoạn che** với bài khôi phục, từng **ngày phát dự báo** với bài dự báo. "
         "Số càng nhỏ thì sai số càng đều giữa các đoạn hoặc các ngày. Đơn vị: °C.", ""]
    if rec is not None and len(rec):
        L += ["## Khôi phục", ""]
        for sc, g in rec.groupby("kich_ban"):
            col = "do_lech_chuan_MAE_theo_doan" if sc != "M1_sparse" else "do_lech_chuan_MAE_theo_ngay"
            don_vi = "đoạn" if sc != "M1_sparse" else "ngày"
            worst_col = "doan_te_nhat" if sc != "M1_sparse" else "ngay_te_nhat"
            worst_mae = "MAE_doan_te_nhat" if sc != "M1_sparse" else "MAE_ngay_te_nhat"
            w = g.loc[g[worst_mae].idxmax()]
            L.append(f"- **{sc}** ({int(g['so_mau'].iloc[0])} giờ): MAE thấp nhất là {_ties(g, 'MAE')} "
                     f"({g['MAE'].min():.3f}); ổn định nhất theo {don_vi} là {_ties(g, col)} "
                     f"(độ lệch chuẩn {g[col].min():.3f}). "
                     + (f"Đoạn khó nhất bắt đầu lúc {w[worst_col]}" if don_vi == "đoạn"
                        else f"Ngày khó nhất là {w[worst_col]}")
                     + f": {_ties(g, worst_mae, 'max')} có MAE {w[worst_mae]:.3f}.")
        L.append("")
    if fc is not None and len(fc):
        L += ["## Dự báo", ""]
        for h, g in fc.groupby("tam_du_bao_gio"):
            col = "do_lech_chuan_MAE_theo_ngay"
            ls = g[g["phuong_phap"].isin(METHOD_ORDER[:4])]
            L.append(f"- **Trước {h} giờ** ({int(g['so_mau'].iloc[0])} mẫu): MAE thấp nhất là {_ties(g, 'MAE')} "
                     f"({g['MAE'].min():.3f}); trong bốn phương pháp, thấp nhất là {_ties(ls, 'MAE')} "
                     f"({ls['MAE'].min():.3f}). Ổn định nhất theo ngày là {_ties(g, col)} "
                     f"(độ lệch chuẩn {g[col].min():.3f}).")
            if h == 24:
                L.append("  Ở tầm 24 giờ, \"cùng giờ hôm trước\" của giờ đích chính là mốc phát, nên hai "
                         "cách đối chiếu cho cùng một kết quả.")
        L.append("")
    if len(ln):
        L += ["## Lagrange và Newton", "",
              f"Trên cùng tập nút, hai cách chênh nhau tối đa {ln['chenh_lech_lon_nhat_C'].max():.1e} °C "
              f"trên {int(ln['so_moc_chung'].sum())} mốc. Mức này chỉ là sai số làm tròn số thực của máy "
              "tính, khớp với lý thuyết: hai công thức cho cùng một đa thức nội suy.", ""]
    return "\n".join(L)


# ---------------------------------------------------------------------------

def run(root: Path, tv1: Path | None, tv2: Path | None, tv3: Path | None, out_dir: Path) -> dict:
    data = root / "data"
    truth = load_truth_series(data)
    res = {"inputs": {}}

    rec_parts = []
    for name, path, sc in [("TV1", tv1, "M1_sparse"), ("TV2", tv2, None)]:
        if path is not None and path.exists():
            rec_parts.append(read_reconstruction(path, sc))
            res["inputs"][name] = str(path.relative_to(root)) if path.is_relative_to(root) else str(path)
        else:
            res["inputs"][name] = None
    rec_long = pd.concat(rec_parts, ignore_index=True) if rec_parts else None
    fc_long = read_forecast(tv3) if tv3 is not None and tv3.exists() else None
    res["inputs"]["TV3"] = (str(tv3.relative_to(root)) if tv3 is not None and tv3.exists() and tv3.is_relative_to(root)
                            else (str(tv3) if tv3 is not None and tv3.exists() else None))

    out_dir.mkdir(parents=True, exist_ok=True)
    ln_parts = []
    if rec_long is not None:
        res["kiem_tra_khoi_phuc"] = check_reconstruction(rec_long, data, truth)
        res["bang_khoi_phuc"] = reconstruction_table(rec_long, data)
        ln_parts.append(lagrange_vs_newton(rec_long, ["scenario"], "Khôi phục"))
    if fc_long is not None:
        res["kiem_tra_du_bao"] = check_forecast(fc_long, data, truth)
        res["bang_du_bao"] = forecast_table(fc_long)
        ln_parts.append(lagrange_vs_newton(fc_long, ["horizon"], "Dự báo"))
    res["lagrange_newton"] = pd.concat(ln_parts, ignore_index=True) if ln_parts else pd.DataFrame()

    files = {"bang_khoi_phuc": "bang_sai_so_khoi_phuc.csv", "bang_du_bao": "bang_sai_so_du_bao.csv",
             "lagrange_newton": "doi_chieu_lagrange_newton.csv",
             "kiem_tra_khoi_phuc": "kiem_tra_dau_vao_khoi_phuc.csv",
             "kiem_tra_du_bao": "kiem_tra_dau_vao_du_bao.csv"}
    for k, fn in files.items():
        if k in res and len(res[k]):
            res[k].to_csv(out_dir / fn, index=False, encoding="utf-8-sig", float_format="%.6g")
        elif (out_dir / fn).exists():
            (out_dir / fn).unlink()      # bỏ bảng cũ của phần lần này không có đầu vào
    notes = stability_notes(res.get("bang_khoi_phuc"), res.get("bang_du_bao"), res["lagrange_newton"])
    thieu = []
    for k in ["kiem_tra_khoi_phuc", "kiem_tra_du_bao"]:
        if k in res:
            c = res[k]
            for _, r in c[(c["so_moc_thieu"] > 0) | (c["so_moc_thua"] > 0)].iterrows():
                ten = (r["kich_ban"] + ", " if "kich_ban" in c else "") + r["phuong_phap"]
                thieu.append(f"- {ten}: thiếu {r['so_moc_thieu']} mốc, thừa {r['so_moc_thua']} mốc "
                             f"so với {r['so_moc_can_cham']} mốc cần chấm.")
    notes += "\n## Mốc thiếu dự đoán\n\n" + ("\n".join(thieu) if thieu else
             "Không có: mọi phương pháp đều có dự đoán ở đúng các mốc cần chấm.") + "\n"
    missing = [k for k, v in res["inputs"].items() if v is None]
    if missing:
        notes += "\n## Còn thiếu\n\nChưa có kết quả của: " + ", ".join(missing) + ".\n"
    (out_dir / "ghi_chu_do_on_dinh.md").write_text(notes, encoding="utf-8")
    res["ghi_chu"] = notes
    return res


def main() -> None:
    root = Path(__file__).resolve().parents[2]
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--tv1", default=str(root / "reports/tv1_week4/m1_predictions.csv"))
    ap.add_argument("--tv2", default=str(root / "reports/tv2_week4/point_predictions.csv"))
    ap.add_argument("--tv3", default=str(root / "reports/tv3_forecast_results.csv"))
    ap.add_argument("--out-dir", default=str(root / "reports/tv4_week4"))
    a = ap.parse_args()
    res = run(root, Path(a.tv1), Path(a.tv2), Path(a.tv3), Path(a.out_dir))
    pd.set_option("display.width", 200)
    for k in ["kiem_tra_khoi_phuc", "kiem_tra_du_bao"]:
        if k in res:
            print(f"\n== {k}\n", res[k].to_string(index=False))
    for k in ["bang_khoi_phuc", "bang_du_bao", "lagrange_newton"]:
        if k in res and len(res[k]):
            print(f"\n== {k}\n", res[k].round(4).to_string(index=False))
    print("\n" + res["ghi_chu"])
    print("Đã lưu vào:", a.out_dir)


if __name__ == "__main__":
    main()
