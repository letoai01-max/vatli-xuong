"""kiem_thu_du_phong.py – [27/12/2026] khoá dự phòng: Tavily cho tìm kiếm, Cloudflare cho ảnh minh hoạ. Không mạng, không khoá thật."""
import os as _os; _os.environ["SO_HET_LUOT"] = "0"      # [28/12] bài này kiểm phần không có sổ chung; sổ chung: kiem_thu_so_het_luot.py
import base64, json, os, sys, tempfile
for t in [t for t in os.environ if t.startswith(("GEMINI_", "OPENROUTER", "GROQ", "META_", "CLOUDFLARE", "CF_", "CFG_", "TAVILY", "BRAVE", "MODEL_T"))]: del os.environ[t]
os.environ["GEMINI_API_KEY"] = "G0"
import tavily_xuong as TV, tim_kiem as TK, cf_ai as C0, cloudflare_xuong as CF, tao_de as T, el_ai as EA, quota_xuong as Q
hong = []


def kt(ten, dung, them=""):
    print(("✅ " if dung else "❌ ") + ten + ("" if dung else " %s" % (them,))); dung or hong.append(ten)


class R:
    def __init__(s, ma, d): s.status_code, s.d, s.text, s.headers = ma, d, json.dumps(d), {}
    def json(s): return s.d


goi, TRA = [], {}
def post_tv(url, **k): goi.append((url, k)); return TRA["tv"]
KQ = R(200, {"results": [{"url": "https://vinmec.com/a", "title": "Máy khử rung", "content": "Tụ điện của máy khử rung có điện dung khoảng 32 μF. Máy rất phổ biến."}, {"url": "javascript:x", "title": "", "content": "1"}]})
class RQ:                                       # requests riêng của tavily, không đụng mô-đun khác
    RequestException = TV.requests.RequestException
    post = staticmethod(post_tv)
    @staticmethod
    def get(url, **k): xem.append(url); return TRA["usage"]
xem = []; TRA["usage"] = R(500, {})
TV.requests = RQ
def moi(khoa="bi-mat-tv"): os.environ["TAVILY_API_KEY"] = khoa; TV.dat_lai(); goi.clear(); xem.clear()

