# Challenge 04 - Sắp xếp ổn định N bản ghi (v, label): v giảm dần, v bằng nhau thì label tăng dần.
#
# Song song bằng tiến trình, theo thuật toán sample sort (sắp xếp theo mẫu).
#
# 1. ĐỌC:       cha chia file thành các đoạn trọn dòng; mỗi tiến trình tự đọc đoạn của mình.
# 2. CHỌN MỐC:  cha lấy một mẫu nhỏ rải đều trong file, sắp xếp mẫu rồi chọn các mốc.
# 3. CHIA:      mỗi tiến trình chia các bản ghi của mình vào các khoảng nằm giữa hai mốc.
# 4. TRAO ĐỔI:  tiến trình i nhận về mọi bản ghi thuộc khoảng i từ tất cả tiến trình khác.
# 5. SẮP XẾP:   mỗi tiến trình sắp xếp khoảng của mình bằng bucket sort theo v.
# 6. GHÉP:      khoảng i đứng trước hẳn khoảng i + 1 nên cha chỉ cần nối, không phải trộn.
#
# Các tiến trình con được tạo một lần khi nạp file rồi dùng lại cho mọi lần gọi MAIN.
# Trong lúc tính, label để ở dạng bytes: so sánh bytes UTF-8 cho cùng thứ tự với so sánh chuỗi.

P = min(16, multiprocessing.cpu_count())  # số tiến trình, tính cả cha (tiến trình 0)

ONG = []          # ONG[i][j] là ống một chiều (đầu nhận, đầu gửi) từ tiến trình i tới j
CHU_NHOM = 0      # pid của tiến trình đã tạo nhóm
MANG_CHUNG = []   # mảng chia sẻ để các con trả cột v đã sắp xếp


# ---------------------------------------------------------------- sắp xếp trong một tiến trình

def sap_xep_chen(ds):
    """Sắp xếp chèn, dùng cho danh sách ngắn."""
    for i in range(1, len(ds)):
        x = ds[i]
        v, nhan = x
        j = i - 1
        while j >= 0:
            y = ds[j]
            if y[0] > v or (y[0] == v and y[1] <= nhan):
                break           # y đứng trước x; bằng nhau cũng dừng nên ổn định
            ds[j + 1] = y
            j -= 1
        ds[j + 1] = x
    return ds


def sap_xep_nhan(ds, d=0):
    """Radix sort theo label khi mọi v bằng nhau: chia theo byte thứ d, rồi từng ô theo byte kế."""
    if len(ds) <= 24:
        return sap_xep_chen(ds)
    while True:
        ket_qua = []             # label đã hết byte thì đứng trước mọi label dài hơn
        cac_o = [None] * 256
        for x in ds:
            nhan = x[1]
            if d >= len(nhan):
                ket_qua.append(x)
            elif cac_o[nhan[d]] is None:
                cac_o[nhan[d]] = [x]
            else:
                cac_o[nhan[d]].append(x)
        cac_o = [o for o in cac_o if o is not None]
        d += 1
        if ket_qua or len(cac_o) > 1:
            break                # nếu mọi label cùng một byte thì xét luôn byte kế, khỏi gọi đệ quy
    for o in cac_o:
        ket_qua += o if len(o) == 1 else sap_xep_nhan(o, d)
    return ket_qua


