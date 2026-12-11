# Thông báo đăng ký môn học với RabbitMQ

Bài thực hành mẫu Publisher–Subscriber với 4 chương trình Python dùng `pika` và RabbitMQ, kèm `thong_ke.py` cho câu 4.

## Cấu trúc thư mục

| File | Vai trò |
| :--- | :--- |
| `docker-compose.yml` | Chạy RabbitMQ (`rabbitmq:4-management`, cổng AMQP `5672`, Web UI `15672`) |
| `common.py` | Kết nối broker, khai báo `fanout` exchange `dang_ky_mon`, vòng lặp subscriber dùng `manual ack` |
| `dang_ky.py` | Publisher gửi thông báo đăng ký mới (`ma_sv`, `ma_mon`, `so_tin_chi`, `ma_thong_bao`) và gửi lại thông báo cũ |
| `gui_email.py` | Subscriber đọc `email_queue` và in xác nhận gửi email |
| `hoc_phi.py` | Subscriber đọc `hoc_phi_queue`, tính tiền (`500,000 VND/tín chỉ`), chống cộng trùng theo `ma_thong_bao` |
| `thoi_khoa_bieu.py` | Subscriber đọc `tkb_queue`, cập nhật và in danh sách môn học của từng sinh viên |
| `thong_ke.py` | Subscriber đọc `thong_ke_queue`, đếm sĩ số từng môn |

Mỗi thông báo là một JSON gồm 4 trường:

```json
{
  "ma_thong_bao": "7e03971e",
  "ma_sv": "22020001",
  "ma_mon": "INT3105",
  "so_tin_chi": 3
}
```

## Cách chạy

```bash
docker compose up -d
# Web UI: http://localhost:15672 (user: guest / pass: guest)
pip install -r requirements.txt
```

Chạy 3 subscriber ở 3 terminal riêng, sau đó chạy publisher `dang_ky.py` (menu tương tác hoặc truyền tham số `--sv`, `--mon`, `--tc`, `--resend-last`):

```bash
python gui_email.py
python hoc_phi.py
python thoi_khoa_bieu.py
python dang_ky.py
```

## Trả lời 5 câu hỏi và minh chứng

### Câu 1. Đăng ký 1 môn: Email, Học phí, Thời khóa biểu có đều nhận được thông báo không?

**Trả lời:** Có, cả Email, Học phí và Thời khóa biểu đều nhận được thông báo. Theo mẫu Publisher–Subscriber trên RabbitMQ, publisher (`dang_ky.py`) chỉ gửi sự kiện một lần vào exchange kiểu `fanout` (`dang_ky_mon`), còn mỗi subscriber tạo một queue riêng (`email_queue`, `hoc_phi_queue`, `tkb_queue`) rồi gắn (binding) vào exchange đó nên broker sao chép thông báo sang cả 3 queue.

**Kiểm chứng:**

```bash
python dang_ky.py --sv 22020001 --mon INT3105 --tc 3
```

```text
[Đăng ký] Đã gửi thông báo: ma_tb=7e03971e | SV=22020001 | Môn=INT3105 | TC=3
Đã gửi email cho SV 22020001 xác nhận đăng ký môn INT3105 (3 tín chỉ) [ma_tb=7e03971e]
[Học phí] SV 22020001 + 3 TC (INT3105) = 1,500,000 VND | Tổng tiền SV 22020001: 1,500,000 VND [ma_tb=7e03971e]
[Thời khóa biểu] Đã thêm môn INT3105 cho SV 22020001 | Danh sách môn: ['INT3105'] [ma_tb=7e03971e]
```

### Câu 2. Nếu cả 3 chương trình cùng đọc một hàng đợi thì chuyện gì xảy ra? Vì sao?

**Trả lời:** Mỗi thông báo chỉ đến đúng 1 trong 3 chương trình theo cơ chế chia vòng (round-robin), hai chương trình còn lại bị mất thông báo đó. Lý do là trong RabbitMQ một hàng đợi chỉ giao mỗi message cho một subscriber rồi xóa khỏi queue sau khi ack, không chép ra nhiều bản như khi mỗi subscriber dùng một queue riêng gắn vào exchange `fanout`.

**Kiểm chứng:** Cho cả 3 chạy chung `--queue chung_queue` rồi gửi 3 môn:

```bash
python gui_email.py --queue chung_queue
python hoc_phi.py --queue chung_queue
python thoi_khoa_bieu.py --queue chung_queue

python dang_ky.py --sv 22020001 --mon INT3105 --tc 3
python dang_ky.py --sv 22020001 --mon INT3306 --tc 3
python dang_ky.py --sv 22020001 --mon INT2204 --tc 4
```

```text
[Đăng ký] Đã gửi thông báo: ma_tb=512190a6 | SV=22020001 | Môn=INT3105 | TC=3
[Đăng ký] Đã gửi thông báo: ma_tb=be6d62bd | SV=22020001 | Môn=INT3306 | TC=3
[Đăng ký] Đã gửi thông báo: ma_tb=c23920fe | SV=22020001 | Môn=INT2204 | TC=4

--- Email ---
Đã gửi email cho SV 22020001 xác nhận đăng ký môn INT3306 (3 tín chỉ) [ma_tb=be6d62bd]

--- Học phí ---
[Học phí] SV 22020001 + 3 TC (INT3105) = 1,500,000 VND | Tổng tiền SV 22020001: 1,500,000 VND [ma_tb=512190a6]

--- Thời khóa biểu ---
[Thời khóa biểu] Đã thêm môn INT2204 cho SV 22020001 | Danh sách môn: ['INT2204'] [ma_tb=c23920fe]
```

