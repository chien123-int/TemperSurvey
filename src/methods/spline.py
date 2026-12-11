import os
import numpy as np
import pandas as pd


def tinh_he_so_spline(x, y):
    x = np.array(x, dtype=float)
    y = np.array(y, dtype=float)
    n = len(x) - 1
    if n < 2:
        raise ValueError("Cần ít nhất 3 nút")
    if np.any(np.diff(x) <= 0):
        raise ValueError("x phải tăng dần")

    # bước 1: bước lưới h_k và a_k = y_k
    h = x[1:] - x[:-1]
    a = y.copy()

    # bước 2: hệ 3 đường chéo (n+1)x(n+1) tìm c_0..c_n
    A = np.zeros((n + 1, n + 1))
    vp = np.zeros(n + 1)
    # điều kiện biên tự nhiên c_0 = 0, c_n = 0
    A[0, 0] = 1
    A[n, n] = 1
    for k in range(1, n):
        A[k, k - 1] = h[k - 1]
        A[k, k] = 2 * (h[k - 1] + h[k])
        A[k, k + 1] = h[k]
        vp[k] = 3 * (y[k + 1] - y[k]) / h[k] - 3 * (y[k] - y[k - 1]) / h[k - 1]
    c = np.linalg.solve(A, vp)

    # bước 3: tính b_k, d_k từ c_k và h_k
    b = (y[1:] - y[:-1]) / h - h * (2 * c[:-1] + c[1:]) / 3
    d = (c[1:] - c[:-1]) / (3 * h)
    return a[:-1], b, c[:-1], d


def noi_suy_spline(x, y, x_can_tinh):
    x = np.array(x, dtype=float)
    n = len(x) - 1
    a, b, c, d = tinh_he_so_spline(x, y)

    diem = np.atleast_1d(np.array(x_can_tinh, dtype=float))
    kq = np.zeros(len(diem))
    for i in range(len(diem)):
        t = diem[i]
        # chọn đoạn k; x > x_n dùng đoạn cuối g_{n-1}, x < x_0 dùng đoạn đầu g_0
        k = 0
        for j in range(n):
            if t >= x[j]:
                k = j
        dx = t - x[k]
        kq[i] = a[k] + b[k] * dx + c[k] * dx ** 2 + d[k] * dx ** 3

    if np.ndim(x_can_tinh) == 0:
        return kq[0]
    return kq


def doc_csv(duong_dan):
    df = pd.read_csv(duong_dan, sep=";")
    df["thoigian"] = pd.to_datetime(df["Date"] + " " + df["Time"], format="%d/%m/%Y %H:%M")
    return df


if __name__ == "__main__":
    # kiểm tra khớp nút: ví dụ (0, 1), (2, 1), (5, 4)
    xs = [0, 2, 5]
    ys = [1, 1, 4]
    gt = noi_suy_spline(xs, ys, xs)
    print("Kiểm tra khớp nút")
    print("Giá trị tại nút:", gt)
    print("Sai số lớn nhất:", np.max(np.abs(gt - np.array(ys))))

    # đọc dữ liệu thật trong data/ (chỉ dùng tập valid, không đụng tập test)
    thu_muc = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "data")
    df = doc_csv(os.path.join(thu_muc, "reconstruction", "valid", "M2_3h.csv"))
    sach = doc_csv(os.path.join(thu_muc, "reconstruction", "valid", "clean.csv"))
    print("\nTập valid:", len(df), "giờ,", df["thoigian"].iloc[0], "->", df["thoigian"].iloc[-1])

    # x là số giờ kể từ giờ đầu tiên của tập valid
    gio = np.arange(len(df), dtype=float)
    nhiet = df["Temperature_2m"].to_numpy(dtype=float)
    che_het = df["mask"].astype(str).str.upper().to_numpy() == "TRUE"

    # ca 1: tự động tìm đoạn 3 giờ bị che liên tiếp đầu tiên (mask=True trong M2_3h)
    i0 = None
    for i in range(len(df) - 2):
        if che_het[i] and che_het[i + 1] and che_het[i + 2]:
            if (i == 0 or not che_het[i - 1]) and (i + 3 == len(df) or not che_het[i + 3]):
                i0 = i
                break
    if i0 is None:
        raise ValueError("Không tìm thấy đoạn 3 giờ bị che liên tiếp trong M2_3h.csv")
    che = [i0, i0 + 1, i0 + 2]
    assert all(che_het[che]), "đoạn này phải là đoạn bị che"
    # dùng 12 giờ đã biết (mask=False) mỗi phía
    biet = [i for i in range(max(0, i0 - 12), min(len(df), i0 + 3 + 12)) if not che_het[i]]
    kh = noi_suy_spline(gio[biet], nhiet[biet], gio[che])
    that = sach["Temperature_2m"].to_numpy(dtype=float)[che]
    sai_so = kh - that
    mae = np.mean(np.abs(sai_so))
    rmse = np.sqrt(np.mean(sai_so ** 2))
    print("\nCa 1: khôi phục 3 giờ bị che")
    for i in range(3):
        print(df["thoigian"][che[i]], "thật:", that[i], "khôi phục:", round(kh[i], 3), "sai số:", round(abs(sai_so[i]), 3))
    print("MAE =", round(mae, 4), " RMSE =", round(rmse, 4))

    # ca 2: dự báo trước 1 giờ, chỉ dùng 24 giờ đến hết mốc phát dự báo
    dbao = pd.read_csv(os.path.join(thu_muc, "forecasting", "valid", "forecast_samples.csv"), sep=";")
    dbao["goc"] = pd.to_datetime(dbao["forecast_origin"], format="%d/%m/%Y %H:%M")
    dbao["dich"] = pd.to_datetime(dbao["target_timestamp"], format="%d/%m/%Y %H:%M")
    mau = dbao[(dbao["goc"] == "2026-07-05 12:00") & (dbao["horizon_hours"] == 1)].iloc[0]
    g = sach.index[sach["thoigian"] == mau["goc"]][0]
    gio_s = np.arange(len(sach), dtype=float)
    nhiet_s = sach["Temperature_2m"].to_numpy(dtype=float)
    dau = list(range(g - 23, g + 1))
    db = noi_suy_spline(gio_s[dau], nhiet_s[dau], gio_s[g] + 1)
    that2 = mau["target_temperature_scoring_only"]
    print("\nCa 2: dự báo trước 1 giờ, mốc phát", mau["goc"], "-> mục tiêu", mau["dich"])
    print("Thật:", that2, " Dự báo:", round(db, 3), " Sai số tuyệt đối:", round(abs(db - that2), 3))