def sap_xep(ds, cot_v=None):
    """Bucket sort: rải bản ghi vào các ô theo v giảm dần, rồi sắp xếp từng ô có nhiều bản ghi.

    cot_v là cột v của ds, truyền vào nếu đã có sẵn để khỏi phải tách lại.
    """
    if len(ds) <= 24:
        return sap_xep_chen(ds)
    cot_v = cot_v or [x[0] for x in ds]
    lon, nho = max(cot_v), min(cot_v)
    if lon == nho:
        return sap_xep_nhan(ds)
    # Ô của v là (lon - v) >> dich. Số ô gấp khoảng 4 đến 16 lần số bản ghi nên ít ô bị trùng.
    dich = max(0, (lon - nho).bit_length() - len(ds).bit_length() - 3)
    cac_o = [None] * (((lon - nho) >> dich) + 1)
    for v, x in zip(cot_v, ds):
        k = (lon - v) >> dich
        o = cac_o[k]
        if o is None:
            cac_o[k] = x
        elif type(o) is tuple:
            cac_o[k] = [o, x]
        else:
            o.append(x)
    ket_qua = []
    for o in cac_o:
        if o is None:
            continue
        if type(o) is tuple:
            ket_qua.append(o)
        elif len(o) == 2:
            a, b = o
            if a[0] < b[0] or (a[0] == b[0] and a[1] > b[1]):
                a, b = b, a  # chỉ đổi chỗ khi b phải đứng trước a
            ket_qua.append(a)
            ket_qua.append(b)
        else:
            ket_qua += sap_xep(o)
    return ket_qua


# ---------------------------------------------------------------- các bước của một tiến trình

def doc_doan(duong_dan, dau, cuoi):
    """Đọc các byte [dau, cuoi) của file thành danh sách (v, label)."""
    with open(duong_dan, 'rb') as tep:
        tep.seek(dau)
        tu = tep.read(cuoi - dau).split()
    it = iter(tu)
    return list(zip(map(int, it), it))


def tim_khoang(v, nhan, moc):
    """Tìm nhị phân: trả về số mốc đứng trước hẳn bản ghi (v, nhan)."""
    trai, phai = 0, len(moc)
    while trai < phai:
        giua = (trai + phai) // 2
        if v < moc[giua][0] or (v == moc[giua][0] and nhan > moc[giua][1]):
            trai = giua + 1
        else:
            phai = giua
    return trai


def chia_khoang(ds, moc):
    """Chia các bản ghi vào len(moc) + 1 khoảng, giữ nguyên thứ tự trong mỗi khoảng."""
    khoang = [[] for _ in range(len(moc) + 1)]
    if not moc:
        return [ds]
    # Bảng tra tối đa 1024 ô theo v. Ô không chứa mốc nào thì mọi v trong ô thuộc cùng một
    # khoảng, tra ra ngay; chỉ những ô có chứa mốc mới phải tìm nhị phân.
    lon, nho = moc[0][0], moc[-1][0]
    dich = max(0, (lon - nho).bit_length() - 10)
    so_moc = [0] * (((lon - nho) >> dich) + 1)
    for v, _ in moc:
        so_moc[(lon - v) >> dich] += 1
    bang, i = [], 0
    for dem in so_moc:
        bang.append(None if dem else khoang[i].append)
        i += dem
    for x in ds:
        k = (lon - x[0]) >> dich
        if k < 0:
            khoang[0].append(x)
        elif k >= len(bang):
            khoang[-1].append(x)
        elif bang[k] is not None:
            bang[k](x)
        else:
            khoang[tim_khoang(x[0], x[1], moc)].append(x)
    return khoang


def dong_goi(ds):
    """Tách danh sách bản ghi thành (cột v, các label nối bằng dấu cách) để gửi cho nhanh."""
    return [x[0] for x in ds], b' '.join([x[1] for x in ds])


def gui_khoang(toi, goi):
    """Gửi gói thứ j cho tiến trình j, bắt đầu từ tiến trình kế bên."""
    for k in range(1, len(goi)):
        j = (toi + k) % len(goi)
        ONG[toi][j][1].send(goi[j])


