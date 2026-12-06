from __future__ import annotations
import argparse, importlib.util, sys
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

def load_module(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod

def score(truth, pred):
    err = np.asarray(pred, float) - np.asarray(truth, float)
    return float(np.mean(np.abs(err))), float(np.sqrt(np.mean(err**2))), float(np.max(np.abs(err)))

def masked_runs(mask):
    ids = np.flatnonzero(mask)
    if not len(ids): return []
    cuts = np.flatnonzero(np.diff(ids) > 1)
    starts = np.r_[ids[0], ids[cuts+1]]
    ends = np.r_[ids[cuts], ids[-1]]
    return list(zip(starts, ends))

def local_nodes(observed, a, b, k):
    known = np.flatnonzero(np.isfinite(observed))
    left, right = known[known < a], known[known > b]
    nl, nr = (k+1)//2, k//2
    if len(left) < nl: nl, nr = len(left), k-len(left)
    if len(right) < nr: nr, nl = len(right), k-len(right)
    ids = np.r_[left[-nl:] if nl else np.array([], dtype=int),
                right[:nr] if nr else np.array([], dtype=int)]
    if len(ids) < 2:
        raise ValueError(f"Không đủ nút cho đoạn {a}:{b}")
    return ids

def predict_newton_or_lagrange(df, method, k, newton, lagrange):
    hours = df.hour.to_numpy(float)
    obs = df.observed.to_numpy(float)
    mask = df["mask"].to_numpy(bool)
    out = obs.copy()
    for a,b in masked_runs(mask):
        ids = local_nodes(obs,a,b,k)
        q = hours[a:b+1]
        if method == "Newton":
            out[a:b+1] = newton.newton_interpolate(hours[ids],obs[ids],q)
        else:
            out[a:b+1] = [lagrange.lagrange_interpolate(
                hours[ids].tolist(),obs[ids].tolist(),float(x)) for x in q]
    return out

def predict_spline(df, spline):
    hours=df.hour.to_numpy(float)
    obs=df.observed.to_numpy(float)
    mask=df["mask"].to_numpy(bool)
    known=np.flatnonzero(~mask & np.isfinite(obs))
    if len(known)<3: raise ValueError("Spline cần ít nhất 3 nút đã biết")
    out=obs.copy()
    out[mask]=spline.noi_suy_spline(hours[known],obs[known],hours[mask])
    return out

def predict_ls(df, ls, degree, n_side):
    hours=df.hour.to_numpy(float).tolist()
    obs=df.observed.to_numpy(float).tolist()
    mask=df["mask"].to_numpy(bool).tolist()
    filled,_=ls.reconstruct_gaps(hours,obs,mask,ls.polynomial_predictor(degree),n_side)
    return np.asarray(filled,float)

def evaluate(df, pred):
    m=df["mask"].to_numpy(bool)
    return score(df.truth.to_numpy(float)[m],pred[m])


def create_plots(results, segments, points, outdir):
    """Tạo biểu đồ so sánh sai số và minh họa một đoạn khôi phục khó."""
    scenario_order = ["M2_3h", "M3_6h", "M4_12h"]
    method_order = ["Newton", "Lagrange", "Natural cubic spline", "Polynomial least squares"]
    method_labels = {
        "Newton": "Newton",
        "Lagrange": "Lagrange",
        "Natural cubic spline": "Cubic Spline",
        "Polynomial least squares": "Least Squares",
    }
    colors = ["#2878B5", "#F28E2B", "#59A14F", "#B07AA1"]

    # Biểu đồ MAE và RMSE: mỗi kịch bản có bốn phương pháp.
    x = np.arange(len(scenario_order))
    width = 0.19
    for metric in ["MAE_C", "RMSE_C"]:
        fig, ax = plt.subplots(figsize=(10, 5.8))
        for i, method in enumerate(method_order):
            vals = []
            for scenario in scenario_order:
                row = results[(results["scenario"] == scenario) & (results["method"] == method)]
                vals.append(float(row.iloc[0][metric]) if not row.empty else np.nan)
            ax.bar(x + (i - 1.5) * width, vals, width, label=method_labels[method], color=colors[i])

        metric_name = "MAE" if metric == "MAE_C" else "RMSE"
        ax.set_title(f"So sánh {metric_name} giữa các phương pháp khôi phục")
        ax.set_xlabel("Kịch bản dữ liệu bị khuyết")
        ax.set_ylabel(f"{metric_name} (°C)")
        ax.set_xticks(x)
        ax.set_xticklabels(["M2 – thiếu 3 giờ", "M3 – thiếu 6 giờ", "M4 – thiếu 12 giờ"])
        ax.grid(axis="y", alpha=0.25)
        ax.legend(ncol=2, frameon=False)
        fig.tight_layout()
        filename = "week4_mae_comparison.png" if metric == "MAE_C" else "week4_rmse_comparison.png"
        fig.savefig(outdir / filename, dpi=220, bbox_inches="tight")
        plt.close(fig)

    # Chọn đoạn có MAE lớn nhất trong toàn bộ kết quả segment-level.
    if not segments.empty and not points.empty:
        worst = segments.loc[segments["MAE_C"].idxmax()]
        start, end = pd.to_datetime(worst["start"]), pd.to_datetime(worst["end"])
        plot_data = points[
            (points["scenario"] == worst["scenario"]) &
            (pd.to_datetime(points["timestamp"]) >= start) &
            (pd.to_datetime(points["timestamp"]) <= end)
        ].copy()
        plot_data["timestamp"] = pd.to_datetime(plot_data["timestamp"])
        if not plot_data.empty:
            fig, ax = plt.subplots(figsize=(11, 5.8))
            # Giá trị thực tế giống nhau giữa các phương pháp, chỉ vẽ một lần.
            actual = plot_data[plot_data["method"] == method_order[0]].sort_values("timestamp")
            if actual.empty:
                actual = plot_data.sort_values("timestamp").drop_duplicates("timestamp")
            ax.plot(actual["timestamp"], actual["actual_C"], color="black",
                    marker="o", linewidth=2.5, label="Nhiệt độ thực tế")

            for i, method in enumerate(method_order):
                sub = plot_data[plot_data["method"] == method].sort_values("timestamp")
                if not sub.empty:
                    ax.plot(sub["timestamp"], sub["predicted_C"], marker=".",
                            linewidth=1.7, color=colors[i], label=method_labels[method])

            ax.set_title(
                f"Khôi phục đoạn có sai số lớn nhất – {worst['scenario']}\n"
                f"{start:%d/%m/%Y %H:%M} đến {end:%d/%m/%Y %H:%M}"
            )
            ax.set_xlabel("Thời gian")
            ax.set_ylabel("Nhiệt độ (°C)")
            ax.grid(alpha=0.25)
            ax.legend(ncol=2, frameon=False)
            fig.autofmt_xdate()
            fig.tight_layout()
            fig.savefig(outdir / "week4_worst_segment_reconstruction.png", dpi=220, bbox_inches="tight")
            plt.close(fig)


def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("--data-root",default="data")
    ap.add_argument("--out-dir",default="reports/tv2_week4")
    args=ap.parse_args()
    root=Path.cwd().resolve()
    data=Path(args.data_root).resolve()
    outdir=Path(args.out_dir).resolve()
    outdir.mkdir(parents=True,exist_ok=True)

    newton_dir=root/"src/methods/tv2_newton"
    sys.path.insert(0,str(newton_dir))
    import newton
    lagrange=load_module("tv1_lagrange",root/"src/methods/lagrange/lagrange.py")
    spline=load_module("tv3_spline",root/"src/methods/spline.py")
    ls=load_module("tv4_least_squares",root/"src/methods/tv4/least_squares.py")

    scenarios=["M2_3h","M3_6h","M4_12h"]
    k_grid=[2,3,4,5,6,8,10,12,16,20,24]
    degrees=[1,2,3]
    n_sides=[1,2,3,4,6,8,12]
    tune_rows=[]
    chosen={}

    # Chỉ dùng validation để chọn tham số.
    for sc in scenarios:
        v=pd.read_csv(data/"reconstruction"/"valid"/f"{sc}.csv",sep=";")
        ts=pd.to_datetime(v["Date"]+" "+v["Time"],format="%d/%m/%Y %H:%M")
        v=v.copy()
        v["timestamp"]=ts
        v["hour"]=np.arange(len(v),dtype=float)
        v["mask"]=v["mask"].astype(str).str.upper().eq("TRUE")
        v["observed"]=pd.to_numeric(v["Temperature_2m"],errors="coerce")
        v["truth"]=pd.to_numeric(v["temperature_original_scoring_only"],errors="coerce")

        # Newton và Lagrange dùng cùng số nút k, cùng cách chọn nút hai phía.
        for method in ["Newton","Lagrange"]:
            candidates=[]
            for k in k_grid:
                p=predict_newton_or_lagrange(v,method,k,newton,lagrange)
                mae,rmse,maxae=evaluate(v,p)
                row={"scenario":sc,"method":method,"k":k,"MAE_C":mae,"RMSE_C":rmse,"MaxAE_C":maxae}
                tune_rows.append(row); candidates.append(row)
            chosen[(sc,method)]=min(candidates,key=lambda r:r["MAE_C"])["k"]

        # Spline tự nhiên: dùng toàn bộ nút quan sát của split, không có tham số tune.
        p=predict_spline(v,spline)
        mae,rmse,maxae=evaluate(v,p)
        tune_rows.append({"scenario":sc,"method":"Natural cubic spline",
                          "parameter":"natural; all observed nodes",
                          "MAE_C":mae,"RMSE_C":rmse,"MaxAE_C":maxae})
        chosen[(sc,"Natural cubic spline")]=None

        # Least Squares: chọn bậc và số nút mỗi phía trên validation.
        candidates=[]
        for degree in degrees:
            for n_side in n_sides:
                p=predict_ls(v,ls,degree,n_side)
                mae,rmse,maxae=evaluate(v,p)
                row={"scenario":sc,"method":"Polynomial least squares",
                     "degree":degree,"n_side":n_side,
                     "MAE_C":mae,"RMSE_C":rmse,"MaxAE_C":maxae}
                tune_rows.append(row); candidates.append(row)
        best=min(candidates,key=lambda r:r["MAE_C"])
        chosen[(sc,"Polynomial least squares")]=(best["degree"],best["n_side"])

    tuning=pd.DataFrame(tune_rows)
    tuning.to_csv(outdir/"validation_tuning.csv",index=False,encoding="utf-8-sig")

    # Test: tham số đã khóa từ validation.
    test_rows=[]; segment_rows=[]; point_rows=[]
    for sc in scenarios:
        d=pd.read_csv(data/"reconstruction"/"test"/f"{sc}.csv",sep=";")
        d["timestamp"]=pd.to_datetime(d["Date"]+" "+d["Time"],format="%d/%m/%Y %H:%M")
        d["hour"]=np.arange(len(d),dtype=float)
        d["mask"]=d["mask"].astype(str).str.upper().eq("TRUE")
        d["observed"]=pd.to_numeric(d["Temperature_2m"],errors="coerce")
        d["truth"]=pd.to_numeric(d["temperature_original_scoring_only"],errors="coerce")

        methods=["Newton","Lagrange","Natural cubic spline","Polynomial least squares"]
        for method in methods:
            param=chosen[(sc,method)]
            if method in ("Newton","Lagrange"):
                pred=predict_newton_or_lagrange(d,method,int(param),newton,lagrange)
                param_text=f"k={param}"
            elif method=="Natural cubic spline":
                pred=predict_spline(d,spline); param_text="natural; all observed nodes"
            else:
                degree,n_side=param
                pred=predict_ls(d,ls,int(degree),int(n_side))
                param_text=f"degree={degree}; n_side={n_side}"

            mask=d["mask"].to_numpy(bool)
            mae,rmse,maxae=evaluate(d,pred)
            err=pred[mask]-d.truth.to_numpy(float)[mask]
            dates=d.timestamp.to_numpy()[mask]
            perday=pd.DataFrame({"date":pd.to_datetime(dates).date,"abs_err":np.abs(err)}).groupby("date").abs_err.mean()
            test_rows.append({"scenario":sc,"method":method,"selected_params":param_text,
                              "n_masked":int(mask.sum()),"MAE_C":mae,"RMSE_C":rmse,
                              "MaxAE_C":maxae,"MAE_std_by_day_C":float(perday.std(ddof=1)),
                              "worst_day_MAE_C":float(perday.max())})
            for a,b in masked_runs(mask):
                e=pred[a:b+1]-d.truth.to_numpy(float)[a:b+1]
                segment_rows.append({"scenario":sc,"method":method,
                    "start":str(d.timestamp.iloc[a]),"end":str(d.timestamp.iloc[b]),
                    "length_hours":b-a+1,"MAE_C":float(np.mean(np.abs(e))),
                    "RMSE_C":float(np.sqrt(np.mean(e**2))),"MaxAE_C":float(np.max(np.abs(e)))})
            for idx in np.flatnonzero(mask):
                point_rows.append({"scenario":sc,"method":method,
                    "timestamp":str(d.timestamp.iloc[idx]),"actual_C":float(d.truth.iloc[idx]),
                    "predicted_C":float(pred[idx]),"absolute_error_C":float(abs(pred[idx]-d.truth.iloc[idx]))})

    results=pd.DataFrame(test_rows)
    segments=pd.DataFrame(segment_rows)
    points=pd.DataFrame(point_rows)
    results.to_csv(outdir/"test_summary.csv",index=False,encoding="utf-8-sig")
    segments.to_csv(outdir/"segment_errors.csv",index=False,encoding="utf-8-sig")
    points.to_csv(outdir/"point_predictions.csv",index=False,encoding="utf-8-sig")

    # Ví dụ sai số lớn nhất theo từng phương pháp/kịch bản.
    worst=segments.sort_values("MAE_C",ascending=False).groupby(["scenario","method"],as_index=False).head(1)
    worst.to_csv(outdir/"worst_segments.csv",index=False,encoding="utf-8-sig")

    # Tạo biểu đồ minh họa từ chính kết quả test vừa tính.
    create_plots(results, segments, points, outdir)

    print("\nTHAM SỐ ĐƯỢC CHỌN TRÊN VALIDATION")
    for key,val in chosen.items(): print(key, "=>", val)
    print("\nKẾT QUẢ TEST")
    print(results.round(4).to_string(index=False))
    print("\nĐÃ LƯU CSV VÀ BIỂU ĐỒ TẠI:",outdir)
    print("Biểu đồ: week4_mae_comparison.png, week4_rmse_comparison.png, week4_worst_segment_reconstruction.png")

if __name__=="__main__":
    main()
