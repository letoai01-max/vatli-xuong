"""kiem_thu_tai_thang.py – xưởng tải thẳng vào Drive (tai_thang.py) và ô "Chủ đề cần tải". Không gọi mạng, không cần khoá.   [30/12/2026]"""
import contextlib, hashlib, io, os, re, sys, zipfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
os.environ.pop("CHU_DE", None)
import tai_tai_lieu as T, tai_thang as TH
NHIP, TH.NHIP_GIAY = TH.NHIP_GIAY, 0
dat = []
def kt(ten, dk):
    dat.append(bool(dk)); print(("✅ " if dk else "❌ ") + ten)

class O:
    def __init__(s, v): s.value = v
class Tab:
    def __init__(s, title, dong): s.title, s.d, s.dd = title, [list(r) for r in dong], []
    def get_all_values(s, value_render_option=None): return [list(r) if value_render_option else [str(x) for x in r] for r in s.d]
    def _dat(s, h, c, gt):
        while len(s.d) < h: s.d.append([])
        while len(s.d[h-1]) < c: s.d[h-1].append("")
        s.d[h-1][c-1] = gt
    def update(s, range_name, values, value_input_option=None):
        m = re.match(r"([A-Z])(\d+)", range_name)
        for i, r in enumerate(values):
            for j, x in enumerate(r): s._dat(int(m.group(2)) + i, ord(m.group(1)) - 64 + j, x)
    def get(s, rg):
        a, h, b = re.match(r"([A-Z])(\d+):([A-Z])", rg).groups(); r = [str(x) for x in s.d[int(h)-1][ord(a)-65:ord(b)-64]]
        while r and r[-1] == "": r.pop()
        return [r]
    def append_row(s, r, **k): s.d.append(list(r)); return {"updates": {"updatedRange": "%s!A%d:M%d" % (s.title, len(s.d), len(s.d))}}
    def append_rows(s, ds, **k): s.d += [list(r) for r in ds]
    def format(s, rg, f): s.dd.append(rg)
class Bang:
    title = "thu"
    def __init__(s, **t): s.t = t
    def worksheets(s): return list(s.t.values())
    def worksheet(s, n): return s.t[n]
class Goi:
    def __init__(s, f): s.f = f
    def execute(s): return s.f()
class Drive:
    def __init__(s): s.tep, s.hong = {}, False
    def files(s): return s
    def create(s, **k): raise AssertionError("Tài khoản dịch vụ không được tạo tệp")
    def update(s, fileId, body, media_body=None, fields=""):
        def lam():
            if media_body is None:
                s.co_dt = len(s.dt.d) > 1 if hasattr(s, "dt") else None
                s.tep[fileId] = (body, s.tep[fileId][1]); return {"id": fileId}
            s.dau = body
            b = media_body.getbytes(0, media_body.size()); s.tep[fileId] = (body, b)
            return {"id": fileId, "size": str(len(b) - (1 if s.hong else 0)), "md5Checksum": hashlib.md5(b).hexdigest()}
        return Goi(lam)
class Resp:
    def __init__(s, b=b"", ma=200, h=None): s.b, s.status_code, s.headers = b, ma, T.requests.structures.CaseInsensitiveDict(h or {})
    is_redirect = property(lambda s: 300 <= s.status_code < 400 and "Location" in s.headers)
    def iter_content(s, n): return (s.b[i:i+n] for i in range(0, len(s.b), n))
    def close(s): pass
    def __enter__(s): return s
    def __exit__(s, *a): pass
PDF = lambda x=b"": b"%PDF-1.7\n" + x + os.urandom(30000) + b"\n%%EOF"
def nen(ten):
    f = io.BytesIO(); z = zipfile.ZipFile(f, "w")
    for t in ten: z.writestr(t, os.urandom(15000))
    z.close(); return f.getvalue()
MANG = {}
def get(u, **k):
    r = MANG[u]
    if isinstance(r, Exception): raise r
    return Resp(r, h={"Content-Type": "application/pdf", "Content-Length": str(len(r))}) if isinstance(r, bytes) else r
