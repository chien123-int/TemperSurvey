# Kết quả thực nghiệm, phân tích sai số và kết luận

- **Người thực hiện:** TV3 — Đào Minh Tuấn
- **Phạm vi bàn giao (Tuần 5):** Phần *Kết quả, phân tích và kết luận* phục vụ TV1 ghép vào báo cáo PDF tổng hợp (6–10 trang).
- **Nguồn số liệu:** Toàn bộ bảng số liệu và dẫn chứng được tổng hợp trực tiếp từ kết quả chính thức trên tập kiểm tra (`test`, 12/07–31/07/2026) trong thư mục `reports/` (`tv1_week4/`, `tv2_week4/`, `tv3_forecast_results.csv`, `tv4_week4/`) và chuỗi khí tượng gốc `data/reconstruction/test/clean.csv`.
- **Quy ước đo độ ổn định:** Độ lệch chuẩn mẫu ($\text{ddof}=1$) của MAE tính theo từng **đoạn che** (bài toán khôi phục liên tiếp) hoặc từng **ngày** (bài toán khôi phục rời rạc và bài toán dự báo). Giá trị càng nhỏ thể hiện sai số càng đồng đều giữa các đoạn/ngày.

---

## 1. Kết quả khôi phục dữ liệu thiếu (`M1_sparse`, `M2_3h`, `M3_6h`, `M4_12h`)

Thực nghiệm khôi phục được đánh giá trên tập kiểm tra (`test`, 480 giờ) với 4 kịch bản có mức độ thiếu tăng dần: thiếu điểm rời rạc 10% (`M1_sparse`: 48 điểm trên 18 ngày) và thiếu liên tiếp 3 giờ (`M2_3h`: 30 đoạn, 90 giờ), 6 giờ (`M3_6h`: 15 đoạn, 90 giờ) và 12 giờ (`M4_12h`: 8 đoạn, 96 giờ). Bộ tham số của từng phương pháp được chọn trước trên tập xác thực (`valid`) theo MAE nhỏ nhất.

### Bảng 1. Sai số và độ ổn định khôi phục dữ liệu thiếu trên tập `test` (đơn vị: °C)

| Kịch bản (Số mẫu) | Phương pháp | Tham số đã chọn (`valid`) | MAE | RMSE | MaxAE | ĐLC MAE theo đoạn | ĐLC MAE theo ngày |
| :--- | :--- | :--- | :---: | :---: | :---: | :---: | :---: |
| **`M1_sparse`** (48) | Lagrange | $k=2$ nút lân cận | **0,339** | **0,495** | **1,500** | — | **0,329** |
| | Newton | $k=2$ nút lân cận | **0,339** | **0,495** | **1,500** | — | **0,329** |
| | Spline bậc ba tự nhiên | Toàn bộ nút quan sát | 0,374 | 0,522 | 1,565 | — | 0,359 |
| | Bình phương tối thiểu | Bậc 1, $n_{\text{side}}=1$ | **0,339** | **0,495** | **1,500** | — | **0,329** |
| **`M2_3h`** (90; 30 đoạn) | Lagrange | $k=2$ (2 nút biên) | **0,478** | 0,698 | 2,025 | 0,437 | 0,389 |
| | Newton | $k=2$ (2 nút biên) | **0,478** | 0,698 | 2,025 | 0,437 | 0,389 |
| | Spline bậc ba tự nhiên | Toàn bộ nút quan sát | 0,556 | 0,803 | 2,172 | 0,502 | 0,383 |
| | Bình phương tối thiểu | Bậc 3, $n_{\text{side}}=3$ | 0,490 | **0,680** | **1,861** | **0,370** | **0,347** |
| **`M3_6h`** (90; 15 đoạn) | Lagrange | $k=2$ (2 nút biên) | 0,821 | 0,997 | **2,343** | 0,435 | 0,430 |
| | Newton | $k=2$ (2 nút biên) | 0,821 | 0,997 | **2,343** | 0,435 | 0,430 |
| | Spline bậc ba tự nhiên | Toàn bộ nút quan sát | 0,828 | 1,024 | 2,659 | **0,310** | **0,296** |
| | Bình phương tối thiểu | Bậc 3, $n_{\text{side}}=3$ | **0,712** | **0,880** | 2,852 | 0,371 | 0,357 |
| **`M4_12h`** (96; 8 đoạn) | Lagrange | $k=4$ (2 nút/phía) | **1,047** | 1,565 | **4,771** | 0,714 | 0,726 |
| | Newton | $k=4$ (2 nút/phía) | **1,047** | 1,565 | **4,771** | 0,714 | 0,726 |
| | Spline bậc ba tự nhiên | Toàn bộ nút quan sát | 1,188 | 1,760 | 5,882 | 0,871 | 0,835 |
| | Bình phương tối thiểu | Bậc 2, $n_{\text{side}}=2$ | 1,155 | **1,559** | 4,815 | **0,647** | **0,694** |

*Ghi chú: Giá trị in đậm là tốt nhất trong từng kịch bản. Với `M1_sparse`, mỗi vị trí thiếu là 1 giờ rời rạc nên độ ổn định tính theo 18 ngày có điểm che (độ lệch chuẩn sai số tuyệt đối theo điểm lần lượt là 0,366 °C với Lagrange/Newton/Bình phương tối thiểu và 0,367 °C với Spline). Nguồn: `reports/tv1_week4/m1_sparse_test_metrics.csv`, `reports/tv1_week4/m1_predictions.csv`, `reports/tv2_week4/test_summary.csv`, `reports/tv4_week4/bang_sai_so_khoi_phuc.csv`.*

