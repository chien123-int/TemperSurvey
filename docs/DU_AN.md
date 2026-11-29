
# Hồ sơ dự án TemperSurvey

**Đề tài** · So sánh các phương pháp nội suy và xấp xỉ hàm trong khôi phục và dự báo nhiệt độ theo giờ tại Hà Nội.

**Câu hỏi nghiên cứu** · Lagrange, Newton, spline bậc ba và bình phương tối thiểu khác nhau thế nào về độ chính xác và độ ổn định khi khôi phục dữ liệu thiếu và dự báo nhiệt độ trước 1, 6 và 24 giờ?

## Dữ liệu và phạm vi

Dùng chuỗi nhiệt độ ở độ cao 2 m của một điểm tại Hà Nội, theo giờ Việt Nam. Khoảng khảo sát dự kiến từ 03/04 đến 31/07/2026, tương đương 120 ngày và 2.880 mốc giờ nếu đủ dữ liệu. Nguồn dự kiến là ERA5 qua Open-Meteo. Tài liệu [dữ liệu](../data/README.md) ghi tọa độ, cấu trúc file và các mốc chia tập.

Chia theo thứ tự thời gian thành **80 ngày phát triển**, **20 ngày xác thực** để chọn tham số và **20 ngày kiểm tra** để báo cáo kết quả. Phép so sánh chính dùng cùng chuỗi nhiệt độ cho cả bốn phương pháp. Mưa, độ che phủ mây và độ ẩm dùng để phân tích sai số và làm thí nghiệm bổ sung với bình phương tối thiểu nhiều biến.

## Phương pháp

1. **Lagrange và Newton.** Dùng cùng tập nút để dựng đa thức nội suy. Hai cách biểu diễn cho cùng đa thức trong tính toán chính xác. So sánh kết quả, ghi nhận chênh lệch do tính toán số nếu có.
2. **Spline bậc ba tự nhiên.** Dùng đa thức bậc ba theo từng đoạn. Khi dự báo, nêu rõ quy tắc ngoại suy được chọn.
3. **Bình phương tối thiểu.** Thử đa thức bậc 1–3 và chọn bậc trên tập xác thực. Nếu chạy thí nghiệm nhiều biến, so sánh hai phiên bản trên cùng các mốc: một phiên bản chỉ dùng lịch sử nhiệt độ và một phiên bản có thêm các biến thời tiết đã biết.

## Thiết kế thực nghiệm

- **Thiếu điểm rời rạc.** Che ngẫu nhiên 10% số điểm đủ điều kiện trong tập kiểm tra. Dùng cùng mặt nạ cho cả bốn phương pháp và lưu hạt giống ngẫu nhiên để chạy lại.
- **Thiếu liên tiếp.** Che các đoạn 3, 6 và 12 giờ có dữ liệu ở hai phía. Tính sai số đúng tại các giờ đã che.
- **Dự báo tương lai.** Dịch mốc dự báo qua tập kiểm tra và dự báo trước 1, 6 và 24 giờ. Chỉ dùng thông tin đã biết đến mốc dự báo. Dùng cách giữ nguyên nhiệt độ hiện tại và nhiệt độ cùng giờ hôm trước để đối chiếu.

Hai ca chạy thử ban đầu là **khôi phục một đoạn 3 giờ** và **dự báo trước 1 giờ**. Khi đánh giá chính thức, báo cáo **MAE và RMSE (°C)** theo từng kịch bản. Đo độ ổn định bằng mức biến động của MAE giữa các lần che hoặc giữa các ngày dự báo. Kết luận riêng theo từng nhiệm vụ dựa trên kết quả thu được.

## Cấu trúc repo và luồng làm việc

- **`data/`** chứa dữ liệu đầu vào. Lưu bản tải gốc là `hanoi_era5_raw.csv` và bản đã kiểm tra, có nhãn chia tập là `hanoi_hourly.csv`.
- **`src/methods/`** chứa hàm của bốn phương pháp. Mỗi người phụ trách một phương pháp có thể viết vào một file Python riêng để TV5 dễ tích hợp.
- **`notebooks/`** chứa Jupyter Notebook để đọc dữ liệu, gọi các hàm, chạy thực nghiệm và tính MAE, RMSE. TV5 dùng notebook chung để ghép phần việc của cả nhóm.
- **`reports/`** chứa biểu đồ, bảng kết quả chọn lọc và bản báo cáo.
- **`docs/`** chứa hồ sơ dự án và tài liệu hướng dẫn làm việc của nhóm.

Luồng thực nghiệm đi từ dữ liệu trong `data/` qua các hàm trong `src/methods/`. Nhóm chạy các hàm từ `notebooks/` và lưu kết quả cần dùng cho báo cáo vào `reports/`. File `.gitkeep` là file giữ chỗ để Git theo dõi thư mục khi thư mục chưa có nội dung.

## Sản phẩm của nhóm

- Dữ liệu theo giờ có ghi nguồn, thời gian khảo sát và quy tắc chia tập.
- Bốn phương pháp và một notebook có thể chạy lại, kèm bảng sai số và biểu đồ.
- Báo cáo PDF 6–10 trang, hướng dẫn chạy lại và bài trình bày để bảo vệ.

Xem [cẩm nang làm việc](CAM_NANG.md) để biết cách chia việc và bàn giao trong repo.
