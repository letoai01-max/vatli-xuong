"""kiem_thu_gop_anh.py – KIỂM THỬ gop_anh_trung.py với thư mục ảnh và Sheet giả. Không cần khoá, không gọi mạng.   [26/12/2026]"""
import glob, os, sys, tempfile, types

import gop_anh_trung as G
LOI = []


def kiem(ten, dk):
    print(("  ✓ " if dk else "  ✗ ") + ten)
    if not dk: LOI.append(ten)


goc = os.getcwd(); tm = tempfile.mkdtemp(); os.chdir(tm); os.mkdir("images")
for t, b in (("q1_ĐỀ_p1_img1.png", b"A" * 50), ("q1_p1_img1.png", b"A" * 50), ("fig_abc.png", b"B" * 40), ("q2_p1_img1.png", b"B" * 40), ("rieng.png", b"C" * 40)):
    open("images/" + t, "wb").write(b)
doi, thua = G.tim_nhom_trung()
kiem("nhận đúng cặp trùng, ưu tiên fig_ rồi tên gọn", doi == {"q1_ĐỀ_p1_img1.png": "q1_p1_img1.png", "q2_p1_img1.png": "fig_abc.png"} and thua == 90)
RAW = "https://raw.githubusercontent.com/a/b/main/images/"
kiem("link tương đối", G.doi_link("images/q2_p1_img1.png", doi) == "images/fig_abc.png")
kiem("link raw giữ dạng http", G.doi_link(RAW + "q2_p1_img1.png, images/rieng.png", doi) == RAW + "fig_abc.png, images/rieng.png")
kiem("tên mã hoá %", G.doi_link(RAW + "q1_%C4%90%E1%BB%80_p1_img1.png", doi) == RAW + "q1_p1_img1.png")
import unicodedata
kiem("tên có dấu dạng NFD", G.doi_link(unicodedata.normalize("NFD", "images/q1_ĐỀ_p1_img1.png"), doi) == "images/q1_p1_img1.png")
kiem("gộp xong bị lặp thì giữ một", G.doi_link("images/q1_ĐỀ_p1_img1.png, images/q1_p1_img1.png", doi) == "images/q1_p1_img1.png")
kiem("ô không dính ảnh trùng giữ nguyên từng kí tự", G.doi_link("images/rieng.png ;https://drive.google.com/x", doi) == "images/rieng.png ;https://drive.google.com/x")

D = [["Mã câu", "Link ảnh"], ["C1", "images/q1_ĐỀ_p1_img1.png"], ["C2", "images/rieng.png"], ["C3", RAW + "q2_p1_img1.png"], ["C4", ""]]
class WS:
    def __init__(s, d): s.d = d; s.ghi = []
    def get_all_values(s): return [list(r) for r in s.d]
    def col_values(s, n): return [r[n - 1] for r in s.d]
    def batch_update(s, cap, **k):
        for c in cap: s.d[int(c["range"][1:]) - 1][ord(c["range"][0]) - 65] = c["values"][0][0]; s.ghi.append(c["range"])
ws, khac = WS([list(r) for r in D]), WS([["x"], ["xem images/q2_p1_img1.png"]])
kho = types.SimpleNamespace(worksheet=lambda t: ws, worksheets=lambda: [ws, khac])
quyen = []
import gspread, google.oauth2.service_account as SA
gspread.authorize = lambda c: types.SimpleNamespace(open_by_key=lambda k: kho)
SA.Credentials.from_service_account_info = staticmethod(lambda i, scopes: quyen.append(scopes[0]))
os.environ.update(GOOGLE_CREDENTIALS="{}", SHEET_ID="k")
def chay(cd): os.environ["CHE_DO"] = cd; G.main()
n = len(os.listdir("images"))
chay("xem"); kiem("xem: không ghi, không xoá, quyền chỉ đọc", not ws.ghi and len(os.listdir("images")) == n and quyen[-1].endswith(".readonly"))
chay("xoa"); kiem("xoá khi chưa gộp: tệp còn được nhắc thì giữ", len(os.listdir("images")) == n)
chay("gop"); kiem("gộp: đổi đúng 2 ô, không xoá tệp, có sao lưu", ws.ghi == ["B2", "B4"] and len(os.listdir("images")) == n and "C3" in open(glob.glob("sao_luu_*.csv")[0], encoding="utf-8-sig").read())
chay("xoa"); kiem("xoá: chỉ tệp không tab nào nhắc tới; bản giữ lại còn nguyên", sorted(os.listdir("images")) == sorted(["q1_p1_img1.png", "fig_abc.png", "q2_p1_img1.png", "rieng.png"]))
kiem("mọi link sau khi gộp đều còn tệp", all(os.path.isfile("images/" + r[1].rsplit("/", 1)[1]) for r in ws.d[1:] if r[1]))
os.chdir(goc)
print("\n" + ("❌ %d ca sai: %s" % (len(LOI), "; ".join(LOI)) if LOI else "TẤT CẢ ĐẠT"))
sys.exit(1 if LOI else 0)