![So sánh MAE khôi phục theo kịch bản thiếu liên tiếp](tv2_week4/week4_mae_comparison.png)

![So sánh RMSE khôi phục theo kịch bản thiếu liên tiếp](tv2_week4/week4_rmse_comparison.png)

`[CHỜ CHÈN HÌNH TV5: Biểu đồ tổng hợp MAE và RMSE khôi phục cho đủ cả 4 kịch bản M1_sparse, M2_3h, M3_6h, M4_12h kèm độ lệch chuẩn MAE]`

### Phân tích theo độ dài đoạn thiếu

1. **Sai số tăng nhanh theo độ dài khoảng thiếu:** Khi chuyển từ thiếu 1 giờ rời rạc (`M1_sparse`) sang thiếu liên tiếp 3h, 6h và 12h, MAE của mọi phương pháp đều tăng hơn 3 lần (từ khoảng 0,34–0,37 °C lên 1,05–1,19 °C), còn RMSE tăng lên mức 1,56–1,76 °C. Điều này phù hợp với bản chất của nhiệt độ theo giờ: khoảng trống càng dài thì thông tin về pha ngày–đêm bên trong đoạn thiếu càng mất hoàn toàn.
2. **Thiếu ngắn (`M1_sparse` và `M2_3h`):** Nội suy đa thức cục bộ ít nút (`Lagrange`/`Newton` với $k=2$, tức nội suy tuyến tính giữa hai giờ liền kề hai phía) đạt MAE thấp nhất (0,339 °C ở `M1_sparse` và 0,478 °C ở `M2_3h`). Ở `M1_sparse`, Bình phương tối thiểu được chọn bậc 1 với $n_{\text{side}}=1$ (2 nút) nên suy biến trùng hoàn toàn với nội suy tuyến tính. Ở `M2_3h`, Bình phương tối thiểu (bậc 3, $n_{\text{side}}=3$) bám sát về MAE (0,490 °C) nhưng vượt trội về RMSE (0,680 °C), MaxAE (1,861 °C) và độ ổn định theo đoạn (ĐLC 0,370 °C so với 0,437 °C của Lagrange/Newton).
3. **Thiếu trung bình (`M3_6h`):** Bình phương tối thiểu (bậc 3, $n_{\text{side}}=3$) cho độ chính xác tốt nhất cả về MAE (0,712 °C, giảm 13,2% so với Lagrange/Newton) lẫn RMSE (0,880 °C). Việc dùng 6 nút hai phía để khớp xấp xỉ bậc ba giúp nắm bắt độ cong của nửa chu kỳ ngày–đêm mà không bị ép đi qua nhiễu cục bộ như nội suy chính xác. Spline bậc ba tự nhiên có MAE tương đương Lagrange/Newton (0,828 °C so với 0,821 °C) nhưng ổn định nhất theo đoạn (ĐLC 0,310 °C).
4. **Thiếu dài (`M4_12h`):** Lagrange/Newton tăng lên $k=4$ nút (đa thức bậc ba qua 2 nút mỗi phía) đạt MAE thấp nhất (1,047 °C), trong khi Bình phương tối thiểu (bậc 2, $n_{\text{side}}=2$) có RMSE thấp nhất (1,559 °C) và ổn định nhất (ĐLC theo đoạn 0,647 °C). Ngược lại, Spline bậc ba tự nhiên có sai số lớn nhất (MAE 1,188 °C; RMSE 1,760 °C; MaxAE 5,882 °C) do điều kiện trơn toàn cục dễ tạo độ vồng ngược chiều khi hai biên cách nhau tới 12 giờ.
5. **Hiện tượng Runge khi tăng bậc đa thức nội suy:** Dữ liệu chọn tham số trên tập `valid` của `M1_sparse` (`reports/tv1_week4/m1_sparse_validation_tuning.csv`) minh họa rất rõ lý do phải giới hạn số nút $k$ nhỏ: khi tăng số nút từ $k=2$ lên $k=10, 12, 16, 20, 24$, MAE trên `valid` của Lagrange/Newton vọt từ 0,400 °C lên 0,880 °C, 2,191 °C, 9,148 °C, 53,662 °C và 998,599 °C (RMSE đạt 6.912,86 °C ở $k=24$).

### Đối chiếu Lagrange và Newton

Trên cùng tập nút nội suy, lý thuyết khẳng định đa thức nội suy là duy nhất nên hai dạng biểu diễn Lagrange và Newton phải cho cùng kết quả. Kết quả kiểm chứng trên toàn bộ tập `test` (`reports/tv4_week4/doi_chieu_lagrange_newton.csv` và `reports/tv1_week4/m1_predictions.csv`) khớp hoàn toàn với lý thuyết:

- `M1_sparse` (48 mốc): độ lệch lớn nhất `0,0 °C`.
- `M2_3h` (90 mốc): độ lệch lớn nhất `3,55 × 10⁻¹⁵ °C`, trung bình `1,58 × 10⁻¹⁶ °C`.
- `M3_6h` (90 mốc): độ lệch lớn nhất `7,11 × 10⁻¹⁵ °C`, trung bình `1,22 × 10⁻¹⁵ °C`.
- `M4_12h` (96 mốc): độ lệch lớn nhất `2,84 × 10⁻¹⁴ °C`, trung bình `7,59 × 10⁻¹⁵ °C`.

