"""
kiem_thu_nc_tuong_tu.py – KIỂM THỬ nc_tuong_tu.py (tìm đề tài gần giống, Cloudflare). Không cần khoá, không gọi mạng.
Chạy: python kiem_thu_nc_tuong_tu.py   (sai một ca → thoát mã 1)
"""
import io
import os
import sys
import types
import contextlib

import nc_tuong_tu as T

LOI = []


def kiem(ten, dk):
    if not dk:
        LOI.append(ten)
    print(("✅ " if dk else "❌ ") + ten)


# ---- kiểm gói ----
goi = {"phienBan": 1, "ma": "TT_SKKN-0101-0900-ABCD", "loai": "tuong_tu",
       "truyVan": {"id": "SKKN-0101-0900-ABCD", "ten": "Xây dựng hệ thống Multi-Agent tạo học liệu Vật lí", "tomTat": "Tự động hoá soạn đề"},
       "kho": [{"id": "SK1", "ten": "Ứng dụng AI tạo đề kiểm tra Vật lí", "tomTat": "", "nguon": "Sáng kiến đã công nhận"},
               {"id": "SKKN-0101-0900-ABCD", "ten": "Xây dựng hệ thống Multi-Agent tạo học liệu Vật lí", "nguon": "Hồ sơ sáng kiến"},
               {"id": "SK2", "ten": "ứng dụng AI  tạo đề kiểm tra vật lí!", "nguon": "Sáng kiến đã công nhận"},
               {"id": "SK3", "ten": "", "tomTat": "không có tên"},
               {"id": "SK4", "ten": "Dạy bơi cho học sinh tiểu học", "nguon": "Hồ sơ sáng kiến"},
               "rác"]}
kiem("gói hợp lệ không báo lỗi", T.kiem_goi_tt(goi) == [])
kiem("gói sai loại / thiếu truyVan / kho không phải danh sách bị bắt", len(T.kiem_goi_tt({"loai": "ai_buoc", "ma": "x", "kho": {}})) == 3)
kiem("gói không phải object", T.kiem_goi_tt([1]) == ["gói không phải JSON object"])

# ---- chọn kho ----
ds = T.chon_kho(goi)
kiem("bỏ chính đề tài đang làm, mục không tên, mục không phải dict, mục trùng y hệt (không dấu, dấu câu)", [m["id"] for m in ds] == ["SK1", "SK4"])
kiem("văn bản = tên + tóm tắt, cắt ≤ 600 kí tự", T.van_ban({"ten": "A", "tomTat": "x" * 2000}).startswith("A. x") and len(T.van_ban({"ten": "A", "tomTat": "x" * 2000})) == 600)
g2 = dict(goi, truyVan=dict(goi["truyVan"], id=""), kho=goi["kho"] + [{"id": "SK9", "ten": "Xây dựng hệ thống Multi-Agent tạo học liệu Vật lí", "tomTat": "Tự động hoá soạn đề."}])
kiem("không có id truy vấn: mục trùng chữ với truy vấn được đánh dấu trung_y_het", [m["id"] for m in T.chon_kho(g2) if m["trung_y_het"]] == ["SK9"])
nhieu = dict(goi, kho=[{"id": str(i), "ten": "Đề tài số %d" % i} for i in range(1000)])
kiem("kho tối đa 400 mục", len(T.chon_kho(nhieu)) == T.TOI_DA_KHO)

# ---- ngân sách ----
kiem("cắt theo ngân sách: truy vấn 10 + mỗi mục 30, trần 100 → giữ 3 mục",
     len(T.cat_theo_ngan_sach([{"vb": "a"}] * 10, 100, lambda m: 10 if m is None else 30)) == 3)
kiem("trần nhỏ hơn cả truy vấn → không giữ mục nào", T.cat_theo_ngan_sach([{"vb": "a"}], 5, lambda m: 10) == [])

# ---- cosine / xếp hạng ----
kiem("cosine cùng hướng = 1, vuông góc = 0, véc-tơ 0 = 0",
     abs(T.cosine([1, 2], [2, 4]) - 1) < 1e-9 and T.cosine([1, 0], [0, 1]) == 0 and T.cosine([0, 0], [1, 1]) == 0)