TH.requests.get = get
IP = {"noibo.vn": "10.0.0.5"}
TH.socket.getaddrinfo = lambda h, p, **k: [(2, 1, 6, "", (IP.get(h, "93.184.216.34"), p))]
CD, TM = "Đề thi thử tốt nghiệp THPT môn Vật lí", "2. De tot nghiep THPT/Đề thi thử tốt nghiệp THPT môn Vật lí"
def moi(link, rong=5, co_tab=True, tt="Chờ", lan=0):
    ss = Tab("SanSangTai", [T.COT_SS] + [["2026-12-30 08:00:00", u, t, CD, "TN", TM, "", tt, lan, ""] for u, t in link])
    dt = Tab("DaTai", [["Thời gian", "Tên file", "Link Drive", "URL nguồn", "MD5", "Chủ đề", "Kích thước (byte)"]])
    tr = Tab("TepRong", [["Mã tệp", "Trạng thái", "Lúc", "Thư mục đích", "Tên tệp"]] + [["F%025d" % i, "Trống", "", "", ""] for i in range(rong)])
    cd = Tab("ChuDe", [["Chủ đề theo dõi", "Bật", "", "", "Số file", "", "Loại"], [CD, True, "", "", 7, "", "TN"], ["Đề HSG Vật lí 12", False, "", "", 0, "", "HSG_B"]])
    nk = Tab("NhatKyChay", [["a", "b", "c", "d", "e"]])
    t = {"SanSangTai": ss, "DaTai": dt, "ChuDe": cd, "NhatKyChay": nk}
    if co_tab: t["TepRong"] = tr
    return Bang(**t), ss, dt, tr, cd
def chay(b, ss, dt, dr, con=lambda x=0: True):
    x = TH.TaiThang(T, b, dt, ss, con, dr)
    with contextlib.redirect_stdout(io.StringIO()): mo = x.mo(); dem = x.chay() if mo else None
    return x, mo, dem
tt = lambda ss: [r[7] for r in ss.d[1:]]

# 1. tải được: ghi đè tệp rỗng, DaTai đủ 13 cột
a = PDF(); MANG["https://a.vn/de.pdf"] = a
b, ss, dt, tr, cd = moi([("https://a.vn/de.pdf", "De thi thu Vat li 2026.pdf")]); dr = Drive(); dr.dt = dt
x, mo, dem = chay(b, ss, dt, dr); x.cong_chu_de(cd); d = dt.d[1]; fid = "F" + "0" * 25
kt("tải được, ghi vào tệp rỗng đầu tiên, nội dung nguyên vẹn", dem["tai"] == 1 and dr.tep[fid][1] == a and dr.tep[fid][0]["mimeType"] == "application/pdf")
kt("chỉ đặt tên thật sau khi DaTai đã có dòng (xưởng đọc đề không nhặt tệp dở)", dr.co_dt and "name" not in dr.dau and not T.D.la_file_doc_duoc(dr.dau["mimeType"], "cho_xuong_1"))
kt("giãn nhịp để chừa hạn mức Google cho xưởng khác", NHIP >= 10)
kt("SanSangTai = Đã tải", tt(ss) == ["Đã tải"])
kt("DaTai đúng 13 cột như ghiDaTai_", len(d) == 13 and d[1] == "De thi thu Vat li 2026.pdf" and fid in d[2] and d[3] == "https://a.vn/de.pdf" and d[4] == hashlib.md5(a).hexdigest()
   and d[5] == CD and d[6] == len(a) and d[7] == hashlib.sha256(a).hexdigest() and d[10] == fid and d[11] == "đạt")
kt("xưởng đọc đề lấy được mã tệp từ link", T.D.lay_id_file(d[2]) == fid)
kt("TepRong = Chờ xếp, có thư mục đích", tr.d[1][1] == "Chờ xếp" and tr.d[1][3] == TM)
kt("cộng số tệp vào ChuDe", cd.d[1][4] == 8)
# 2. các trường hợp loại
LOAI = [("https://a.vn/js.pdf", PDF(b"/JavaScript (x)"), "Bỏ"), ("https://a.vn/nho.pdf", b"%PDF-1.4 nho", "Bỏ"), ("https://a.vn/gia.pdf", b"khong phai pdf" * 3000, "Bỏ"),
        ("https://a.vn/macro.docx", nen(["word/document.xml", "word/vbaProject.bin"]), "Bỏ"), ("https://a.vn/chay.zip", nen(["de.pdf", "cai.exe"]), "Bỏ"),
        ("https://a.vn/web.pdf", Resp(b"<html>", h={"Content-Type": "text/html"}), "Lỗi"), ("https://a.vn/mat.pdf", Resp(ma=404), "Lỗi"),
        ("https://a.vn/thieu.pdf", Resp(PDF(), h={"Content-Length": "99999"}), "Lỗi"), ("https://a.vn/lon.pdf", Resp(b"", h={"Content-Length": str(40 * 1048576)}), "Lỗi"),
        ("https://noibo.vn/x.pdf", PDF(), "Lỗi"), ("https://a.vn/vong.pdf", Resp(ma=302, h={"Location": "http://127.0.0.1/x"}), "Lỗi"), ("file:///etc/passwd", b"", "Lỗi")]