moi(""); TRA["tv"] = KQ; kt("thiếu khoá: không gọi mạng", TV.tim("x") == [] and not goi)
moi(); k = TV.tim("x"); kt("tìm: đúng địa chỉ, bỏ link lạ", len(k) == 1 and goi[0][0] == "https://api.tavily.com/search" and goi[0][1]["json"]["search_depth"] == "basic", k)
moi(); [TV.tim("x%d" % i) for i in range(30)]; kt("trần 12 lượt mỗi lần chạy", len(goi) == 12, len(goi))
moi(); TRA["tv"] = R(432, {}); TV.tim("x"); TV.tim("y"); kt("hết lượt tháng: gọi một lần rồi thôi", len(goi) == 1)
moi(); TRA["tv"] = R(401, {}); TV.tim("x"); TV.tim("y"); kt("khoá sai: gọi một lần rồi thôi", len(goi) == 1)
moi(); os.environ["TAVILY"] = "0"; kt("công tắc tắt", not TV.san_sang()); del os.environ["TAVILY"]
# [28/12/2026] giữ nhịp tháng, không hỏi trùng, chọn trích đoạn sát chủ đề bằng Cloudflare
import datetime as dt
N = lambda con, ngay: TV._tran_theo_nhip(con, dt.date(2026, 12, ngay))
kt("nhịp tháng: đầu tháng còn nhiều thì đủ 12, gần cạn thì giảm, hết thì 0", [N(1000, 1), N(200, 11), N(20, 11), N(2, 11), N(0, 11), N(500, 31)] == [12, 10, 3, 2, 0, 12], [N(1000, 1), N(200, 11), N(20, 11), N(2, 11), N(0, 11), N(500, 31)])
TRA["tv"] = KQ
moi(); TRA["usage"] = R(200, {"key": {"usage": 998, "limit": 1000}, "account": {"plan_usage": 10, "plan_limit": 1000}}); [TV.tim("y%d" % i) for i in range(9)]
kt("tháng còn 2 lượt: chỉ gọi 2, hỏi hạn mức một lần", len(goi) == 2 and len(xem) == 1, (len(goi), len(xem)))
moi(); TRA["usage"] = R(200, {"key": {"usage": 5, "limit": None}, "account": None}); [TV.tim("z%d" % i) for i in range(20)]; kt("dữ liệu hạn mức lạ: giữ trần 12", len(goi) == 12, len(goi))
TRA["usage"] = R(500, {})
moi(); a = TV.tim("cùng câu"); a.append("sửa"); b = TV.tim("cùng câu"); kt("cùng một câu chỉ tốn 1 lượt", len(goi) == 1 and len(b) == 1); kt("không lấy mạng xã hội", "facebook.com" in goi[0][1]["json"]["exclude_domains"])
BA = R(200, {"results": [{"url": "https://%s.vn/x" % t, "content": c} for t, c in (("lac", "Giá vé xem phim khoảng 90 nghìn đồng một người."), ("sat", "Tụ điện của máy khử rung có điện dung 32 μF."))]})
TRA["tv"] = BA; moi(); kt("không có Cloudflare: giữ thứ tự của Tavily", TV.so_lieu(["Tụ điện"])[1] == ["lac.vn", "sat.vn"])
os.environ["CF_API_TOKEN"], os.environ["CF_ACCOUNT_ID"] = "k", "a" * 32; CF.dat_lai(); C0.dat_lai(); nhung_that = C0.nhung
C0.nhung = lambda ds, model=None: [[1.0, 0.0] if "Tụ" in d else [0.0, 1.0] for d in ds]
moi(); kt("có Cloudflare: trích đoạn sát chủ đề lên trước", TV.so_lieu(["Tụ điện"])[1] == ["sat.vn", "lac.vn"])
def nhung_hong(*a, **k): raise C0.HetNganSach("hết")
C0.nhung = nhung_hong; moi(); kt("  Cloudflare hết ngân sách: vẫn có số liệu", TV.so_lieu(["Tụ điện"])[1] == ["lac.vn", "sat.vn"]); C0.nhung = nhung_that
# sổ neuron chung: việc ban ngày không ăn vào phần của chỉ mục ngữ nghĩa
doc = []
class Kho: open_by_key = staticmethod(lambda i: "kho")
def bat_dau_gia(kho, dung=3480): doc.append(kho); C0._TT.update(da_dung_truoc=dung, giai_truoc=dung, da_doc_so=True)
nho = (T.X.ket_noi, C0.bat_dau); T.X.ket_noi = lambda: (Kho, None, ""); C0.bat_dau = bat_dau_gia; os.environ["GOOGLE_CREDENTIALS"] = "{}"
CF.dat_lai(); C0.dat_lai(); s1 = [CF.san_sang() for _ in range(3)]; kt("sổ chung báo đã dùng hết phần giải: dừng, chỉ đọc sổ một lần, còn đủ phần nhúng", s1 == [False] * 3 and doc == ["kho"] and C0.con_lai("nhung") > 5000, (s1, doc))
doc.clear(); C0.bat_dau = lambda k: bat_dau_gia(k, 200); CF.dat_lai(); C0.dat_lai(); kt("sổ chung còn nhiều: dùng bình thường", CF.san_sang() and len(doc) == 1)
def ket_noi_hong(): raise RuntimeError("x")
T.X.ket_noi = ket_noi_hong; CF.dat_lai(); C0.dat_lai(); kt("không đọc được sổ: chạy như trước", CF.san_sang())
doc.clear(); T.X.ket_noi = lambda: (Kho, None, ""); os.environ["CF_DOC_SO"] = "0"; CF.dat_lai(); C0.dat_lai(); kt("CF_DOC_SO = 0: không đọc sổ", CF.san_sang() and not doc); del os.environ["CF_DOC_SO"], os.environ["GOOGLE_CREDENTIALS"]
T.X.ket_noi, C0.bat_dau = nho; del os.environ["CF_API_TOKEN"], os.environ["CF_ACCOUNT_ID"]; CF.dat_lai(); C0.dat_lai()