m3 = [{"id": "a", "ten": "A", "nguon": "x"}, {"id": "b", "ten": "B", "nguon": "x"}, {"id": "c", "ten": "C", "nguon": "x", "trung_y_het": True}]
x = T.xep_hang([1, 0], [[0.9, 0.1], [0.1, 0.9], [0, 1]], m3, nguong=0.8)
kiem("xếp hạng: giữ mục ≥ ngưỡng và mục trùng y hệt (điểm 1.0), cao trước", [r["id"] for r in x] == ["c", "a"] and x[0]["diem"] == 1.0)
kiem("xếp hạng: tối đa toi_da mục", len(T.xep_hang([1], [[1]] * 10, [{"id": str(i), "ten": "", "nguon": ""} for i in range(10)], 0.5, 3)) == 3)

# ---- lí do bỏ qua (Meta điều phối) ----
kiem("CauHinh NC_CF_SEARCH = false → bỏ qua trước mọi thứ", "CauHinh" in T.ly_do_bo_qua(True, frozenset(), {"NC_CF_SEARCH": "FALSE"}))
kiem("Meta cho khoá CLOUDFLARE_API_TOKEN nghỉ → bỏ qua", "Meta" in T.ly_do_bo_qua(True, frozenset({"CLOUDFLARE_API_TOKEN"}), {}))
kiem("thiếu khoá → bỏ qua", "chưa có" in T.ly_do_bo_qua(False, frozenset(), {}))
kiem("đủ điều kiện → chạy", T.ly_do_bo_qua(True, frozenset({"GEMINI_API_KEY_2"}), {"NC_CF_SEARCH": "true"}) == "")

# ---- lõi chạy với nhúng giả ----
VT = {"Xây": [1, 0, 0], "Ứng": [0.95, 0.3, 0], "Dạy": [0, 0, 1]}
nhung_gia = lambda ds: [VT[s.split()[0]] for s in ds]
kq = T.chay(goi, nhung_gia, lambda vb: 1.0, 300)
kiem("lõi: so 2 mục, trả mục gần nghĩa (SK1), bỏ mục khác nghĩa (SK4)", kq["soSoSanh"] == 2 and [r["id"] for r in kq["ganGiong"]] == ["SK1"])
kiem("lõi: ngưỡng lạ → mặc định; ngưỡng bị kẹp 0.5–0.99", T.chay(dict(goi, nguong="abc"), nhung_gia, lambda vb: 1, 300)["nguong"] == T.NGUONG_MAC_DINH
     and T.chay(dict(goi, nguong=0.1), nhung_gia, lambda vb: 1, 300)["nguong"] == 0.5)
kiem("lõi: kho rỗng → không gọi Cloudflare, báo lí do", T.chay(dict(goi, kho=[]), lambda ds: 1 / 0, lambda vb: 1, 300)["boQua"] != "")
try:
    T.chay(goi, lambda ds: [[1, 0, 0]], lambda vb: 1, 300)
    kiem("lõi: số véc-tơ không khớp → ném lỗi", False)
except RuntimeError:
    kiem("lõi: số véc-tơ không khớp → ném lỗi", True)


# ---- main với mô-đun giả (không mạng) ----
class HetNganSach(Exception):
    pass


