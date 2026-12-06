# Kết quả nghiên cứu TemperSurvey

Tóm tắt các kết quả có ý nghĩa để đưa vào báo cáo, kèm giải thích. Số liệu lấy từ `reports/tv4_week4/` (tập kiểm tra 12/07–31/07/2026, tham số đã khoá trên tập xác thực). Cập nhật 06/12/2026.

## 1. Câu hỏi và cách đánh giá

**Câu hỏi.** Lagrange, Newton, spline bậc ba tự nhiên và bình phương tối thiểu khác nhau thế nào về độ chính xác và độ ổn định khi khôi phục nhiệt độ bị thiếu và khi dự báo trước 1, 6, 24 giờ?

**Cách đánh giá.** Mọi phương pháp chấm trên cùng các mốc: khôi phục 48/90/90/96 giờ bị che (M1/M2/M3/M4), dự báo 1.337 mẫu. Đo MAE và RMSE (°C). Độ ổn định là độ lệch chuẩn của MAE giữa các đoạn che hoặc giữa các ngày. Bài dự báo có hai mốc đối chiếu đơn giản: giữ nguyên nhiệt độ hiện tại, và lấy nhiệt độ cùng giờ hôm trước.

## 2. Kết quả

**Khôi phục – MAE (°C)**

| Kịch bản | Lagrange = Newton | Spline | Bình phương tối thiểu |
|---|---|---|---|
| M1 – điểm rời rạc | **0,339** | 0,374 | **0,339** |
| M2 – thiếu 3 giờ | **0,478** | 0,556 | 0,490 |
| M3 – thiếu 6 giờ | 0,821 | 0,828 | **0,712** |
| M4 – thiếu 12 giờ | **1,047** | 1,188 | 1,155 |

**Dự báo – MAE (°C)**

| Tầm | Lagrange = Newton | Spline | Bình phương tối thiểu | Giữ nguyên | Cùng giờ hôm trước |
|---|---|---|---|---|---|
| 1 giờ | 0,577 | 0,581 | 0,597 | **0,569** | 1,113 |
| 6 giờ | 2,583 | 2,600 | 2,069 | 2,550 | **1,119** |
| 24 giờ | 1,820 | 1,820 | 1,271 | **1,128** | **1,128** |

## 3. Các phát hiện và giải thích

**(1) Khôi phục tốt khi khoảng thiếu ngắn; sai số tăng theo độ dài khoảng thiếu.**
MAE tốt nhất tăng từ 0,34 °C (điểm rời rạc) lên 0,48, 0,71 và 1,05 °C (thiếu 3, 6, 12 giờ). *Giải thích:* các giờ cần ước lượng càng xa nút đã biết thì sai số nội suy càng lớn, vì thừa số $|\omega(x)| = \prod |x - x_i|$ trong công thức sai số tăng theo khoảng cách tới các nút. Với khoảng thiếu 12 giờ, đoạn bị che có thể chứa trọn đỉnh nhiệt buổi trưa chiều mà không nút nào "nhìn thấy" (xem phát hiện 8).

**(2) Đa thức bậc thấp, ít nút cho kết quả tốt nhất (hiện tượng Runge).**
Ở M1–M3, Lagrange và Newton tốt nhất khi chỉ dùng 2 nút, tức là nội suy tuyến tính; ở M1, bình phương tối thiểu cũng chọn bậc 1, nên ba phương pháp trùng nhau hoàn toàn. *Giải thích:* thêm nút làm bậc đa thức tăng, đa thức dao động mạnh giữa và ngoài các nút (hiện tượng Runge, Chương 5). Chuỗi nhiệt độ ERA5 lại có bước nhảy (ví dụ 8→9 giờ, 16→17 giờ), càng làm đa thức bậc cao lệch.

**(3) Bình phương tối thiểu có lợi khi khoảng thiếu dài.**
Ở M3, bình phương tối thiểu có MAE thấp nhất (0,712 so với 0,821); ở M2 và M4 nó ổn định nhất giữa các đoạn (độ lệch chuẩn 0,370 và 0,647), và ở M4 có RMSE thấp nhất (1,559). *Giải thích:* đường xấp xỉ không bắt buộc đi qua mọi điểm nên ít bị kéo theo nhiễu hay bước nhảy của từng giờ, đổi lại có thể bỏ sót chi tiết khi khoảng thiếu ngắn.

**(4) Spline có sai số cao nhất ở cả bốn kịch bản khôi phục.**
*Giải thích:* trong thực nghiệm, spline tự nhiên được dựng trên mọi giờ đã biết của cả tập (không có tham số chọn), còn ba phương pháp kia dùng vài giờ quanh đoạn che với tham số chọn trên tập xác thực. Đây là khác biệt về cách dùng nút, nên kết luận "spline kém hơn" chỉ đúng với cấu hình này.

**(5) Khi dự báo, không phương pháp nội suy hay xấp xỉ nào thắng được mốc đối chiếu đơn giản.**
Trước 1 giờ, "giữ nguyên" tốt nhất; trước 6 và 24 giờ, "cùng giờ hôm trước" tốt nhất với MAE gần như không đổi (1,11–1,13 °C). *Giải thích:* dự báo bằng đa thức là **ngoại suy**: điểm cần tính nằm ngoài khoảng các nút, nên $|\omega(x)|$ tăng rất nhanh theo tầm dự báo (Chương 5, công thức sai số Lagrange). Trong khi đó, nhiệt độ có chu kỳ ngày đêm rõ (thấp nhất khoảng 4 giờ sáng, cao nhất khoảng 16 giờ), nên "cùng giờ hôm trước" tận dụng được chu kỳ này và sai số không phụ thuộc tầm dự báo.