Mức chênh lệch tối đa $2,84 \times 10^{-14}$ °C nằm hoàn toàn trong ngưỡng sai số làm tròn dấu phẩy động 64-bit (`float64`), không làm thay đổi bất kỳ chữ số có nghĩa nào của MAE hay RMSE.

---

## 2. Kết quả dự báo nhiệt độ trước 1, 6 và 24 giờ

Bài toán dự báo được đánh giá trên tập `test` với tổng cộng **1.337 mẫu** không thiếu dự đoán (`0 NaN`): 455 mẫu cho tầm 1 giờ (19 ngày), 450 mẫu cho tầm 6 giờ (19 ngày) và 432 mẫu cho tầm 24 giờ (18 ngày). Mọi phương pháp chỉ sử dụng lịch sử nhiệt độ đến hết mốc phát $t_0$. Các tham số $(k, \text{stride})$ được chọn trên tập `valid` theo MAE nhỏ nhất (`reports/tv3_tuan4.md`).

### Bảng 2. Sai số và độ ổn định dự báo nhiệt độ trên tập `test` (đơn vị: °C)

| Tầm dự báo (Số mẫu) | Phương pháp | Tham số đã chọn (`valid`) | MAE | RMSE | MaxAE | ĐLC MAE theo ngày | Ngày tệ nhất (MAE) |
| :--- | :--- | :--- | :---: | :---: | :---: | :---: | :--- |
| **1 giờ** (455; 19 ngày) | Lagrange | $k=2, \text{stride}=24\text{h}$ | 0,577 | 0,858 | 3,883 | 0,106 | 22/07 (0,768) |
| | Newton | $k=2, \text{stride}=24\text{h}$ | 0,577 | 0,858 | 3,883 | 0,106 | 22/07 (0,768) |
| | Spline bậc ba tự nhiên | $k=3, \text{stride}=24\text{h}$ | 0,581 | 0,860 | 3,917 | 0,107 | 22/07 (0,776) |
| | Bình phương tối thiểu | Bậc 3, $k=4, \text{stride}=24\text{h}$ | 0,597 | 0,872 | 4,010 | 0,113 | 22/07 (0,801) |
| | *Đối chiếu: giữ nguyên* | $\hat{y}(t_0+1)=y(t_0)$ | **0,569** | **0,850** | **3,800** | **0,106** | 22/07 (0,742) |
| | *Đối chiếu: cùng giờ hôm trước* | $\hat{y}(t_0+1)=y(t_0-23)$ | 1,113 | 1,606 | 7,300 | 0,688 | 27/07 (3,079) |
| **6 giờ** (450; 19 ngày) | Lagrange | $k=2, \text{stride}=24\text{h}$ | 2,583 | 3,129 | 8,100 | 0,668 | 22/07 (3,889) |
| | Newton | $k=2, \text{stride}=24\text{h}$ | 2,583 | 3,129 | 8,100 | 0,668 | 22/07 (3,889) |
| | Spline bậc ba tự nhiên | $k=3, \text{stride}=24\text{h}$ | 2,600 | 3,148 | 8,024 | 0,668 | 22/07 (3,943) |
| | Bình phương tối thiểu | Bậc 1, $k=12, \text{stride}=12\text{h}$ | 2,069 | 2,502 | 7,526 | **0,462** | 27/07 (3,106) |
| | *Đối chiếu: giữ nguyên* | $\hat{y}(t_0+6)=y(t_0)$ | 2,550 | 3,067 | 7,900 | 0,616 | 22/07 (3,625) |
| | *Đối chiếu: cùng giờ hôm trước* | $\hat{y}(t_0+6)=y(t_0-18)$ | **1,119** | **1,614** | **7,300** | 0,706 | 27/07 (3,283) |
| **24 giờ** (432; 18 ngày) | Lagrange | $k=2, \text{stride}=24\text{h}$ | 1,820 | 2,544 | 10,300 | 1,161 | 27/07 (5,092) |
| | Newton | $k=2, \text{stride}=24\text{h}$ | 1,820 | 2,544 | 10,300 | 1,161 | 27/07 (5,092) |
| | Spline bậc ba tự nhiên | $k=3, \text{stride}=24\text{h}$ | 1,820 | 2,544 | 10,300 | 1,161 | 27/07 (5,092) |
| | Bình phương tối thiểu | Bậc 1, $k=6, \text{stride}=24\text{h}$ | 1,271 | 1,647 | **6,407** | **0,621** | 26/07 (2,858) |
| | *Đối chiếu: giữ nguyên* | $\hat{y}(t_0+24)=y(t_0)$ | **1,128** | **1,630** | 7,300 | 0,706 | 26/07 (3,038) |
| | *Đối chiếu: cùng giờ hôm trước* | $\hat{y}(t_0+24)=y(t_0)$ | **1,128** | **1,630** | 7,300 | 0,706 | 26/07 (3,038) |

*Ghi chú: Ở tầm 24 giờ, "cùng giờ hôm trước" của mốc đích $t_0 + 24\text{h}$ chính là mốc phát $t_0$, nên hai cách đối chiếu trùng nhau. Chênh lệch lớn nhất giữa Lagrange và Newton trên bài toán dự báo là $1,07 \times 10^{-14}$ °C (1h), $7,11 \times 10^{-15}$ °C (6h) và $0,0$ °C (24h). Nguồn: `reports/tv4_week4/bang_sai_so_du_bao.csv`, `reports/tv4_week4/doi_chieu_lagrange_newton.csv`, `reports/tv3_tuan4.md`.*

