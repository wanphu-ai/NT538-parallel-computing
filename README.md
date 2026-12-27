# NT538.R11 - Giải thuật xử lý song song và phân bố

Mã nguồn 6 challenge thực hành của **Nhóm 8**, viết bằng **Python 3.8**.

| File | Bài toán |
|---|---|
| [challenge_01.py](challenge_01.py) | Tính tổng mảng số nguyên |
| [challenge_02.py](challenge_02.py) | Số Fibonacci |
| [challenge_03.py](challenge_03.py) | Nhân hai ma trận |
| [challenge_04.py](challenge_04.py) | Sắp xếp mảng một chiều |
| [challenge_05.py](challenge_05.py) | Tìm kiếm trong mảng số nguyên lớn |
| [challenge_06.py](challenge_06.py) | Phân tích không gian nhúng (cặp điểm gần nhất) |

## Ghi chú

- Mỗi file có hàm `MAIN(input_file_path)` nhận đường dẫn file dữ liệu và trả về kết quả.
- Hệ thống chấm nạp sẵn các thư viện được phép dùng (`multiprocessing`, `threading`, ...), nên trong file
  không có lệnh `import`. Muốn chạy riêng thì phải đưa các thư viện này vào trước khi nạp file.
- Code tạo tiến trình bằng `fork`, nên cần chạy trên Linux hoặc WSL, không chạy trực tiếp trên Windows.