def trao_doi(toi, khoang):
    """Gửi khoảng j cho tiến trình j, nhận về mọi phần của khoảng toi theo thứ tự trong file.

    Mỗi gói kèm số bản ghi đứng trước khoảng đó ở nơi gửi. Cộng các số này lại thì tiến trình
    toi biết khoảng của mình bắt đầu từ vị trí nào trong kết quả cuối cùng.
    """
    so_tt = len(khoang)
    goi, truoc = [], 0
    for j in range(so_tt):
        goi.append((truoc, None if j == toi else dong_goi(khoang[j])))
        truoc += len(khoang[j])
    # Gửi bằng một luồng riêng để vừa gửi vừa nhận. Nếu mọi tiến trình cùng gửi xong mới nhận
    # thì khi ống đầy, tất cả sẽ chờ nhau mãi (deadlock).
    luong_gui = threading.Thread(target=gui_khoang, args=(toi, goi))
    luong_gui.start()
    # Ở bước k, tiến trình (toi - k) đang gửi tới toi. Giữ gói theo chỉ số
    # đoạn file để khi ghép, các bản ghi trùng khóa vẫn đúng thứ tự ban đầu.
    goi_nhan = [None] * so_tt
    for k in range(1, so_tt):
        i = (toi - k) % so_tt
        goi_nhan[i] = ONG[i][toi][0].recv()

    ds, cot_v, vi_tri = [], [], goi[toi][0]
    for i in range(so_tt):
        if i == toi:
            ds += khoang[toi]
            cot_v += [x[0] for x in khoang[toi]]
        else:
            truoc, (phan_v, cac_nhan) = goi_nhan[i]
            ds += zip(phan_v, cac_nhan.split(b' '))
            cot_v += phan_v
            vi_tri += truoc
    luong_gui.join()
    return ds, cot_v, vi_tri


# ---------------------------------------------------------------- nhóm tiến trình

def lam_nong(so_luong):
    """Xin trước bộ nhớ cho so_luong bản ghi để lúc MAIN chạy khỏi phải xin hệ điều hành.

    Cứ 1000 bản ghi thì giữ lại một, nhờ vậy Python không trả vùng nhớ này về hệ điều hành.
    """
    return [(i, str(i)) for i in range(10 ** 8, 10 ** 8 + so_luong)][::1000]


def dong_ong_thua(toi):
    """Đóng các đầu ống không thuộc về tiến trình toi, để khi một tiến trình chết thì ống báo lỗi."""
    for i in range(len(ONG)):
        for j in range(len(ONG)):
            if j != toi:
                ONG[i][j][0].close()
            if i != toi:
                ONG[i][j][1].close()


def tien_trinh_con(toi, tao_san):
    """Vòng lặp của con: nhận đoạn, đọc, nhận mốc, chia, trao đổi, sắp xếp, trả kết quả."""
    dong_ong_thua(toi)
    tu_cha, ve_cha = ONG[0][toi][0], ONG[toi][0][1]
    try:
        if tao_san:
            giu_lai = lam_nong(300_000)  # biến này chỉ để giữ bộ nhớ, không dùng để tính
            ve_cha.send('san sang')
        while True:
            ds = doc_doan(*tu_cha.recv())
            moc = tu_cha.recv()
            ds, cot_v, vi_tri = trao_doi(toi, chia_khoang(ds, moc))
            cot_v, cac_nhan = dong_goi(sap_xep(ds, cot_v))
            MANG_CHUNG[vi_tri:vi_tri + len(cot_v)] = cot_v
            ve_cha.send_bytes(cac_nhan)
    except EOFError:  # cha thoát thì con thoát
        pass


def tao_nhom(so_tt, n, tao_san):
    """Tạo mảng chia sẻ n ô, các ống và so_tt - 1 tiến trình con.

    tao_san là True khi nạp file: con làm nóng bộ nhớ và cha chờ con sẵn sàng. Khi phải tạo nhóm
    ngay trong MAIN thì bỏ hai việc này vì chúng tốn nhiều thời gian hơn phần lợi thu được.
    """
    global CHU_NHOM, MANG_CHUNG
    CHU_NHOM = multiprocessing.current_process().pid
    fork = multiprocessing.get_context('fork')
    MANG_CHUNG = fork.RawArray('i', n)
    ONG[:] = [[fork.Pipe(False) for j in range(so_tt)] for i in range(so_tt)]
    for k in range(1, so_tt):
        fork.Process(target=tien_trinh_con, args=(k, tao_san), daemon=True).start()
    dong_ong_thua(0)
    if tao_san:
        for k in range(1, so_tt):
            ONG[k][0][0].recv()