![Biến thiên trung bình nhiệt độ theo giờ trong ngày tại Hà Nội](hinh2_trung_binh_theo_gio.png)

`[CHỜ CHÈN HÌNH TV5: Biểu đồ so sánh MAE và RMSE dự báo 1h, 6h, 24h giữa 4 phương pháp và 2 cách đối chiếu]`

`[CHỜ CHÈN HÌNH TV5: Biểu đồ độ ổn định (MAE theo ngày hoặc boxplot sai số) của bài toán dự báo 1h, 6h, 24h]`

### Phân tích kết quả dự báo

1. **Ở tầm 1 giờ:** Quán tính nhiệt trong 1 giờ rất mạnh nên đối chiếu **giữ nguyên** đạt kết quả tốt nhất (MAE 0,569 °C; RMSE 0,850 °C; ĐLC theo ngày 0,106 °C). Bốn phương pháp chỉ kém nhẹ không đáng kể (MAE từ 0,577 đến 0,597 °C), trong đó Lagrange/Newton tốt nhất nhóm (0,577 °C). Do cùng chọn bước lấy mẫu $\text{stride}=24\text{h}$, các phương pháp thực chất chỉ điều chỉnh một độ dốc rất nhỏ quanh $y(t_0)$ (chỉ tiến $1/24$ bước lưới) để tránh bùng nổ ngoại suy, nên kết quả gần sát mức giữ nguyên.
2. **Ở tầm 6 giờ:** Đây là tầm dự báo khó nhất đối với mọi phương pháp ngoại suy đơn biến. **Đối chiếu cùng giờ hôm trước** vượt trội rõ rệt (MAE 1,119 °C; RMSE 1,614 °C), thấp hơn gần một nửa so với phương pháp tốt nhất trong 4 phương pháp là **Bình phương tối thiểu** (MAE 2,069 °C; RMSE 2,502 °C; ổn định nhất theo ngày với ĐLC 0,462 °C). Lagrange, Newton (2,583 °C) và Spline (2,600 °C) đều kém hơn cả đối chiếu giữ nguyên (2,550 °C).
3. **Ở tầm 24 giờ:** **Đối chiếu giữ nguyên / cùng giờ hôm trước** tiếp tục đạt MAE thấp nhất (1,128 °C; RMSE 1,630 °C). Trong 4 phương pháp, **Bình phương tối thiểu** (bậc 1, $k=6, \text{stride}=24\text{h}$) là phương pháp duy nhất đạt hiệu năng gần đối chiếu (MAE 1,271 °C; RMSE 1,647 °C) và vượt trội về độ ổn định theo ngày (ĐLC 0,621 °C so với 0,706 °C của đối chiếu) cũng như giới hạn sai số cực đại (MaxAE 6,407 °C so với 7,300 °C). Ngược lại, Lagrange, Newton và Spline đều suy giảm mạnh (MAE 1,820 °C; RMSE 2,544 °C; MaxAE 10,300 °C; ĐLC 1,161 °C).
4. **Vì sao ngoại suy đa thức và spline kém ổn định ở tầm 6h và 24h?**
   - *Về cấu trúc dữ liệu:* Chuỗi nhiệt độ Hà Nội có chu kỳ ngày–đêm rất rõ (như Hình 2, chênh lệch giữa sáng sớm và đầu giờ chiều thường đạt 6–8 °C). Ở tầm 6 giờ (tương đương $1/4$ chu kỳ ngày), nhiệt độ thường đảo pha mạnh (từ đáy sáng sớm lên đỉnh trưa, hoặc từ đỉnh chiều xuống tối). Đa thức ngoại suy đơn biến không chứa thành phần tuần hoàn theo giờ nên không dự đoán được sự đổi pha này.
   - *Về toán học ngoại suy:* Với bước $\text{stride}=24\text{h}$ và $k=2$ nút (Lagrange/Newton) hoặc $k=3$ nút cách đều (Spline tự nhiên), công thức ngoại suy tiến 1 bước 24 giờ đều rút gọn về chính xác biểu thức tuyến tính $\hat{y}(t_0+24) = 2y(t_0) - y(t_0-24) = y(t_0) + [y(t_0) - y(t_0-24)]$. Bất kỳ biến động ngẫu nhiên hoặc mưa đột ngột nào tại $t_0$ đều bị **khuếch đại gấp đôi** sang ngày hôm sau. Trong khi đó, Bình phương tối thiểu khớp đường thẳng qua 6 ngày liên tiếp ($\text{stride}=24\text{h}$) hoặc 12 mốc ($\text{stride}=12\text{h}$) nên làm trơn được nhiễu nhất thời và không khuếch đại sốc nhiệt.
5. **Vì sao đối chiếu "cùng giờ hôm trước" hiệu quả?** Cách đối chiếu này tự động bảo toàn đúng **pha của chu kỳ ngày–đêm** (nhiệt độ lúc 14:00 hôm nay tương đồng mạnh với 14:00 hôm qua hơn nhiều so với 08:00 cùng ngày) mà không đưa thêm phương sai ngoại suy. Vì thế sai số của nó duy trì ổn định quanh mức ~1,12 °C ở cả ba tầm 1h, 6h và 24h, chỉ tăng cao khi xảy ra thay đổi thời tiết liên ngày đột ngột (như mưa lớn ngày 27/07).

