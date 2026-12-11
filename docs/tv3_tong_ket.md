# Tổng kết công việc TV3 – Đào Minh Tuấn

Tài liệu tóm gọn toàn bộ phần việc, cơ sở toán học, kết quả thực nghiệm và cách chạy lại của **TV3 (Đào Minh Tuấn)** trong đề tài *Khôi phục và dự báo nhiệt độ theo giờ tại Hà Nội*, phục vụ nhóm review và ghép vào báo cáo Tuần 5.

---

## 1. TV3 đã làm gì qua từng tuần

### Tuần 2 – Rà soát và thống kê 3 biến phụ (`reports/tv3_tuan2.md`)
- Kiểm tra 3 cột `Rain (mm)`, `Cloud_cover (%)`, `Relative_humidity_2m (%)` trên chuỗi ghép `data/reconstruction/{train,valid,test}/clean.csv`: đủ **2.880 mốc giờ** (`03/04/2026 00:00` – `31/07/2026 23:00`, GMT+7), **0 ô trống**, toàn bộ giá trị đúng đơn vị và nằm trong khoảng hợp lệ.

| Biến (đơn vị) | Min | Trung vị | Trung bình | Max | Độ lệch chuẩn | Số mức giá trị | Chuỗi giữ nguyên dài nhất |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| Lượng mưa (`Rain`, mm) | 0,00 | 0,00 | 0,27 | 11,40 | 0,91 | 67 | 258 giờ (`0,00 mm`) |
| Độ che phủ mây (`Cloud_cover`, %) | 0 | 95,0 | 73,71 | 100 | 34,81 | 101 | 43 giờ (`100%`) |
| Độ ẩm tương đối (`Relative_humidity_2m`, %) | 43 | 80,0 | 78,52 | 100 | 12,26 | 58 | 7 giờ (`92%`) |

- **Thống kê mưa:** có **868 / 2.880 giờ có mưa** (`30,14%`), **2.012 giờ không mưa** (`69,86%`), tổng lượng mưa toàn kỳ **780,60 mm**, đỉnh mưa theo giờ **11,40 mm** lúc `28/07/2026 01:00`.
- **Kiểm tra đứng giá:** không có cột hằng số hay kẹt cảm biến; dữ liệu đạt yêu cầu bàn giao cho bước mô hình hóa.

### Tuần 3 – Tự cài đặt Spline bậc ba tự nhiên (`src/methods/spline.py`, `reports/tv3_tuan3.md`)
- Tự cài đặt hai hàm `tinh_he_so_spline(x, y)` và `noi_suy_spline(x, y, x_can_tinh)` chỉ dùng `numpy` (không dùng `scipy`), đồng bộ giao diện tham số `(x, y, x_can_tinh)` với nhóm để TV5 tích hợp.
- Kiểm tra khớp nút trên bộ mẫu `(0, 1), (2, 1), (5, 4)`: sai số lớn nhất tại các nút bằng **0,0**.
- Chạy thử khôi phục đoạn che 3 giờ trên `data/reconstruction/valid/M2_3h.csv` và dự báo 1 giờ trên `data/forecasting/valid/forecast_samples.csv` (chỉ dùng tập `valid`, không đụng tập `test`).

### Tuần 4 – Thực nghiệm dự báo 1h, 6h, 24h (`src/experiments/tv3_forecast.py`, `reports/tv3_forecast_results.csv`, `reports/tv3_tuan4.md`)
- Chạy đánh giá đủ **4 phương pháp** của nhóm (`Lagrange`, `Newton`, `Spline bậc ba tự nhiên`, `Bình phương tối thiểu`) cùng **2 đối chiếu bắt buộc** (`Giữ nguyên tại mốc phát`, `Cùng giờ hôm trước`) trên toàn bộ **1.337 mẫu** của tập `test` (`455` mẫu `1h`, `450` mẫu `6h`, `432` mẫu `24h`, **0 mốc thiếu `NaN`**).
- Tuân thủ chống rò rỉ dữ liệu: tại mỗi mốc phát $t_0$, chỉ dùng dữ liệu tại các giờ $\le t_0$; toàn bộ siêu tham số $(k, \text{stride}, \text{bậc})$ được chốt theo MAE nhỏ nhất trên tập `valid`:

| Khoảng dự báo | Lagrange & Newton (`k`, `stride`) | Spline bậc ba (`k`, `stride`) | Bình phương tối thiểu (`bậc`, `k`, `stride`) |
| :---: | :---: | :---: | :---: |
| **1h** | `k=2, stride=24h` (MAE valid `0,5520 °C`) | `k=3, stride=24h` (MAE valid `0,5554 °C`) | `bậc=3, k=4, stride=24h` (MAE valid `0,5750 °C`) |
| **6h** | `k=2, stride=24h` (MAE valid `2,4214 °C`) | `k=3, stride=24h` (MAE valid `2,4379 °C`) | `bậc=1, k=12, stride=12h` (MAE valid `1,9577 °C`) |
| **24h** | `k=2, stride=24h` (MAE valid `1,9123 °C`) | `k=3, stride=24h` (MAE valid `1,9123 °C`) | `bậc=1, k=6, stride=24h` (MAE valid `1,3997 °C`) |

