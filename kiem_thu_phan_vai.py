"""kiem_thu_phan_vai.py – [26/12/2026] model giỏi dùng hết trên mọi khoá trước; việc số lượng lớn không đụng model giỏi. Không cần mạng."""
import os as _os; _os.environ["SO_HET_LUOT"] = "0"      # [28/12] bài này kiểm phần không có sổ chung; sổ chung: kiem_thu_so_het_luot.py
import json, os, sys
for t in [t for t in os.environ if t.startswith(("GEMINI_API", "OPENROUTER", "GROQ", "META_", "PHAN_VAI", "CFG_"))]: del os.environ[t]
os.environ.update({"GEMINI_API_KEY": "k0", "GEMINI_API_KEY_1": "k1", "GEMINI_API_KEY_2": "k2"})
import doc_de as X, phan_vai as PV
hong, goi, tra, ngu, han = [], [], {}, [], []
T1, T2 = PV.nhom("tinh"); N1, N2 = PV.nhom("nhieu"); GOC = ["gemini-3.5-flash-lite", "gemini-3.8-flash"]


def kiem(ten, dung):
    print(("✅ " if dung else "❌ ") + ten); dung or hong.append(ten)


class R:
    def __init__(s, ma, d): s.status_code, s.d, s.text = ma, d, json.dumps(d)
    def json(s): return s.d


OK = R(200, {"candidates": [{"content": {"parts": [{"text": "x"}]}}]}); NGAY = R(429, {"error": {"message": "PerDay"}}); PHUT = R(429, {"error": {"message": "PerMinute"}}); L503 = R(503, {"error": {"message": "qua tai"}})


def post(url, headers=None, data=None, timeout=None):
    m, k = url.split("/models/")[1].split(":")[0], headers["x-goog-api-key"]; goi.append((k, m, json.loads(data)["generationConfig"])); han.append(timeout)
    r = tra.get((k, m), tra.get(m, OK)); return r(len(goi)) if callable(r) else r


X.requests.post = post; X.time.sleep = ngu.append


def moi(viec, **tra_loi):
    sys.argv = ["trung_tam.py", viec + ".py"]; goi.clear(); tra.clear(); ngu.clear(); han.clear(); PV._DEM.update(tinh=0, da_bao=True); PV._CHAM.clear()
    X.TRANG_THAI_KHOA.update({"tra_phi": False, "da_dung_tra_phi": 0, "het": set(), "hong": set(), "ngay": False, "model_het": set()})


P = lambda: {"contents": [{"role": "user", "parts": [{"text": "a"}]}], "generationConfig": {"maxOutputTokens": 16384}}
di = lambda: [(k, m) for k, m, _ in goi]
moi("tao_de"); ds = PV.sap_xep(GOC)
kiem("tạo đề: model giỏi trước, model nhanh sau", ds == [T1, T2, N1, N2])
tra[("k0", T1)] = NGAY; kq = X._goi_gemini_theo_khoa(P(), ds)
kiem("khoá 1 hết model giỏi → khoá 2 model giỏi, KHÔNG tụt xuống lite", di() == [("k0", T1), ("k1", T1)] and kq[1] == T1)
goi.clear(); X._goi_gemini_theo_khoa(P(), ds); kiem("không gửi lại (khoá, model) đã hết ngày", di() == [("k1", T1)])
kiem("model giỏi được suy nghĩ kĩ và thêm chỗ trả lời", goi[0][2]["thinkingConfig"] == {"thinkingLevel": "medium"} and goi[0][2]["maxOutputTokens"] == 28384)
moi("tao_de"); tra[T1] = NGAY; tra[T2] = NGAY; kq = X._goi_gemini_theo_khoa(P(), ds)
kiem("mọi khoá hết model giỏi mới xuống model nhanh", kq[1] == N1 and len(goi) == 7 and goi[-1][2]["thinkingConfig"] == {"thinkingLevel": "low"} and goi[-1][2]["maxOutputTokens"] == 16384)
moi("tao_de"); tra[("k0", T1)] = PHUT; X._goi_gemini_theo_khoa(P(), ds); kiem("nghẽn phút: đổi khoá ngay, không ngủ", di()[-1] == ("k1", T1) and not ngu)
moi("doc_de"); ds = PV.sap_xep(GOC); X._goi_gemini_theo_khoa(P(), ds)
kiem("đọc đề: chỉ model nhanh, không đụng model giỏi", ds == [N1, N2] and di() == [("k0", N1)])
moi("duyet_cau"); ds = PV.sap_xep(GOC); [X._goi_gemini_theo_khoa(P(), ds) for _ in range(45)]
kiem("duyệt câu: đủ 40 lượt model giỏi thì chuyển model nhanh", sum(m == T1 for _, m in di()) == 40 and di()[-1][1] == N1)
moi("tao_de"); tra[T1] = L503; kq = X._goi_gemini_theo_khoa(P(), [T1, T2]); kiem("model quá tải: thử 2 khoá rồi sang model kế", kq[1] == T2 and len({k for k, m in di() if m == T1}) == 2)
moi("tao_de")
for m in (T1, T2, N1, N2): tra[m] = NGAY
try: X._goi_gemini_theo_khoa(P(), [T1, T2, N1, N2]); e = None
except X.HetHanMuc as x: e = x
kiem("hết sạch: báo hết NGÀY để hoãn đúng", bool(e and e.theo_ngay))
os.environ["GEMINI_API_KEY_TRA_PHI"] = "tp"; moi("tao_de")
for k in ("k0", "k1", "k2"):
    for m in (T1, T2, N1, N2): tra[(k, m)] = NGAY
