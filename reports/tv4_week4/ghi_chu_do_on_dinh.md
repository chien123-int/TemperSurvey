# Ghi chú về độ ổn định (TV4, Tuần 4)

Độ ổn định đo bằng độ lệch chuẩn mẫu (ddof=1) của MAE tính trên từng đơn vị: từng **đoạn che** với bài khôi phục, từng **ngày phát dự báo** với bài dự báo. Số càng nhỏ thì sai số càng đều giữa các đoạn hoặc các ngày. Đơn vị: °C.

## Khôi phục

- **M1_sparse** (48 giờ): MAE thấp nhất là Lagrange = Newton = Bình phương tối thiểu (0.339); ổn định nhất theo ngày là Lagrange = Newton = Bình phương tối thiểu (độ lệch chuẩn 0.329). Ngày khó nhất là 2026-07-12: Spline bậc ba có MAE 1.565.
- **M2_3h** (90 giờ): MAE thấp nhất là Lagrange = Newton (0.478); ổn định nhất theo đoạn là Bình phương tối thiểu (độ lệch chuẩn 0.370). Đoạn khó nhất bắt đầu lúc 2026-07-22 14:00:00: Spline bậc ba có MAE 1.910.
- **M3_6h** (90 giờ): MAE thấp nhất là Bình phương tối thiểu (0.712); ổn định nhất theo đoạn là Spline bậc ba (độ lệch chuẩn 0.310). Đoạn khó nhất bắt đầu lúc 2026-07-22 03:00:00: Lagrange = Newton có MAE 1.817.
- **M4_12h** (96 giờ): MAE thấp nhất là Lagrange = Newton (1.047); ổn định nhất theo đoạn là Bình phương tối thiểu (độ lệch chuẩn 0.647). Đoạn khó nhất bắt đầu lúc 2026-07-13 08:00:00: Spline bậc ba có MAE 3.265.

## Dự báo

- **Trước 1 giờ** (455 mẫu): MAE thấp nhất là Đối chiếu: giữ nguyên (0.569); trong bốn phương pháp, thấp nhất là Lagrange = Newton (0.577). Ổn định nhất theo ngày là Đối chiếu: giữ nguyên (độ lệch chuẩn 0.106).
- **Trước 6 giờ** (450 mẫu): MAE thấp nhất là Đối chiếu: cùng giờ hôm trước (1.119); trong bốn phương pháp, thấp nhất là Bình phương tối thiểu (2.069). Ổn định nhất theo ngày là Bình phương tối thiểu (độ lệch chuẩn 0.462).
- **Trước 24 giờ** (432 mẫu): MAE thấp nhất là Đối chiếu: giữ nguyên = Đối chiếu: cùng giờ hôm trước (1.128); trong bốn phương pháp, thấp nhất là Bình phương tối thiểu (1.271). Ổn định nhất theo ngày là Bình phương tối thiểu (độ lệch chuẩn 0.621).
  Ở tầm 24 giờ, "cùng giờ hôm trước" của giờ đích chính là mốc phát, nên hai cách đối chiếu cho cùng một kết quả.

## Lagrange và Newton

Trên cùng tập nút, hai cách chênh nhau tối đa 2.8e-14 °C trên 1661 mốc. Mức này chỉ là sai số làm tròn số thực của máy tính, khớp với lý thuyết: hai công thức cho cùng một đa thức nội suy.

## Mốc thiếu dự đoán

Không có: mọi phương pháp đều có dự đoán ở đúng các mốc cần chấm.
