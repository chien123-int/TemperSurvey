"""
Kiểm thử cho newton.py và newton_experiments.py.

Chạy:  pytest tests/ -v
Đặt tests/ cạnh newton.py (hoặc trong repo, file tự tìm src/methods).
Các test "dữ liệu thật" tự bỏ qua (skip) nếu không tìm thấy dữ liệu.
"""
import hashlib
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

for p in [Path(__file__).resolve().parent.parent, Path(__file__).resolve().parent.parent / "src" / "methods"]:
    if (p / "newton.py").exists():
        sys.path.insert(0, str(p))
        break

import newton as nw
import newton_experiments as ex


# =========================================================================== #
# 1. Lõi toán học
# =========================================================================== #
class TestNewtonCore:
    def test_reproduces_polynomial_exactly(self):
        f = lambda x: 2 * x**3 - x**2 + 0.5 * x + 3
        xs = np.array([0.0, 1.0, 2.0, 4.0])  # 4 nút -> bậc 3, nút không cách đều
        q = np.array([-1.0, 0.5, 3.0, 7.0])  # gồm cả ngoại suy
        np.testing.assert_allclose(nw.newton_interpolate(xs, f(xs), q), f(q), atol=1e-9)

    def test_passes_through_nodes(self):
        rng = np.random.default_rng(0)
        xs = np.arange(8.0)
        ys = rng.normal(25, 3, 8)
        np.testing.assert_allclose(nw.newton_interpolate(xs, ys, xs), ys, atol=1e-9)

    def test_known_divided_differences(self):
        # f(x)=x^2 tại 0,1,2: f[x0]=0, f[x0,x1]=1, f[x0,x1,x2]=1
        np.testing.assert_allclose(nw.divided_differences([0, 1, 2], [0, 1, 4]), [0, 1, 1])

    def test_single_node_is_constant(self):
        np.testing.assert_allclose(nw.newton_interpolate([5.0], [27.0], [0, 5, 100]), 27.0)

    def test_two_nodes_is_line(self):
        out = nw.newton_interpolate([0, 10], [20, 30], [0, 5, 10, 20])
        np.testing.assert_allclose(out, [20, 25, 30, 40])

    def test_unsorted_nodes_same_result(self):
        xs = np.array([3.0, 0.0, 2.0, 1.0])
        ys = np.array([5.0, 1.0, 9.0, 4.0])
        a = nw.newton_interpolate(xs, ys, [0.5, 2.5])
        b = nw.newton_interpolate(np.sort(xs), ys[np.argsort(xs)], [0.5, 2.5])
        np.testing.assert_allclose(a, b)

    def test_scalar_query_and_shape(self):
        xs, ys = [0.0, 1.0, 2.0], [1.0, 2.0, 5.0]
        assert np.ndim(nw.newton_interpolate(xs, ys, 1.5)) == 0
        assert nw.newton_interpolate(xs, ys, np.zeros((2, 3))).shape == (2, 3)

    def test_matches_lagrange_on_random_nodes(self):
        rng = np.random.default_rng(1)
        for n in (2, 3, 5, 8):
            xs = np.sort(rng.choice(np.arange(0, 40), n, replace=False)).astype(float)
            ys = rng.normal(28, 4, n)
            q = np.linspace(xs.min(), xs.max(), 25)
            assert nw.compare_with_lagrange(xs, ys, q)["max_abs_diff"] < 1e-8

    def test_large_hour_values_stay_stable(self):
        # Mốc giờ lớn (ví dụ ~2800) nhờ chuẩn hóa nút vẫn cho kết quả chính xác với dữ liệu tuyến tính
        xs = 2800.0 + np.arange(6)
        ys = 20 + 0.3 * (xs - 2800)
        np.testing.assert_allclose(nw.newton_interpolate(xs, ys, [2802.5, 2810]), [20.75, 23.0], atol=1e-8)

    def test_extrapolation_is_not_clipped(self):
        # Quy tắc ngoại suy: đa thức không bị cắt. Dữ liệu tuyến tính -> ngoại suy tuyến tính.
        out = nw.newton_interpolate([0, 1, 2], [0, 1, 2], [10])
        np.testing.assert_allclose(out, [10.0], atol=1e-9)

    @pytest.mark.parametrize("bad_x,bad_y,exc", [
        ([1, 1, 2], [1, 2, 3], ValueError),            # nút trùng
        ([1, 2, 3], [1, 2], ValueError),                # lệch độ dài
        ([1, 2, np.nan], [1, 2, 3], ValueError),        # NaN ở x
        ([1, 2, 3], [1, np.nan, 3], ValueError),        # NaN ở y
        ([], [], ValueError),                           # rỗng
    ])
    def test_invalid_input_raises(self, bad_x, bad_y, exc):
        with pytest.raises(exc):
            nw.newton_interpolate(bad_x, bad_y, [1.5])


