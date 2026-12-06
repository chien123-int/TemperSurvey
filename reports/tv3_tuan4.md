# Ghi chú bàn giao Tuần 4 – TV3: Đào Minh Tuấn

- **Nhiệm vụ:** Chạy thực nghiệm dự báo nhiệt độ trước 1, 6 và 24 giờ trên tập kiểm tra (`test`) bằng đủ 4 phương pháp trong `src/methods/` kèm 2 cách đối chiếu bắt buộc.
- **Sản phẩm bàn giao cho TV4 & TV5:**
  - Script chạy lại: `src/experiments/tv3_forecast.py`
  - File kết quả dự báo trên tập `test`: `reports/tv3_forecast_results.csv`

## 1. Cách chạy lại

Từ thư mục gốc của repo, chạy:

```powershell
python src/experiments/tv3_forecast.py
```

- **Đầu vào:** `data/reconstruction/{train,valid,test}/clean.csv` (ghép thành chuỗi lịch sử liên tục 2.880 giờ) và `data/forecasting/{valid,test}/forecast_samples.csv`.
- **Hàm phương pháp đã dùng:**
  - Lagrange: `lagrange_interpolate` (`src/methods/lagrange/lagrange.py`)
  - Newton: `newton_interpolate` (`src/methods/tv2_newton/newton.py`)
  - Spline bậc ba tự nhiên: `noi_suy_spline` (`src/methods/spline.py`)
  - Bình phương tối thiểu: `least_squares_predict` (`src/methods/tv4/least_squares.py`)
- **Quy tắc chống rò rỉ:** Với mỗi mốc phát $t_0$, mọi phương pháp và cách đối chiếu chỉ dùng nhiệt độ tại các giờ $\le t_0$; các tham số chỉ được chọn trên tập `valid`.

## 2. Bộ tham số đã chốt trên tập xác thực (`valid`)

Các phương pháp chọn tham số theo **MAE nhỏ nhất trên tập `valid`** theo từng khoảng dự báo (Lagrange và Newton dùng đúng cùng tập nút $(k, \text{stride})$ theo quy ước nhóm):

| Khoảng dự báo | Lagrange & Newton (`k`, `stride`) | Spline bậc ba (`k`, `stride`) | Bình phương tối thiểu (`bậc`, `k`, `stride`) |
| :---: | :---: | :---: | :---: |
| **1h** | `k=2`, `stride=24h` (MAE valid = 0.5520 °C) | `k=3`, `stride=24h` (MAE valid = 0.5554 °C) | `bậc=3`, `k=4`, `stride=24h` (MAE valid = 0.5750 °C) |
| **6h** | `k=2`, `stride=24h` (MAE valid = 2.4214 °C) | `k=3`, `stride=24h` (MAE valid = 2.4379 °C) | `bậc=1`, `k=12`, `stride=12h` (MAE valid = 1.9577 °C) |
| **24h** | `k=2`, `stride=24h` (MAE valid = 1.9123 °C) | `k=3`, `stride=24h` (MAE valid = 1.9123 °C) | `bậc=1`, `k=6`, `stride=24h` (MAE valid = 1.3997 °C) |

*Ghi chú:* `k` là số nút quá khứ lấy lùi từ mốc phát theo bước `stride` giờ ($t_0, t_0 - \text{stride}, \dots, t_0 - (k-1)\cdot\text{stride}$). Với 3 nút cách đều nhau, ngoại suy spline bậc ba tự nhiên tiến thêm đúng 1 bước (`24h`) cho cùng công thức toán học $2y_2 - y_1$ như ngoại suy tuyến tính 2 nút.

## 3. Cấu trúc file CSV bàn giao (`reports/tv3_forecast_results.csv`)

Mã hóa `utf-8-sig`, phân cách bằng dấu phẩy (`,`), tổng cộng **1.337 dòng dữ liệu** (không tính dòng tiêu đề):

| Tên cột | Ý nghĩa |
| :--- | :--- |
| `moc_phat` | Mốc giờ phát dự báo (UTC+7, định dạng `YYYY-MM-DD HH:MM:SS`) |
| `moc_dich` | Mốc giờ cần dự báo (`moc_phat + khoang_du_bao`) |
| `khoang_du_bao` | Khoảng dự báo: `1h`, `6h`, hoặc `24h` |
| `gia_tri_that` | Nhiệt độ thực tế tại mốc đích (°C, từ `target_temperature_scoring_only`) |
| `du_bao_lagrange` | Dự báo bằng nội suy Lagrange (°C) |
| `du_bao_newton` | Dự báo bằng nội suy Newton (°C) |
| `du_bao_spline` | Dự báo bằng spline bậc ba tự nhiên (°C) |
| `du_bao_binh_phuong_toi_thieu` | Dự báo bằng bình phương tối thiểu (°C) |
| `doi_chieu_giu_nguyen` | Đối chiếu 1: giữ nhiệt độ tại mốc phát (°C) |
| `doi_chieu_cung_gio_hom_truoc` | Đối chiếu 2: nhiệt độ trước mốc đích 24 giờ (°C) |

## 4. Kiểm tra số lượng mẫu chấm và mốc thiếu (tập `test`)

| Khoảng dự báo | Số mẫu chấm | Số mốc thiếu (`NaN`) | Độ lệch lớn nhất `|Lagrange - Newton|` |
| :---: | :---: | :---: | :---: |
| **1h** | 455 | 0 | `7.11e-15` °C |
| **6h** | 450 | 0 | `7.11e-15` °C |
| **24h** | 432 | 0 | `0.00e+00` °C |
| **Tổng cộng** | **1.337** | **0** | — |

- **Ghi chú mốc thiếu:** Không có mốc thiếu (`0 NaN`) ở cả 4 phương pháp và 2 cách đối chiếu vì chuỗi lịch sử liên tục từ `train` sang `valid` và `test` đủ dữ liệu quá khứ cho mọi mốc phát trong tập `test` (`13/07/2026 00:00` – `31/07/2026 22:00`).
- **Tóm tắt nhanh MAE / RMSE trên tập `test` (°C)** (để TV4, TV5 đối chiếu khi vẽ biểu đồ và lập bảng):
  - **1h:** Giữ nguyên `0.5688 / 0.8500` · Lagrange & Newton `0.5771 / 0.8579` · Spline `0.5808 / 0.8604` · Bình phương tối thiểu `0.5972 / 0.8719` · Cùng giờ hôm trước `1.1125 / 1.6065`
  - **6h:** Cùng giờ hôm trước `1.1193 / 1.6144` · Bình phương tối thiểu `2.0693 / 2.5023` · Giữ nguyên `2.5496 / 3.0666` · Lagrange & Newton `2.5830 / 3.1289` · Spline `2.5998 / 3.1476`
  - **24h:** Giữ nguyên & Cùng giờ hôm trước `1.1278 / 1.6300` · Bình phương tối thiểu `1.2706 / 1.6470` · Lagrange, Newton & Spline `1.8199 / 2.5444`