# ---------------------------------------------------------------- việc riêng của cha

def chia_file(duong_dan, so_tt):
    """Trả về các vị trí byte; đoạn i là [vi_tri[i], vi_tri[i + 1]), luôn gồm các dòng trọn vẹn."""
    with open(duong_dan, 'rb') as tep:
        tep.readline()
        vi_tri = [tep.tell()]
        cuoi = tep.seek(0, 2)
        dai = cuoi - vi_tri[0]
        for i in range(1, so_tt):
            tep.seek(vi_tri[0] + dai * i // so_tt - 1)
            tep.readline()  # đi tiếp tới đầu dòng kế
            vi_tri.append(tep.tell())
    return vi_tri + [cuoi]


def chon_moc(duong_dan, dau, cuoi, so_tt):
    """Lấy mẫu 8 * so_tt chỗ cách đều trong file, mỗi chỗ 8 dòng; trả về so_tt - 1 mốc."""
    mau = []
    so_cho = 8 * so_tt
    with open(duong_dan, 'rb', 256) as tep:  # chỉ đọc mỗi lần 256 byte vì mỗi chỗ cần rất ít
        for i in range(so_cho):
            tep.seek(dau + (cuoi - dau) * i // so_cho - 1)
            tep.readline()
            for _ in range(8):
                tu = tep.readline().split()
                if tu:
                    mau.append((int(tu[0]), tu[1]))
    mau = sap_xep(mau)
    # Cha còn phải ghép nên nhận khoảng nhỏ hơn. Cha ghép lần lượt nên khoảng sau lớn dần.
    ti_le = [0.5] + [1 + i / so_tt for i in range(so_tt - 1)]
    return [mau[int(len(mau) * sum(ti_le[:i]) / sum(ti_le))] for i in range(1, so_tt)]


def MAIN(input_file_path):
    with open(input_file_path, 'rb') as tep:
        n = int(tep.readline())
    so_tt = min(P, 2 + n // 2000)  # dữ liệu ít thì không cần đủ P tiến trình
    if CHU_NHOM != multiprocessing.current_process().pid or so_tt > len(ONG) or n > len(MANG_CHUNG):
        tao_nhom(so_tt, n, False)  # chưa có nhóm riêng, hoặc nhóm đang có không đủ lớn

    vi_tri = chia_file(input_file_path, so_tt)                       # 1. đọc
    for k in range(1, so_tt):
        ONG[0][k][1].send((input_file_path, vi_tri[k], vi_tri[k + 1]))
    moc = chon_moc(input_file_path, vi_tri[0], vi_tri[-1], so_tt)    # 2. chọn mốc
    for k in range(1, so_tt):
        ONG[0][k][1].send(moc)

    ds = doc_doan(input_file_path, vi_tri[0], vi_tri[1])
    ds, cot_v, _ = trao_doi(0, chia_khoang(ds, moc))                 # 3, 4. chia, trao đổi
    ket_qua = [(v, nhan.decode()) for v, nhan in sap_xep(ds, cot_v)]  # 5. sắp xếp
    mang = memoryview(MANG_CHUNG).cast('B').cast('i')
    for k in range(1, so_tt):                                        # 6. ghép theo thứ tự
        cac_nhan = ONG[k][0][0].recv_bytes().decode()
        if cac_nhan:
            cac_nhan = cac_nhan.split(' ')
            o_dau = len(ket_qua)  # con k đã ghi cột v vào đúng vị trí này
            ket_qua += zip(mang[o_dau:o_dau + len(cac_nhan)].tolist(), cac_nhan)
    return ket_qua


tao_nhom(P, 10 ** 6, True)     # đủ cho N <= 10^6
GIU_LAI = lam_nong(1_500_000)  # cha giữ toàn bộ 10^6 kết quả nên cần nhiều hơn con