# =========================================================================== #
# 2. Khôi phục
# =========================================================================== #
class TestReconstruct:
    def test_runs_detection(self):
        m = np.array([0, 1, 1, 0, 0, 1, 0, 1, 1, 1], dtype=bool)
        assert ex._runs(m) == [(1, 2), (5, 5), (7, 9)]
        assert ex._runs(np.zeros(5, dtype=bool)) == []

    def test_linear_series_recovered_exactly(self):
        h = np.arange(24.0)
        truth = 20 + 0.5 * h
        obs = truth.copy()
        obs[[5, 6, 7, 15]] = np.nan
        for k in (2, 3, 4, 6):
            filled = ex.reconstruct_newton(h, obs, k)
            np.testing.assert_allclose(filled, truth, atol=1e-8)

    def test_quadratic_recovered_with_k3_or_more(self):
        h = np.arange(30.0)
        truth = 10 + 0.2 * h - 0.01 * h**2
        obs = truth.copy()
        obs[10:13] = np.nan
        np.testing.assert_allclose(ex.reconstruct_newton(h, obs, 4), truth, atol=1e-8)

    def test_known_values_preserved_and_no_nan_left(self):
        rng = np.random.default_rng(2)
        h = np.arange(48.0)
        truth = 27 + 4 * np.sin(2 * np.pi * h / 24) + rng.normal(0, .1, 48)
        obs = truth.copy()
        obs[[3, 4, 5, 20, 33]] = np.nan
        filled = ex.reconstruct_newton(h, obs, 4)
        known = ~np.isnan(obs)
        np.testing.assert_array_equal(filled[known], obs[known])
        assert not np.isnan(filled).any()

    def test_input_not_mutated(self):
        h = np.arange(10.0)
        obs = np.arange(10.0) * 1.0
        obs[4] = np.nan
        before = obs.copy()
        ex.reconstruct_newton(h, obs, 4)
        np.testing.assert_array_equal(obs, before)  # NaN == NaN qua assert_array_equal

    def test_gap_at_edges_does_not_crash(self):
        h = np.arange(20.0)
        truth = 20 + 0.5 * h
        obs = truth.copy()
        obs[:2] = np.nan
        obs[-2:] = np.nan
        filled = ex.reconstruct_newton(h, obs, 4)
        assert not np.isnan(filled).any()
        np.testing.assert_allclose(filled, truth, atol=1e-8)  # dữ liệu tuyến tính -> ngoại suy chính xác

    def test_k_larger_than_available_is_capped(self):
        h = np.arange(6.0)
        obs = np.array([1.0, 2.0, np.nan, 4.0, 5.0, 6.0])
        assert np.isfinite(ex.reconstruct_newton(h, obs, 50)[2])

    def test_needs_two_known_points(self):
        with pytest.raises(ValueError):
            ex.reconstruct_newton([0, 1, 2], [1.0, np.nan, np.nan], 2)

    def test_uses_only_nearest_nodes(self):
        # Giá trị rất xa đoạn thiếu không được ảnh hưởng kết quả khi k nhỏ
        h = np.arange(40.0)
        base = 20 + 0.5 * h
        obs = base.copy(); obs[20] = np.nan
        far = obs.copy(); far[0] = 999.0
        a = ex.reconstruct_newton(h, obs, 4)[20]
        b = ex.reconstruct_newton(h, far, 4)[20]
        assert a == pytest.approx(b)


