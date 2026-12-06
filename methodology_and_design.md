# TV2 – Phương pháp và thiết kế thực nghiệm

## 1. Mục tiêu thực nghiệm

Thực nghiệm nhằm đánh giá khả năng khôi phục và dự báo nhiệt độ theo giờ bằng phương pháp nội suy, tập trung vào phương pháp Newton và so sánh với các phương pháp đối chiếu.

Hai nhiệm vụ được xem xét:

- **Khôi phục dữ liệu:** đánh giá khả năng ước lượng các giá trị nhiệt độ bị che khuất trong chuỗi dữ liệu.
- **Dự báo nhiệt độ:** đánh giá khả năng ước lượng nhiệt độ tại các thời điểm tương lai dựa trên những quan sát đã có tại thời điểm dự báo.

Các phương pháp được đánh giá trên cùng dữ liệu và cùng điều kiện thực nghiệm để bảo đảm tính công bằng khi so sánh.

## 2. Dữ liệu và cách chia tập

Dữ liệu sử dụng là chuỗi nhiệt độ theo giờ từ Open-Meteo, gồm 2.880 quan sát, trong khoảng thời gian từ ngày 03/04/2026 đến ngày 31/07/2026.

Dữ liệu được chia theo thứ tự thời gian thành ba tập:

| Tập dữ liệu | Thời lượng | Số quan sát | Mục đích |
|---|---:|---:|---|
| Train | 80 ngày | 1.920 | Phần dữ liệu lịch sử ban đầu |
| Validation | 20 ngày | 480 | Lựa chọn tham số và cấu hình |
| Test | 20 ngày | 480 | Đánh giá cuối cùng |

Không xáo trộn dữ liệu vì thứ tự thời gian có ý nghĩa đối với bài toán chuỗi thời gian.

Tập validation được sử dụng để lựa chọn tham số phù hợp. Sau khi lựa chọn, cấu hình được giữ cố định khi đánh giá trên tập test. Không sử dụng kết quả test để điều chỉnh tham số.

Đối với dự báo, dữ liệu lịch sử được ghép theo trình tự thời gian để truy xuất các quan sát trước thời điểm dự báo. Việc ghép chuỗi không có nghĩa là được phép sử dụng dữ liệu tương lai: thuật toán chỉ được truy xuất các mốc lịch sử không vượt quá thời điểm phát hành dự báo.

## 3. Thiết kế thực nghiệm khôi phục dữ liệu

### 3.1. Tạo dữ liệu thiếu

Để đánh giá khả năng khôi phục, các giá trị nhiệt độ được che đi có chủ đích. Dữ liệu được tổ chức thành bốn kịch bản:

| Mã kịch bản | Dạng thiếu dữ liệu | Mô tả |
|---|---|---|
| M1_sparse | Thiếu điểm rời rạc | Che khoảng 10% số điểm, các điểm thiếu không nhất thiết liên tiếp |
| M2_3h | Thiếu đoạn 3 giờ | Các giá trị nhiệt độ bị thiếu liên tiếp trong 3 giờ |
| M3_6h | Thiếu đoạn 6 giờ | Các giá trị nhiệt độ bị thiếu liên tiếp trong 6 giờ |
| M4_12h | Thiếu đoạn 12 giờ | Các giá trị nhiệt độ bị thiếu liên tiếp trong 12 giờ |

Với các kịch bản thiếu theo đoạn, các đoạn thiếu không chồng lấn và có khoảng cách đệm. Vị trí thiếu không được đặt sát biên chuỗi nhằm hạn chế trường hợp không đủ dữ liệu ở hai phía để thực hiện nội suy.

Mỗi kịch bản che khoảng 10% số điểm trong từng tập dữ liệu. Các vị trí bị che được lưu trong `shared_masks.csv`.

### 3.2. Bảo đảm tính công bằng khi so sánh

Để tránh việc một phương pháp được đánh giá trên những vị trí dễ hơn phương pháp khác, mask được tạo một lần cho từng tập dữ liệu và từng kịch bản.

