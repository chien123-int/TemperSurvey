# Cẩm nang làm việc nhóm TemperSurvey

Tài liệu này hướng dẫn 5 thành viên lấy dữ liệu, làm phần việc của mình và ghép kết quả vào repo chung. Xem [hồ sơ dự án](DU_AN.md) để biết câu hỏi nghiên cứu và cách chấm thực nghiệm.

## Bắt đầu

1. Chấp nhận lời mời vào repo và mở terminal ở thư mục muốn lưu dự án.
2. Tải repo về máy.

   ```powershell
   git clone https://github.com/chien123-int/TemperSurvey.git
   cd TemperSurvey
   ```

3. Sau khi cập nhật `main`, tạo một nhánh cho phần việc của mình. Ví dụ bên dưới dành cho TV1.

   ```powershell
   git switch main
   git pull --ff-only origin main
   git switch -c tv1-lagrange
   ```

## Dữ liệu và thư mục

- **TV1** lưu bản tải gốc ở `data/hanoi_era5_raw.csv` cùng thông tin nguồn. **TV2** kiểm tra giờ thiếu, giờ trùng, đơn vị và ô trống. **TV5** lưu bản bàn giao có cột `split` ở `data/hanoi_hourly.csv`. Xem [cấu trúc dữ liệu](../data/README.md).
- **TV3** tóm tắt mưa, mây và độ ẩm. **TV4** vẽ chuỗi nhiệt độ và đồ thị theo giờ trong ngày. Lưu biểu đồ chọn lọc vào `reports/` và ghi rõ múi giờ, đơn vị.
- Khi triển khai, **TV1** viết Lagrange, **TV2** viết Newton, **TV3** viết spline bậc ba và **TV4** viết bình phương tối thiểu. Đặt các hàm trong `src/methods/`. **TV5** tích hợp vào notebook trong `notebooks/`.

Trước khi ghép code, thống nhất cách truyền các mốc giờ đã biết, giá trị nhiệt độ tương ứng và mốc cần ước lượng. Khi so sánh Lagrange với Newton, dùng đúng cùng tập nút. Khi dự báo, chỉ đưa vào dữ liệu đã biết đến mốc phát dự báo.

## Bàn giao phần việc

1. Chạy lại phần của mình và ghi rõ file cần mở, đầu vào và kết quả mong đợi.
2. Kiểm tra `git status`, rồi dùng `git add -- <tệp-cần-nộp>` để chọn đúng các tệp của mình. Ghi commit rõ việc đã làm và đẩy nhánh lên GitHub. Ví dụ cho TV1 sau khi đã tạo tệp:

   ```powershell
   git add -- src/methods/lagrange.py
   git commit -m "Implement Lagrange interpolation"
   git push -u origin tv1-lagrange
   ```

3. Mở pull request vào `main`. Trong mô tả, ghi việc đã làm, cách kiểm tra và phần còn phụ thuộc vào người khác. Nhờ một thành viên chạy lại trước khi ghép.

Bàn giao **dữ liệu gốc và ghi chú kiểm tra** trước khi chia tập. Bàn giao **bốn hàm và hai ca chạy thử** trước khi chạy toàn bộ thực nghiệm. Khi nộp notebook cuối, kiểm tra thành viên khác có thể mở và chạy lại từ dữ liệu trong repo.