---

## 3. Phân tích trường hợp sai số lớn

Đối chiếu các đoạn và mốc có sai số cực đại trong tập `test` với ba biến khí tượng đi kèm (`Rain`, `Cloud_cover`, `Relative_humidity_2m` trong `data/reconstruction/test/clean.csv`) cho thấy sai số lớn không xảy ra ngẫu nhiên mà tập trung vào hai nhóm nguyên nhân rõ rệt: **đổi chiều chu kỳ nhiệt bị che mất đỉnh/đáy** và **sốc lạnh do mưa lớn đột ngột**.

### 3.1. Trường hợp sai số lớn trong bài toán khôi phục

- **`M4_12h` — Đoạn `13/07/2026 08:00–19:00` (tệ nhất toàn thực nghiệm khôi phục):**
  - *Mức sai số:* Spline bậc ba có MAE **3,265 °C**, MaxAE **5,882 °C**; Lagrange và Newton có MAE **2,526 °C**, MaxAE **4,771 °C**; Bình phương tối thiểu có MAE **2,508 °C**, MaxAE **4,815 °C**.
  - *Diễn biến thời tiết:* Đoạn che phủ trọn 12 giờ ban ngày. Hai biên quan sát đều mát (`07:00`: 28,2 °C, mây 98%, ẩm 93%; `20:00`: 30,6 °C, mây 88%, ẩm 80%), nhưng bên trong đoạn che mây tan nhanh xuống còn 26% lúc `14:00` khiến nhiệt độ tăng vọt +3,8 °C chỉ trong 1 giờ (`09:00`: 29,3 °C $\to$ `10:00`: 33,1 °C), đạt đỉnh 34,6 °C lúc `14:00`, rồi giảm sâu do mưa chiều (`16:00`: mưa 2,2 mm, nhiệt độ hạ từ 34,4 °C xuống 30,4 °C lúc `17:00`).
  - *Bản chất toán học:* Đường nội suy chỉ biết hai biên thấp nên cắt ngang qua phần chân của đường cong nhiệt ban ngày, hoàn toàn không thể tái tạo đỉnh nắng 34,6 °C ở giữa khoảng thiếu. Với Spline tự nhiên, ràng buộc đạo hàm liên tục từ các đoạn ngoài biên khiến đường cong bị vồng lệch lớn hơn (MaxAE 5,882 °C).
- **`M2_3h` — Đoạn `15/07/2026 14:00–16:00` và `22/07/2026 14:00–16:00`:**
  - Ngày `15/07` (`14:00–16:00`, tệ nhất của Lagrange/Newton với MAE **1,617 °C** và Bình phương tối thiểu với MAE **1,407 °C**): đoạn che nằm đúng đỉnh nhiệt chiều (35,1 $\to$ 35,8 $\to$ 35,5 °C), kẹp giữa `13:00` (34,6 °C) và `17:00` khi nhiệt độ tụt mạnh xuống 33,1 °C (độ ẩm tăng vọt từ 57% lên 74%, mây 100%).
  - Ngày `22/07` (`14:00–16:00`, tệ nhất của Spline với MAE **1,910 °C**, MaxAE **2,172 °C**): đoạn che cũng phủ đúng đỉnh chiều (34,4 $\to$ 34,9 $\to$ 34,8 °C), trong khi ngay trước biên trái nhiệt độ hơi giảm (`12:00`: 34,0 °C $\to$ `13:00`: 33,5 °C) và ngay sau biên phải có mưa nhẹ (`17:00`: mưa 0,2 mm, giảm còn 32,7 °C, độ ẩm nhảy 60% $\to$ 71%). Độ dốc âm ở cả hai phía biên khiến Spline bậc ba uốn võng xuống đúng vị trí đỉnh nhiệt.
- **`M3_6h` — Đoạn `22/07/2026 03:00–08:00` (tệ nhất cả 4 phương pháp):**
  - *Mức sai số:* Lagrange/Newton có MAE **1,817 °C** (MaxAE 2,343 °C); Bình phương tối thiểu **1,400 °C**; Spline **1,352 °C**.
  - *Diễn biến thời tiết:* Đoạn che đi qua đáy sáng sớm (26,5 °C lúc `04:00`, mây 100%, ẩm 90%), nhưng ngay sau biên phải mây giảm xuống 55% và nhiệt độ nhảy +2,8 °C (`08:00`: 28,3 °C $\to$ `09:00`: 31,1 °C). Đường nội suy tuyến tính nối thẳng từ `02:00` (27,0 °C) tới `09:00` (31,1 °C) tăng quá sớm, ước lượng cao hơn thực tế suốt khung giờ `04:00–08:00`.
- **`M1_sparse` — Mốc `12/07/2026 17:00` (sai số điểm lớn nhất):**
  - Cả 4 phương pháp đều sai số lớn nhất đúng tại mốc này (Lagrange/Newton/Bình phương tối thiểu: dự đoán 31,40 °C so với thực tế 29,9 °C, MaxAE **1,500 °C**; Spline: 31,47 °C, MaxAE **1,565 °C**). Nguyên nhân là trận mưa lớn lúc `16:00` (**4,6 mm**, mây 94%) làm nhiệt độ tụt đột ngột -2,7 °C từ `16:00` (32,6 °C) xuống `17:00` (29,9 °C, độ ẩm vọt từ 71% lên 81%) rồi hồi nhẹ lên 30,2 °C lúc `18:00`.

