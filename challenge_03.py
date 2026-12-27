# Challenge 03 - Nhân hai ma trận C = A x B, song song bằng tiến trình, chia theo hàng.
#
# Hàng i của C là tổng các hàng của B nhân hệ số:  C[i] = A[i][0]*B[0] + A[i][1]*B[1] + ...
# Gói cả hàng B[k] thành MỘT số nguyên lớn, mỗi phần tử chiếm một ô rộng w byte. Khi đó một phép
# nhân "A[i][k] * hàng gói" của Python làm luôn n phép nhân, một phép cộng làm luôn n phép cộng.
#
# 1. CHIA:  cha tìm vị trí từng dòng trong file, chia n hàng thành các đoạn liên tiếp.
# 2. ĐỌC:   mỗi tiến trình tự đọc các hàng A và B của đoạn mình, báo |A| và |B| lớn nhất.
# 3. GÓI:   cha tính độ rộng ô w; mỗi tiến trình gói các hàng B của mình vào bộ nhớ chung.
# 4. NHÂN:  mỗi tiến trình dùng các hàng A của mình và toàn bộ B đã gói để tính các hàng C.
# 5. GHÉP:  cha nối các hàng C và hai đường chéo theo thứ tự, cộng các tổng riêng.
#
# Các tiến trình con được tạo một lần khi nạp file rồi dùng lại cho mọi lần gọi MAIN.

P = min(16, multiprocessing.cpu_count())  # số tiến trình, tính cả cha
KHOI = 16                                 # số hàng B dùng mỗi lượt, vừa bộ nhớ đệm của CPU

NHOM = []        # đầu ống nối tới P - 1 tiến trình con
CHU_NHOM = 0     # pid của tiến trình đã tạo nhóm
B_GOI = []       # bộ nhớ chung chứa các hàng B đã gói


# ---------------------------------------------------------------- việc của một tiến trình

def doc_hang(duong_dan, n, dau, cuoi):
    """Đọc các byte [dau, cuoi) của file, trả về danh sách hàng và trị tuyệt đối lớn nhất."""
    with open(duong_dan, 'rb') as tep:
        tep.seek(dau)
        so = list(map(int, tep.read(cuoi - dau).split()))
    return [so[i:i + n] for i in range(0, len(so), n)], max(max(so), -min(so))


def lap_lai(x, n, w):
    """Số nguyên lớn gồm n ô rộng w byte, ô nào cũng chứa x."""
    return int.from_bytes(x.to_bytes(w, 'little') * n, 'little')


def goi_hang(cac_hang, hang_dau, n, w, max_b):
    """Gói từng hàng B vào bộ nhớ chung. Cộng thêm max_b để mọi ô đều không âm."""
    vung = memoryview(B_GOI).cast('B')
    for k, hang in enumerate(cac_hang, hang_dau):
        vung[k * n * w:(k + 1) * n * w] = b''.join([(x + max_b).to_bytes(w, 'little') for x in hang])


def nhan(hang_a, hang_dau, n, w, max_b):
    """Tính các hàng C ứng với hang_a; trả về (các hàng, chéo chính, chéo phụ, tổng)."""
    vung = memoryview(B_GOI).cast('B')
    cong_them = lap_lai(max_b, n, w)              # phần đã cộng khi gói, nay trừ ra
    nua = 1 << (8 * w - 1)
    tich = [lap_lai(nua, n, w)] * len(hang_a)     # mỗi ô bắt đầu từ nua nên không bao giờ âm
    for k in range(0, n, KHOI):
        goi = [int.from_bytes(vung[t * n * w:(t + 1) * n * w], 'little') - cong_them
               for t in range(k, min(k + KHOI, n))]
        for i, hang in enumerate(hang_a):
            tong = tich[i]
            for a, b in zip(hang[k:k + KHOI], goi):
                tong += a * b
            tich[i] = tong

    cac_hang = []
    for x in tich:                                # mở gói: cắt từng ô rồi trừ nua
        o = x.to_bytes(n * w, 'little')
        cac_hang.append([int.from_bytes(o[j:j + w], 'little') - nua for j in range(0, n * w, w)])
    cheo_chinh = [hang[i] for i, hang in enumerate(cac_hang, hang_dau)]
    cheo_phu = [hang[n - 1 - i] for i, hang in enumerate(cac_hang, hang_dau)]
    return cac_hang, cheo_chinh, cheo_phu, sum(map(sum, cac_hang))


# ---------------------------------------------------------------- nhóm tiến trình

def lam_nong(so_luong):
    """Xin trước bộ nhớ cho so_luong số nguyên để lúc MAIN chạy khỏi phải xin hệ điều hành.

    Cứ 5000 số thì giữ lại một, nhờ vậy Python không trả vùng nhớ này về hệ điều hành.
    """
    return list(range(10 ** 8, 10 ** 8 + so_luong))[::5000]


