"""kiem_thu_cuu_them.py – KIỂM THỬ cuu_them.py và chỗ nối với duyet_cau.py. Không cần khoá, không gọi mạng.   [26/12/2026]"""
import json, os, sys, types

for k in list(os.environ):
    if k.startswith("CUU_"): del os.environ[k]
import duyet_cau as D
C = D.CT
LOI = []


def kiem(ten, dk):
    print(("  ✓ " if dk else "  ✗ ") + ten)
    if not dk: LOI.append(ten)


def co(**k):
    for t in list(os.environ):
        if t.startswith("CUU_"): del os.environ[t]
    os.environ.update({a: str(b).lower() for a, b in k.items()})


class HetHan(Exception): pass


def ctx(tra=None, tang3=None, **k):
    def goi(payload, models):
        goi.lan += 1
        r = tra(goi.lan, payload) if tra else []
        return {"candidates": [{"content": {"parts": [{"text": "```json\n%s\n```" % json.dumps(r, ensure_ascii=False)}]}}]}, models[0]
    goi.lan = 0
    return dict({"goi_gemini": goi, "cac_model": ["m-lite", "m"], "loai_dang": D.loai_dang, "khop": D.khop, "chuan": D.chuan, "dap_an_may": D.dap_an_may,
                 "json_cuoi": D.json_cuoi, "tang3": tang3 or (lambda *a: {}), "so_lieu_lech": D.so_lieu_lech, "ss": D.SAI_SO_MAY_GIAI, "GROQ_CHE_DO": "ghi_chu",
                 "con_gio": lambda *a: True, "HetHanMuc": HetHan, "toi_da": 20}, **k)


def cau(dang="Trả lời ngắn", ly="", bc=None, g2=None, g4=None, nd="Vật nặng rơi tự do", dap_an="", **k):
    x = {"ma": "C1", "dang": dang, "noi_dung": nd, "phuong_an": "", "dap_an": dap_an, "nghi_van": [ly] if ly else [], "bat_dong": [ly] if ly else [], "loi_nang": [],
         "ghi_chu": [], "sua": {}, "co_hinh": False, "hoan": False, "bc": bc or {}, "g2": g2 or {}, "g4": g4 or {}}
    x.update(k)
    return x


print("1. Cờ")
kiem("duyet_cau nạp được cuu_them", C is not None)
co(); kiem("mặc định mọi cờ tắt", not any(D._ct(t) for t in ("CUU_SO_MANH", "CUU_SO_SANH_MOI", "CUU_GIAI_LAI", "CUU_DEM_PA", "CUU_LOAI_BAC2")))
co(CUU_THEM=True, CUU_GIAI_LAI=False); kiem("CUU_THEM bật tất cả, tắt riêng được một bậc", D._ct("CUU_TRONG_TAI") and not D._ct("CUU_GIAI_LAI"))
C.TAT_TAM = True; kiem("TAT_TAM tắt bậc ảnh hưởng kết quả, vẫn cho thống kê", not D._ct("CUU_TRONG_TAI") and D._ct("CUU_THONG_KE", False)); C.TAT_TAM = False

print("2. Đọc số")
for s, v in (("2,5.10^-3", 2.5e-3), ("$2{,}5\\cdot 10^{-3}\\text{ m}$", 2.5e-3), ("2.5e-3", 2.5e-3), ("1.234,5", 1234.5), ("6·10⁻⁵ T", 6e-5), ("2.10^3", 2000), ("10^{-3}", 1e-3),
             ("Đáp số: 0,25 m", .25), ("-3,2", -3.2), ("12 V", 12), ("3 \\times 10^8 m/s", 3e8), ("5 m/s²", 5), ("−1,5", -1.5), ("200 J khi x = 10^3 m", 200)):
    kiem("%s → %g" % (s, v), abs(C.lay_so_manh(s) - v) <= 1e-9 * max(1, abs(v)))