![Đoạn khôi phục sai số lớn nhất trong thực nghiệm thiếu liên tiếp](tv2_week4/week4_worst_segment_reconstruction.png)

### 3.2. Trường hợp sai số lớn trong bài toán dự báo

- **Tầm 1 giờ — Mốc `13/07/2026 09:00 → 10:00` và `27/07/2026 16:00 → 17:00`:**
  - Mốc `13/07 09:00 → 10:00` tạo ra MaxAE lớn nhất cho cả 4 phương pháp (3,88–4,01 °C) và giữ nguyên (3,80 °C) do nhiệt độ tăng đột biến +3,8 °C trong 1 giờ (29,3 $\to$ 33,1 °C, độ ẩm hạ 89% $\to$ 75%) khi bức xạ buổi sáng tăng mạnh.
  - Mốc `27/07 16:00 → 17:00` đứng thứ hai ở các phương pháp nội suy (3,22–3,50 °C) và lớn nhất ở đối chiếu cùng giờ hôm trước (**7,30 °C**): mưa dông rất lớn (`15:00`: 4,5 mm; `16:00`: 9,8 mm; `17:00`: 5,0 mm; mây 100%) kéo nhiệt độ rơi từ 29,2 °C xuống 25,7 °C (-3,5 °C trong 1 giờ, ẩm vọt 84% $\to$ 98%).
- **Tầm 6 giờ — Mốc `27/07/2026 11:00 → 17:00` và `26/07/2026 06:00–07:00 → 12:00–13:00`:**
  - Mốc `27/07 11:00 → 17:00` ghi nhận MaxAE lên tới **8,10 °C** (Lagrange/Newton), **8,02 °C** (Spline) và **7,90 °C** (giữ nguyên): lúc `11:00` trời nóng 33,6 °C nhưng mưa lớn buổi chiều kéo nhiệt độ lúc `17:00` xuống 25,7 °C (giảm 7,9 °C sau 6 giờ).
  - Ngày `26/07` (`06:00 → 12:00` và `07:00 → 13:00`) tạo ra MaxAE của Bình phương tối thiểu (**7,53 °C**) và đứng thứ hai ở Lagrange/Newton/Spline (**7,75 °C**) do biên độ tăng nhiệt buổi sáng rất lớn (từ 26,8 °C lúc `06:00` lên 34,6 °C lúc `12:00`).
- **Tầm 24 giờ — Mốc `27/07/2026 17:00 → 28/07/2026 17:00` (ví dụ điển hình về khuếch đại ngoại suy):**
  - Lagrange, Newton và Spline đều dự báo **18,40 °C** trong khi thực tế là **28,7 °C** (**MaxAE = 10,30 °C**, kéo MAE ngày 27/07 lên tới 5,092 °C). Nguyên nhân trực tiếp: lúc `17:00` ngày 26/07 nhiệt độ là 33,0 °C, sang `17:00` ngày 27/07 tụt xuống 25,7 °C vì mưa 5,0 mm (-7,3 °C). Công thức ngoại suy tuyến tính $2y(t_0) - y(t_0-24) = 2(25,7) - 33,0 = 18,4$ °C giả định đà giảm -7,3 °C/ngày sẽ tiếp diễn sang ngày 28/07, tạo ra mức nhiệt phi thực tế giữa mùa hè Hà Nội. Trong khi đó, Bình phương tối thiểu hồi quy qua 6 ngày giữ MaxAE ở mức **6,41 °C** (tại mốc `26/07 17:00 → 27/07 17:00`).

`[CHỜ CHÈN HÌNH TV5: Biểu đồ chuỗi thời gian dự báo ngày 27/07–28/07/2026 minh họa cú tụt nhiệt do mưa lớn và hiện tượng ngoại suy vọt lố xuống 18,4 °C ở tầm 24h]`

---

## 4. Giới hạn của thực nghiệm và phương pháp

### 4.1. Giới hạn về phạm vi dữ liệu và thiết kế thực nghiệm

1. **Một điểm địa lý duy nhất:** Dữ liệu chỉ đại diện cho một ô lưới tại Hà Nội (`21,0°N; 105,75°E`, độ cao 18 m, múi giờ `Asia/Bangkok` GMT+7), chưa kiểm chứng trên các vùng khí hậu khác (ven biển, miền núi) hay nhiều trạm đồng thời.
2. **Thời lượng ngắn và mang tính mùa vụ:** Chuỗi gồm 120 ngày (2.880 giờ, từ 03/04 đến 31/07/2026), trong đó tập kiểm tra `test` chỉ dài 20 ngày giữa mùa hè (12/07–31/07/2026, 480 giờ) với nhiều đợt mưa dông nhiệt đới (tổng toàn kỳ có 868/2.880 giờ có mưa, chiếm 30,14%; lượng mưa giờ cực đại đạt 11,40 mm lúc `01:00` ngày 28/07/2026). Do đó kết quả chưa phản ánh mùa đông hay các đợt không khí lạnh kéo dài.
3. **Đặc thù dữ liệu tái phân tích ERA5:** Dữ liệu lấy từ ERA5 qua Open-Meteo có bản chất là sản phẩm tái phân tích trên ô lưới (đã được làm trơn không gian so với nhiệt kế trạm mặt đất), nên sai số thực tế trên cảm biến đo trực tiếp có nhiễu cao hơn có thể khác biệt.
4. **Phạm vi thực nghiệm chính là đơn biến:** Theo thiết kế trong `docs/DU_AN.md`, phép so sánh công bằng giữa 4 phương pháp chỉ dùng chuỗi lịch sử `temperature_2m`; các biến mưa, mây, độ ẩm mới được dùng để phân tích nguyên nhân sai số, chưa đánh giá mô hình bình phương tối thiểu nhiều biến trong bộ bảng tổng hợp này.

