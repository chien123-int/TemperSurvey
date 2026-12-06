# Bàn giao TV4 – Tuần 4: dữ liệu mặt nạ và kết quả chấm

Tài liệu này tóm tắt những gì cả nhóm cần biết sau phần việc của TV4: bộ mặt nạ khôi phục đã được sinh lại, quy ước chấm sai số, kết quả Tuần 4 trên tập kiểm tra và các việc còn treo. Cập nhật ngày 06/12/2026, sau khi đã có đủ kết quả của TV1, TV2 và TV3.

## 1. Dữ liệu mặt nạ đã được sinh lại

Bộ mặt nạ cũ trong `data/reconstruction/` có bốn lỗi. Bộ hiện tại đã sửa hết và được sinh bằng script, ai chạy lại cũng ra đúng các file này.

| Lỗi ở bộ cũ | Hậu quả | Đã sửa |
|---|---|---|
| `test/M4_12h.csv` ghi tên cột là `Temperature_2` | Code đọc cột theo tên báo lỗi ở lần chạy test cuối | 12 file mặt nạ có cùng dòng tiêu đề `Temperature_2m` |
| `valid/M2_3h.csv` có đoạn che ngay giờ đầu tập (22/06, 00:00–02:00) | Đoạn chỉ có dữ liệu một phía, thành bài ngoại suy | Mọi đoạn cách biên tập ít nhất 6 giờ đã biết |
| `valid/M3_6h.csv` có hai đoạn 6 giờ dính thành một đoạn 12 giờ | Kịch bản "6 giờ" lẫn ca 12 giờ; `manifest.json` ghi 15 đoạn nhưng `mask_ranges.csv` chỉ có 14 | Mọi đoạn dài đúng 3, 6 hoặc 12 giờ; ba file ghi chép khớp nhau |
| Nhiều đoạn che chỉ cách nhau 1–2 giờ | Hai đoạn 3 giờ thực chất thành khoảng trống khoảng 7 giờ | Hai đoạn liền nhau cách nhau ít nhất 6 giờ đã biết |

**Cách tạo.** `src/data/make_masks.py` đọc các file `clean.csv`, dùng hạt giống `20260403`, rồi ghi lại 12 file mặt nạ, `mask_ranges.csv`, `MASK_NOTES.md` và phần mô tả mặt nạ trong `manifest.json`. Các file `clean.csv` và `data/forecasting/` không đổi.

```powershell
python src/data/make_masks.py
```

**Số giờ bị che mỗi tập.** Cứ 480 giờ có 30, 15 và 8 đoạn, nên tỉ lệ che như nhau ở ba tập.

| Kịch bản | train (1.920 giờ) | valid (480 giờ) | test (480 giờ) |
|---|---|---|---|
| M1 – điểm rời rạc, 10% | 192 điểm | 48 điểm | 48 điểm |
| M2 – đoạn 3 giờ | 120 đoạn, 360 giờ | 30 đoạn, 90 giờ | 30 đoạn, 90 giờ |
| M3 – đoạn 6 giờ | 60 đoạn, 360 giờ | 15 đoạn, 90 giờ | 15 đoạn, 90 giờ |
| M4 – đoạn 12 giờ | 32 đoạn, 384 giờ | 8 đoạn, 96 giờ | 8 đoạn, 96 giờ |

Ở tập train, số đoạn đã tăng gấp 4 so với bộ cũ (trước là 30, 15, 8) để tỉ lệ che bằng hai tập kia. Kết quả khôi phục của TV2 đã được kiểm tra là dùng đúng bộ mặt nạ mới. Bài dự báo của TV3 không dùng mặt nạ.

## 2. Quy ước chấm sai số