def mo_dun_gia(co_khoa=True, nghi=frozenset(), nut=None, nhung=None):
    ghi = []
    so = {"bat_dau": 0, "ghi_so": 0, "quota": 0}

    class Phien:
        def __init__(self, drive, kq_id, goi):
            self.phan_tram, self.buoc = 0, ""

        def ghi(self, tt, ep=False, **k):
            ghi.append((tt, k))

        def loi(self, s):
            ghi.append(("LOI", {"loi": s}))

    G = types.SimpleNamespace(doc_json_drive=lambda d, i: dict(goi), Phien=Phien)
    dung = {"n": 0.0}

    def _nhung(ds, model):
        if nhung:
            return nhung(ds)
        dung["n"] += 2.5
        return nhung_gia(ds)

    CF = types.SimpleNamespace(co_khoa=lambda: co_khoa, HetNganSach=HetNganSach, _bien=lambda t, d="": d, nhung=_nhung,
                               uoc_neuron=lambda m, t: 0.1, uoc_token=lambda s: 5, ten_ngan=lambda m: m.split("/")[-1],
                               da_dung=lambda: dung["n"], bat_dau=lambda k: so.__setitem__("bat_dau", so["bat_dau"] + 1),
                               ghi_so=lambda k: so.__setitem__("ghi_so", so["ghi_so"] + 1))
    Q = types.SimpleNamespace(khoa_nghi=lambda: nghi, ghi_sheet=lambda k: so.__setitem__("quota", so["quota"] + 1))

    class Ws:
        def get_all_values(self):
            return [["Khoá", "Giá trị"]] + [[k, v] for k, v in (nut or {}).items()]

    class Kho:
        def worksheet(self, ten):
            return Ws()

    DC = types.SimpleNamespace(ID_KHO_CHUNG="x")
    sys.modules.update({"cf_ai": CF, "giao_thuc": G, "quota_xuong": Q, "de_cuong": DC})
    T.ket_noi = lambda: (types.SimpleNamespace(open_by_key=lambda k: Kho()), None)
    os.environ.update({"GOI_ID": "g", "KQ_ID": "k"})
    return ghi, so


def chay_main():
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        T.main()
    return buf.getvalue()


ghi, so = mo_dun_gia()
out = chay_main()
xong = [k for t, k in ghi if t == "XONG"]
kiem("main: chạy thật → XONG có ganGiong, model, neuron; ghi sổ neuron + Quota_SuDung một lần",
     xong and xong[-1]["ganGiong"] and xong[-1]["model"] == "bge-m3" and xong[-1]["neuron"] == 2.5 and so == {"bat_dau": 1, "ghi_so": 1, "quota": 1})
kiem("main: nhật ký không in tên đề tài", "Multi-Agent" not in out and "kiểm tra Vật lí" not in out)

ghi, so = mo_dun_gia(nghi=frozenset({"CLOUDFLARE_API_TOKEN"}))
out = chay_main()
kiem("main: Meta cho nghỉ → XONG rỗng + boQua, không gọi Cloudflare, không ghi sổ",
     ghi[-1][0] == "XONG" and ghi[-1][1]["ganGiong"] == [] and "Meta" in ghi[-1][1]["boQua"] and so["bat_dau"] == 0 and so["ghi_so"] == 0)

ghi, so = mo_dun_gia(co_khoa=False)
chay_main()
kiem("main: thiếu khoá → XONG rỗng + boQua (Apps Script hiện lí do)", ghi[-1][0] == "XONG" and "chưa có" in ghi[-1][1]["boQua"])

ghi, so = mo_dun_gia(nut={"NC_CF_SEARCH": "false"})
chay_main()
kiem("main: CauHinh tắt → XONG rỗng + boQua", ghi[-1][0] == "XONG" and "CauHinh" in ghi[-1][1]["boQua"])


def het(ds):
    raise HetNganSach("chạm trần")


ghi, so = mo_dun_gia(nhung=het)
chay_main()
kiem("main: hết trần neuron → XONG rỗng + boQua, vẫn ghi sổ", ghi[-1][0] == "XONG" and "neuron" in ghi[-1][1]["boQua"] and so["ghi_so"] == 1)


def hong(ds):
    raise RuntimeError("HTTP 500")


ghi, so = mo_dun_gia(nhung=hong)
chay_main()
kiem("main: Cloudflare lỗi khác → LOI (Apps Script báo, hồ sơ không ảnh hưởng), vẫn ghi sổ", ghi[-1][0] == "LOI" and so["ghi_so"] == 1)

goc = dict(goi)
goi["loai"] = "ai_buoc"
ghi, so = mo_dun_gia()
chay_main()
kiem("main: gói sai → LOI ngay, không gọi gì", ghi[-1][0] == "LOI" and so["bat_dau"] == 0)
goi.update(goc)

if LOI:
    print("\n❌ %d ca sai: %s" % (len(LOI), "; ".join(LOI)))
    sys.exit(1)
print("\n✅ Tất cả ca kiểm thử nc_tuong_tu đạt.")