**(6) Trong bốn phương pháp, bình phương tối thiểu ngoại suy tốt nhất.**
Ở tầm 6 và 24 giờ, bình phương tối thiểu có MAE thấp nhất trong bốn phương pháp (2,069 và 1,271) và ổn định nhất theo ngày (0,462 và 0,621). *Giải thích:* như phát hiện (3), đường xấp xỉ bậc thấp ít dao động hơn đa thức nội suy nên khi kéo dài ra ngoài, nó lệch chậm hơn.

**(7) Lagrange và Newton cho cùng kết quả – kiểm chứng lý thuyết bằng số liệu.**
Trên 1.661 mốc dùng chung tập nút, hai cách chênh nhau tối đa 2,8·10⁻¹⁴ °C. *Giải thích:* với $n+1$ nút, đa thức nội suy bậc $\le n$ là duy nhất; Lagrange và Newton chỉ là hai cách biểu diễn. Chênh lệch còn lại là sai số làm tròn số thực của máy tính.

**(8) Có những đoạn khó với mọi phương pháp.**
Đoạn 13/07, 08:00–19:00 (M4) có MAE 2,5–3,3 °C ở cả bốn phương pháp. *Giải thích:* đoạn che giấu trọn đỉnh nhiệt trong ngày (nhiệt độ thật lên 33–34,6 °C từ 10 đến 15 giờ), trong khi các giờ đã biết ở hai đầu chỉ khoảng 28–31 °C. Mọi phương pháp chỉ dựa vào nút lân cận nên gần như nối hai đầu đoạn và hụt đỉnh khoảng 4–5 °C. Đây là giới hạn chung: thông tin bị che thì không phương pháp nội suy nào khôi phục được; muốn làm tốt hơn phải dùng thêm hiểu biết về chu kỳ ngày đêm.

## 4. Hạn chế

- Một điểm lưới ERA5 (dữ liệu tái phân tích, không phải trạm đo), 120 ngày mùa nóng; tập kiểm tra chỉ 20 ngày và ít biến động hơn tập xác thực, nên sai số trên tập kiểm tra có thể thấp hơn thực tế.
- Số mẫu nhỏ ở M4 (8 đoạn) và M3 (15 đoạn): chênh lệch MAE vài phần trăm độ giữa các phương pháp có thể không có ý nghĩa thống kê.
- Các phương pháp dùng nút khác nhau (spline dùng toàn bộ tập; ba phương pháp kia dùng cửa sổ cục bộ; TV3 dự báo với nút cách nhau 24 giờ).
- Bốn phương pháp chính chỉ dùng chuỗi nhiệt độ; mưa, mây, độ ẩm chỉ được thử trong thí nghiệm phụ nhiều biến.

## 5. Kết luận

- **Khôi phục:** cả bốn phương pháp khôi phục tốt khoảng thiếu ngắn (MAE < 0,6 °C với khoảng thiếu đến 3 giờ). Phương pháp đơn giản (nội suy tuyến tính, đa thức bậc thấp) là đủ và thường tốt nhất; bình phương tối thiểu có lợi khi khoảng thiếu dài và ổn định hơn.
- **Dự báo:** nội suy và xấp xỉ đa thức không phù hợp để dự báo nhiệt độ xa hơn vài giờ, vì bản chất là ngoại suy. Mốc "cùng giờ hôm trước" khai thác chu kỳ ngày đêm tốt hơn.
- **Hướng mở rộng:** dùng hàm cơ sở có chu kỳ 24 giờ trong bình phương tối thiểu (dạng $A + B\cos\frac{2\pi t}{24} + C\sin\frac{2\pi t}{24}$, cùng kỹ thuật ở Chương 5); hoàn thiện mô hình nhiều biến. Thí nghiệm phụ của TV4 (Tuần 3) đã cho thấy hướng này đúng: bình phương tối thiểu nhiều biến dùng lịch sử nhiệt độ, gồm nhiệt độ cùng giờ hôm trước, đạt MAE 0,488 / 1,058 / 1,102 °C trên tập kiểm tra, thấp hơn mốc đối chiếu tốt nhất khoảng 14% / 5% / 2%. Hệ số học được cho thấy mô hình tự pha trộn "giữ nguyên" và "cùng giờ hôm trước" theo tầm dự báo. Thêm mưa, mây, độ ẩm không có lợi rõ. Mô hình học từ 80 ngày dữ liệu nên chỉ là thí nghiệm phụ; ở tầm 24 giờ mức hơn 2% chưa vượt dao động giữa các ngày. Chi tiết ở mục 9–10 của `notebooks/tv4_least_squares.ipynb`.

## 6. Nguồn số liệu

| Nội dung | File |
|---|---|
| Bảng sai số khôi phục, dự báo | `reports/tv4_week4/bang_sai_so_khoi_phuc.csv`, `bang_sai_so_du_bao.csv` |
| Độ ổn định, ca khó | `reports/tv4_week4/ghi_chu_do_on_dinh.md` |
| Lagrange – Newton | `reports/tv4_week4/doi_chieu_lagrange_newton.csv` |
| Hình đoạn sai số lớn nhất | `reports/tv2_week4/week4_worst_segment_reconstruction.png` |
| Chu kỳ ngày đêm | `reports/hinh2_trung_binh_theo_gio.png` |
| Thí nghiệm nhiều biến (tập xác thực và kiểm tra) | `notebooks/tv4_least_squares.ipynb`, mục 7, 9, 10 |
