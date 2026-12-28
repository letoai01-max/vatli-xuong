"""kiem_thu_xuat_de.py – KIỂM THỬ xuất questions.json, trạng thái agent, nhãn khoá API, tệp RAR. Không cần khoá, không gọi mạng.   [26/12/2026]"""
import base64, datetime as dt, json, os, re, shutil, sys, tempfile

for k in ("XUAT_QUESTIONS", "XUAT_TRANG_THAI", "CFG_XUAT_QUESTIONS", "CFG_XUAT_TRANG_THAI"): os.environ.pop(k, None)
import doc_de as X, quota_xuong as Q, suc_khoe as S, xuat_de as E
LOI = []


def kiem(ten, dk):
    print(("  ✓ " if dk else "  ✗ ") + ten)
    if not dk: LOI.append(ten)


class Tab:
    def __init__(s, v): s.v = v
    def get_all_values(s): return s.v
class Kho:
    def __init__(s, **t): s.t = t
    def worksheet(s, ten): return Tab(s.t[ten])


tm = tempfile.mkdtemp(); tep = os.path.join(tm, "questions.json")
td = X.COT_NH + ["Link ảnh"]
def dong(ma, tt, **k):
    r = dict({"Mã câu": ma, "Trạng thái duyệt": tt, "Nội dung": "nd " + ma, "Phương án": "A. 1\nB. 2", "Lời giải / HDC": "lg", "Dạng": "Đúng/sai", "Lớp": "11"}, **k)
    return [r.get(t, "") for t in td]
d = [td, dong("C1", "Cần người xem", **{"Link ảnh": "images/a.png"}), dong("C2", "AI duyệt"), dong("C3", "Loại"), dong("", "Cần người xem"), dong("C5", " cần người xem ")]
print("1. questions.json")
E.xuat_questions(Kho(NganHangCauHoi=d), tep); q = json.load(open(tep, encoding="utf-8"))
kiem("chỉ câu Cần người xem", [x["ma_cau"] for x in q] == ["C1", "C5"])
cu = json.load(open("questions.json", encoding="utf-8"))
kiem("đủ mọi khoá của questions.json đang dùng, đúng thứ tự", list(q[0])[:7] == ["ma_cau", "noi_dung", "phuong_an", "dap_an", "loi_giai", "trang_thai", "link_anh"] and (not cu or set(cu[0]) <= set(q[0])))
kiem("lời giải, hình, dạng, lớp đúng cột", (q[0]["loi_giai"], q[0]["link_anh"], q[0]["dang"], q[0]["lop"]) == ("lg", "images/a.png", "Đúng/sai", "11"))
os.environ["CFG_XUAT_TRANG_THAI"] = "Cần người xem, Loại"
kiem("thêm Loại qua CauHinhDong", len(E.xuat_questions(Kho(NganHangCauHoi=d), tep)) == 3); del os.environ["CFG_XUAT_TRANG_THAI"]
truoc = open(tep, encoding="utf-8").read()
for ten, xau in (("Sheet trống", [td]), ("thiếu cột", [["Mã câu", "Nội dung"], ["1", "2"]])):
    try: E.xuat_questions(Kho(NganHangCauHoi=xau), tep); kiem(ten + " → báo lỗi", False)
    except ValueError: kiem(ten + " → báo lỗi, giữ tệp cũ", open(tep, encoding="utf-8").read() == truoc)
os.environ["XUAT_QUESTIONS"] = "false"; kiem("công tắc tắt → không ghi", E.xuat_questions(Kho(NganHangCauHoi=d), tep) is None and open(tep, encoding="utf-8").read() == truoc); del os.environ["XUAT_QUESTIONS"]
kiem("tao_de vẫn dùng được chỉ mục trùng", E.tinh_chi_muc([{"ma": str(i), "chu": {"a b c", "b c d", "c d e"}, "dang": {"a b c", "b c d", "c d e"}} for i in range(2)])[0][1] == [("1", 100, 100)])