- **Sai số** $e = \hat y - y$, đơn vị °C. Báo cáo **MAE**, **RMSE**, **MaxAE** và **số mẫu**.
- **Mốc chấm trên tập test:** khôi phục M1 có 48 giờ, M2 có 90, M3 có 90, M4 có 96. Dự báo có 1.337 mẫu, gồm 455 mẫu tầm 1 giờ, 450 mẫu tầm 6 giờ và 432 mẫu tầm 24 giờ. Mọi phương pháp chấm trên cùng các mốc này. Mốc nào thiếu dự đoán thì ghi rõ số lượng và lý do.
- **Độ ổn định:** độ lệch chuẩn mẫu (`ddof=1`) của MAE tính trên từng đơn vị:
  - M2–M4: từng **đoạn che**, không theo ngày, vì mỗi ngày có số giờ bị che khác nhau và có đoạn vắt qua nửa đêm.
  - M1: từng **ngày**, vì mỗi điểm che chỉ là một giờ.
  - Dự báo: từng **ngày phát dự báo**.
- **Hai cách đối chiếu:** "giữ nguyên" là nhiệt độ tại mốc phát; "cùng giờ hôm trước" là nhiệt độ 24 giờ trước giờ đích. Ở tầm 24 giờ, hai cách này trùng nhau.
- **Lagrange và Newton:** dùng đúng cùng tập nút. Hai dự đoán chỉ được khác nhau ở mức sai số làm tròn.

## 3. Kết quả Tuần 4 trên tập kiểm tra

