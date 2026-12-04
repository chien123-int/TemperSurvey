# Báo cáo Tuần 2 – TV3: Đào Minh Tuấn

- **Đề tài:** Khôi phục và dự báo nhiệt độ theo giờ tại Hà Nội
- **Nhiệm vụ Tuần 2:** Rà soát ba cột lượng mưa, độ che phủ mây và độ ẩm tương đối; ghi đơn vị, đếm số giờ có mưa và kiểm tra cột ít biến động
- **Sản phẩm bàn giao:** Mô tả ba biến và thống kê nhanh
- **Dữ liệu đầu vào:** ghép ba file `data/reconstruction/{train,valid,test}/clean.csv` trong repo
  - Phạm vi: từ `03/04/2026 00:00` đến `31/07/2026 23:00` (múi giờ `Asia/Bangkok`, GMT+7)
  - Đủ **2.880 mốc giờ** (120 ngày × 24 giờ), không trùng giờ, không thiếu giờ, đúng thứ tự thời gian
  - Không có ô trống ở cả ba cột được rà soát

## 1. Đơn vị đo của ba biến

| Cột trong CSV | Tên biến | Đơn vị | Ghi chú |
| :--- | :--- | :---: | :--- |
| `Rain (mm)` | Lượng mưa | mm (milimét) | Giá trị theo giờ, độ phân giải 0,1 mm |
| `Cloud_cover (%)` | Độ che phủ mây | % | Thang 0–100 |
| `Relative_humidity_2m (%)` | Độ ẩm tương đối ở độ cao 2 m | % | Thang 0–100 |

Cả ba cột đều nằm trong khoảng hợp lệ: không có lượng mưa âm, và độ che phủ mây cùng độ ẩm đều không vượt 100%.

## 2. Bảng thống kê nhanh (N = 2.880 giờ)

| Biến (đơn vị) | Min | Q25 | Trung vị | Trung bình | Q75 | Max | Độ lệch chuẩn |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| Lượng mưa (`Rain`, mm) | 0,00 | 0,00 | 0,00 | 0,27 | 0,10 | 11,40 | 0,91 |
| Độ che phủ mây (`Cloud_cover`, %) | 0 | 48,0 | 95,0 | 73,71 | 100,0 | 100 | 34,81 |
| Độ ẩm tương đối (`Relative_humidity_2m`, %) | 43 | 70,0 | 80,0 | 78,52 | 89,0 | 100 | 12,26 |

*Ghi chú: độ lệch chuẩn tính theo mẫu (n − 1).*

## 3. Số giờ có mưa

| Chỉ tiêu | Kết quả |
| :--- | :--- |
| Số giờ có mưa (`Rain > 0 mm`) | **868 / 2.880 giờ** (**30,14%**) |
| Số giờ không mưa (`Rain = 0 mm`) | **2.012 giờ** (**69,86%**) |
| Tổng lượng mưa toàn kỳ | **780,60 mm** |
| Lượng mưa theo giờ lớn nhất | **11,40 mm**, lúc `01:00` ngày `28/07/2026` |

## 4. Kiểm tra cột ít biến động

| Biến | Số mức giá trị khác nhau | Giá trị xuất hiện nhiều nhất | Số giờ liên tiếp dài nhất giữ nguyên một giá trị |
| :--- | :---: | :--- | :---: |
| `Rain` | 67 | `0,00 mm` (2.012 giờ, 69,86%) | 258 giờ |
| `Cloud_cover` | 101 | `100%` (917 giờ, 31,84%) | 43 giờ |
| `Relative_humidity_2m` | 58 | `92%` (117 giờ, 4,06%) | 7 giờ |

**Nhận xét:**

- Không có cột nào bị đứng giá hoặc là hằng số.
- `Rain` là cột ít biến động nhất theo nghĩa phần lớn thời gian bằng 0 (trung vị `0,00 mm`), đồng thời lệch phải mạnh: trung bình `0,27 mm` nhưng cực đại `11,40 mm`.
- `Cloud_cover` biến động rộng nhất (độ lệch chuẩn `34,81%`, trung vị `95,0%`), tập trung ở mức mây dày.
- `Relative_humidity_2m` biến động vừa phải (độ lệch chuẩn `12,26%`), thường ở mức cao quanh `80%`; chỉ có 3 giờ đạt `100%`.

## 5. Kết luận Tuần 2

Ba cột `Rain`, `Cloud_cover` và `Relative_humidity_2m` đầy đủ, đúng đơn vị và nằm trong khoảng hợp lệ. Không phát hiện cột nào bị đứng giá. Dữ liệu sẵn sàng bàn giao cho các bước tiếp theo.
