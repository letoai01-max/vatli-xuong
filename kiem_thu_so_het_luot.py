"""kiem_thu_so_het_luot.py – [28/12/2026] sổ chung khoá hết lượt ngày + nhớ khoá nghẽn phút. Không mạng, không khoá thật."""
import json, os, sys, time
for t in [t for t in os.environ if t.startswith(("GEMINI_", "OPENROUTER", "GROQ", "META_", "CLOUDFLARE", "CF_", "CFG_", "PHAN_VAI", "SO_HET", "GOOGLE_CRED"))]: del os.environ[t]
import so_het_luot as SO, doc_de as X, groq_xuong as G, quota_xuong as Q, ve_lai_hinh as VE, phan_vai as PV
hong = []


def kt(ten, dung, them=""):
    print(("✅ " if dung else "❌ ") + ten + ("" if dung else " %s" % (them,))); dung or hong.append(ten)


class Tab:                                              # tab KhoaHetLuot giả, dùng chung giữa các "tác vụ"
    def __init__(s): s.d, s.doc = [], 0
    def append_rows(s, r, **k): s.d += [list(x) for x in r]
    def get(s, *a, **k): s.doc += 1; return [list(x[:3]) for x in s.d]
    def delete_rows(s, a, b): del s.d[a - 2:b - 1]


class R:
    def __init__(s, ma, d, h=None): s.status_code, s.d, s.text, s.headers = ma, d, json.dumps(d), h or {}
    def json(s): return s.d


class Luong:                                            # luồng phụ chạy ngay cho dễ kiểm
    def __init__(s, target=None, daemon=None, **k): s.t = target
    def start(s): s.t()
class TH: Thread = Luong; RLock, Lock = SO.threading.RLock, SO.threading.Lock
SO.threading = TH
NGAY = R(429, {"error": {"message": "GenerateRequestsPerDayPerProjectPerModel-FreeTier"}})
PHUT = R(429, {"error": {"message": "PerMinute", "x": 1}}); PHUT.text = '{"quotaId":"PerMinute","retryDelay": "30s"}'
OK = R(200, {"candidates": [{"content": {"parts": [{"text": "ok"}]}}], "usageMetadata": {}})
goi, tra, ngu = [], {"f": None}, []
def post(url, headers=None, data=None, timeout=None, **k):
    khoa = (headers or {}).get("x-goog-api-key") or (headers or {}).get("Authorization", "")[7:]
    m = url.split("/models/")[1].split(":")[0] if "/models/" in url else json.loads(data)["model"]
    goi.append((khoa, m)); return tra["f"](khoa, m)
class RQ: RequestException = X.requests.RequestException
RQ.post = staticmethod(post); X.requests = G.requests = RQ
X.time = type("T", (), {"sleep": staticmethod(lambda s: ngu.append(s)), "time": staticmethod(time.time)}); G.time = X.time
tab = Tab()


def tac_vu(moi_so=False, co_sheet=True):
    """Bắt đầu một tác vụ mới: mất sạch trí nhớ trong máy, chỉ còn sổ chung."""
    if moi_so: tab.d.clear(); tab.doc = 0
    SO._ket_thuc(); SO.dat_lai(); SO._mo_tab = (lambda: tab) if co_sheet else (lambda: None)
    X.TRANG_THAI_KHOA.clear(); X.TRANG_THAI_KHOA.update({"tra_phi": False, "da_dung_tra_phi": 0, "het": set(), "hong": set(), "ngay": False})
    G._HET_NGAY.clear(); goi.clear(); ngu.clear(); PV._DEM["tinh"] = 0


def hoi(models=("gemini-3.8-flash", "gemini-3.5-flash-lite"), **k): return X.goi_gemini(dict({"contents": [], "generationConfig": {}}, **k), list(models))


