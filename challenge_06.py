# Challenge 06 - Khoảng cách cặp điểm gần nhất của Q bộ điểm 2D, song song bằng tiến trình.
#
# 1. TÌM BỘ:      P tiến trình cùng đếm dòng để biết mỗi bộ nằm ở đâu trong file.
# 2. CHIA:        cắt file thành P phần bằng nhau theo số byte, tiến trình k phụ trách phần k.
#                 Bộ nào nằm trên nhiều phần thì các tiến trình của những phần đó cùng giải.
# 3. XẾP CỘT:     mỗi tiến trình đọc phần của mình và xếp điểm vào các cột theo x.
# 4. TRAO ĐỔI:    các tiến trình cùng giải một bộ gửi điểm cho nhau để mỗi bên giữ trọn một
#                 dải (nhiều cột liền nhau) của bộ đó.
# 5. QUÉT CỘT:    mỗi tiến trình xếp từng cột của mình theo y rồi tìm cặp gần nhất trong cột
#                 và cặp nằm hai bên cạnh chung của hai cột.
# 6. GỘP:         cha lấy min của các dải, rồi xét nốt các cặp nằm ở hai dải kề nhau.
# 7. CHIA ĐỂ TRỊ: dùng cho bộ ít điểm hoặc không hợp với chia cột (cùng x, dạng lưới...), mỗi
#                 tiến trình giải trọn một số bộ.
#
# Các tiến trình con được tạo một lần khi nạp file rồi dùng lại cho mọi lần gọi MAIN.

P = min(16, multiprocessing.cpu_count())  # số tiến trình
IT_DIEM = 2000       # bộ nhỏ hơn cỡ này thì không chia cột
H = 120              # có 2H cột, đánh số từ -H đến H - 1
KHOI = 1 << 14       # đếm dòng theo từng khối cỡ này
KHUC = 1 << 16       # đổi chữ thành số theo từng khúc cỡ này
CO_XA = 1 << 32      # lớn hơn mọi khoảng cách theo một trục

NHOM = []            # đầu ống nối cha với từng tiến trình


# ---------------------------------------------------------------- hình học

def can_tren(d2):
    """Số nguyên d nhỏ nhất có d*d >= d2: cặp gần hơn phải có |dx| < d và |dy| < d."""
    return math.isqrt(d2 - 1) + 1 if d2 else 0


def quet(diem, d2):
    """diem gồm các (u, v) xếp theo u: so mỗi điểm với các điểm sau nó có du < d."""
    if d2 == 0:
        return 0
    d = can_tren(d2)
    for i, (u, v) in enumerate(diem, 1):
        while i < len(diem) and diem[i][0] - u < d:
            dv = diem[i][1] - v
            if -d < dv < d:
                moi = (diem[i][0] - u) ** 2 + dv * dv
                if moi == 0:
                    return 0
                if moi < d2:
                    d2 = moi
                    d = can_tren(d2)
            i += 1
    return d2


def chia_de_tri(diem):
    """diem gồm các (x, y) xếp theo x; trả về bình phương khoảng cách nhỏ nhất."""
    d2 = min([(a - c) * (a - c) + (b - d) * (b - d)
              for (a, b), (c, d) in zip(diem, diem[1:])])  # khởi đầu bằng các cặp kề nhau
    if d2 == 0:
        return 0

    def giai(trai, phai):
        """Cập nhật d2 với các cặp nằm trong diem[trai:phai]."""
        nonlocal d2
        if phai - trai <= 32:
            d2 = quet(diem[trai:phai], d2)
            return
        a = b = giua = (trai + phai) // 2
        giai(trai, giua)
        giai(giua, phai)
        x, d = diem[giua][0], can_tren(d2)
        while a > trai and x - diem[a - 1][0] < d:  # diem[a:b] là các điểm sát đường chia
            a -= 1
        while b < phai and diem[b][0] - x < d:
            b += 1
        d2 = quet(sorted([(y, x) for x, y in diem[a:b]]), d2)

    giai(0, len(diem))
    return d2


# ---------------------------------------------------------------- chia cột