# [28/12/2026] nhiều khoá: khoá hỏng thì sang khoá kế; HẾT LƯỢT thì dừng, không chuyển tài khoản
def dat(**k):
    for t in [t for t in os.environ if t.startswith(("TAVILY_API", "CLOUDFLARE_", "CF_A"))]: del os.environ[t]
    os.environ.update(k); TV.dat_lai(); CF.dat_lai(); C0.dat_lai(); goi.clear(); xem.clear()
ai = lambda: [k["headers"]["Authorization"][7:] for _, k in goi]
dat(TAVILY_API_KEY="a", TAVILY_API_KEY2="c", TAVILY_API_KEY_1="b", TAVILY_API_KEY3="a", TAVILY_API_KEY10="d", TAVILY_API_KEY4=" "); kt("nhận khoá đánh số đúng thứ tự, bỏ khoá trống và trùng", [k for _, k in TV.ds_khoa()] == ["a", "b", "c", "d"], TV.ds_khoa())
class TRALOI:
    def __init__(s, d): s.d = d
def post_nhieu(url, **k):
    goi.append((url, k)); return TRA["tv"].d.get(k["headers"]["Authorization"][7:], KQ)
RQ.post = staticmethod(post_nhieu)
dat(TAVILY_API_KEY="a", TAVILY_API_KEY1="b"); TRA["tv"] = TRALOI({}); TV.tim("q1"); TV.tim("q2"); kt("khoá chính tốt: không đụng khoá dự phòng", ai() == ["a", "a"], ai())
dat(TAVILY_API_KEY="a", TAVILY_API_KEY1="b"); TRA["tv"] = TRALOI({"a": R(401, {})}); r = TV.tim("q1"); TV.tim("q2"); kt("khoá chính hỏng: sang khoá dự phòng, không quay lại", len(r) == 1 and ai() == ["a", "b", "b"], ai())
dat(TAVILY_API_KEY="a", TAVILY_API_KEY1="b"); TRA["tv"] = TRALOI({"a": R(432, {})}); r = TV.tim("q1"); TV.tim("q2"); kt("khoá chính hết lượt tháng: dừng, KHÔNG chuyển tài khoản", r == [] and ai() == ["a"], ai())
dat(TAVILY_API_KEY="a", TAVILY_API_KEY1="b"); TRA["tv"] = TRALOI({"a": R(401, {}), "b": R(401, {})}); TV.tim("q1"); TV.tim("q2"); kt("mọi khoá hỏng: mỗi khoá hỏi một lần rồi thôi", ai() == ["a", "b"], ai())
RQ.post = staticmethod(post_tv)
cfg_, tl = [], {}
def post_cfn(url, headers=None, data=None, timeout=None, **k):
    t = headers["Authorization"][7:]; cfg_.append((t, url.split("/accounts/")[1].split("/")[0])); return tl.get(t, R(200, {"result": {"data": [[1.0]]}, "success": True}))
class RC0:
    RequestException = C0.requests.RequestException
    post = staticmethod(post_cfn)