---

## 2. Cơ sở toán học tóm gọn của Spline bậc ba tự nhiên

Cho $n+1$ nút tăng dần $x_0 < x_1 < \dots < x_n$ với giá trị $y_k = f(x_k)$. Trên mỗi đoạn con $[x_k, x_{k+1}]$ ($k = 0, \dots, n-1$), hàm spline là đa thức bậc ba:

$$g_k(x) = a_k + b_k(x - x_k) + c_k(x - x_k)^2 + d_k(x - x_k)^3$$

### Quy trình 3 bước tính các hệ số $a_k, b_k, c_k, d_k$
1. **Bước 1 (bước lưới và hệ số bậc 0):** $h_k = x_{k+1} - x_k$ và $a_k = y_k$.
2. **Bước 2 (giải hệ 3 đường chéo tìm $c_0, \dots, c_n$):** từ điều kiện liên tục giá trị, đạo hàm bậc một và bậc hai tại các nút trong $k = 1, \dots, n-1$, lập hệ phương trình tuyến tính cỡ $(n+1)\times(n+1)$:
   $$h_{k-1}c_{k-1} + 2(h_{k-1} + h_k)c_k + h_k c_{k+1} = 3\frac{y_{k+1} - y_k}{h_k} - 3\frac{y_k - y_{k-1}}{h_{k-1}}$$
   kết hợp **điều kiện biên tự nhiên** $c_0 = 0, \; c_n = 0$ (tức $g''(x_0) = g''(x_n) = 0$) để hệ đủ $n+1$ phương trình, ma trận chéo trội chặt và có nghiệm duy nhất (giải bằng `np.linalg.solve`).
3. **Bước 3 (suy ra $b_k, d_k$):**
   $$b_k = \frac{y_{k+1} - y_k}{h_k} - \frac{h_k(2c_k + c_{k+1})}{3}, \qquad d_k = \frac{c_{k+1} - c_k}{3h_k}$$

### Quy tắc ngoại suy khi dự báo
- Khi điểm cần tính nằm ngoài miền nút: dùng đa thức đoạn cuối $g_{n-1}(x)$ nếu $x > x_n$, và dùng đa thức đoạn đầu $g_0(x)$ nếu $x < x_0$.
- Với cấu hình 3 nút cách đều nhau ($k=3, \text{stride}=24\text{h}$), ngoại suy spline bậc ba tự nhiên tiến thêm đúng 1 bước (`24h`) cho cùng công thức toán học $2y_2 - y_1$ như ngoại suy tuyến tính 2 nút (Lagrange/Newton với $k=2$).

---

## 3. Rút ra được gì từ kết quả dự báo (tập `test`, $N = 1.337$)

### Bảng tổng hợp MAE / RMSE trên tập `test` (°C)

| Phương pháp / Đối chiếu | `1h` ($n=455$) MAE / RMSE | `6h` ($n=450$) MAE / RMSE | `24h` ($n=432$) MAE / RMSE |
| :--- | :---: | :---: | :---: |
| **Lagrange** | `0,5771` / `0,8579` | `2,5830` / `3,1289` | `1,8199` / `2,5444` |
| **Newton** | `0,5771` / `0,8579` | `2,5830` / `3,1289` | `1,8199` / `2,5444` |
| **Spline bậc ba tự nhiên** | `0,5808` / `0,8604` | `2,5998` / `3,1476` | `1,8199` / `2,5444` |
| **Bình phương tối thiểu** | `0,5972` / `0,8719` | **`2,0693` / `2,5023`** | **`1,2706` / `1,6470`** |
| *Đối chiếu 1: Giữ nguyên* | **`0,5688` / `0,8500`** | `2,5496` / `3,0666` | **`1,1278` / `1,6300`** |
| *Đối chiếu 2: Cùng giờ hôm trước* | `1,1125` / `1,6065` | **`1,1193` / `1,6144`** | **`1,1278` / `1,6300`** |

