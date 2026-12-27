# Challenge 02 - F(A) mod Q cho N truy vấn, song song bằng tiến trình.
#
# Tách A = i * B + j với B = 2^14, rồi dùng công thức cộng của dãy Fibonacci:
#     F(iB + j) = F(iB + 1) * F(j) + F(iB) * F(j - 1)   (mod Q)
# Tính sẵn các giá trị này vào bảng thì mỗi truy vấn chỉ còn tra bảng.
#
# 1. CHIA:  cha chia file thành tối đa P đoạn byte, mốc chia luôn nằm ở khoảng trắng.
# 2. GỬI:   cha gửi cho mỗi con vị trí đoạn của nó và Q, không gửi dữ liệu.
# 3. TÍNH:  cha và các con cùng lúc lập bảng, đọc đoạn của mình và tính từng truy vấn.
#           Con ghi kết quả vào vùng riêng của nó trong mảng chia sẻ.
# 4. GHÉP:  cha nối kết quả các đoạn theo đúng thứ tự trong file.
#
# Các tiến trình con được tạo một lần khi nạp file rồi dùng lại cho mọi lần gọi MAIN.

P = min(16, multiprocessing.cpu_count())  # số tiến trình, tính cả cha
B = 1 << 14                               # x >> 14 là x // B, x & 16383 là x % B
SO_KHOI = 200_000_000 // B + 1            # số giá trị của i khi A <= 2 * 10^8

NHOM = []         # đầu ống nối tới P - 1 tiến trình con
CHU_NHOM = 0      # pid của tiến trình đã tạo nhóm
MANG_CHUNG = []   # mảng chia sẻ chứa kết quả của các con


# ---------------------------------------------------------------- tính một đoạn

def lap_bang(q):
    """Trả về 4 bảng (mod q): F(j), F(j - 1), F(iB), F(iB + 1).

    Q nhỏ thì dãy lặp lại rất sớm, khi đó chỉ trả về một bảng chứa đúng một chu kỳ.
    """
    a, b = 1, 0  # F(-1), F(0)
    f = [a, b]   # f[k] = F(k - 1)
    for k in range(B):
        a, b = b, (a + b) % q
        f.append(b)
        if b == 0 and a == 1:      # gặp lại cặp 1, 0 ban đầu: hết một chu kỳ
            return [f[1:k + 2]]
    truoc, giua, sau = f[B:B + 2] + [(a + b) % q]  # F(B - 1), F(B), F(B + 1)

    a, b = 0, 1  # F(iB), F(iB + 1) với i = 0
    khoi, khoi_sau = [a], [b]
    for i in range(1, SO_KHOI):
        a, b = (b * giua + a * truoc) % q, (b * sau + a * giua) % q
        khoi.append(a)
        khoi_sau.append(b)
    return [f[1:], f, khoi, khoi_sau]


def tinh_doan(duong_dan, dau, cuoi, q):
    """Việc của một tiến trình: tự đọc các byte [dau, cuoi) rồi tính F(x) mod q từng số."""
    bang = lap_bang(q)
    with open(duong_dan, 'rb') as tep:
        tep.seek(dau)
        cac_so = map(int, tep.read(cuoi - dau).split())
    if len(bang) == 1:
        f, chu_ky = bang[0], len(bang[0])
        return [f[x % chu_ky] for x in cac_so]
    f, f_truoc, khoi, khoi_sau = bang
    ket_qua = []
    for x in cac_so:
        i, j = x >> 14, x & 16383
        ket_qua.append((khoi_sau[i] * f[j] + khoi[i] * f_truoc[j]) % q)
    return ket_qua


# ---------------------------------------------------------------- chia dữ liệu