# =========================================================================== #
# 3. Dự báo
# =========================================================================== #
class TestForecast:
    def test_linear_series_exact(self):
        temps = 20 + 0.1 * np.arange(200.0)
        p = ex.forecast_newton(temps, [100, 150], [6, 24], k=2, stride=1)
        np.testing.assert_allclose(p, [temps[106], temps[174]], atol=1e-8)

    def test_stride_used_for_node_spacing(self):
        temps = 20 + 0.1 * np.arange(200.0)
        p = ex.forecast_newton(temps, [150], [1], k=3, stride=24)  # nút: 102, 126, 150
        np.testing.assert_allclose(p, [temps[151]], atol=1e-8)

    def test_no_future_leakage(self):
        rng = np.random.default_rng(3)
        temps = 27 + rng.normal(0, 2, 300)
        origin, hz = 100, 24
        a = ex.forecast_newton(temps, [origin], [hz], k=4, stride=3)[0]
        # Đổi toàn bộ dữ liệu SAU mốc phát hành (kể cả mốc đích) không được đổi dự báo
        t2 = temps.copy()
        t2[origin + 1:] = -50.0
        b = ex.forecast_newton(t2, [origin], [hz], k=4, stride=3)[0]
        assert a == b
        # Ngược lại, đổi dữ liệu tại nút (<= mốc phát hành) thì dự báo phải đổi
        t3 = temps.copy()
        t3[origin] += 5.0
        assert ex.forecast_newton(t3, [origin], [hz], k=4, stride=3)[0] != a

    def test_insufficient_history_gives_nan(self):
        temps = np.arange(100.0)
        p = ex.forecast_newton(temps, [10], [1], k=4, stride=24)  # cần lùi 72 giờ
        assert np.isnan(p[0])

    def test_output_shape(self):
        temps = np.arange(200.0)
        assert ex.forecast_newton(temps, [50, 60, 70], [1, 6, 24], 2).shape == (3,)


# =========================================================================== #
# 4. Chỉ số & lưu file
# =========================================================================== #
class TestMetricsAndSaving:
    def test_mae_rmse(self):
        e = np.array([1.0, -1.0, 3.0, -3.0])
        assert ex.mae(e) == pytest.approx(2.0)
        assert ex.rmse(e) == pytest.approx(np.sqrt(5.0))

    def test_summarize_groups_and_nan(self):
        err = np.array([1.0, 1.0, 3.0, 3.0, np.nan])
        groups = np.array(["a", "a", "b", "b", "b"])
        s = ex.summarize(err, groups)
        assert s["n"] == 4
        assert s["MAE"] == pytest.approx(2.0)
        assert s["MAE_std_theo_ngay"] == pytest.approx(np.std([1.0, 3.0], ddof=1))
        assert s["MAE_ngay_xau_nhat"] == pytest.approx(3.0)

    def test_summarize_empty_is_nan_not_crash(self):
        s = ex.summarize(np.array([np.nan, np.nan]), np.array(["a", "b"]))
        assert s["n"] == 0 and np.isnan(s["MAE"])

    def test_save_table_refuses_inside_data_root(self, tmp_path):
        data = tmp_path / "data"; data.mkdir()
        with pytest.raises(PermissionError):
            ex.save_table(pd.DataFrame({"a": [1]}), data / "out.csv", data_root=data)
        with pytest.raises(PermissionError):
            ex.save_table(pd.DataFrame({"a": [1]}), data / "sub" / "deep.csv", data_root=data)
        assert not any(data.iterdir())

    def test_save_table_writes_outside(self, tmp_path):
        data = tmp_path / "data"; data.mkdir()
        p = ex.save_table(pd.DataFrame({"a": [1]}), tmp_path / "out" / "r.csv", data_root=data)
        assert p.exists()