### Nhận xét chính
1. **Lagrange và Newton trùng nhau tới sai số máy:** độ lệch lớn nhất `|Lagrange - Newton|` trên tập `test` là `7,11e-15 °C` (`1h` và `6h`) và `0,00 °C` (`24h`), xác nhận tính duy nhất của đa thức nội suy trên cùng tập nút và kiểm chứng cài đặt của TV1, TV2 khớp hoàn toàn.
2. **Ngoại suy đa thức và spline kém ổn định ở `6h` và `24h`:** ở `1h`, cả 4 phương pháp có sai số nhỏ và bám sát đối chiếu Giữ nguyên (`MAE ~0,577–0,597 °C`). Tuy nhiên khi dự báo xa hơn (`6h`, `24h`), việc kéo dài đường cong/đường thẳng qua ít nút quá khứ dễ khuếch đại xu hướng nhất thời, khiến Lagrange, Newton và Spline có sai số cao (`MAE ~2,58–2,60 °C` ở `6h` và `1,82 °C` ở `24h`).
3. **Bình phương tối thiểu ổn định nhất trong 4 phương pháp ở `6h` và `24h`:** nhờ xấp xỉ bậc thấp trên nhiều nút quá khứ (`12` nút ở `6h`, `6` nút ở `24h`), phương pháp này giảm nhiễu rõ rệt, hạ `MAE` xuống `2,0693 °C` (`6h`) và `1,2706 °C` (`24h`) — tốt hơn rõ rệt so với 3 phương pháp nội suy.
4. **Đối chiếu cùng giờ hôm trước vượt trội nhờ chu kỳ ngày–đêm 24h:** ở `6h`, đối chiếu cùng giờ hôm trước đạt `MAE = 1,1193 °C` (thấp hơn gần một nửa so với Bình phương tối thiểu), và ở `24h` đạt `MAE = 1,1278 °C`. Điều này cho thấy nhiệt độ theo giờ mang tính tuần hoàn 24h rất mạnh; các phương pháp đa thức thuần túy chỉ dựa trên xu hướng gần nhất khó cạnh tranh với thông tin cùng pha của ngày trước đó.

### Hai mốc sai số lớn tiêu biểu (trích từ `reports/tv3_forecast_results.csv`)
- **Mốc `6h` (`2026-07-27 11:00` → `2026-07-27 17:00`):** nhiệt độ thực tế giảm sâu bất thường từ `33,6 °C` lúc phát xuống **`25,7 °C`** lúc 17:00. Lagrange & Newton dự báo `33,80 °C` (sai số **8,10 °C**), Spline dự báo `33,72 °C` (sai số **8,02 °C**), Giữ nguyên sai **7,90 °C**, ngay cả Cùng giờ hôm trước (`33,0 °C`) cũng sai **7,30 °C**.
- **Mốc `24h` (`2026-07-27 17:00` → `2026-07-28 17:00`):** ngay sau cú tụt nhiệt độ ngày 27/07 (`33,0 °C` → `25,7 °C`), ngoại suy 24h của Lagrange, Newton và Spline kéo tiếp theo đà giảm xuống **`18,40 °C`**, trong khi thực tế ngày 28/07 hồi phục về **`28,7 °C`** — tạo sai số lớn nhất toàn tập là **10,30 °C**. (Ở `24h`, Bình phương tối thiểu tránh được cú kéo quá đà này; sai số cực đại toàn tập của Bình phương tối thiểu chỉ là **6,41 °C** tại mốc `2026-07-26 17:00` → `2026-07-27 17:00`.)

---

## 4. Cách chạy lại các file của TV3 và khai báo đóng góp cá nhân

### Cách chạy lại (từ thư mục gốc của repo)
Yêu cầu môi trường Python đã cài `numpy` và `pandas`:

```powershell
# 1. Kiểm tra cài đặt Spline bậc ba tự nhiên (khớp nút + thử khôi phục 3h & dự báo 1h trên tập valid)
python src/methods/spline.py

# 2. Chạy lại toàn bộ thực nghiệm dự báo 1h, 6h, 24h và xuất reports/tv3_forecast_results.csv
python src/experiments/tv3_forecast.py
```

### Khai báo đóng góp cá nhân – TV3 (Đào Minh Tuấn)
- **Tuần 2:** Trực tiếp kiểm tra chất lượng và lập báo cáo thống kê 3 biến phụ (`Rain`, `Cloud_cover`, `Relative_humidity_2m`) trong `reports/tv3_tuan2.md`.
- **Tuần 3:** Tự cài đặt thuật toán nội suy Spline bậc ba tự nhiên (`src/methods/spline.py`), viết tài liệu công thức và hướng dẫn tích hợp (`reports/tv3_tuan3.md`), đồng thời khắc phục lỗi hard-code ngày ở khối chạy thử sau khi nhóm cập nhật mặt nạ dữ liệu.
- **Tuần 4:** Xây dựng pipeline thực nghiệm dự báo `1h/6h/24h` chống rò rỉ dữ liệu (`src/experiments/tv3_forecast.py`), chọn tham số trên tập `valid`, chạy chấm điểm 1.337 mẫu tập `test` cho cả 4 phương pháp + 2 đối chiếu và bàn giao `reports/tv3_forecast_results.csv` cùng ghi chú `reports/tv3_tuan4.md` cho TV4, TV5.
- **Tuần 5:** Tổng hợp tài liệu `docs/tv3_tong_ket.md` phục vụ review và biên tập báo cáo cuối kỳ của nhóm.
