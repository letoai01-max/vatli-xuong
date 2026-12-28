"""kiem_thu_du_phong.py – [27/12/2026] khoá dự phòng: Tavily cho tìm kiếm, Cloudflare cho ảnh minh hoạ. Không mạng, không khoá thật."""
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
TV.requests = RQ
def moi(khoa="bi-mat-tv"): os.environ["TAVILY_API_KEY"] = khoa; TV.dat_lai(); goi.clear()

moi(""); TRA["tv"] = KQ; kt("thiếu khoá: không gọi mạng", TV.tim("x") == [] and not goi)
moi(); k = TV.tim("x"); kt("tìm: đúng địa chỉ, bỏ link lạ", len(k) == 1 and goi[0][0] == "https://api.tavily.com/search" and goi[0][1]["json"]["search_depth"] == "basic", k)
moi(); [TV.tim("x") for _ in range(30)]; kt("trần 12 lượt mỗi lần chạy", len(goi) == 12, len(goi))
moi(); TRA["tv"] = R(432, {}); TV.tim("x"); TV.tim("y"); kt("hết lượt tháng: gọi một lần rồi thôi", len(goi) == 1)
moi(); TRA["tv"] = R(401, {}); TV.tim("x"); TV.tim("y"); kt("khoá sai: gọi một lần rồi thôi", len(goi) == 1)
moi(); os.environ["TAVILY"] = "0"; kt("công tắc tắt", not TV.san_sang()); del os.environ["TAVILY"]
nh = [k for k in Q._TONG if "tavily" in k]; kt("ghi lượt theo tên khoá, không lộ giá trị", nh == ["xưởng tavily-search [TAVILY_API_KEY]"], nh)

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