print("2. Trạng thái agent")
bay = dt.datetime(2026, 12, 26, 12, 0, tzinfo=S.CG.TZ)
g = lambda h: (bay - dt.timedelta(hours=h)).strftime("%d/%m/%Y %H:%M")
A = [["Tên agent", "", "", "Chu kì", "Tốt", "Lỗi", "Ghi chú", ""], ["Meta-agent", "", "", "26", g(5), "", "", ""], ["Kho chung", "", "", "26", g(60), "", "", ""], ["Tạo đề", "", "", "", g(300), "", "", ""],
     ["Agent Giáo án", "", "", "26", g(3), g(1), "TypeError bí mật", ""], ["Ôn thi HSG", "", "", "26", g(3), g(1), "429 quota", ""], ["Agent tải tài liệu", "", "", "26", g(1), "", "", ""],
     ["Xưởng Video (Python)", "", "", "26", g(1), "", "", ""], ["STEM", "", "", "26", "", "", "", ""]]
r = S.lap(A, bay); tt = {a["so"]: a["trang_thai"] for a in r["agent"]}
kiem("đủ 11 agent 0–10", [a["so"] for a in r["agent"]] == list(range(11)))
kiem("đúng nhịp → tốt; quá chu kì → chưa tốt; theo yêu cầu → tốt", (tt[7], tt[0], tt[1], tt[4]) == ("tot", "chua_tot", "tot", "tot"))
kiem("lỗi gần đây → chưa tốt; hết lượt 429 → không tính là hỏng", (tt[2], tt[3]) == ("chua_tot", "tot"))
kiem("dòng Xưởng không tính cho agent con; thiếu dòng → chưa rõ, không báo Tốt bừa", tt[9] == "chua_ro" and tt[6] == "chua_ro")
kiem("có chu kì mà chưa chạy lần nào → chưa tốt", tt[5] == "chua_tot")
kiem("không lộ nội dung ghi chú", "bí mật" not in json.dumps(r, ensure_ascii=False))
kiem("chỉ định tên trong trung_tam_dieu_phoi.json", {a["so"]: a["trang_thai"] for a in S.lap(A, bay, {"9": "Xưởng Video (Python)"})["agent"]}[9] == "tot")

print("3. Nhãn khoá API")
ng = dt.datetime.now(Q._TZ_QUOTA).strftime("%Y-%m-%d")
class WS:
    def get(s, *a, **k): return [[ng, "xưởng m1", 5, 5, 0, 0], [ng, "xưởng m1 [GROQ_API_KEY_1]", 1, 1, 0, 0], [ng, "xưởng m2 [OPENROUTERHAPHUONG8888888]", 2, 2, 0, 0]]
j = os.path.join(tm, "q.json"); Q.xuat_json(WS(), j); nd = open(j, encoding="utf-8").read()
kiem("không còn tên secret, vẫn phân biệt được khoá", not re.search(r"GROQ_API|OPENROUTER", nd) and {k["nhan"] for k in json.loads(nd)["khoa"]} == {"m1 · khoá gốc", "m1 · khoá phụ 1", "m2 · khoá phụ 2"})

print("4. RAR")
# tệp RAR3 không nén, dựng tại chỗ: đầu tệp + khối archive + một khối file lưu nguyên
import struct, zlib
def khoi(loai, co, than, them=b""):
    h = struct.pack("<BHH", loai, co, 7 + len(than)) + than
    return struct.pack("<H", zlib.crc32(h) & 0xffff) + h + them
def rar(ten, nd):
    t = ten.encode()
    f = struct.pack("<IIBIIBBHI", len(nd), len(nd), 2, zlib.crc32(nd), 0x5a21_0000 | 0x21, 29, 0x30, len(t), 0x20) + t
    return b"Rar!\x1a\x07\x00" + khoi(0x73, 0, b"\0" * 6) + khoi(0x74, 0x8000, f, nd) + khoi(0x7b, 0x4000, b"")
if shutil.which("unar") or shutil.which("unrar"):
    ra = X.giai_nen(rar("de_thi.pdf", b"%PDF-1.4 thu"))
    kiem("đọc được đề .pdf trong .rar", [(t, bytes(b)) for t, b in ra] == [("de_thi.pdf", b"%PDF-1.4 thu")])
else:
    print("  (bỏ qua: máy này không có unar / unrar)")
shutil.rmtree(tm)
print("\n" + ("❌ %d ca sai: %s" % (len(LOI), "; ".join(LOI)) if LOI else "TẤT CẢ ĐẠT"))
sys.exit(1 if LOI else 0)