Nguồn số liệu (đều đã có trên `main`):
- Khôi phục M1: `reports/tv1_week4/m1_predictions.csv` (TV1, PR #11).
- Khôi phục M2–M4: `reports/tv2_week4/point_predictions.csv` (TV2, PR #8).
- Dự báo: `reports/tv3_forecast_results.csv` (TV3, PR #6).

**Khôi phục – MAE (°C)**

| Kịch bản | Lagrange = Newton | Spline bậc ba | Bình phương tối thiểu |
|---|---|---|---|
| M1 – điểm rời rạc | **0,339** | 0,374 | **0,339** |
| M2 – 3 giờ | **0,478** | 0,556 | 0,490 |
| M3 – 6 giờ | 0,821 | 0,828 | **0,712** |
| M4 – 12 giờ | **1,047** | 1,188 | 1,155 |

**Dự báo – MAE (°C)**

| Tầm | Lagrange = Newton | Spline bậc ba | Bình phương tối thiểu | Giữ nguyên | Cùng giờ hôm trước |
|---|---|---|---|---|---|
| 1 giờ | 0,577 | 0,581 | 0,597 | **0,569** | 1,113 |
| 6 giờ | 2,583 | 2,600 | 2,069 | 2,550 | **1,119** |
| 24 giờ | 1,820 | 1,820 | 1,271 | **1,128** | **1,128** |

RMSE, MaxAE, số mẫu và độ ổn định đầy đủ nằm trong `reports/tv4_week4/`.

**Những điểm chính**
- Sai số khôi phục tăng theo độ dài khoảng thiếu: MAE tốt nhất khoảng 0,34 °C (điểm rời rạc), 0,48 °C (3 giờ), 0,71 °C (6 giờ) và 1,05 °C (12 giờ). Không có phương pháp thắng ở mọi kịch bản. Bình phương tối thiểu ổn định nhất theo đoạn ở M2 và M4.
- Spline có MAE cao nhất ở cả bốn kịch bản khôi phục.
- Đoạn 13/07, 08:00–19:00 (M4) khó với mọi phương pháp, MAE từ 2,5 đến 3,3 °C. Đây là ca sai số lớn nên đưa vào báo cáo.
- Khi dự báo, **không phương pháp nào thắng cách đối chiếu đơn giản**. Trong bốn phương pháp, bình phương tối thiểu tốt nhất và ổn định nhất ở tầm 6 và 24 giờ.
- Lagrange và Newton chênh nhau tối đa **2,8·10⁻¹⁴ °C** trên 1.661 mốc. Mức này chỉ là sai số làm tròn, khớp với lý thuyết: hai công thức cho cùng một đa thức nội suy.
- MAE và RMSE do TV4 tính lại khớp với số các thành viên tự báo cáo: `reports/tv1_week4/m1_sparse_test_metrics.csv`, `reports/tv2_week4/test_summary.csv` và bảng tóm tắt trong `reports/tv3_tuan4.md`.

**Cần ghi rõ trong báo cáo (phần phương pháp và hạn chế)**
- Ở bài khôi phục, spline dùng mọi giờ đã biết của cả tập, còn Lagrange, Newton và bình phương tối thiểu chỉ dùng vài giờ quanh mỗi đoạn che.
- Ở M1, M2 và M3, Newton và Lagrange tốt nhất với `k=2`, tức là nội suy tuyến tính. Dùng nhiều nút hơn thì đa thức dao động mạnh hơn (hiện tượng Runge).
- Ở M1, Lagrange, Newton và bình phương tối thiểu cho kết quả trùng nhau ở mọi điểm, vì tham số chọn trên tập xác thực (2 nút; bậc 1 với 1 điểm mỗi phía) biến cả ba thành nội suy tuyến tính giữa hai giờ liền kề.
- Ở tầm 24 giờ, Lagrange, Newton và spline cho kết quả trùng nhau do cấu hình nút của TV3 (nút cách nhau 24 giờ).

## 4. Việc còn treo

| Ai | Việc |
|---|---|
| **TV5** | Lấy bảng và ghi chú trong `reports/tv4_week4/` cho notebook chung và biểu đồ. Đoạn 13/07 (M4) là ca sai số lớn có thể minh hoạ. |
| **TV4 (Tuần 5)** | Ghi vào hướng dẫn chạy lại hai điểm ở mục 5: script của TV1 chạy dạng module, và kiểm thử của TV2 cần thêm `src/methods/tv2_newton` vào đường dẫn tìm module. |
| **Cả nhóm** | Dùng cùng quy ước độ ổn định (`ddof=1`, theo đoạn hoặc theo ngày như mục 2) để số trong báo cáo và slide khớp nhau. |

## 5. Chạy lại

Từ thư mục gốc repo, cài `pandas`, `numpy`, `matplotlib`, `jupyter` và `pytest`.

Kết quả chi tiết của từng thành viên (chỉ cần khi muốn sinh lại):

```powershell
python -m src.experiments.tv1_week4          # TV1 – M1; phải chạy dạng module
python run_week4_reconstruction.py           # TV2 – M2, M3, M4
python src/experiments/tv3_forecast.py       # TV3 – dự báo
```

Kiểm thử toàn bộ repo (kiểm thử của TV2 cần thư mục của Newton trong đường dẫn tìm module):

```powershell
$env:PYTHONPATH = "src/methods/tv2_newton"
python -m pytest tests -q
```

Phần chấm của TV4:

```powershell
python src/experiments/tv4_week4.py
```

Hoặc mở `notebooks/tv4_tuan4_danh_gia.ipynb` và chọn Run All. Kết quả được ghi vào `reports/tv4_week4/`:

| File | Nội dung |
|---|---|
| `bang_sai_so_khoi_phuc.csv` | MAE, RMSE, MaxAE, số mẫu, độ ổn định theo đoạn và theo ngày, đoạn tệ nhất |
| `bang_sai_so_du_bao.csv` | Như trên cho dự báo, gồm cả hai cách đối chiếu |
| `doi_chieu_lagrange_newton.csv` | Chênh lệch lớn nhất và trung bình giữa Lagrange và Newton theo từng ca |
| `ghi_chu_do_on_dinh.md` | Ghi chú độ ổn định, sinh tự động từ các bảng |
| `kiem_tra_dau_vao_*.csv` | Số mốc cần chấm, số mốc có dự đoán, số mốc thiếu, giá trị thật có khớp `data/` không |

## 6. File liên quan của TV4

- `src/data/make_masks.py`: sinh mặt nạ khôi phục.
- `src/methods/tv4/least_squares.py`, `least_squares_multivariate.py` và `tests/test_least_squares.py`: phương pháp bình phương tối thiểu (Tuần 3).
- `src/experiments/tv4_week4.py` và `notebooks/tv4_tuan4_danh_gia.ipynb`: chấm điểm Tuần 4.
- `notebooks/tv4_bieu_do_nhiet_do.ipynb`, `reports/hinh1_chuoi_toan_ky.png`, `reports/hinh2_trung_binh_theo_gio.png`: biểu đồ Tuần 2.