IP["127.0.0.1"] = "127.0.0.1"
for u, nd, mong in LOAI:
    MANG[u] = nd; b, ss, dt, tr, cd = moi([(u, "")]); dr = Drive(); x, mo, dem = chay(b, ss, dt, dr)
    kt("%s → %s, không ghi Drive (%s)" % (u, mong, ss.d[1][9][:50]), tt(ss) == [mong] and not dr.tep and len(dt.d) == 1 and tr.d[1][1] == "Trống")
MANG["https://a.vn/tot.docx"] = nen(["word/document.xml", "word/media/a.png"]); b, ss, dt, tr, cd = moi([("https://a.vn/tot.docx", "")]); dr = Drive(); chay(b, ss, dt, dr)
kt("docx sạch được nhận đúng loại", tt(ss) == ["Đã tải"] and dt.d[1][8] == TH.MIME["docx"])
# 3. trùng
MANG["https://b.vn/khac.pdf"] = a
b, ss, dt, tr, cd = moi([("https://a.vn/de.pdf", "x.pdf"), ("https://b.vn/khac.pdf", "y.pdf"), ("https://a.vn/de.pdf", "z.pdf")]); dr = Drive(); _, _, dem = chay(b, ss, dt, dr)
kt("trùng nội dung và trùng link không tải lại", tt(ss) == ["Đã tải", "Trùng", "Trùng"] and len(dr.tep) == 1)
# 4. chuyển hướng, Google Drive
MANG["https://a.vn/r"] = Resp(ma=302, h={"Location": "/that.pdf"}); MANG["https://a.vn/that.pdf"] = PDF()
b, ss, dt, tr, cd = moi([("https://a.vn/r", "De.pdf")]); chay(b, ss, dt, Drive()); kt("theo chuyển hướng, ghi URL cuối", tt(ss) == ["Đã tải"] and dt.d[1][9] == "https://a.vn/that.pdf")
g = "https://drive.google.com/uc?export=download&id=ABC"; MANG[g] = Resp(b"<html>", h={"Content-Type": "text/html"})
MANG["https://drive.usercontent.google.com/download?export=download&confirm=t&id=ABC"] = PDF()
b, ss, dt, tr, cd = moi([(g, "De.pdf")]); chay(b, ss, dt, Drive()); kt("tệp Google Drive lớn", tt(ss) == ["Đã tải"])
# 5. quay về cách cũ
b, ss, dt, tr, cd = moi([("https://a.vn/de.pdf", "")], co_tab=False); kt("chưa cài Apps Script → giữ 'Chờ'", chay(b, ss, dt, Drive())[1] is False and tt(ss) == ["Chờ"])
b, ss, dt, tr, cd = moi([("https://a.vn/de.pdf", "")], rong=0); kt("hết tệp rỗng → giữ 'Chờ'", chay(b, ss, dt, Drive())[1] is False and tt(ss) == ["Chờ"])
MANG["https://a.vn/2.pdf"] = PDF()
b, ss, dt, tr, cd = moi([("https://a.vn/de.pdf", ""), ("https://a.vn/2.pdf", "")], rong=1); chay(b, ss, dt, Drive()); kt("chỉ còn 1 tệp rỗng → dòng sau giữ 'Chờ'", tt(ss) == ["Đã tải", "Chờ"])
goc = TH.cong_tac; TH.cong_tac = lambda: False; b, ss, dt, tr, cd = moi([("https://a.vn/de.pdf", "")]); kt("công tắc tắt → giữ 'Chờ'", chay(b, ss, dt, Drive())[1] is False and tt(ss) == ["Chờ"]); TH.cong_tac = goc
b, ss, dt, tr, cd = moi([("https://a.vn/de.pdf", "")]); chay(b, ss, dt, Drive(), con=lambda x=0: False); kt("hết giờ → giữ 'Chờ'", tt(ss) == ["Chờ"])
b, ss, dt, tr, cd = moi([("https://a.vn/de.pdf", "")], tt=TH.DANG_TAI); chay(b, ss, dt, Drive(), con=lambda x=0: False); kt("dòng lượt trước bỏ dở được trả về 'Chờ'", tt(ss) == ["Chờ"])
b, ss, dt, tr, cd = moi([("https://a.vn/de.pdf", "")], tt="Lỗi", lan=3); chay(b, ss, dt, Drive()); kt("lỗi đủ 3 lần thì thôi", tt(ss) == ["Lỗi"] and ss.d[1][8] == 3)
# 6. Apps Script vừa nhận dòng này
b, ss, dt, tr, cd = moi([("https://a.vn/de.pdf", "")]); dr = Drive(); cu = ss.get_all_values
def doc(**k):
    r = cu(**k); ss.d[1][7] = "Đã tải"; return r