Cả bốn phương pháp khôi phục sử dụng cùng vị trí bị che trong cùng một kịch bản. Giá trị nhiệt độ ban đầu được giữ riêng để làm dữ liệu đối chiếu khi tính sai số, không được cung cấp cho thuật toán trong quá trình khôi phục.

Nhờ đó, sự khác biệt về kết quả phản ánh sự khác biệt giữa các phương pháp thay vì do vị trí thiếu dữ liệu khác nhau.

### 3.3. Các phương pháp khôi phục

Thực nghiệm xem xét bốn phương pháp:

1. **Nội suy Newton:** sử dụng đa thức Newton xây dựng từ các nút dữ liệu đã biết, dựa trên tỷ sai phân chia.
2. **Nội suy Lagrange:** xây dựng đa thức nội suy Lagrange từ các điểm dữ liệu lân cận đã biết.
3. **Natural cubic spline:** sử dụng spline bậc ba tự nhiên để tạo đường cong liên tục đi qua các điểm quan sát.
4. **Polynomial least squares:** sử dụng phương pháp bình phương tối thiểu đa thức cục bộ để ước lượng giá trị tại các vị trí bị thiếu.

Đối với Newton và Lagrange, số nút lân cận được thử nghiệm theo các giá trị k = 4, 6, 8, 10, 12. Các nút được lựa chọn cân bằng ở hai phía đoạn thiếu khi đủ dữ liệu.

Đối với Polynomial least squares, sử dụng 12 nút lân cận và thử các bậc đa thức 1, 2, 3.

Tham số được lựa chọn dựa trên MAE của tập validation. Việc lựa chọn được thực hiện riêng theo từng độ dài đoạn thiếu để tìm cấu hình phù hợp với từng kịch bản.

## 4. Thiết kế thực nghiệm dự báo nhiệt độ

### 4.1. Khoảng dự báo

Thực nghiệm xét ba khoảng dự báo:

| Horizon | Ý nghĩa |
|---|---|
| 1 giờ | Dự báo nhiệt độ sau 1 giờ |
| 6 giờ | Dự báo nhiệt độ sau 6 giờ |
| 24 giờ | Dự báo nhiệt độ sau 24 giờ |

Tại mỗi thời điểm phát hành dự báo t, thuật toán sử dụng các quan sát lịch sử để ước lượng nhiệt độ tại thời điểm t + h.

### 4.2. Phương pháp Newton

Phương pháp Newton sử dụng k nút lịch sử được lấy lùi từ thời điểm dự báo theo khoảng cách stride.

Các tham số được thử nghiệm:

- Số nút lịch sử: k thuộc {2, 3, 4, 5, 6, 7, 8}.
- Khoảng cách giữa các nút: stride thuộc {1, 3, 6, 12, 24} giờ.

Với mỗi cấu hình, đa thức Newton được xây dựng từ các nút lịch sử và tính giá trị tại thời điểm dự báo tương lai.

### 4.3. Phương pháp đối chiếu

Newton được so sánh với hai phương pháp cơ sở:

- **Persistence (giữ nguyên):** lấy nhiệt độ tại thời điểm phát hành dự báo làm giá trị dự báo cho thời điểm tương lai.
- **Same-hour previous day (cùng giờ hôm trước):** lấy nhiệt độ tại thời điểm tương ứng của ngày hôm trước làm giá trị dự báo.

Cả ba phương pháp được đánh giá trên cùng các mẫu dự báo và cùng horizon.

### 4.4. Lựa chọn tham số

Các cấu hình Newton được thử nghiệm trên tập validation. Với mỗi horizon, lựa chọn cặp tham số (k, stride) có MAE thấp nhất.

Sau khi lựa chọn, cấu hình được cố định và sử dụng để đánh giá trên tập test. Không thực hiện tìm kiếm tham số trên test.

## 5. Kiểm soát rò rỉ dữ liệu tương lai

Đây là yêu cầu quan trọng trong thực nghiệm dự báo chuỗi thời gian. Nếu thuật toán sử dụng dữ liệu tại hoặc sau thời điểm cần dự báo để xây dựng đầu vào, kết quả đánh giá sẽ không phản ánh khả năng dự báo thực tế.