kiem("không có số → nan", C.lay_so_manh("không rõ") != C.lay_so_manh("không rõ"))
co(); kiem("tắt cờ: khop như cũ (2,5.10^-3 ≠ 0,0025)", not D.khop("TLN", "2,5.10^-3", "0,0025"))
co(CUU_SO_MANH=True)
kiem("bật cờ: 2,5.10^-3 = 0,0025", D.khop("TLN", "2,5.10^-3", "0,0025"))
kiem("bật cờ: 2,5.10^-3 ≠ 2,5", not D.khop("TLN", "2,5.10^-3", "2,5"))
kiem("nghìn: 1.200 = 1200", D.khop("TLN", "1.200", "1200"))
kiem("số thường so y như cũ", all(D.khop("TLN", a, b) == D._khop_goc("TLN", a, b) for a in ("2", "2,01", "0,5", "-3", "15") for b in ("2", "2,0", "0,502", "3", "15,05")))
kiem("trắc nghiệm / đúng sai không đổi", D.khop("TN", "B", "B") and not D.khop("DS", "a) Đ, b) S, c) Đ, d) S", "a) Đ, b) S, c) Đ, d) Đ"))

print("3. So sánh đơn vị, g")
ss = lambda h, m, dv, nd="Một mạch điện": C.so_sanh_moi(h, m, dv, nd, .02)
kiem("5 cm ↔ 0,05 m", "đơn vị" in ss("5 cm", "0,05", "m"))
kiem("36 km/h ↔ 10 m/s", "đơn vị" in ss("36 km/h", "10", "m/s"))
kiem("5 cm ≠ 0,5 m", ss("5 cm", "0,5", "m") == "")
kiem("không ghi đơn vị thì không đoán", ss("5", "0,05", "m") == "")
kiem("khác thứ nguyên → không", ss("5 cm", "0,05", "s") == "")
kiem("g 10 ↔ 9,8 khi có trọng lực", "g = 10" in ss("20 m", "19,6", "m", "Vật rơi tự do 2 s"))
kiem("đề cho sẵn g → không", ss("20 m", "19,6", "m", "Vật rơi tự do, lấy g = 10 m/s²") == "")
kiem("không dính trọng lực → không", ss("20 V", "19,6", "V", "Mạch điện") == "")

print("4. Cứu bằng code (0 lượt AI)")
co(CUU_SO_SANH_MOI=True)
x = cau(ly="HDC gốc 5, máy giải 0,05 – cần xem", bc={"hdc": "5", "may": "0,05"}, g2={"dap_an_hdc": "5 cm"}, g4={"don_vi": "m", "dap_so": .05}, dap_an="5"); c = ctx()
kiem("HDC và máy khác đơn vị → cứu, giữ đáp án HDC", C.cuu_file([x], None, c)["code"] == 1 and not x["bat_dong"] and not x["nghi_van"] and not x["sua"] and x["ghi_chu"][-1].startswith("[cứu"))
kiem("không gọi AI", c["goi_gemini"].lan == 0)
kiem("duyet_cau xếp loại AI duyệt", D.xep_loai(x) == D.TT["AI"])
x = cau(ly="Không có HDC; hai lời giải độc lập chưa thống nhất (5 / 0,05)", bc={"tu": "5", "may": "0,05"}, g2={"tu_giai": "5 cm"}, g4={"don_vi": "m"}, dap_an="7")
kiem("không HDC mà khác đáp án đã ghi → không tự duyệt", C.cuu_file([x], None, ctx())["code"] == 0 and x["bat_dong"])
x = cau(ly="HDC gốc 5, máy giải 0,05 – cần xem", bc={"hdc": "5", "may": "0,05"}, g2={"dap_an_hdc": "5 cm"}, g4={"don_vi": "m"}); x["bat_dong"].append("Thiếu dữ kiện khi không có hình gốc")
kiem("còn lí do khác → không cứu", C.cuu_file([x], None, ctx())["code"] == 0)

