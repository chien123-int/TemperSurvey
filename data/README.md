# Dữ liệu nhiệt độ Hà Nội

Nguồn dự kiến là dữ liệu tái phân tích ERA5 qua [Open-Meteo Historical Weather API](https://open-meteo.com/en/docs/historical-weather-api). Tọa độ truy vấn dự kiến là `21.00975, 105.80194`. Ghi lại tọa độ yêu cầu, tọa độ ô lưới API trả về, múi giờ, khoảng ngày và URL truy vấn khi bàn giao.

## Cột cần giữ

- `time` là mốc giờ theo giờ Việt Nam (UTC+7).
- `temperature_2m` là nhiệt độ không khí ở độ cao 2 m, đơn vị °C.
- `rain` là lượng mưa, đơn vị mm.
- `cloud_cover` là độ che phủ mây, đơn vị %.
- `relative_humidity_2m` là độ ẩm tương đối, đơn vị %.

Giữ bản tải gốc dưới tên `hanoi_era5_raw.csv`. Bàn giao bản chuẩn hóa dưới tên `hanoi_hourly.csv`, có một dòng mỗi giờ và thêm cột `split`. Lưu riêng ghi chú giờ thiếu, giờ trùng và cách xử lý. Giữ giá trị gốc để đối chiếu khi tạo các tình huống bị thiếu giả lập.

## Phân chia theo thời gian

- `development`: 03/04–21/06/2026, 80 ngày.
- `validation`: 22/06–11/07/2026, 20 ngày.
- `test`: 12/07–31/07/2026, 20 ngày.

Dùng tập xác thực để chọn tham số. Giữ tập kiểm tra cho lần đánh giá cuối.