Để tránh hiện tượng này, thực nghiệm áp dụng các nguyên tắc sau:

1. Tại thời điểm phát hành dự báo t, chỉ sử dụng những quan sát có thời gian nhỏ hơn hoặc bằng t.
2. Các nút của đa thức Newton đều được lấy từ quá khứ hoặc chính thời điểm t, không lấy từ thời điểm tương lai.
3. Nhiệt độ thực tế tại thời điểm t + h chỉ được sử dụng làm giá trị đối chiếu sau khi đã tạo dự báo.
4. Baseline Persistence chỉ sử dụng nhiệt độ tại thời điểm t.
5. Baseline Same-hour previous day sử dụng nhiệt độ tại thời điểm t + h - 24 giờ. Với các horizon 1, 6 và 24 giờ, thời điểm này đều không vượt quá t.
6. Tham số được lựa chọn trên validation và giữ cố định khi đánh giá trên test.

Trong mã `newton_experiments.py`, hàm `forecast_newton()` xây dựng các nút theo công thức:

`nodes = origin - stride * np.arange(k)[::-1]`

Sau đó kiểm tra điều kiện nút lịch sử không vượt quá thời điểm phát hành dự báo:

`assert nodes.max() <= origin`

Điều kiện này giúp phát hiện trường hợp lựa chọn nút có khả năng gây rò rỉ dữ liệu tương lai.

## 6. Chỉ số đánh giá

Các phương pháp được đánh giá bằng ba chỉ số chính:


### 6.1. Mean Absolute Error (MAE)

MAE đo sai số tuyệt đối trung bình giữa giá trị dự báo hoặc khôi phục và giá trị thực tế.

$$
MAE = \frac{1}{n}\sum_{i=1}^{n}|y_i-\hat{y}_i|
$$

### 6.2. Root Mean Squared Error (RMSE)

RMSE đo căn bậc hai của sai số bình phương trung bình, có xu hướng phản ánh mạnh hơn các sai số lớn.

$$
RMSE = \sqrt{\frac{1}{n}\sum_{i=1}^{n}(y_i-\hat{y}_i)^2}
$$

### 6.3. Maximum Absolute Error (MaxAE)

MaxAE là sai số tuyệt đối lớn nhất trong các điểm được đánh giá.

$$
MaxAE = \max_{1\leq i\leq n}|y_i-\hat{y}_i|
$$


Các chỉ số được tính theo đơn vị °C. Với bài toán dự báo, ngoài MAE và RMSE tổng thể, còn xem xét độ lệch chuẩn MAE theo ngày và MAE của ngày có sai số lớn nhất để đánh giá mức độ ổn định.

## 7. Đối chiếu với mã thực nghiệm

Các thành phần trong thiết kế được đối chiếu với mã `newton_experiments.py` như sau:

| Nội dung | Thành phần trong mã | Vai trò |
|---|---|---|
| Chia tập | `SPLITS` | Xác định train, valid, test |
| Đọc dữ liệu khôi phục | `load_masked()` | Đọc dữ liệu đã che và mask |
| Khôi phục Newton | `reconstruct_newton()` | Ước lượng các điểm bị thiếu |
| Chọn tham số khôi phục | `tune_reconstruction()` | Thử tham số trên validation |
| Đánh giá khôi phục | `eval_reconstruction()` | Đánh giá trên validation và test |
| Dự báo Newton | `forecast_newton()` | Dự báo từ các nút lịch sử |
| Baseline | `baseline_predictions()` | 

## 7. Kết luận về thiết kế thực nghiệm

Thiết kế thực nghiệm sử dụng cách chia dữ liệu theo thời gian, lựa chọn tham số trên validation và đánh giá cuối cùng trên test. Đối với khôi phục, các phương pháp được so sánh trên cùng vị trí thiếu dữ liệu. Đối với dự báo, thuật toán chỉ được phép sử dụng thông tin có sẵn tại thời điểm phát hành dự báo.

Các nguyên tắc này giúp hạn chế rò rỉ dữ liệu, bảo đảm tính công bằng giữa các phương pháp và tăng độ tin cậy của kết quả đánh giá.