C0.requests = RC0; K2 = dict(CLOUDFLARE_API_TOKEN="t0", CLOUDFLARE_ACCOUNT_ID="A0", CLOUDFLARE_API_TOKEN1="t1", CLOUDFLARE_ACCOUNT_ID1="A1", CLOUDFLARE_API_TOKEN_2="t2")
dat(**K2); kt("Cloudflare: mỗi token đi với tài khoản cùng số, thiếu thì dùng tài khoản chính", C0.ds_khoa() == [("CLOUDFLARE_API_TOKEN", "t0", "A0"), ("CLOUDFLARE_API_TOKEN1", "t1", "A1"), ("CLOUDFLARE_API_TOKEN2", "t2", "A0")], C0.ds_khoa())
C0.nhung(["x"]); kt("  khoá chính tốt: không đụng khoá dự phòng", cfg_ == [("t0", "A0")], cfg_)
dat(**K2); cfg_.clear(); tl["t0"] = R(401, {"errors": [{"code": 10000, "message": "Authentication error"}]}); C0.nhung(["x"]); C0.nhung(["y"])
kt("  khoá chính hỏng: sang khoá kế, ghi sổ đúng tên khoá", cfg_ == [("t0", "A0"), ("t1", "A1"), ("t1", "A1")] and C0.nhan("m").endswith("[CLOUDFLARE_API_TOKEN1]"), cfg_)
dat(**K2); cfg_.clear(); tl["t0"] = R(429, {"errors": [{"code": 4006, "message": "daily free allocation"}]})
try: C0.nhung(["x"]); e = None
except C0.HetNganSach as x: e = x
kt("  khoá chính hết hạn mức ngày: dừng, KHÔNG chuyển tài khoản", e is not None and cfg_ == [("t0", "A0")] and C0._TT["het_ngay"], cfg_)
dat(**K2); cfg_.clear(); tl["t0"] = R(403, {"errors": [{"code": 5018, "message": "model requires paid plan"}]})
try: C0.nhung(["x"])
except RuntimeError: pass
kt("  lỗi quyền của riêng model: không coi là khoá hỏng", cfg_ == [("t0", "A0")], cfg_)
dat()

nh = [k for k in Q._TONG if "tavily" in k]; kt("ghi lượt theo tên khoá, không lộ giá trị", sorted(nh) == ["xưởng tavily-search [TAVILY_API_KEY1]", "xưởng tavily-search [TAVILY_API_KEY]"], nh)

TK.time.sleep = lambda s: None; TRA["tv"] = KQ
moi(); TK.tim_ddg = lambda q: [{"url": "https://a.vn/de.pdf", "tieuDe": "đề"}]; r = TK.tim(["q1"]); kt("DuckDuckGo có kết quả: không tốn lượt Tavily", not goi and r[1] == "DuckDuckGo", r)
moi(); TK.tim_ddg = lambda q: []; r = TK.tim(["q1"]); kt("DuckDuckGo và Brave rỗng: dùng Tavily", len(goi) == 1 and r[1] == "Tavily" and r[0][0]["url"] == "https://vinmec.com/a", r)
moi(""); r = TK.tim(["q1"]); kt("không có Tavily: như cũ", r[0] == [] and r[1] == "không có", r)

viec = {"cauHinh": {"grade": "11", "subject": "Vật lí"}, "trangThai0": {"yc": {"p1": 1, "p2": 0, "p3": 0, "p4": 0}, "dm": {"p1": ["Tụ điện"]}, "vtThucTien": {"p1": [1]}}}
het = R(429, {"error": {"message": "RequestsPerDay"}})
class RT:
    RequestException = T.requests.RequestException
    post = staticmethod(lambda *a, **k: TRA["gg"])
that, T.requests = T.requests, RT
TRA["gg"] = het; moi(); T._TRA_CUU_DA_CO.clear(); T._TRA_CUU_BO_QUA.clear(); s = T.tra_so_lieu_thuc_te(viec, 1); kt("Google Search hết lượt: số liệu lấy từ Tavily, có nguồn", "32 μF" in s and "vinmec.com" in s, s)
moi(""); T._TRA_CUU_DA_CO.clear(); T._TRA_CUU_BO_QUA.clear(); kt("  không có Tavily: trả rỗng như cũ", T.tra_so_lieu_thuc_te(viec, 1) == "")
TRA["gg"] = R(200, {"candidates": [{"content": {"parts": [{"text": "a – 1 V"}]}, "groundingMetadata": {"groundingChunks": [{"web": {"title": "b.vn"}}]}}]})
moi(); T._TRA_CUU_DA_CO.clear(); T._TRA_CUU_BO_QUA.clear(); kt("  Google Search còn lượt: không đụng Tavily", T.tra_so_lieu_thuc_te(viec, 1) == "a – 1 V" and not goi)
T.requests = that