![Chuỗi nhiệt độ toàn kỳ khảo sát tại Hà Nội](hinh1_chuoi_toan_ky.png)

### 4.2. Hạn chế của các phương pháp nội suy và xấp xỉ cổ điển

1. **Không có cơ chế mô hình hóa tính chu kỳ 24 giờ:** Đa thức đại số và spline bậc ba bản chất là hàm không tuần hoàn. Khi đoạn thiếu dài (`M4_12h`) hoặc khi dự báo lệch pha (`6h`), chúng không thể tự tái tạo đỉnh nắng trưa hay đáy sáng sớm nếu không có nút nằm trong pha đó.
2. **Nhạy cảm với bậc đa thức và nhiễu cục bộ:** Nội suy đa thức chính xác (Lagrange, Newton) dễ gặp hiện tượng dao động Runge khi tăng số nút (như đã thấy trên `valid` của `M1_sparse`) và buộc phải đi qua cả các điểm bị nhiễu do mưa đột ngột. Spline bậc ba tự nhiên khắc phục dao động toàn cục nhưng vẫn bị ảnh hưởng mạnh bởi độ dốc tại hai biên khoảng thiếu.
3. **Bất ổn về bản chất khi ngoại suy tương lai:** Các phương pháp nội suy được thiết kế cho bài toán *nội suy bên trong khoảng nút*, không dành cho ngoại suy dài hạn. Khi ngoại suy ra ngoài nút cuối $t_0$, mọi cú sốc thời tiết tức thời đều bị khuếch đại (như dự báo 18,4 °C ở tầm 24h), khiến cả 4 phương pháp cổ điển đều không vượt qua được các mốc đối chiếu đơn giản (`giữ nguyên` ở 1h và `cùng giờ hôm trước` ở 6h, 24h).

---

## 5. Kết luận

### 5.1. Trả lời trực tiếp câu hỏi nghiên cứu

> *Câu hỏi nghiên cứu (`docs/DU_AN.md`):* **Lagrange, Newton, spline bậc ba và bình phương tối thiểu khác nhau thế nào về độ chính xác và độ ổn định khi khôi phục dữ liệu thiếu và dự báo nhiệt độ trước 1, 6 và 24 giờ?**

1. **Lagrange và Newton** cho kết quả **trùng nhau hoàn toàn về mặt toán học** trên cùng tập nút (chênh lệch thực nghiệm tối đa $2,84 \times 10^{-14}$ °C, thuần túy do làm tròn số thực). Cả hai đạt MAE khôi phục tốt nhất ở thiếu rời rạc (`M1_sparse`: 0,339 °C), thiếu ngắn (`M2_3h`: 0,478 °C) và thiếu dài (`M4_12h`: 1,047 °C) khi giới hạn số nút nhỏ ($k=2$ hoặc $k=4$), nhưng kém ổn định hơn Bình phương tối thiểu và kém hiệu quả khi ngoại suy dự báo 6h, 24h.
2. **Bình phương tối thiểu** nổi bật nhất về **tính cân bằng giữa độ chính xác và độ ổn định**: đứng đầu về độ chính xác khôi phục đoạn 6 giờ (`M3_6h`: MAE 0,712 °C, RMSE 0,880 °C), có RMSE thấp nhất ở `M2_3h` (0,680 °C) và `M4_12h` (1,559 °C), ổn định nhất theo đoạn ở `M2_3h` và `M4_12h`, đồng thời là **phương pháp duy nhất trong 4 phương pháp** kiểm soát tốt sai số dự báo ở tầm 6h (MAE 2,069 °C) và 24h (MAE 1,271 °C; ĐLC 0,621 °C).
3. **Spline bậc ba tự nhiên** đảm bảo độ trơn $C^2$ và đạt độ ổn định tốt nhất ở `M3_6h` (ĐLC theo đoạn 0,310 °C), nhưng có sai số cao hơn các phương pháp còn lại ở `M1_sparse` (0,374 °C), `M2_3h` (0,556 °C) và đặc biệt `M4_12h` (MAE 1,188 °C; MaxAE 5,882 °C); khi ngoại suy 6h và 24h thì kém ổn định tương đương đa thức nội suy.
4. **So sánh bài toán khôi phục và bài toán dự báo:** Các phương pháp nội suy và xấp xỉ cổ điển hoạt động **hiệu quả trong khôi phục khoảng thiếu ngắn đến trung bình** ($\le 6$ giờ, MAE dưới 0,83 °C) nhờ có thông tin kẹp hai phía, nhưng **không phù hợp để dự báo nhiệt độ tầm 6h và 24h** — nơi các quy tắc đối chiếu đơn giản (`giữ nguyên` ở 1h, `cùng giờ hôm trước` ở 6h và 24h) đều đạt MAE thấp hơn.

### 5.2. Khuyến nghị phương pháp theo từng bài toán