def lap_ke_hoach(duong_dan, n, dau, cuoi, cat):
    """Lập kế hoạch cho bộ nằm trong file[dau:cuoi], bị cắt tại các byte trong cat.

    Trả về (các mốc cắt đã dời tới đầu dòng, ranh giới các dải, s, vung). Mọi tiến trình cùng
    giải bộ này đều tự tính và ra kết quả giống nhau nên không cần gửi kế hoạch cho nhau.
    Cột c gồm các điểm có x // 2^s == c; vùng sát mỗi cạnh rộng 1/vung cột.
    """
    xs, vi_tri = [], [dau]
    with open(duong_dan, 'rb', buffering=1024) as f:
        for k in range(32):  # lấy mẫu x ở 32 chỗ cách đều nhau
            f.seek(dau + k * (cuoi - dau) // 32)
            if k:
                f.readline()  # nhảy vào giữa dòng nên bỏ phần còn lại của dòng đó
            xs += [int(f.readline().split()[0]) for _ in range(min(40, n // 1000 + 4))]
        for c in cat:
            f.seek(c)
            f.readline()
            vi_tri.append(f.tell())
    xs.sort()
    s = (max(-xs[0], xs[-1]) // 64).bit_length()
    s = min(23, max(6, s))  # <= 23 để mã nhỏ hơn 2^53, >= 6 để chia được 64 vùng
    # Dải thứ k chiếm tỉ lệ số điểm bằng tỉ lệ byte của phần thứ k, để việc của các bên đều nhau
    moc = [-H] + [xs[(c - dau) * len(xs) // (cuoi - dau)] >> s for c in cat] + [H]
    # Càng nhiều điểm thì cặp gần nhất càng sát nhau nên vùng sát cạnh càng hẹp
    vung = min(64, 1 << (n // 1000).bit_length())
    return vi_tri + [cuoi], moc, s, vung


def xep_vao_cot(du_lieu, s, vung):
    """du_lieu gồm các dòng 'x y'; trả về 2H cột, mỗi cột là [giữa, sát trái, sát phải],
    hoặc None nếu có điểm nằm ngoài các cột.

    Điểm (x, y) được nén thành số thực 2^s * y + x: xếp theo mã trong một cột là xếp theo y.
    """
    cot = [[[], [], []] for _ in range(2 * H)]  # H cột đầu cho x >= 0, H cột sau cho x < 0
    them = []  # them[x // (bề rộng cột / vung)] đưa điểm vào đúng danh sách
    for giua, trai, phai in cot:
        them += [trai.append] + [giua.append] * (vung - 2) + [phai.append]
    dich = s - (vung.bit_length() - 1)  # dịch bit để chia cho bề rộng một vùng
    bien = H << s
    w = float(1 << s)
    dau = 0
    while dau < len(du_lieu):  # làm từng khúc để dữ liệu nằm gọn trong bộ nhớ đệm của CPU
        cuoi = du_lieu.find(b'\n', dau + KHUC) + 1 or len(du_lieu)
        tu = du_lieu[dau:cuoi].split()
        dau = cuoi
        if s < 23:  # với s = 23, các cột phủ hết miền tọa độ của đề
            xs = list(map(int, tu[::2]))
            if xs and (min(xs) < -bien or max(xs) >= bien):
                return None
            diem = zip(xs, map(int, tu[1::2]))
        else:
            so = map(int, tu)
            diem = zip(so, so)
        for x, y in diem:
            them[x >> dich](w * y + x)
    return cot[H:] + cot[:H]  # xếp lại theo thứ tự từ cột -H đến cột H - 1


def quet_cot(cot, cot_dau, s, vung):
    """Tìm cặp gần nhất trong một dải; trả về (d2, các điểm sát hai cạnh ngoài, giới hạn).

    Chỉ tìm các cặp gần hơn 1/vung cột (giới hạn, tính theo bình phương); trả về None nếu
    phải so quá nhiều cặp.
    Cạnh k nằm giữa cột k - 1 và cột k. Cộng k * CO_XA vào y để điểm ở các cạnh khác nhau luôn
    cách xa nhau, nhờ đó xét được mọi cạnh bằng một lần quét theo y.
    """
    w = float(1 << s)
    d = (1 << s) // vung
    d2 = gioi_han = d * d
    con_lai = sum([len(ds) for c in cot for ds in c]) + 1000  # số cặp còn được so
    canh = []
    for c in range(cot_dau, cot_dau + len(cot)):
        giua, trai, phai = cot[c - cot_dau]
        cot[c - cot_dau] = None  # xong cột nào trả bộ nhớ cột đó
        ma = giua + trai + phai
        ma.sort()
        i = 0
        gan = d * w  # hai mã lệch nhau quá mức này thì dy >= d
        for u in [u for u, v in zip(ma, ma[1:]) if v - u <= gan]:  # điểm có điểm kề ở gần
            i = ma.index(u, i) + 1
            if ma[i] == u:  # hai mã giống nhau trong cùng cột là hai điểm trùng
                return 0, [], gioi_han
            k = i
            while k < len(ma) and ma[k] - u <= d * w:
                v = ma[k]
                d2 = min(d2, int(v // w - u // w) ** 2 + int(v % w - u % w) ** 2)
                k += 1
            d = can_tren(d2)
            con_lai -= k - i
            if con_lai < 0:
                return None
        for ds, k in (trai, c), (phai, c + 1):
            canh += [(int(v // w) - c + k * CO_XA, int(v % w) + (c << s))
                     for v in ds if abs(v % w + (c - k) * w) <= d]
    # Xét các cạnh trong dải, chỉ để lại cho cha điểm ở hai cạnh ngoài cùng (giáp dải khác)
    d2 = quet(sorted(canh), d2)
    ngoai = cot_dau, cot_dau + len(cot)
    return d2, [q for q in canh if (q[0] + CO_XA // 2) // CO_XA in ngoai], gioi_han


def gop_dai(cac_dai):
    """Gộp kết quả quet_cot của các dải trong một bộ và xét các cặp nằm ở hai dải kề nhau.

    Trả về None nếu chia cột không thành công, khi đó bộ này được giải bằng chia để trị.
    """
    if any(dai is not None and dai[0] == 0 for dai in cac_dai):
        return 0
    if not cac_dai or None in cac_dai:
        return None
    d2 = quet(sorted([q for _, canh, _ in cac_dai for q in canh]), min([d[0] for d in cac_dai]))
    return d2 if d2 < cac_dai[0][2] else None  # chỉ chắc đúng trong vùng đã xét


# ---------------------------------------------------------------- việc của tiến trình con

def doc_doan(duong_dan, dau, cuoi):
    with open(duong_dan, 'rb', buffering=0) as f:
        f.seek(dau)
        return f.read(cuoi - dau)


def dem_dong(toi, ong, duong_dan, dau, cuoi):
    """Số dấu xuống dòng trong từng khối của file[dau:cuoi]."""
    with open(duong_dan, 'rb', buffering=0) as f:
        f.seek(dau)
        return [f.read(KHOI).count(b'\n') for _ in range(dau, cuoi, KHOI)]


def giai_bo_nho(toi, ong, duong_dan, cac_bo):
    """Giải trọn từng bộ trong cac_bo bằng chia để trị; trả về danh sách d2."""
    ket_qua = []
    for n, dau, cuoi in cac_bo:
        so = list(map(int, doc_doan(duong_dan, dau, cuoi).split()))
        ket_qua.append(chia_de_tri(sorted(zip(so[::2], so[1::2]))) if n > 1 else 0)
    return ket_qua


def gop_cot(cot, cot_them):
    """Thêm các điểm của cot_them vào cột tương ứng trong cot."""
    for ba_ds, ba_ds_them in zip(cot, cot_them):
        for ds, ds_them in zip(ba_ds, ba_ds_them):
            ds += ds_them
    return cot


def trao_doi(toi, ong, goi):
    """Gửi goi[k] cho tiến trình k, nhận phần của mình từ k rồi gộp hết vào goi[toi]."""
    # Cùng gửi sang phải và nhận từ trái trước, nếu không các tiến trình phải chờ nhau dây chuyền
    ban = sorted([k for k in goi if k != toi], key=lambda k: (k - toi) % P)
    # Gửi bằng thread riêng: nếu mọi tiến trình cùng gửi trước rồi mới nhận thì kẹt khi ống đầy
    luong = threading.Thread(target=lambda: [ong[toi, k][1].send(goi[k]) for k in ban])
    luong.start()
    dai = goi[toi]
    for k in sorted(ban, key=lambda k: (toi - k) % P):
        for i, cot in ong[k, toi][0].recv().items():
            dai[i] = None if None in (dai[i], cot) else gop_cot(dai[i], cot)
    luong.join()
    return dai


def giai_phan(toi, ong, duong_dan, co, cac_bo):
    """Việc của tiến trình toi; trả về {bộ: kết quả quet_cot trên dải của mình}."""
    goi = {toi: {}}  # goi[k][i]: các cột của bộ i thuộc dải của tiến trình k
    ke_hoach = {}
    for i, (n, dau, cuoi) in enumerate(cac_bo):
        a, b = dau * P // co, (cuoi - 1) * P // co  # bộ i trải từ phần a đến phần b
        if n >= IT_DIEM and a <= toi <= b:
            cat = [k * co // P for k in range(a + 1, b + 1)]
            vi_tri, moc, s, vung = lap_ke_hoach(duong_dan, n, dau, cuoi, cat)
            cot = xep_vao_cot(doc_doan(duong_dan, *vi_tri[toi - a:toi - a + 2]), s, vung)
            for k in range(a, b + 1):
                goi.setdefault(k, {})[i] = cot and cot[moc[k - a] + H:moc[k - a + 1] + H]
            ke_hoach[i] = moc[toi - a], s, vung
    dai = trao_doi(toi, ong, goi)
    return {i: dai[i] if dai[i] is None else quet_cot(dai[i], *ke_hoach[i]) for i in dai}


def lam_nong():
    """Xin trước bộ nhớ khi nạp file, để lúc MAIN chạy khỏi phải xin hệ điều hành.

    Giữ lại rải rác một ít, nhờ vậy Python không trả các vùng nhớ này về hệ điều hành.
    """
    so = list(range(10 ** 9, 10 ** 9 + 600_000))
    khoi = [bytes(10_000) for _ in range(3000)]
    return so[::1000], khoi[::100], khoi[-1]


def tien_trinh_con(toi, dau_cha, dau_con, ong):
    """Vòng lặp nhận việc (tên hàm, các tham số), làm xong gửi kết quả về cho cha."""
    for dau in dau_cha:
        dau.close()  # để khi cha kết thúc thì recv() báo lỗi và tiến trình con tự thoát
    ham = {'dem': dem_dong, 'phan': giai_phan, 'nho': giai_bo_nho}
    giu_lai = lam_nong()  # biến này chỉ để giữ bộ nhớ
    dau_con[toi].send('san sang')
    while True:
        ten, *tham_so = dau_con[toi].recv()
        dau_con[toi].send(ham[ten](toi, ong, *tham_so))


# ---------------------------------------------------------------- việc của tiến trình cha

def tao_nhom():
    """Tạo P tiến trình con, mỗi cặp nối nhau bằng ống; NHOM giữ các đầu ống của cha."""
    ctx = multiprocessing.get_context('fork')
    dau_cha, dau_con = zip(*[ctx.Pipe() for _ in range(P)])
    ong = {(a, b): ctx.Pipe(duplex=False) for a in range(P) for b in range(P) if a != b}
    for k in range(P):
        ctx.Process(target=tien_trinh_con, args=(k, dau_cha, dau_con, ong), daemon=True).start()
    NHOM[:] = dau_cha
    for dau in NHOM:
        dau.recv()  # chờ con sẵn sàng để MAIN không phải chờ


def chay_song_song(viec):
    """Giao viec[k] cho tiến trình k; trả về danh sách kết quả."""
    for dau, v in zip(NHOM, viec):
        dau.send(v)
    return [dau.recv() for dau, _ in zip(NHOM, viec)]


def tim_cac_bo(duong_dan):
    """Trả về cỡ file và (n, dau, cuoi) của từng bộ: các điểm của bộ nằm trong file[dau:cuoi]."""
    with open(duong_dan, 'rb') as f:
        co = f.seek(0, 2)
        buoc = (co // KHOI // P + 1) * KHOI
        viec = [('dem', duong_dan, a, a + buoc) for a in range(0, co, buoc)]
        so_dong = [x for dem in chay_song_song(viec) for x in dem]  # số dòng kết thúc trong từng khối
        f.seek(0)
        q = int(f.readline())
        cac_bo = []
        khoi, truoc = 0, 0  # trước khối này có bao nhiêu dấu xuống dòng
        dong, vi_tri = 1, f.tell()
        for _ in range(q):
            f.seek(vi_tri)
            n = int(f.readline())
            dau = f.tell()
            dong += n + 1  # bộ sau bắt đầu ở dòng này
            while khoi < len(so_dong) and truoc + so_dong[khoi] < dong:
                truoc += so_dong[khoi]
                khoi += 1
            f.seek(khoi * KHOI)
            for _ in range(dong - truoc):
                f.readline()
            vi_tri = min(co, f.tell())
            cac_bo.append((n, dau, vi_tri))
    return co, cac_bo


def MAIN(input_file_path):
    co, cac_bo = tim_cac_bo(input_file_path)                                    # 1
    d2 = [None] * len(cac_bo)
    if any(n >= IT_DIEM for n, _, _ in cac_bo):
        phan = chay_song_song([('phan', input_file_path, co, cac_bo)] * P)      # 2, 3, 4, 5
        d2 = [gop_dai([p[i] for p in phan if i in p]) for i in range(len(cac_bo))]  # 6
    con_lai = [i for i, x in enumerate(d2) if x is None]
    so_con = min(P, len(con_lai))
    viec = [('nho', input_file_path, [cac_bo[i] for i in con_lai[k::P]]) for k in range(so_con)]
    for k, ket_qua in enumerate(chay_song_song(viec)):                          # 7
        for i, x in zip(con_lai[k::P], ket_qua):
            d2[i] = x
    return [round(math.sqrt(x), 4) for x in d2]


tao_nhom()  # tạo sẵn nhóm tiến trình ngay khi nạp file
