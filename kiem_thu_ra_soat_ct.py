"""
kiem_thu_ra_soat_ct.py – KIỂM THỬ ra_soat_ct.py (không cần khoá, không gọi mạng).   [24/12/2026]
Đối chiếu từng quy tắc với ratSoatCT2018 (ChucNang.gs). Sai một ca → thoát mã 1 để Actions báo đỏ.
"""
import importlib, os, sys, types

THU_MUC = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, THU_MUC)
for ten in ["gspread", "latex_chuan", "google", "google.oauth2", "google.oauth2.service_account", "googleapiclient",
            "googleapiclient.discovery", "googleapiclient.http", "requests"]:
    try:
        importlib.import_module(ten)
    except ImportError:
        sys.modules[ten] = types.ModuleType(ten)
sys.modules["google.oauth2"].service_account = sys.modules["google.oauth2.service_account"]
sys.modules["googleapiclient.discovery"].build = lambda *a, **k: None
sys.modules["googleapiclient.http"].MediaIoBaseDownload = object
if not hasattr(sys.modules["latex_chuan"], "chuan_hoa_latex"):
    sys.modules["latex_chuan"].chuan_hoa_latex = lambda x: x

import ra_soat_ct as R

LOI = []


def ca(ten, dk):
    print(("✅ " if dk else "❌ ") + ten)
    if not dk: LOI.append(ten)


TD = ["Mã câu", "Mã YCCĐ", "Mã bài", "Lớp", "Nội dung", "Phương án", "Kiểm tra", "Trạng thái duyệt"]
C = {t: i for i, t in enumerate(TD)}
YCCD = {"VL11-B08-TH1": "Mô tả dao động", "VL12-B11-VD1": "Từ trường"}
KHONG_TK = lambda nd, pa: ""
CO_TK = lambda nd, pa: "giao thoa ánh sáng"


def cau(tt="AI duyệt", ma="VL11-B08-TH1", kt=""):
    return {"dong": 2, "ma": "C1", "tt": tt, "ma_yccd": ma, "nd": "Con lắc", "pa": "A\nB", "kt": kt}


# chọn câu
d = [TD, ["C1", "", "", "", "a", "", "", "AI duyệt"], ["C2", "", "", "", "b", "", "[CT2018 14/12] ✓ thuộc chương trình", "AI duyệt"],
     ["C3", "", "", "", "c", "", "", "Loại"], ["C4", "", "", "", "d", "", "", ""], ["", "", "", "", "e", "", "", ""]]
ds = R.chon_cau(d, C)
ca("chọn: bỏ câu Loại, câu đã có [CT2018, dòng không mã; ô trạng thái trống vẫn rà", [x["ma"] for x in ds] == ["C1", "C4"] and ds[0]["dong"] == 2)

# quy tắc kết luận
k = R.ket_luan(cau(), {"ngoai_ct2018": False, "ma_hop_li": True}, YCCD, "24/12", KHONG_TK)
ca("thuộc CT, mã đúng → ✓, không đổi trạng thái", k["tt"] == "AI duyệt" and k["kt"] == "[CT2018 24/12] ✓ thuộc chương trình" and k["nhom"] == "dat")
k = R.ket_luan(cau(kt="[5 tầng 01/12] Đạt"), {"ngoai_ct2018": True, "ma_hop_li": True, "ly_do": "CT 2006"}, YCCD, "24/12", KHONG_TK)
ca("ngoài CT → Loại, nối sau Kiểm tra cũ bằng ' | '", k["tt"] == "Loại" and k["kt"] == "[5 tầng 01/12] Đạt | [CT2018 24/12] ✗ ngoài chương trình: CT 2006")
k = R.ket_luan(cau(tt="Đã duyệt"), {"ngoai_ct2018": True, "ma_hop_li": True}, YCCD, "24/12", KHONG_TK)
ca("ngoài CT nhưng giáo viên đã duyệt → chỉ 'Cần người xem'", k["tt"] == "Cần người xem" and k["nhom"] == "xem")
k = R.ket_luan(cau(), {"ngoai_ct2018": False, "ma_hop_li": False, "ma_dung": "vl12-b11-vd1"}, YCCD, "24/12", KHONG_TK)
ca("mã sai, có mã đúng hợp lệ → sửa mã, giữ trạng thái", k["sua_ma"] == "VL12-B11-VD1" and k["tt"] == "AI duyệt" and "sửa mã VL11-B08-TH1 → VL12-B11-VD1" in k["kt"])
k = R.ket_luan(cau(), {"ngoai_ct2018": False, "ma_hop_li": False, "ma_dung": "VL99-B01-NB1"}, YCCD, "24/12", KHONG_TK)
ca("mã sai, mã gợi ý không có trong YCCD → Cần người xem", k["sua_ma"] == "" and k["tt"] == "Cần người xem" and "gượng ép" in k["kt"])
k = R.ket_luan(cau(tt="Đã duyệt"), {"ngoai_ct2018": False, "ma_hop_li": False}, YCCD, "24/12", KHONG_TK)
ca("mã sai ở câu giáo viên đã duyệt → giữ Đã duyệt, chỉ ghi chú", k["tt"] == "Đã duyệt" and "gượng ép" in k["kt"])
k = R.ket_luan(cau(), {"ngoai_ct2018": False, "ma_hop_li": True}, YCCD, "24/12", CO_TK)
ca("có từ khoá nội dung cũ → Cần người xem", k["tt"] == "Cần người xem" and 'từ khoá nội dung cũ "giao thoa ánh sáng"' in k["kt"])
k = R.ket_luan(cau(tt="Đã duyệt"), {"ngoai_ct2018": False, "ma_hop_li": True}, YCCD, "24/12", CO_TK)
ca("từ khoá cũ ở câu giáo viên đã duyệt → giữ Đã duyệt", k["tt"] == "Đã duyệt")
k = R.ket_luan(cau(ma=""), {"ngoai_ct2018": False, "ma_hop_li": False, "ma_dung": "VL11-B08-TH1"}, YCCD, "24/12", KHONG_TK)
ca("mã trống, có mã đúng → 'sửa mã (trống) → …'", "sửa mã (trống) → VL11-B08-TH1" in k["kt"])

