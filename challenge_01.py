# Challenge 01 - Tổng các số nguyên dương chia hết cho 3, song song bằng tiến trình.
#
# 1. CHIA:  cha chia file thành P đoạn byte, mốc chia luôn nằm ở khoảng trắng.
# 2. GỬI:   cha gửi cho mỗi con vị trí đoạn của nó, không gửi dữ liệu.
# 3. TÍNH:  cha và các con cùng lúc đọc đoạn của mình và tính tổng riêng.
# 4. GỘP:   cha cộng P tổng riêng.
#
# Các tiến trình con được tạo một lần khi nạp file rồi dùng lại cho mọi lần gọi MAIN.

P = min(16, multiprocessing.cpu_count())  # số tiến trình, tính cả cha
DUOI_KHONG = re.compile(rb'\.0*(?!\S)')   # phần đuôi ".", ".0", ".00"... ở cuối một số

NHOM = []     # đầu ống nối tới P - 1 tiến trình con
CHU_NHOM = 0  # pid của tiến trình đã tạo nhóm


# ---------------------------------------------------------------- tính một đoạn

def tinh_tong(doan):
    """Tổng các số nguyên dương chia hết cho 3 trong một đoạn byte."""
    if b'e' in doan or b'E' in doan or b'+' in doan:
        return tinh_tong_tung_so(doan)
    # Bỏ đuôi ".0" để 12.0 thành 12: replace xử lý nhanh dạng hay gặp, DUOI_KHONG xử lý
    # các dạng còn lại. Sau đó isdigit chỉ giữ chuỗi toàn chữ số, nên số âm (có dấu "-")
    # và số lẻ (còn dấu ".") đều bị loại.
    doan = doan.replace(b'\n', b' ').replace(b'.0 ', b' ')
    cac_so = DUOI_KHONG.sub(b'', doan).split()
    return sum(x for x in map(int, filter(bytes.isdigit, cac_so)) if x % 3 == 0)


def tinh_tong_tung_so(doan):
    """Như trên nhưng xét từng số theo đúng định nghĩa, cho dạng hiếm như 3e2 hay +9."""
    tong = 0
    for chuoi in doan.split():
        x = decimal.Decimal(chuoi.decode())
        if x == int(x) and x > 0 and int(x) % 3 == 0:
            tong += int(x)
    return tong


def xu_ly_doan(duong_dan, dau, cuoi):
    """Việc của một tiến trình: tự đọc các byte [dau, cuoi) rồi tính tổng riêng."""
    with open(duong_dan, 'rb') as f:
        f.seek(dau)
        return tinh_tong(f.read(cuoi - dau))


# ---------------------------------------------------------------- chia dữ liệu

def chia_doan(duong_dan):
    """Trả về P + 1 mốc; đoạn i là các byte [moc[i], moc[i + 1])."""
    with open(duong_dan, 'rb') as f:
        dau = len(f.readline())  # bỏ dòng đầu chứa N
        cuoi = f.seek(0, 2)
        moc = [dau]
        for i in range(1, P):
            vi_tri = max(moc[-1], dau + (cuoi - dau) * i // P)
            f.seek(vi_tri)
            while f.read(1) > b' ':  # đang ở giữa một số thì đi tiếp tới hết số đó
                vi_tri += 1
            moc.append(vi_tri)
    return moc + [cuoi]


# ---------------------------------------------------------------- nhóm tiến trình

def tien_trinh_con(ong_cha, ong_con):
    """Vòng lặp của con: nhận một đoạn, tính, trả tổng riêng. Cha thoát thì con thoát."""
    ong_cha.close()
    try:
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


def MAIN(input_file_path):
    if CHU_NHOM != multiprocessing.current_process().pid:
        tao_nhom()  # tiến trình này chưa có nhóm riêng

    moc = chia_doan(input_file_path)                                 # 1. chia
    for i, ong in enumerate(NHOM):
        ong.send((input_file_path, moc[i], moc[i + 1]))              # 2. gửi
    tong = xu_ly_doan(input_file_path, moc[P - 1], moc[P])           # 3. cha tính đoạn cuối
    return tong + sum(ong.recv() for ong in NHOM)                    # 4. gộp


tao_nhom()