| Bài toán / Kịch bản | Phương pháp khuyến nghị | Lý do chính (dựa trên kết quả thực nghiệm) |
| :--- | :--- | :--- |
| Khôi phục thiếu rời rạc (`M1_sparse`, 1h) | **Nội suy tuyến tính ($k=2$: Lagrange/Newton hoặc Bình phương tối thiểu bậc 1)** | MAE và RMSE thấp nhất (0,339 / 0,495 °C), đơn giản, không dao động. |
| Khôi phục thiếu ngắn (`M2_3h`) | **Lagrange/Newton ($k=2$)** hoặc **Bình phương tối thiểu (bậc 3, $n_{\text{side}}=3$)** | Lagrange/Newton có MAE thấp nhất (0,478 °C); Bình phương tối thiểu có RMSE (0,680 °C) và độ ổn định (ĐLC 0,370 °C) tốt nhất. |
| Khôi phục thiếu trung bình (`M3_6h`) | **Bình phương tối thiểu (bậc 3, $n_{\text{side}}=3$)** | Vượt trội cả MAE (0,712 °C) lẫn RMSE (0,880 °C), độ ổn định tốt (ĐLC 0,371 °C). |
| Khôi phục thiếu dài (`M4_12h`) | **Lagrange/Newton ($k=4$)** (ưu tiên MAE) hoặc **Bình phương tối thiểu (bậc 2)** (ưu tiên ổn định); nên kết hợp thêm thông tin chu kỳ ngày | MAE tối thiểu vẫn trên 1,04 °C do mất trọn pha ban ngày; tránh dùng Spline tự nhiên toàn cục (MaxAE tới 5,88 °C). |
| Dự báo trước 1 giờ | **Đối chiếu giữ nguyên** (hoặc Lagrange/Newton $k=2$, $\text{stride}=24\text{h}$) | Quán tính 1 giờ áp đảo (MAE 0,569 °C; các phương pháp chỉ đạt 0,577–0,597 °C). |
| Dự báo trước 6 giờ và 24 giờ | **Đối chiếu cùng giờ hôm trước** làm chuẩn nền; nếu cần mô hình giải tích đơn biến thì chọn **Bình phương tối thiểu** | Cùng giờ hôm trước giữ đúng pha ngày–đêm (MAE ~1,12 °C); trong 4 phương pháp chỉ Bình phương tối thiểu tránh được khuếch đại ngoại suy (24h: MAE 1,271 °C, MaxAE 6,41 °C). Hướng cải tiến thực tế cần mô hình chuỗi thời gian có tính mùa vụ (ví dụ điều hòa Fourier/SARIMA) và biến khí tượng (mưa, mây, độ ẩm). |

---

## Phụ lục cho TV1 ghép báo cáo

### A. Tóm tắt đóng góp của TV3 (Đào Minh Tuấn) — Tuần 2 đến Tuần 5

| Tuần | Nội dung công việc đã hoàn thành | Sản phẩm chính trong repo |
| :---: | :--- | :--- |
| **Tuần 2** | Rà soát 3 biến khí tượng bổ trợ (`Rain`, `Cloud_cover`, `Relative_humidity_2m`) trên toàn bộ 2.880 giờ; kiểm tra đơn vị, khoảng hợp lệ, số giờ mưa và hiện tượng đứng giá. | `reports/tv3_tuan2.md` |
| **Tuần 3** | Cài đặt thuật toán nội suy Spline bậc ba tự nhiên từ đầu bằng `numpy` (giải hệ ba đường chéo, quy tắc ngoại suy đoạn biên), chạy kiểm thử khớp nút và 2 ca chạy thử trên tập `valid`. | `src/methods/spline.py`, `reports/tv3_tuan3.md` |
| **Tuần 4** | Xây dựng script và chạy thực nghiệm dự báo trước 1h, 6h và 24h trên tập `test` (1.337 mẫu, 0 `NaN`) cho đủ 4 phương pháp kèm 2 cách đối chiếu; chọn tham số trên tập `valid` theo quy tắc chống rò rỉ. | `src/experiments/tv3_forecast.py`, `reports/tv3_forecast_results.csv`, `reports/tv3_tuan4.md` |
| **Tuần 5** | Tổng hợp kết quả khôi phục (`M1`–`M4`) và dự báo (`1h`, `6h`, `24h`), phân tích các trường hợp sai số lớn gắn với dữ liệu mưa/mây/độ ẩm, nêu giới hạn thực nghiệm và viết kết luận trả lời câu hỏi nghiên cứu. | `reports/tv3_tuan5_ket_qua_ket_luan.md` |

### B. Mẫu khai báo sử dụng công cụ AI (gợi ý ngắn gọn, trung thực)

> **Khai báo sử dụng AI (TV3 — Đào Minh Tuấn):** Trong quá trình thực hiện, tôi có sử dụng trợ lý AI hỗ trợ rà soát mã nguồn Python, gợi ý cấu trúc kịch bản thực nghiệm và biên tập diễn đạt báo cáo. Mọi công thức toán học (spline bậc ba tự nhiên, quy tắc chống rò rỉ dữ liệu), kết quả chạy thực nghiệm và toàn bộ số liệu trích dẫn trong báo cáo đều do tôi trực tiếp kiểm tra, đối chiếu với mã nguồn và các tệp CSV/JSON trong kho lưu trữ dự án trước khi nộp.