# địa chỉ ô
ca("a1: cột 1, 26, 27, 52", [R.a1(1, 2), R.a1(26, 3), R.a1(27, 4), R.a1(52, 5)] == ["A2", "Z3", "AA4", "AZ5"])


# ghi Sheet: dò lại dòng theo Mã câu, bỏ câu đã có dấu
class TabGia:
    def __init__(s, cot):
        s.cot, s.cap, s.mau = cot, [], []

    def col_values(s, n): return s.cot[n]

    def batch_update(s, cap, value_input_option=None): s.cap += cap; s.vio = value_input_option

    def batch_format(s, mau): s.mau += mau


tab = TabGia({C["Mã câu"] + 1: ["Mã câu", "C9", "C1", "C2"], C["Kiểm tra"] + 1: ["Kiểm tra", "", "", "[CT2018 24/12] ✓"]})
x1, x2 = dict(cau(), ma="C1"), dict(cau(), ma="C2")
k1 = R.ket_luan(x1, {"ngoai_ct2018": True, "ma_hop_li": True}, YCCD, "24/12", KHONG_TK)
k2 = R.ket_luan(x2, {"ngoai_ct2018": False, "ma_hop_li": True}, YCCD, "24/12", KHONG_TK)
tk = {"dat": 0, "sua": 0, "xem": 0, "loai": 0}
n = R.ghi(tab, C, [(x1, k1), (x2, k2)], tk)
o = {u["range"]: u["values"][0][0] for u in tab.cap}
ca("ghi: câu dịch xuống dòng 3 được ghi đúng dòng mới", o.get("G3", "").endswith("✗ ngoài chương trình") and o.get("H3") == "Loại")
ca("ghi: câu đã có dấu (bên khác vừa rà) bị bỏ qua", "G4" not in o and n == 1 and tk["loai"] == 1)
ca("ghi: RAW + tô nền ô trạng thái Loại", tab.vio == "RAW" and tab.mau and tab.mau[0]["range"] == "H3")
tab2 = TabGia({C["Mã câu"] + 1: ["Mã câu", "C1"], C["Kiểm tra"] + 1: ["Kiểm tra", ""]})
k3 = R.ket_luan(dict(cau(), ma="C1"), {"ngoai_ct2018": False, "ma_hop_li": False, "ma_dung": "VL12-B11-VD1"}, YCCD, "24/12", KHONG_TK)
R.ghi(tab2, C, [(dict(cau(), ma="C1"), k3)], dict(tk))
o2 = {u["range"]: u["values"][0][0] for u in tab2.cap}
ca("ghi: sửa mã → cập nhật Mã YCCĐ, Mã bài, Lớp (số)", o2.get("B2") == "VL12-B11-VD1" and o2.get("C2") == "VL12-B11" and o2.get("D2") == 12)

# lô lỗi → chia đôi; hết hạn mức → ném ra
goi = []
def gia_tham_dinh(lo, yccd, m):
    goi.append(len(lo))
    if len(lo) > 2: raise ValueError("JSON cụt")
    return {x["ma"]: {"ngoai_ct2018": False, "ma_hop_li": True} for x in lo}
R.tham_dinh = gia_tham_dinh
kq = R.an_toan([dict(cau(), ma="M%d" % i) for i in range(5)], YCCD, [])
ca("lô 5 câu lỗi → chia đôi tới khi đủ nhỏ, đủ 5 kết quả", len(kq) == 5 and goi[0] == 5)
def het(lo, yccd, m): raise R.X.HetHanMuc("429")
R.tham_dinh = het
try:
    R.an_toan([cau()], YCCD, []); ca("hết hạn mức được ném ra để dừng lượt", False)
except R.X.HetHanMuc:
    ca("hết hạn mức được ném ra để dừng lượt", True)

print("\nTẤT CẢ ĐẠT" if not LOI else "\n%d CA SAI" % len(LOI))
sys.exit(1 if LOI else 0)