def chia_doan(duong_dan):
    """Trả về N, Q và các mốc; đoạn i là các byte [moc[i], moc[i + 1])."""
    with open(duong_dan, 'rb') as tep:
        n, q = map(int, tep.readline().split())
        dau = tep.tell()
        cuoi = tep.seek(0, 2)
        so_doan = min(P, 2 + (cuoi - dau) // 50_000)  # file nhỏ thì không cần đủ P tiến trình
        # Cha ghép lần lượt từng đoạn, nên đoạn sau lớn hơn đoạn trước một chút: trong lúc cha
        # ghép các đoạn đầu thì những con phía sau tính nốt phần của mình.
        ti_le = [1 + 0.02 * i for i in range(so_doan)]
        moc = [dau]
        for i in range(1, so_doan):
            vi_tri = max(moc[-1], dau + int((cuoi - dau) * sum(ti_le[:i]) / sum(ti_le)))
            tep.seek(vi_tri)
            while tep.read(1) > b' ':  # đang ở giữa một số thì đi tiếp tới hết số đó
                vi_tri += 1
            moc.append(vi_tri)
    return n, q, moc + [cuoi]


# ---------------------------------------------------------------- nhóm tiến trình

def lam_nong(so_luong):
    """Xin trước bộ nhớ cho so_luong số nguyên để lúc MAIN chạy khỏi phải xin hệ điều hành.

    Cứ 5000 số thì giữ lại một, nhờ vậy Python không trả vùng nhớ này về hệ điều hành.
    """
    return list(range(10 ** 8, 10 ** 8 + so_luong))[::5000]


def tien_trinh_con(ong_cha, ong_con):
    """Vòng lặp của con: nhận một đoạn, tính, ghi vào mảng chung, báo số kết quả."""
    ong_cha.close()
    giu_lai = lam_nong(250_000)  # biến này chỉ để giữ bộ nhớ, không dùng để tính
    try:
        ong_con.send('san sang')
        while True:
            duong_dan, dau, cuoi, q = ong_con.recv()
            ket_qua = tinh_doan(duong_dan, dau, cuoi, q)
            MANG_CHUNG[dau // 2:dau // 2 + len(ket_qua)] = ket_qua
            ong_con.send(len(ket_qua))
    except EOFError:  # cha thoát thì con thoát
        pass


def tao_nhom(so_o):
    """Tạo mảng chia sẻ có so_o ô và P - 1 tiến trình con, mỗi con một ống hai chiều."""
    global CHU_NHOM, MANG_CHUNG
    CHU_NHOM = multiprocessing.current_process().pid
    NHOM.clear()
    fork = multiprocessing.get_context('fork')
    MANG_CHUNG = fork.RawArray('I', so_o)
    for _ in range(P - 1):
        ong_cha, ong_con = fork.Pipe()
        fork.Process(target=tien_trinh_con, args=(ong_cha, ong_con), daemon=True).start()
        ong_con.close()
        NHOM.append(ong_cha)
    for ong in NHOM:
        ong.recv()  # chờ con báo sẵn sàng, để MAIN không phải chờ con khởi động


def MAIN(input_file_path):
    n, q, moc = chia_doan(input_file_path)                           # 1. chia
    # Mỗi số chiếm ít nhất 2 byte (chữ số và khoảng trắng) nên đoạn bắt đầu ở byte dau
    # ghi từ ô dau // 2 thì không bao giờ lấn sang đoạn sau.
    so_o = moc[-1] // 2 + 1
    if CHU_NHOM != multiprocessing.current_process().pid or so_o > len(MANG_CHUNG):
        tao_nhom(so_o)  # chưa có nhóm riêng, hoặc mảng chung không đủ chỗ

    cac_con = NHOM[:len(moc) - 2]  # đoạn 0 của cha, mỗi đoạn còn lại một con
    for i, ong in enumerate(cac_con, 1):
        ong.send((input_file_path, moc[i], moc[i + 1], q))           # 2. gửi
    ket_qua = tinh_doan(input_file_path, moc[0], moc[1], q)          # 3. cha tính đoạn đầu
    mang = memoryview(MANG_CHUNG).cast('B').cast('I')
    for i, ong in enumerate(cac_con, 1):                             # 4. ghép theo thứ tự
        o_dau = moc[i] // 2
        ket_qua += mang[o_dau:o_dau + ong.recv()].tolist()
    del ket_qua[n:]  # bỏ phần dư nếu có; viết ket_qua[:n] thì phải chép lại cả danh sách
    return ket_qua


tao_nhom(5_600_000)  # đủ cho 10^6 số, mỗi số tối đa 9 chữ số và xuống dòng 2 byte
GIU_LAI = lam_nong(1_200_000)  # cha giữ toàn bộ 10^6 kết quả nên cần nhiều hơn con
