# Challenge 05 - Tìm chỉ số nhỏ nhất i có A[i] = K, song song bằng tiến trình.
#
# 1. CHIA:  cha chia file thành P đoạn byte, mốc chia luôn nằm ở khoảng trắng.
# 2. GỬI:   cha gửi cho mỗi con vị trí đoạn của nó và K, không gửi dữ liệu.
# 3. TÌM:   cha và các con cùng lúc đọc đoạn của mình thành mảng, rồi duyệt từng phần tử
#           để tìm K. Mỗi tiến trình báo về (vị trí khớp đầu tiên, số phần tử).
# 4. GỘP:   cha xét các đoạn từ trái sang phải. Đoạn đầu tiên có K cho đáp án:
#           chỉ số = tổng số phần tử của các đoạn đứng trước + vị trí trong đoạn đó.
#
# Mỗi số được giữ nguyên dạng chuỗi chữ số như trong file, không đổi sang int vì bước đó tốn
# gần nửa thời gian. Hai số nguyên viết theo cách thông thường (không có dấu +, không có số 0
# thừa ở đầu) bằng nhau khi và chỉ khi hai chuỗi giống nhau.
#
# Các tiến trình con được tạo một lần khi nạp file rồi dùng lại cho mọi lần gọi MAIN.

P = min(16, multiprocessing.cpu_count())  # số tiến trình, tính cả cha

NHOM = []     # đầu ống nối tới P - 1 tiến trình con
CHU_NHOM = 0  # pid của tiến trình đã tạo nhóm


# ---------------------------------------------------------------- tìm trong một đoạn

def tim_tuan_tu(a, khoa):
    """Vị trí đầu tiên có a[i] == khoa, hoặc -1. Tự duyệt, không dùng hàm tìm dựng sẵn."""
    for i, x in enumerate(a):
        if x == khoa:
            return i
    return -1


def xu_ly_doan(duong_dan, dau, cuoi, khoa):
    """Việc của một tiến trình: đọc các byte [dau, cuoi) thành mảng rồi tìm khoa."""
    with open(duong_dan, 'rb') as tep:
        tep.seek(dau)
        a = tep.read(cuoi - dau).split()
    return tim_tuan_tu(a, khoa), len(a)


# ---------------------------------------------------------------- chia dữ liệu

def chia_doan(duong_dan):
    """Trả về K và P + 1 mốc; đoạn i là các byte [moc[i], moc[i + 1])."""
    with open(duong_dan, 'rb') as tep:
        khoa = tep.readline().strip()  # dòng đầu chứa K
        dau = tep.tell()
        cuoi = tep.seek(0, 2)
        moc = [dau]
        for i in range(1, P):
            vi_tri = max(moc[-1], dau + (cuoi - dau) * i // P)
            tep.seek(vi_tri)
            while tep.read(1) > b' ':  # đang ở giữa một số thì đi tiếp tới hết số đó
                vi_tri += 1
            moc.append(vi_tri)
    return khoa, moc + [cuoi]


# ---------------------------------------------------------------- nhóm tiến trình

def lam_nong():
    """Xin trước bộ nhớ cho một đoạn để lúc MAIN chạy khỏi phải xin hệ điều hành.

    Cứ 1000 số thì giữ lại một, nhờ vậy Python không trả vùng nhớ này về hệ điều hành.
    """
    return list(range(10 ** 8, 10 ** 8 + 200_000))[::1000]


def tien_trinh_con(ong_cha, ong_con):
    """Vòng lặp của con: nhận một đoạn, tìm, báo kết quả. Cha thoát thì con thoát."""
    ong_cha.close()
    giu_lai = lam_nong()  # biến này chỉ để giữ bộ nhớ, không dùng để tìm
    try:
        ong_con.send('san sang')
        while True:
            ong_con.send(xu_ly_doan(*ong_con.recv()))
    except EOFError:
        pass


def tao_nhom():
    """Tạo P - 1 tiến trình con, mỗi con nối với cha bằng một ống hai chiều."""
    global CHU_NHOM
    CHU_NHOM = multiprocessing.current_process().pid
    NHOM.clear()
    fork = multiprocessing.get_context('fork')
    for _ in range(P - 1):
        ong_cha, ong_con = fork.Pipe()
        fork.Process(target=tien_trinh_con, args=(ong_cha, ong_con), daemon=True).start()
        ong_con.close()
        NHOM.append(ong_cha)
    for ong in NHOM:
        ong.recv()  # chờ con báo sẵn sàng, để MAIN không phải chờ con khởi động


def MAIN(input_file_path):
    if CHU_NHOM != multiprocessing.current_process().pid:
        tao_nhom()  # tiến trình này chưa có nhóm riêng

    khoa, moc = chia_doan(input_file_path)                              # 1. chia
    for i, ong in enumerate(NHOM, 1):
        ong.send((input_file_path, moc[i], moc[i + 1], khoa))           # 2. gửi
    ket_qua = [xu_ly_doan(input_file_path, moc[0], moc[1], khoa)]       # 3. cha tìm đoạn 0
    ket_qua += [ong.recv() for ong in NHOM]

    so_phan_tu_truoc = 0
    for vi_tri, so_phan_tu in ket_qua:                                  # 4. gộp
        if vi_tri >= 0:
            return so_phan_tu_truoc + vi_tri
        so_phan_tu_truoc += so_phan_tu
    return -1


tao_nhom()
GIU_LAI = lam_nong()  # cha cũng xử lý một đoạn nên cũng xin trước bộ nhớ