### Câu 3. Tắt Học phí, đăng ký 5 môn rồi bật lại: Học phí có nhận đủ 5 không? Nếu mất thì sửa thế nào?

**Trả lời:** Có nhận đủ 5 nếu `hoc_phi_queue` đã được khai báo và gắn (bind) sẵn vào exchange `dang_ky_mon` trước lúc tắt với `durable=True` (`auto_delete=False`), message gửi ở chế độ `persistent` (`delivery_mode=2`) và subscriber dùng ack thủ công (`auto_ack=False`). Ngược lại, tin nhắn sẽ bị mất nếu queue chưa bind vào exchange lúc gửi hoặc dùng queue tạm (`auto_delete=True`, tắt chương trình là queue biến mất nên exchange không còn nơi chép message vào), nếu RabbitMQ khởi động lại khi chưa bật `durable` và `persistent`, hoặc nếu bật `auto_ack=True` rồi subscriber sập giữa lúc xử lý. Cách sửa là giữ đủ 3 thiết lập: `queue durable`, `message persistent` và `manual ack`.

**Kiểm chứng:**

- Chạy `python hoc_phi.py --ephemeral`, tắt đi, gửi 5 môn rồi bật lại: nhận **0/5** tin nhắn vì hàng đợi tạm bị xóa khi ngắt kết nối.
- Chạy `python hoc_phi.py` một lần để tạo `hoc_phi_queue`, tắt đi, gửi 5 môn `INT1001`..`INT1005` (mỗi môn 2 TC), rồi bật lại: nhận đủ **5/5** tin nhắn:

```text
[Học phí] Đang lắng nghe queue 'hoc_phi_queue' (durable=True, dedup=True, đơn giá=500,000 VND)...
[Học phí] SV 22020002 + 2 TC (INT1001) = 1,000,000 VND | Tổng tiền SV 22020002: 1,000,000 VND [ma_tb=218329c4]
[Học phí] SV 22020002 + 2 TC (INT1002) = 1,000,000 VND | Tổng tiền SV 22020002: 2,000,000 VND [ma_tb=e93efcd9]
[Học phí] SV 22020002 + 2 TC (INT1003) = 1,000,000 VND | Tổng tiền SV 22020002: 3,000,000 VND [ma_tb=e3ec8478]
[Học phí] SV 22020002 + 2 TC (INT1004) = 1,000,000 VND | Tổng tiền SV 22020002: 4,000,000 VND [ma_tb=85c9a85d]
[Học phí] SV 22020002 + 2 TC (INT1005) = 1,000,000 VND | Tổng tiền SV 22020002: 5,000,000 VND [ma_tb=f795cb00]
```

### Câu 4. Muốn thêm chương trình Thống kê sĩ số từng môn, có phải sửa chương trình Đăng ký không?

**Trả lời:** Không phải sửa publisher (`dang_ky.py`). Trong mẫu Publisher–Subscriber, bên gửi không biết và không phụ thuộc vào danh sách bên nhận; để thêm `Thống kê sĩ số từng môn`, chỉ cần viết thêm subscriber mới (`thong_ke.py`) tạo queue riêng (`thong_ke_queue`) rồi bind vào exchange `dang_ky_mon` là tự nhận được mọi sự kiện đăng ký mới.

**Kiểm chứng:** Chạy thêm `python thong_ke.py` (không sửa `dang_ky.py`) rồi đăng ký 2 sinh viên vào `INT3105`:

```bash
python dang_ky.py --sv 22020010 --mon INT3105 --tc 3
python dang_ky.py --sv 22020011 --mon INT3105 --tc 3
```

```text
[Thống kê] Đang lắng nghe queue 'thong_ke_queue'...
[Thống kê] Môn INT3105: sĩ số = 1 (22020010) [ma_tb=34df343c]
[Thống kê] Môn INT3105: sĩ số = 2 (22020010, 22020011) [ma_tb=14b04815]
```

### Câu 5. Một thông báo bị gửi 2 lần: học phí có bị cộng 2 lần không? Sửa thế nào?

**Trả lời:** Nếu `hoc_phi.py` không xử lý chống trùng thì học phí sẽ bị cộng 2 lần vì hệ thống Pub/Sub giao theo cơ chế "ít nhất một lần" (at-least-once). Cách sửa là thiết kế subscriber idempotent (xử lý trùng vẫn ra một kết quả) bằng mã riêng `ma_thong_bao`: `hoc_phi.py` lưu tập các `ma_thong_bao` đã xử lý (trong demo lưu bằng `set` trong RAM, thực tế lưu ở CSDL hoặc Redis để giữ khi khởi động lại), nếu gặp lại mã cũ thì bỏ qua bước cộng tiền và vẫn gửi `basic_ack` để dọn message khỏi queue.

**Kiểm chứng:**

Chưa chống trùng (`python hoc_phi.py --no-dedup`, gửi 1 môn rồi `python dang_ky.py --resend-last`):

```text
[Học phí] SV 22020020 + 3 TC (INT3105) = 1,500,000 VND | Tổng tiền SV 22020020: 1,500,000 VND [ma_tb=84021e4d]
[Học phí] SV 22020020 + 3 TC (INT3105) = 1,500,000 VND | Tổng tiền SV 22020020: 3,000,000 VND [ma_tb=84021e4d]
```

Bật chống trùng (mặc định `python hoc_phi.py`, gửi 1 môn rồi `python dang_ky.py --resend-last`):

```text
[Học phí] SV 22020021 + 3 TC (INT3105) = 1,500,000 VND | Tổng tiền SV 22020021: 1,500,000 VND [ma_tb=3d5f8952]
[Học phí] Bỏ qua thông báo trùng ma_tb=3d5f8952 | Tổng tiền SV 22020021: 1,500,000 VND
```