ss.get_all_values = doc; chay(b, ss, dt, dr); kt("Apps Script vừa làm xong dòng đó → không tải lại", not dr.tep and ss.d[1][7] == "Đã tải")
# 7. Drive ghi hỏng: không ghi DaTai, để Apps Script dọn và thử lại
b, ss, dt, tr, cd = moi([("https://a.vn/de.pdf", "")]); dr = Drive(); dr.hong = True; chay(b, ss, dt, dr)
kt("Drive ghi sai dung lượng → Lỗi, không ghi DaTai", tt(ss) == ["Lỗi"] and ss.d[1][8] == 1 and len(dt.d) == 1 and tr.d[1][1] == "Đang ghi")
# 8. chủ đề gõ tay
l = cd.d; f = T.chu_de_theo_yeu_cau
kt("gõ đúng tên chủ đề", f(l, CD)["dong"] == 2); kt("gõ một phần, không dấu, chủ đề đang tắt vẫn chạy", f(l, "de hsg vat li 12")["dong"] == 3)
y = f(l, "Vật lí 11 Dao động / Sóng"); kt("chủ đề mới không sửa ChuDe", y["dong"] is None and y["loai"] == "HL" and "/" not in y["chu_de"])
# 9. cả lượt _chay: xếp hàng → tải thẳng → nhật kí
def ca_luot(chu_de="", **k):
    b, ss, dt, tr, cd = moi([], **k); dr = Drive(); TH.ket_noi_drive = lambda: dr
    T.tim_kiem = lambda q: [("Đề thi thử Vật lí", "https://a.vn/de.pdf")]; T.TK.cac_truy_van = lambda c: []
    T.kiem_tra_link = lambda u, lo: (True, "De thi thu Vat li.pdf", 30000, "pdf"); T.ghi_nhip_agent = lambda *a, **k: None
    os.environ["CHU_DE"] = chu_de
    with contextlib.redirect_stdout(io.StringIO()): T._chay(type("G", (), {"open_by_key": lambda s, i: b})(), "x")
    os.environ.pop("CHU_DE"); return b, dr
b, dr = ca_luot(); nk = b.t["NhatKyChay"].d[-1]
kt("cả lượt: đã vào Drive, nhật kí ghi số tệp", len(dr.tep) == 1 and tt(b.t["SanSangTai"]) == ["Đã tải"] and "tải thẳng vào Drive 1" in nk[3] and b.t["ChuDe"].d[1][4] == 8)
b, dr = ca_luot(co_tab=False); nk = b.t["NhatKyChay"].d[-1]
kt("cả lượt khi chưa cài Apps Script: y như cũ", not dr.tep and tt(b.t["SanSangTai"]) == ["Chờ"] and "tải thẳng" not in nk[3] and nk[4] == "CÓ FILE MỚI")
b, dr = ca_luot("Chủ đề lạ môn Vật lí"); kt("cả lượt với chủ đề gõ tay: ChuDe không đổi", b.t["ChuDe"].d[1][2:4] == ["", ""] and b.t["NhatKyChay"].d[-1][1] == "Chủ đề lạ môn Vật lí")

print("TẤT CẢ ĐẠT (%d)" % len(dat) if all(dat) else "CÓ %d LỖI" % dat.count(False)); sys.exit(0 if all(dat) else 1)