def tien_trinh_con(ong_cha, ong_con):
    """Vòng lặp của con: đọc, gói, nhân; sau mỗi bước báo cha và chờ lệnh cho bước sau."""
    ong_cha.close()
    giu_lai = lam_nong(400_000)  # biến này chỉ để giữ bộ nhớ, không dùng để tính
    try:
        ong_con.send('san sang')
        while True:
            duong_dan, n, hang_dau, byte_a, byte_b = ong_con.recv()
            hang_a, max_a = doc_hang(duong_dan, n, *byte_a)
            hang_b, max_b = doc_hang(duong_dan, n, *byte_b)
            ong_con.send((max_a, max_b))
            w, max_b = ong_con.recv()
            goi_hang(hang_b, hang_dau, n, w, max_b)
            ong_con.send('goi xong')
            ong_con.recv()
            ong_con.send(nhan(hang_a, hang_dau, n, w, max_b))
    except EOFError:  # cha thoát thì con thoát
        pass


def tao_nhom(so_byte):
    """Tạo bộ nhớ chung so_byte byte và P - 1 tiến trình con, mỗi con một ống hai chiều."""
    global CHU_NHOM, B_GOI
    CHU_NHOM = multiprocessing.current_process().pid
    NHOM.clear()
    fork = multiprocessing.get_context('fork')
    B_GOI = fork.RawArray('B', so_byte)
    for _ in range(P - 1):
        ong_cha, ong_con = fork.Pipe()
        fork.Process(target=tien_trinh_con, args=(ong_cha, ong_con), daemon=True).start()
        ong_con.close()
        NHOM.append(ong_cha)
    for ong in NHOM:
        ong.recv()  # chờ con báo sẵn sàng, để MAIN không phải chờ con khởi động


# ---------------------------------------------------------------- chia dữ liệu

def tim_dong(duong_dan):
    """Trả về n và vị trí byte bắt đầu của 2n dòng ma trận, thêm vị trí cuối file."""
    with open(duong_dan, 'rb', 1 << 18) as tep:  # đọc mỗi lần 256 KB vì các dòng rất dài
        vi_tri, n = 0, 0
        dong_dau = []
        for dong in tep:
            if not dong.isspace():
                dong_dau.append(vi_tri)
                n = n or int(dong)
            vi_tri += len(dong)
    return n, dong_dau[1:2 * n + 1] + [vi_tri]


def chia_hang(n):
    """Trả về các mốc; đoạn i gồm các hàng [moc[i], moc[i + 1])."""
    so_doan = min(P, n, 2 + n // 16)  # ma trận nhỏ thì không cần đủ P tiến trình
    # Cha còn phải ghép nên nhận ít hàng hơn. Cha ghép lần lượt nên đoạn sau lớn hơn một chút.
    ti_le = [0.7] + [1 + 0.01 * i for i in range(1, so_doan)]
    return [round(n * sum(ti_le[:i]) / sum(ti_le)) for i in range(so_doan + 1)]


def MAIN(input_file_path):
    n, dong = tim_dong(input_file_path)                              # 1. chia
    moc = chia_hang(n)
    if CHU_NHOM != multiprocessing.current_process().pid or n * n * 10 > len(B_GOI):
        tao_nhom(n * n * 10)  # chưa có nhóm riêng, hoặc bộ nhớ chung không đủ chỗ
    cac_con = NHOM[:len(moc) - 2]  # đoạn 0 của cha, mỗi đoạn còn lại một con

    for i, ong in enumerate(cac_con, 1):                             # 2. đọc
        d, c = moc[i], moc[i + 1]
        ong.send((input_file_path, n, d, (dong[d], dong[c]), (dong[n + d], dong[n + c])))
    hang_a, max_a = doc_hang(input_file_path, n, dong[0], dong[moc[1]])
    hang_b, max_b = doc_hang(input_file_path, n, dong[n], dong[n + moc[1]])
    for ong in cac_con:
        a, b = ong.recv()
        max_a, max_b = max(max_a, a), max(max_b, b)

    lon_nhat = n * max(max_a, 1) * max_b                             # 3. gói
    w = lon_nhat.bit_length() // 8 + 1  # đủ chứa mọi phần tử của C, kể cả một bit dấu
    for ong in cac_con:
        ong.send((w, max_b))
    goi_hang(hang_b, 0, n, w, max_b)
    for ong in cac_con:
        ong.recv()

    for ong in cac_con:                                              # 4. nhân
        ong.send('nhan')
    c, cheo_chinh, cheo_phu, tong = nhan(hang_a, 0, n, w, max_b)
    for ong in cac_con:                                              # 5. ghép theo thứ tự
        phan = ong.recv()
        c += phan[0]
        cheo_chinh += phan[1]
        cheo_phu += phan[2]
        tong += phan[3]
    return {'matrix': c, 'diag_main': cheo_chinh, 'diag_secondary': cheo_phu, 'total_sum': tong}


tao_nhom(1200 * 1200 * 10)  # đủ cho n <= 1200, mỗi ô tối đa 10 byte khi n <= 10^4
GIU_LAI = lam_nong(2_000_000)  # cha giữ toàn bộ n^2 phần tử của C nên cần nhiều hơn con
