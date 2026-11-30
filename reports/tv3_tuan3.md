# Báo cáo Tuần 3 – TV3: Đào Minh Tuấn

- **Đề tài:** Khôi phục và dự báo nhiệt độ theo giờ tại Hà Nội
- **Nhiệm vụ Tuần 3:** Cài đặt nội suy spline bậc ba tự nhiên (Chương 5)
- **Sản phẩm bàn giao:** `src/methods/spline.py` (hàm `tinh_he_so_spline`, `noi_suy_spline`) và báo cáo này
- **File cần mở:** `src/methods/spline.py`. Chạy bằng `python src/methods/spline.py` từ thư mục gốc repo (cần `numpy`, `pandas`; hàm chính chỉ dùng `numpy`, không dùng `scipy`)
- **Dữ liệu chạy thử:** đọc trực tiếp trong `data/`, chỉ dùng tập `valid` (22/06–11/07/2026, 480 giờ), không dùng tập `test`:
  - `data/reconstruction/valid/M2_3h.csv` (đầu vào đã che, cột `mask`) và `clean.csv` (chỉ để chấm điểm)
  - `data/forecasting/valid/forecast_samples.csv` (mốc phát và mục tiêu dự báo)

## 1. Công thức spline bậc ba tự nhiên

Với các nút $x_0 < x_1 < \dots < x_n$, trên mỗi đoạn $[x_k, x_{k+1}]$:

$$g_k(x) = a_k + b_k(x - x_k) + c_k(x - x_k)^2 + d_k(x - x_k)^3$$

- **Bước 1:** $h_k = x_{k+1} - x_k$, $a_k = y_k$.
- **Bước 2:** giải hệ ba đường chéo cỡ $(n+1)\times(n+1)$ tìm $c_0, \dots, c_n$ (bằng `np.linalg.solve`):
  - $c_0 = 0$, $c_n = 0$
  - $h_{k-1}c_{k-1} + 2(h_{k-1}+h_k)c_k + h_k c_{k+1} = 3\dfrac{y_{k+1}-y_k}{h_k} - 3\dfrac{y_k-y_{k-1}}{h_{k-1}}$, với $k = 1, \dots, n-1$
- **Bước 3:** $b_k = \dfrac{y_{k+1}-y_k}{h_k} - \dfrac{h_k(2c_k + c_{k+1})}{3}$, $d_k = \dfrac{c_{k+1}-c_k}{3h_k}$.

## 2. Cách gọi hàm (cho TV5)

```python
import sys
sys.path.append("src/methods")
from spline import noi_suy_spline

kq = noi_suy_spline(x, y, x_can_tinh)
```

| Tham số | Kiểu | Ý nghĩa |
| :--- | :--- | :--- |
| `x` | list hoặc mảng numpy | mốc giờ đã biết (số, tăng dần, ít nhất 3 nút) |
| `y` | list hoặc mảng numpy | nhiệt độ (°C) tại các mốc đã biết, cùng độ dài `x` |
| `x_can_tinh` | số hoặc list/mảng | mốc cần ước lượng |
| **Trả về** | số thực nếu `x_can_tinh` là 1 số, ngược lại mảng numpy | nhiệt độ ước lượng (°C) |

- Cùng quy ước thứ tự tham số `(x_nodes, y_nodes, x)` với hàm `lagrange_interpolate` của TV1.
- Nên đổi thời gian thành số giờ (ví dụ `0, 1, 2, ...`) trước khi gọi.
- Chỉ đưa các giờ **đã biết** vào `x`, `y` (bỏ giờ bị che `mask=True` hoặc giờ cần dự báo).
- Cần các hệ số: `a, b, c, d = tinh_he_so_spline(x, y)` (mỗi mảng có $n$ phần tử, ứng với $n$ đoạn).

## 3. Điều kiện biên và ngoại suy

- **Biên tự nhiên:** $c_0 = c_n = 0$, tức đạo hàm bậc hai bằng 0 ở hai đầu mút; thêm 2 phương trình để hệ đủ $n+1$ ẩn và có nghiệm duy nhất.
- **Ngoại suy (dự báo):** nếu $x > x_n$ thì kéo dài đa thức đoạn cuối $g_{n-1}(x)$; nếu $x < x_0$ thì dùng đa thức đoạn đầu $g_0(x)$. Càng xa nút cuối thì sai số càng lớn nên chỉ nên dự báo gần.

## 4. Kết quả chạy thử (`python src/methods/spline.py`)

**Kiểm tra khớp nút** với (0, 1), (2, 1), (5, 4):

| Nút x | 0 | 2 | 5 |
| :--- | :---: | :---: | :---: |
| Giá trị spline | 1,0 | 1,0 | 4,0 |
| Sai số lớn nhất | 0,0 | | |

**Ca 1 – Khôi phục** đoạn che 3 giờ ngày `23/06/2026` (tập `valid`, `M2_3h.csv`), dùng tối đa 12 giờ đã biết (`mask=False`) mỗi phía:

| Giờ | Thật (°C) | Khôi phục (°C) | Sai số tuyệt đối (°C) |
| :--- | :---: | :---: | :---: |
| 02:00 | 29,9 | 29,643 | 0,257 |
| 03:00 | 29,8 | 29,607 | 0,193 |
| 04:00 | 29,4 | 29,643 | 0,243 |

MAE = **0,2309 °C**, RMSE = **0,2325 °C**.

**Ca 2 – Dự báo trước 1 giờ** (mốc phát `05/07/2026 12:00`, mục tiêu `13:00`, chỉ dùng 24 giờ đến hết mốc phát):

| Thật (°C) | Dự báo (°C) | Sai số tuyệt đối (°C) |
| :---: | :---: | :---: |
| 31,8 | 33,5 | 1,7 |

Nhận xét: khôi phục đoạn kẹp giữa hai phía cho sai số nhỏ, còn dự báo bằng ngoại suy đa thức bậc ba kém ổn định hơn nhiều (1 mẫu, chưa đủ để kết luận; sẽ đánh giá đầy đủ trên toàn tập khi chạy thực nghiệm).
