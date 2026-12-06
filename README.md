# TemperSurvey

Khôi phục và dự báo nhiệt độ theo giờ tại Hà Nội.

Bài tập lớn môn Phương pháp tính của nhóm 5 người. Nhóm so sánh Lagrange, Newton, spline bậc ba và bình phương tối thiểu trên hai bài toán: điền dữ liệu nhiệt độ bị thiếu và dự báo nhiệt độ trong tương lai.

## Tài liệu nhóm

- [Cẩm nang làm việc](docs/CAM_NANG.md) hướng dẫn lấy dữ liệu, dùng Git và bàn giao phần việc.
- [Hồ sơ dự án](docs/DU_AN.md) ghi câu hỏi nghiên cứu, phạm vi, cách thực nghiệm và sản phẩm cần nộp.

## Dữ liệu

Dự kiến dùng 120 ngày liên tục tại một điểm ở Hà Nội, từ 03/04/2026 đến 31/07/2026, theo giờ Việt Nam (UTC+7). Nếu đầy đủ, chuỗi có 2.880 mốc giờ. Xem [cấu trúc dữ liệu và cách bàn giao](data/README.md).

Trong thực nghiệm chính, cả bốn phương pháp dùng chung chuỗi nhiệt độ. Mưa, mây và độ ẩm dùng để phân tích sai số theo điều kiện thời tiết và thử thêm một mô hình bình phương tối thiểu nhiều biến.

## Phân công

- **TV1:** tải dữ liệu và ghi nguồn. Triển khai Lagrange.
- **TV2:** kiểm tra và chuẩn hóa dữ liệu. Triển khai Newton và đối chiếu với Lagrange trên cùng tập nút.
- **TV3:** rà soát ba biến thời tiết bổ sung. Triển khai spline bậc ba tự nhiên và ghi rõ quy tắc ngoại suy.
- **TV4:** vẽ biểu đồ nhiệt độ. Triển khai bình phương tối thiểu và chuẩn bị phép thử có thêm biến thời tiết.
- **TV5:** chia tập theo thời gian. Tích hợp bốn phương pháp vào notebook chung và chạy thử.

## Thư mục

- `data/` chứa dữ liệu đầu vào và ghi chú nguồn.
- `src/methods/` chứa hàm Python của bốn phương pháp.
- `notebooks/` chứa notebook chuẩn bị dữ liệu, thử phương pháp và so sánh kết quả.
- `reports/` chứa biểu đồ chọn lọc và bản báo cáo.

## Cách làm việc chung

1. Tạo nhánh từ `main` cho phần việc của mình. Ví dụ, dùng `tv1-lagrange` hoặc `tv3-spline`.
2. Khi ghép code, mỗi phương pháp dùng chung đầu vào gồm các mốc giờ, giá trị nhiệt độ đã biết và mốc giờ cần ước lượng. TV1–TV4 thống nhất cách gọi hàm với TV5 trước khi viết notebook tích hợp.
3. Đẩy nhánh lên GitHub và mở pull request để một bạn khác xem lại. Ghép vào `main` khi đã kiểm tra dữ liệu, công thức hoặc notebook liên quan.

## Thực nghiệm

- **Khôi phục:** dùng cùng vị trí bị che cho cả bốn phương pháp. Thử điểm thiếu rời rạc và đoạn thiếu 3, 6, 12 giờ.
- **Dự báo:** tại mỗi mốc, chỉ dùng dữ liệu đã biết đến mốc đó. Dự báo trước 1, 6 và 24 giờ, rồi đối chiếu với cách giữ nguyên nhiệt độ hiện tại và lấy nhiệt độ cùng giờ hôm trước.
- **Đánh giá:** tính MAE và RMSE theo °C. Báo cáo độ biến động sai số riêng cho từng bài toán và từng khoảng dự báo.
- **Tổng hợp Tuần 4:** mở [notebook chung của TV5](notebooks/tv5_tuan4.ipynb) để chạy lại và xem [bảng sai số, kiểm tra đầu vào và biểu đồ](reports/tv5_week4/).

Repo này là bản khởi tạo. Các thành viên bổ sung dữ liệu, code và kết quả theo phần việc của mình.