X._goi_gemini_theo_khoa(P(), [T1, T2, N1, N2]); kiem("có khoá trả phí: dùng sau cùng, có đếm trần", di()[-1][0] == "tp" and X.TRANG_THAI_KHOA["da_dung_tra_phi"] == 1); del os.environ["GEMINI_API_KEY_TRA_PHI"]
# [28/12/2026] hạn chờ riêng (han_giay) cho việc soạn chuyên đề: model giỏi treo thì không mất 10 phút mỗi lần
def treo(_): raise X.requests.exceptions.ReadTimeout("read timed out")


def treo_lan_dau(n):
    if n == 1: treo(n)
    return OK


moi("chuyen_de"); ds = PV.sap_xep(GOC); X._goi_gemini_theo_khoa(P(), ds)
kiem("chuyên đề: model giỏi chờ tối đa 240 giây, vẫn suy nghĩ kĩ", di() == [("k0", T1)] and han == [240] and goi[0][2]["thinkingConfig"] == {"thinkingLevel": "medium"})
moi("chuyen_de"); tra[T1] = treo_lan_dau; kq = X._goi_gemini_theo_khoa(P(), ds)
kiem("quá hạn lần 1: vẫn model giỏi, khoá kế, suy nghĩ thấp", di() == [("k0", T1), ("k1", T1)] and kq[1] == T1 and goi[1][2]["thinkingConfig"] == {"thinkingLevel": "low"})
moi("chuyen_de"); tra[T1] = treo; kq = X._goi_gemini_theo_khoa(P(), ds)
kiem("quá hạn 2 lần: xuống model kế", kq[1] == T2 and sum(m == T1 for _, m in di()) == 2)
goi.clear(); han.clear(); X._goi_gemini_theo_khoa(P(), ds); kiem("phần sau không gọi lại model đã treo", di() == [("k0", T2)])
moi("chuyen_de"); tra[T1] = treo; tra[T2] = treo; kq = X._goi_gemini_theo_khoa(P(), ds)
kiem("cả hai model giỏi treo: model nhanh soạn tiếp, tổng chờ không quá 16 phút", kq[1] == N1 and sum(han[:-1]) == 960 and han[-1] == 600)
moi("tao_de"); X._goi_gemini_theo_khoa(P(), ds); kiem("việc không khai báo han_giay: vẫn chờ 600 giây như cũ", han == [600])
moi("tao_de"); tra[T1] = treo; X._goi_gemini_theo_khoa(P(), ds); kiem("việc khác bị treo: cách chạy không đổi", not PV._CHAM and goi[1][2]["thinkingConfig"] == {"thinkingLevel": "medium"})
os.environ["PHAN_VAI_HAN_GIAY"] = "0"; moi("chuyen_de"); X._goi_gemini_theo_khoa(P(), ds); kiem("PHAN_VAI_HAN_GIAY = 0: tắt hạn riêng", han == [600]); del os.environ["PHAN_VAI_HAN_GIAY"]
import chuyen_de as CD
CUT = R(200, {"candidates": [{"content": {"parts": [{"text": "dở"}]}, "finishReason": "MAX_TOKENS"}]})
moi("chuyen_de"); tra[T1] = lambda n: CUT if n == 1 else treo(n); chu, md = CD.goi_gemini("he", "nguoi", False, ds)
kiem("chuyên đề bị cắt cụt rồi model treo: model kế soạn tiếp, không bỏ cả bài", (chu, md) == ("x", T2))
moi("chuyen_de")
for m in ds: tra[m] = NGAY
try: CD.goi_gemini("he", "nguoi", False, ds); e = None
except X.HetHanMuc as x: e = x
kiem("chuyên đề: hết sạch hạn mức vẫn báo HetHanMuc như cũ", e is not None)
moi("viec_la"); kiem("việc chưa khai báo: giữ thứ tự cũ", PV.sap_xep(GOC) == GOC and PV.vai() is None)
os.environ["PHAN_VAI"] = "0"; moi("tao_de"); kiem("công tắc tắt: như cũ", PV.sap_xep(GOC) == GOC and PV.vai() is None); del os.environ["PHAN_VAI"]
thieu = [v for v in PV.cau_hinh()["viec"] if not os.path.exists(v + ".py")]; kiem("mọi việc trong phan_vai.json có tệp thật", not thieu)
print("\nHỎNG: " + ", ".join(hong) if hong else "\n✅ Đạt hết."); sys.exit(bool(hong))