# =========================================================================== #
# 5. Đọc dữ liệu (dữ liệu giả nhỏ, cùng định dạng thật)
# =========================================================================== #
def _make_dataset(root: Path, hours_per_split=48):
    """Tạo bộ dữ liệu giả cùng định dạng: phân tách ';', ngày dd/mm/YYYY, giờ H:MM."""
    start = pd.Timestamp("2026-04-03 00:00")
    rows_all = {}
    for i, s in enumerate(ex.SPLITS):
        ts = pd.date_range(start + pd.Timedelta(hours=i * hours_per_split), periods=hours_per_split, freq="h")
        h = np.arange(hours_per_split) + i * hours_per_split
        temp = np.round(26 + 0.05 * h, 1)
        df = pd.DataFrame({
            "Date": ts.strftime("%d/%m/%Y"), "Time": [f"{t.hour}:00" for t in ts],
            "Temperature_2m": temp, "Cloud_cover (%)": 50, "Relative_humidity_2m (%)": 80, "Rain (mm)": 0.0,
        })
        d = root / "reconstruction" / s; d.mkdir(parents=True)
        df.to_csv(d / "clean.csv", sep=";", index=False)
        for sc in ex.SCENARIOS:
            m = df.copy()
            mask = np.zeros(hours_per_split, dtype=bool); mask[10:13] = True
            m["mask"] = np.where(mask, "TRUE", "FALSE")
            m["temperature_original_scoring_only"] = temp
            m.loc[mask, "Temperature_2m"] = np.nan
            m.to_csv(d / f"{sc}.csv", sep=";", index=False)
        rows_all[s] = (ts, temp)
    for s in ex.SPLITS:
        ts, temp = rows_all[s]
        parts = []
        for o_idx in range(20, 30):
            for hz in ex.HORIZONS:
                o, tt = ts[o_idx], ts[o_idx] + pd.Timedelta(hours=hz)
                parts.append({
                    "forecast_origin": f"{o:%d/%m/%Y} {o.hour}:00", "horizon_hours": hz,
                    "target_timestamp": f"{tt:%d/%m/%Y} {tt.hour}:00",
                    "temperature_at_origin": temp[o_idx],
                    "target_temperature_scoring_only": round(temp[o_idx] + 0.05 * hz, 1),
                })
        d = root / "forecasting" / s; d.mkdir(parents=True)
        pd.DataFrame(parts).to_csv(d / "forecast_samples.csv", sep=";", index=False)


@pytest.fixture
def fake_root(tmp_path):
    root = tmp_path / "data"
    _make_dataset(root)
    return root


class TestLoading:
    def test_full_history_continuous(self, fake_root):
        h = ex.load_full_history(fake_root)
        assert len(h) == 3 * 48
        assert (h["hour"].diff().dropna() == 1).all()

    def test_history_gap_detected(self, fake_root):
        p = fake_root / "reconstruction" / "valid" / "clean.csv"
        df = pd.read_csv(p, sep=";").iloc[1:]  # bỏ giờ đầu -> mất liên tục
        df.to_csv(p, sep=";", index=False)
        with pytest.raises(ValueError):
            ex.load_full_history(fake_root)

    def test_load_masked(self, fake_root):
        df = ex.load_masked(fake_root, "test", "M2_3h")
        assert df["mask"].sum() == 3
        assert df.loc[df["mask"], "observed"].isna().all()
        assert df.loc[df["mask"], "truth"].notna().all()

    def test_masked_with_leaked_value_raises(self, fake_root):
        p = fake_root / "reconstruction" / "test" / "M2_3h.csv"
        df = pd.read_csv(p, sep=";")
        df.loc[10, "Temperature_2m"] = 30.0  # điểm bị che nhưng còn giá trị
        df.to_csv(p, sep=";", index=False)
        with pytest.raises(ValueError):
            ex.load_masked(fake_root, "test", "M2_3h")

    def test_forecast_samples_consistency_checked(self, fake_root):
        hist = ex.load_full_history(fake_root)
        ok = ex.load_forecast_samples(fake_root, "valid", hist)
        assert len(ok) == 30 and (ok["target_hour"] - ok["origin_hour"] == ok["horizon_hours"]).all()
        p = fake_root / "forecasting" / "valid" / "forecast_samples.csv"
        df = pd.read_csv(p, sep=";"); df.loc[0, "temperature_at_origin"] += 5
        df.to_csv(p, sep=";", index=False)
        with pytest.raises(ValueError):
            ex.load_forecast_samples(fake_root, "valid", hist)

    def test_find_data_root_dir(self, fake_root):
        assert ex.find_data_root(fake_root) == fake_root.resolve()

    def test_find_data_root_missing(self, tmp_path, monkeypatch):
        monkeypatch.chdir(tmp_path)
        monkeypatch.delenv("TEMPERSURVEY_DATA", raising=False)
        with pytest.raises(FileNotFoundError):
            ex.find_data_root(tmp_path / "nothing")