JPG = b"\xff\xd8" + b"0" * 5000; cf = []
def post_cf(url, headers=None, data=None, timeout=None, **k):
    cf.append(url)
    if "flux" in url: return TRA["flux"]
    return R(200, {"choices": [{"message": {"content": '{"en":"a pendulum"}'}, "finish_reason": "stop"}], "usage": {"prompt_tokens": 100, "completion_tokens": 50}})
class RC:
    RequestException = C0.requests.RequestException
    post = staticmethod(post_cf)
C0.requests = RC
def moi_cf(khoa="k"): os.environ["CF_API_TOKEN"], os.environ["CF_ACCOUNT_ID"] = khoa, "a" * 32; CF.dat_lai(); C0.dat_lai(); cf.clear(); sys.argv = ["trung_tam.py", "tao_de.py"]
TRA["flux"] = R(200, {"result": {"image": base64.b64encode(JPG).decode()}, "success": True})
moi_cf(); kt("tạo ảnh Cloudflare: ra JPEG, tính khoảng 100 neuron", CF.tao_anh("con lắc") == JPG and 100 <= C0.da_dung() < 115, C0.da_dung())
moi_cf(""); kt("  thiếu khoá: None", CF.tao_anh("con lắc") is None and not cf)
moi_cf(); TRA["flux"] = R(200, {"result": {"image": base64.b64encode(b"hong").decode()}}); kt("  ảnh hỏng: None", CF.tao_anh("con lắc") is None)
TRA["flux"] = R(200, {"result": {"image": base64.b64encode(JPG).decode()}})
def het_luot(*a, **k): raise T.X.HetHanMuc("hết")
T.X.goi_gemini = het_luot
for f in ("anh_wikimedia", "anh_openverse", "anh_google_cse"): setattr(T, f, lambda *a: None)
with tempfile.TemporaryDirectory() as d:
    moi_cf(); tt = {"het_ai": False}; loi = []; ra, _ = T.tim_anh_thay_the({"loai": "anhthuc", "moTa": "con lắc", "tuKhoaTimKiem": "x"}, d, "a1", loi, tt)
    kt("tao_de: Gemini hết lượt ảnh → ảnh Cloudflare", ra and open(ra, "rb").read() == JPG, loi)
    moi_cf(); ra, _ = T.tim_anh_thay_the({"loai": "hinhve", "moTa": "mạch điện", "tuKhoaTimKiem": "x"}, d, "a2", [], {"het_ai": True}); kt("  hình vẽ kĩ thuật: KHÔNG dùng Cloudflare", ra is None and not cf)
E1 = getattr(EA, "HetHanMuc")
def gem(mo_ta): raise E1("hết")
EA._tao_anh_gemini = gem; moi_cf(); kt("elearning: Gemini hết lượt ảnh → ảnh Cloudflare", EA.tao_anh_ai("con lắc") == JPG)
moi_cf("")
try: EA.tao_anh_ai("con lắc"); kt("  cả hai không được: báo HetHanMuc như cũ", False)
except E1: kt("  cả hai không được: báo HetHanMuc như cũ", True)
EA._tao_anh_gemini = lambda m: b"GEM"; moi_cf(); kt("  Gemini còn lượt: không đụng Cloudflare", EA.tao_anh_ai("x") == b"GEM" and not cf)
print("\n%s" % ("TẤT CẢ ĐẠT" if not hong else "HỎNG: %s" % hong)); sys.exit(1 if hong else 0)