print("5. Đọc lại số liệu lần 2")
co(CUU_SO_LIEU_LAN2=True)
ly = C.LI_DO_SO_LIEU + " trong bản lưu: 7 kg"
x, y = cau(ly=ly, nd="Vật 5 kg rơi"), cau(ly=ly, nd="Vật 5 kg rơi", ma="C2")
nho = []
r = C.cuu_file([x, y], {"mime": "x", "data": b""}, ctx(tang3=lambda t, ds, m: nho.append(m) or {"C1": ["5 kg"], "C2": ["5 kg", "7 kg"]}))
kiem("lần 2 đủ số liệu → bỏ cờ; vẫn lệch → giữ", r["lan2"] == 1 and not x["bat_dong"] and y["bat_dong"])
kiem("lần 2 dùng model không phải lite", nho == [["m"]])
kiem("lí do của duyet_cau còn đúng chữ", C.LI_DO_SO_LIEU in open("duyet_cau.py", encoding="utf-8").read() and all(('"' + l) in open("duyet_cau.py", encoding="utf-8").read() or ("'" + l) in open("duyet_cau.py", encoding="utf-8").read() for l in C.LI_DO_SO_SANH))

print("6. Thêm phiếu")
kd = "HDC gốc A, máy giải B – cần xem"
def tra(lan, p): return [{"ma_cau": "C1", "phuong_an_dung": ["B"], "tu_tin": "cao"}]
co(CUU_GIAI_LAI=True)
x = cau("Nhiều lựa chọn", kd, {"tu": "B", "may": "B", "gq": "B"} and {"hdc": "", "may": "B", "gq": "B"}); r = C.cuu_file([x], None, ctx(tra))
kiem("may + gq + lại = 3 phiếu, có Groq → cứu", r["phieu"] == 1 and x["sua"].get("dap_an") == "B" and not x["bat_dong"])
x = cau("Nhiều lựa chọn", kd, {"tu": "B", "may": "B"}); kiem("chỉ toàn phiếu Gemini → không", C.cuu_file([x], None, ctx(tra))["phieu"] == 0 and x["bat_dong"])
x = cau("Nhiều lựa chọn", kd, {"hdc": "A", "may": "B", "gq": "B"}); kiem("3 phiếu mà khác HDC gốc → chưa đủ", C.cuu_file([x], None, ctx(tra))["phieu"] == 0 and x["bat_dong"])
x = cau("Nhiều lựa chọn", kd, {"hdc": "A", "tu": "B", "may": "B", "gq": "B"}); kiem("4 phiếu mới được khác HDC gốc", C.cuu_file([x], None, ctx(tra))["phieu"] == 1 and x["sua"]["dap_an"] == "B")
x = cau("Nhiều lựa chọn", kd, {"may": "B", "gq": "B"}, co_hinh=True); kiem("câu có hình → không giải mù", C.cuu_file([x], None, ctx(tra))["phieu"] == 0)
x = cau("Nhiều lựa chọn", kd, {"may": "B", "gq": "B"}); kiem("model không chắc → không tính phiếu", C.cuu_file([x], None, ctx(lambda l, p: [{"ma_cau": "C1", "phuong_an_dung": ["B"], "tu_tin": "thấp"}]))["phieu"] == 0)
co(CUU_TRONG_TAI=True)
x = cau("Nhiều lựa chọn", kd, {"hdc": "B", "tu": "A", "may": "B"}); c = ctx(tra); r = C.cuu_file([x], None, c)
kiem("trọng tài: HDC + máy + trọng tài, hơn 2 phiếu → cứu", r["phieu"] == 1)
gui = []
C.cuu_file([cau("Nhiều lựa chọn", kd, {"hdc": "B", "tu": "A"})], None, ctx(lambda l, p: gui.append(json.dumps(p, ensure_ascii=False)) or []))
kiem("trọng tài không được biết đáp án nào là HDC", gui and "hdc" not in gui[0].lower() and "A" in gui[0])
def het(*a): raise HetHan("cạn")
co(CUU_THEM=True); c = ctx(); c["goi_gemini"] = het
x = cau("Nhiều lựa chọn", kd, {"may": "B", "gq": "B"})
try: C.cuu_file([x], None, c); kiem("hết hạn mức được ném lên", False)
except HetHan: kiem("hết hạn mức được ném lên, câu giữ nguyên", x["bat_dong"] == [kd])