class TestPipelineOnFakeData:
    def test_run_all_end_to_end_and_data_untouched(self, fake_root, tmp_path):
        def snapshot():
            return {str(p): hashlib.md5(p.read_bytes()).hexdigest() for p in sorted(fake_root.rglob("*.csv"))}
        before = snapshot()
        out = tmp_path / "results"
        R = ex.run_all(fake_root, out, verbose=False)
        assert snapshot() == before, "Dữ liệu gốc bị thay đổi!"
        names = {p.name for p in out.glob("*.csv")}
        assert {"recon_ket_qua.csv", "forecast_ket_qua.csv", "recon_du_doan_test.csv",
                "forecast_du_doan_test.csv", "recon_tune_valid.csv", "forecast_tune_valid.csv"} <= names
        # Dữ liệu tuyến tính -> Newton khôi phục gần như chính xác (chỉ sai số làm tròn 0.1 °C của dữ liệu)
        assert R["res_test_r"]["MAE"].max() < 0.06

    def test_run_all_refuses_output_inside_data(self, fake_root):
        with pytest.raises(PermissionError):
            ex.run_all(fake_root, fake_root / "results", verbose=False)


# =========================================================================== #
# 6. Dữ liệu thật (bỏ qua nếu không có)
# =========================================================================== #
@pytest.fixture(scope="module")
def real_root():
    try:
        return ex.find_data_root()
    except FileNotFoundError:
        pytest.skip("Không tìm thấy dữ liệu thật")


class TestRealData:
    def test_sizes_and_masks(self, real_root):
        h = ex.load_full_history(real_root)
        assert len(h) == 2880
        for sc in ex.SCENARIOS:
            for s, n in (("train", 1920), ("valid", 480), ("test", 480)):
                df = ex.load_masked(real_root, s, sc)
                assert len(df) == n and df["mask"].any()

    def test_forecast_samples_valid(self, real_root):
        h = ex.load_full_history(real_root)
        for s in ("valid", "test"):
            f = ex.load_forecast_samples(real_root, s, h)
            assert set(f["horizon_hours"]) == {1, 6, 24}
            assert f["origin_hour"].min() >= 0

    def test_newton_beats_naive_on_short_gaps(self, real_root):
        # Khôi phục điểm rời rạc bằng Newton phải tốt hơn việc điền bằng trung bình toàn đoạn
        df = ex.load_masked(real_root, "test", "M1_sparse")
        err, _, _ = ex.recon_errors(df, 2)
        mean_fill = df["observed"].mean()
        naive = np.mean(np.abs(mean_fill - df.loc[df["mask"], "truth"]))
        assert ex.mae(err) < naive

    def test_run_all_leaves_real_data_untouched(self, real_root, tmp_path):
        files = sorted(Path(real_root).rglob("*.csv"))
        before = {str(p): hashlib.md5(p.read_bytes()).hexdigest() for p in files}
        ex.run_all(real_root, tmp_path / "res", verbose=False)
        after = {str(p): hashlib.md5(p.read_bytes()).hexdigest() for p in sorted(Path(real_root).rglob("*.csv"))}
        assert before == after