for i in range(4): os.environ["GEMINI_API_KEY" + ("_%d" % i if i else "")] = "gia-tri-%d" % i
X._goi_openrouter_du_phong = lambda p: None
for che_do, viec in (("xoay theo model", "duyet_cau.py"), ("xoay theo khoá", "viec_la.py")):
    sys.argv = [viec]; print("—", che_do, "" if bool(PV.vai()) == (viec == "duyet_cau.py") else "(!)")
    tra["f"] = lambda k, m: NGAY if m == "gemini-3.8-flash" and k != "gia-tri-3" else OK
    tac_vu(True); hoi(["gemini-3.8-flash"]); lan1 = list(goi); SO._ket_thuc()
    kt("tác vụ 1 dò ra khoá còn lượt, ghi 3 khoá hết vào sổ", len(lan1) == 4 and len(tab.d) == 3, (lan1, tab.d))
    tac_vu(); hoi(["gemini-3.8-flash"]); kt("tác vụ 2 gọi trúng ngay, không gõ khoá hết", goi == [("gia-tri-3", "gemini-3.8-flash")], goi)
    kt("sổ chỉ có tên khoá, không có giá trị", "gia-tri" not in json.dumps(tab.d) and tab.d[0][2] == "GEMINI_API_KEY", tab.d)
    os.environ["SO_HET_LUOT"] = "0"; tac_vu(); hoi(["gemini-3.8-flash"]); kt("tắt SO_HET_LUOT: y như cũ", len(goi) == 4); del os.environ["SO_HET_LUOT"]
    for r in tab.d: r[0] = time.time() - 5
    tra["f"] = lambda k, m: OK; tac_vu(); hoi(["gemini-3.8-flash"]); kt("qua giờ mở lại: dùng lại khoá đầu", goi[0][0] == "gia-tri-0", goi)
    tra["f"] = lambda k, m: NGAY; tac_vu(True)
    try: hoi()
    except X.HetHanMuc: pass
    tac_vu()
    try: hoi(); kt("mọi khoá hết: báo HetHanMuc theo ngày, 0 lượt gọi", False)
    except X.HetHanMuc as e: kt("mọi khoá hết: báo HetHanMuc theo ngày, 0 lượt gọi", e.theo_ngay and not goi, (e.theo_ngay, goi))
    tac_vu(True)
    try: hoi(tools=[{"google_search": {}}])
    except X.HetHanMuc: pass
    SO._ket_thuc(); kt("hết lượt Google Search: KHÔNG ghi nhầm là model hết lượt", tab.d == [], tab.d)

sys.argv = ["duyet_cau.py"]; print("— nghẽn theo phút")
tra["f"] = lambda k, m: PHUT if k in ("gia-tri-0", "gia-tri-1") else OK
tac_vu(True); hoi(["gemini-3.8-flash"]); hoi(["gemini-3.8-flash"]); hoi(["gemini-3.8-flash"])
kt("khoá nghẽn chỉ bị gõ một lần, các câu sau bỏ qua, không phải chờ", len(goi) == 5 and not ngu, (goi, ngu)); SO._ket_thuc()
kt("nghẽn phút không ghi vào sổ ngày", tab.d == [])
dem = {"n": 0}
def f(k, m): dem["n"] += 1; return PHUT if dem["n"] <= 4 else OK
tra["f"] = f; tac_vu(True); hoi(["gemini-3.8-flash"]); kt("mọi khoá nghẽn: chờ đúng một lần rồi gọi được", len(goi) == 5 and len(ngu) == 1 and 25 < ngu[0] < 32, (goi, ngu))

print("— Groq")
os.environ["GROQ_API_KEY"], os.environ["GROQ_API_KEY_1"] = "bi-mat-a", "bi-mat-b"; M = "openai/gpt-oss-120b"
GN = R(429, {"error": {"message": "Rate limit reached for model on requests per day (RPD): Limit 100, Used 100. Please try again in 2h7m12.5s."}})
GOK = R(200, {"choices": [{"message": {"content": "{}"}}], "usage": {}}); G.CF = None
tra["f"] = lambda k, m: GN if k == "bi-mat-a" else GOK
tac_vu(True); r = G.goi("x", models=[M]); kt("Groq hết ngày: đổi khoá ngay, không chờ", r == ("{}", M) and len(goi) == 2 and not ngu, (goi, ngu)); SO._ket_thuc()
kt("  giờ mở lại lấy theo Groq báo", len(tab.d) == 1 and abs(tab.d[0][0] - time.time() - 7632) < 5, tab.d)
tac_vu(); G.goi("x", models=[M]); kt("  tác vụ sau vào thẳng khoá còn lượt", goi == [("bi-mat-b", M)], goi)
kt("đọc thời gian Groq", [round(SO.groq_mo_lai(x) - time.time()) for x in ("try again in 45m0s", "try again in 8.2s", "try again in 350ms", "lạ")] == [2700, 600, 600, 3600])