print("7. Phương án, trùng, hình, bậc 2")
kiem("(A) … (D)", C.dem_nhan_rong("TN", "", "(A) 1 (B) 2 (C) 3 (D) 4") == 4)
kiem("A/ B/ C/ D/", C.dem_nhan_rong("TN", "", "A/ 1\nB/ 2\nC/ 3\nD/ 4") == 4)
kiem("[a] [b] [c] [d] của câu đúng sai", C.dem_nhan_rong("DS", "", "[a] x [b] y [c] z [d] t") == 4)
kiem("thiếu C → 0", C.dem_nhan_rong("TN", "", "(A) 1 (B) 2 (D) 4") == 0)
kiem("chữ thường trong câu không bị nhận nhầm", C.dem_nhan_rong("TN", "Đặt vào hai đầu AB, CD hiệu điện thế", "") == 0)
co(); a = D.dem_phuong_an("TN", "", "A/ 1 B/ 2 C/ 3 D/ 4"); co(CUU_DEM_PA=True); kiem("nối với dem_phuong_an, tắt cờ thì như cũ", a < 4 and D.dem_phuong_an("TN", "", "A/ 1 B/ 2 C/ 3 D/ 4") == 4)
kiem("khác hình cùng file", C.khac_hinh("images/khong_co_a.png", "images/khong_co_b.png", True) and not C.khac_hinh("images/a.png", "images/a.png", True) and not C.khac_hinh("", "images/b.png", True) and not C.khac_hinh("images/a.png", "images/b.png", False))
kiem("trùng với câu đã bị Loại", C.trung_voi_cau_bi_loai(" 24/11] Trùng hẳn câu C-9; x", {"C-9": "Loại"}) and not C.trung_voi_cau_bi_loai("Trùng hẳn câu C-9", {"C-9": "AI duyệt"}))
co(CUU_LOAI_BAC2=True); kiem("bậc 2: bất đồng → thử lại; ngoài CT / trùng / thiếu phương án → không", C.loai_cuu_duoc_bac2("HDC gốc A, máy giải B") and not any(C.loai_cuu_duoc_bac2(s) for s in ("Ngoài chương trình 2018", "Trùng hẳn câu X", "Thiếu phương án (3/4)")))

print("8. Đo độ chính xác, thống kê")
kiem("sai 2 → TAT; 7 đúng 1 sai → TAT; 10 đúng 1 sai → BAT; quá ít → giữ", [C.danh_gia_do_chinh_xac(*t)[0] for t in ((20, 2), (7, 1), (10, 1), (2, 0))] == ["TAT", "TAT", "BAT", ""])
class WorksheetNotFound(Exception): pass
class Tab:
    def __init__(s, h=8): s.o = {}
    def col_values(s, n): return s.cot.get(n, [])
    def update(s, range_name, values, **k): s.o[range_name] = values
class Kho:
    def __init__(s, **t): s.t = t
    def worksheet(s, ten):
        if ten not in s.t: raise WorksheetNotFound(ten)
        return s.t[ten]
    def add_worksheet(s, ten, **k): s.t[ten] = Tab(); s.t[ten].cot = {1: ["Ngày"]}; return s.t[ten]
t = Tab(); t.cot = {8: ["Cứu", "BAT", "TAT", ""]}
kiem("trạng thái lấy dòng cuối có BAT/TAT; chưa có tab → không tắt", C.doc_trang_thai(Kho(DoChinhXac=t)) and not C.doc_trang_thai(Kho()))
k = Kho(); d = [["Mã câu", "Kiểm tra", "Trạng thái duyệt"], ["1", "[5 tầng 1/1] Trùng hẳn câu 9", "Loại"], ["2", "", "Loại"], ["3", "[5 tầng 1/1] HDC gốc A, máy giải B", "Loại"], ["4", "", "AI duyệt"]]
C.ghi_thong_ke_loai(k, d, {"Kiểm tra": 1, "Trạng thái duyệt": 2}, "26/12/2026")
kiem("thống kê: 3 câu Loại, 1 trùng, 1 bất đồng, 1 khác", k.t["ThongKeLoai"].o["A2"] == [["26/12/2026", 3, 1, 0, 0, 0, 0, 0, 1, 1]])

co()
print("\n" + ("❌ %d ca sai: %s" % (len(LOI), "; ".join(LOI)) if LOI else "TẤT CẢ ĐẠT"))
sys.exit(1 if LOI else 0)