print("— an toàn")
def no(): raise OSError("mất mạng bi-mat")
tac_vu(True); SO._mo_tab = no; tra["f"] = lambda k, m: OK; kt("Sheet hỏng: việc chính vẫn chạy", hoi(["gemini-3.8-flash"])[1] == "gemini-3.8-flash")
tac_vu(True); tab.d += [["abc", 1], [], [time.time() + 9e9, "gemini-3.8-flash", "GEMINI_API_KEY"], ["", "", ""]]; hoi(["gemini-3.8-flash"]); kt("dòng lạ trong sổ: bỏ qua", goi[0][0] == "gia-tri-0", goi)
tac_vu(True); nay = time.time(); tab.d += [[nay - 2e5, "m", "K"]] * 3500 + [[nay + 5000, "m2", "K"]]; SO.het("K", "m2"); kt("sổ dài: dọn dòng cũ, giữ dòng còn hạn", tab.d == [[nay + 5000, "m2", "K"]], len(tab.d))
h = SO.nua_dem_my(1798430000) - 1798430000; kt("giờ mở lại Gemini nằm trong 24 giờ tới", 0 < h <= 86400, h)

print("— 429 không ghi rõ loại")
MO = R(429, {"error": {"message": "You exceeded your current quota"}}); DH = {"t": 1798430000.0}
class Gio:                                              # đồng hồ giả: mỗi lượt gọi 4 giây
    time = staticmethod(lambda: DH["t"]); sleep = staticmethod(lambda s: (DH.__setitem__("t", DH["t"] + s), ngu.append(s))[0])
SO.time = X.time = Gio; sys.argv = ["duyet_cau.py"]
def mot(k, m): DH["t"] += 4; return MO if k == "gia-tri-0" else OK
tra["f"] = mot; tac_vu(True); [hoi(["gemini-3.5-flash-lite"]) for _ in range(300)]; n = sum(k == "gia-tri-0" for k, _ in goi)
kt("khoá báo 429 mãi: nghỉ dài dần, 300 câu chỉ gõ vài lần", n <= 7 and not ngu, n)

print("— mô phỏng một ngày: 24 tác vụ cách nhau 40 phút, mỗi tác vụ 40 câu, 8 khoá, trần thật của Google (5 lượt/phút, 20 lượt/ngày)")
for i in range(4, 8): os.environ["GEMINI_API_KEY_%d" % i] = "gia-tri-%d" % i
def ngay(bat):
    os.environ["SO_HET_LUOT"] = "1" if bat else "0"; tab.d.clear(); dung, gan, dem = {}, {}, {"goi": 0, "hong": 0, "lite": 0, "cho": 0.0}; DH["t"] = 1798441200.0
    def f(k, m):
        dem["goi"] += 1; lite = "lite" in m; DH["t"] += 0.5
        g = gan[(k, m)] = [t for t in gan.get((k, m), []) if t > DH["t"] - 60]
        if dung.get((k, m), 0) >= (500 if lite else 20): dem["hong"] += 1; return NGAY
        if len(g) >= (15 if lite else 5): dem["hong"] += 1; return PHUT
        g.append(DH["t"]); dung[(k, m)] = dung.get((k, m), 0) + 1; dem["lite"] += lite; DH["t"] += 4; return OK
    tra["f"] = f
    for i in range(24):
        tac_vu(); t0 = DH["t"]
        for _ in range(40): hoi(["gemini-3.8-flash", "gemini-3.6-flash", "gemini-3.5-flash-lite"])
        SO._ket_thuc(); dem["cho"] += sum(ngu); DH["t"] = max(DH["t"], t0 + 2400)
    return dem
cu, moi = ngay(False), ngay(True)
print("   trước:", cu, "\n   sau:  ", moi); kt("lượt hỏng giảm ít nhất 80%, không giảm số câu model giỏi", moi["hong"] <= cu["hong"] * 0.2 and moi["lite"] <= cu["lite"] + 5, (cu, moi))
del os.environ["SO_HET_LUOT"]; SO.dat_lai(); print("\n%s" % ("TẤT CẢ ĐẠT" if not hong else "HỎNG: %s" % hong)); sys.exit(1 if hong else 0)
