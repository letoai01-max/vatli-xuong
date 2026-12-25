"""kiem_thu_openrouter.py – cổng OpenRouter dùng chung và các chỗ phản biện độc lập [25/12/2026]. Không gọi mạng, không cần khoá thật."""
import contextlib, io, json, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
for k in list(os.environ):
    if re.match(r"GEMINI_|OPENROUTER|CFG_OPENROUTER|OPENAI|GROQ", k): del os.environ[k]
import requests
import openrouter_xuong as OR
OR.time.sleep = lambda s: None
class R:
    def __init__(s, c, d, h=None): s.status_code, s.text, s.headers = c, d if isinstance(d, str) else json.dumps(d), h or {}
    def json(s): return json.loads(s.text)
def ok(chu, cost=0.001, model=None, fr="stop"): return lambda b: R(200, {"model": model or b["model"], "choices": [{"message": {"content": chu}, "finish_reason": fr}], "usage": {"prompt_tokens": 100, "completion_tokens": 50, "cost": cost}})
def loi(ma, msg="x", h=None): return lambda b: R(ma, {"error": {"message": msg, "code": ma}}, h)
LUNA, DS, FREE = "openai/gpt-5.6-luna", "deepseek/deepseek-v4.1-flash", "openrouter/free"
BANG = {"data": [{"id": LUNA, "pricing": {"prompt": "0.0000002", "completion": "0.0000012"}, "context_length": 1050000, "architecture": {"input_modalities": ["text", "image"]}, "supported_parameters": ["response_format", "max_tokens"]},
                 {"id": DS, "pricing": {"prompt": "0.00000013", "completion": "0.00000059"}, "context_length": 1050000, "architecture": {"input_modalities": ["text"]}, "supported_parameters": ["response_format", "temperature"]}]}
goi, kich, moi_truong = [], [], {"ngay": 0.0, "bang": BANG, "con": {}}
def post(url, headers=None, data=None, **k):
    b = json.loads(data); goi.append((headers["Authorization"][7:], b))
    f = kich.pop(0) if kich else ok('{"a": 1}')
    if isinstance(f, Exception): raise f
    return f(b)
def get(url, headers=None, **k):
    if url.endswith("/models"): return R(200, moi_truong["bang"])
    k = headers["Authorization"][7:]; d = {"usage_daily": moi_truong["ngay"], "limit_remaining": None}
    if k in moi_truong["con"]: d["free_model_daily_requests"] = {"limit": 50, "remaining": moi_truong["con"][k], "used": 0}
    return R(200, {"data": d})
requests.post, requests.get = post, get
TN = [{"role": "user", "content": "xin chào"}]
def moi(viec="tao_de", ngay=0.0, khoa=None, che_do="co_tra_phi", con=None, bang=BANG, **env):
    for k in list(os.environ):
        if k.startswith(("OPENROUTER", "CFG_OPENROUTER")): del os.environ[k]
    os.environ.update(khoa if khoa is not None else {"OPENROUTER1": "sk-or-v1-BIMATAAAA"}); os.environ.update(env); os.environ["OPENROUTER_CHE_DO"] = che_do; moi_truong.update({"bang": bang, "con": con or {}})
    sys.argv = ["trung_tam.py", viec + ".py"]; moi_truong["ngay"] = ngay; goi.clear(); kich.clear(); OR.dat_lai()
dem = 0
def kt(ten, dk, *them):
    global dem
    if not dk: raise SystemExit("✘ %s %s" % (ten, them))
    dem += 1; print("✔", ten)
buf = io.StringIO()
def goi_im(f, *a, **k):
    with contextlib.redirect_stdout(buf): return f(*a, **k)
cm = lambda *a, **k: goi_im(OR.call_model, *a, **k)

# 10 ca của mục 10 trong bản đề xuất
moi(khoa={}); r = cm("giai_doc_lap", TN)
kt("1. thiếu khoá: báo rõ, không gọi", r["trang_thai"] == "THIEU_KHOA" and not goi)
moi(khoa={"OPENROUTER1": "sk-or-A", "OPENROUTER3": "sk-or-B"}); kich[:] = [loi(401)]; r = cm("giai_doc_lap", TN); cm("giai_doc_lap", TN)
kt("2. khoá sai: bỏ khoá đó, không thử lại nó", r["ok"] and [g[0] for g in goi] == ["sk-or-A", "sk-or-B", "sk-or-B"], goi)
moi(); kich[:] = [loi(404, "No endpoints found")]; r = cm("giai_doc_lap", TN); cm("giai_doc_lap", TN)
kt("3. model bị gỡ: sang model kế và nhớ", r["ok"] and [g[1]["model"] for g in goi] == [LUNA, DS, DS], goi)
moi(OPENROUTER_MODEL_GIAI_DOC_LAP="x/khong-co," + DS); r = cm("giai_doc_lap", TN)
kt("3b. model không có trong bảng: không gửi yêu cầu", r["ok"] and [g[1]["model"] for g in goi] == [DS])
moi(); kich[:] = [loi(429), loi(429)]; r = cm("giai_doc_lap", TN)
kt("4. 429: chờ, thử lại một lần, rồi đổi model", r["model"] == DS and [g[1]["model"] for g in goi] == [LUNA, LUNA, DS])
moi(); kich[:] = [requests.ConnectTimeout()] * 9; r = cm("giai_doc_lap", TN)
kt("5. lỗi mạng: số lần thử có giới hạn", not r["ok"] and len(goi) == 4, len(goi))
kich[:] = [requests.ConnectTimeout()] * 9; goi.clear(); cm("giai_doc_lap", TN); cm("giai_doc_lap", TN)
kt("5b. ngắt mạch sau 3 lỗi liên tiếp", len(goi) == 2 and OR._TT["model_hong"].keys() == {LUNA, DS}, len(goi))
moi(); kich[:] = [ok("không phải json"), ok('```json\n{"ket_qua": []}\n```')]; r = cm("giai_doc_lap", TN, response_schema=OR.SCHEMA_GIAI)
kt("6. JSON hỏng: yêu cầu sửa đúng một lần", r["ok"] and r["json"] == {"ket_qua": []} and len(goi) == 2 and "JSON hợp lệ" in goi[1][1]["messages"][-1]["content"])
moi(); kich[:] = [ok('{"b": 1}')] * 9; r = cm("giai_doc_lap", TN, response_schema=OR.SCHEMA_GIAI)
kt("6b. sai schema mãi: trả lỗi, không lặp vô hạn", r["trang_thai"] == "SAI_DAU_RA" and len(goi) == 4, len(goi))
moi(); anh = [{"mime": "image/png", "data": "AA"}]; r = cm("giai_doc_lap", TN, attachments=anh)
kt("7. ảnh chỉ tới model đọc được ảnh", r["ok"] and goi[0][1]["model"] == LUNA and goi[0][1]["messages"][0]["content"][1]["image_url"]["url"].startswith("data:image/png"))
moi(OPENROUTER_MODEL_GIAI_DOC_LAP=DS); r = cm("giai_doc_lap", TN, attachments=anh); r2 = cm("giai_doc_lap", TN, attachments=[{"mime": "application/pdf", "data": ""}])
kt("7b. model không đọc ảnh, hoặc tệp PDF: không gửi", r["trang_thai"] == r2["trang_thai"] == "KHONG_HO_TRO" and not goi)
moi(ngay=0.60); r = cm("giai_doc_lap", TN)
kt("9. vượt trần ngày: dừng, không gọi", r["trang_thai"] == "VUOT_NGAN_SACH" and not goi, r)
moi(OPENROUTER_NGAN_SACH_LUOT="0.02"); kich[:] = [ok("a", 0.019)] * 9; cm("giai_doc_lap", TN); r = cm("giai_doc_lap", TN)
kt("9b. vượt trần mỗi lượt chạy", r["trang_thai"] == "VUOT_NGAN_SACH" and len(goi) == 1, len(goi))
moi(); r = cm("giai_doc_lap", TN, budget=0.000001); kt("9c. ngân sách riêng của tác vụ", r["trang_thai"] == "VUOT_NGAN_SACH" and not goi)
moi(ngay=0.60); r = cm("du_phong", TN); kt("9d. dự phòng: hết trần thì về model miễn phí", r["ok"] and goi[0][1]["model"] == FREE)
moi(OPENROUTER_NGAN_SACH_NGAY="nan"); r = cm("giai_doc_lap", TN); kt("9e. trần ghi sai (nan) = không tiêu", not goi)
moi(); kich[:] = [loi(402)]; r = cm("du_phong", TN); kt("402: hết tiền thì dùng model miễn phí", r["ok"] and goi[-1][1]["model"] == FREE)
moi(khoa={"OPENROUTER%d" % i: "sk-or-%d" % i for i in range(1, 6)}, OPENROUTER_MODELS=FREE); kich[:] = [loi(429, "free-models-per-day")] * 4; r = cm("du_phong", TN)
kt("429 miễn phí: xoay hết các khoá", r["ok"] and len(goi) == 5)

# Khoá, nhật kí, bảo mật
moi(khoa={"OPENROUTER1": "sk-or-1", "OPENROUTER_PROD_KEY": "sk-or-P", "OPENROUTER_TEST_KEY": "sk-or-T", "OPENROUTER_QA_KEY": "sk-or-Q", "OPENROUTER_X": "khac"})
kt("thứ tự khoá, khoá TEST không dùng khi chạy thật", [t for t, _ in OR.ds_khoa()] == ["OPENROUTER_PROD_KEY", "OPENROUTER1", "OPENROUTER_QA_KEY"] and OR.ds_khoa("giai_doc_lap")[0][0] == "OPENROUTER_QA_KEY")
os.environ["OPENROUTER_MOI_TRUONG"] = "test"; kt("chế độ test chỉ dùng khoá TEST", [t for t, _ in OR.ds_khoa()] == ["OPENROUTER_TEST_KEY"])
moi(); kich[:] = [loi(400, "bad key sk-or-v1-BIMATAAAA"), ok('{"a":1}', 0.0123)]; cm("giai_doc_lap", TN)
kt("nhật kí có chi phí thật, che khoá", OR._NHAT_KY[-1][7] == "OK" and OR._NHAT_KY[-1][12] == 0.0123 and "BIMAT" not in json.dumps(OR._NHAT_KY) + buf.getvalue(), OR._NHAT_KY)
class WS:
    def __init__(s): s.d = []
    def append_rows(s, r, **k): s.d += r
    def col_values(s, i): return s.d
class Kho:
    ws = WS()
    def worksheet(s, t): return s.ws
goi_im(OR.ghi_nhat_ky, Kho()); kt("ghi tab DinhTuyen_AI, không ghi trùng", len(Kho.ws.d) == 2 and not OR._NHAT_KY and len(Kho.ws.d[0]) == len(OR.COT_NHAT_KY))
moi(OPENROUTER_CHU_DONG="0"); kt("công tắc OPENROUTER_CHU_DONG=0", OR.giai_lo([{"ma": "1", "dang": "TN", "noi_dung": "x"}]) == ({}, "") and not goi)
moi(viec="doc_de"); kt("việc không khai báo thì không gọi chủ động", not OR.san_sang())

# 8 + 10. Phản biện khi kiểm định đề; các nguồn bất đồng thì gắn cờ
import cong_chat_luong as C
dap = lambda **k: json.dumps({"ket_qua": [{"ma_cau": m.replace("_", "."), "dap_an": d} for m, d in k.items()]})
def gia_gemini(he, nguoi, code, ms):
    if "trích xuất" in he: return '```json\n[{"so":"I.1","dang":"TN","dap_an":"A"}]\n```', "m"
    if "chép nguyên văn" in he: return '```json\n[{"so":"I.1","noi_dung":"đề bài","phuong_an":"A. B. C. D."}]\n```', "m"
    return '```json\n[{"so":"I.1","phuong_an_dung":["%s"]}]\n```' % may, "gemini-x"
class GG:
    kq = {}
    san_sang = staticmethod(lambda: True)
    giai_lo = staticmethod(lambda ds: (dict(GG.kq), "openai/gpt-oss-120b" if GG.kq else ""))
C.G = GG
def kd(m, groq, orr, **env):
    global may
    may = m; GG.kq = {"I.1": groq} if groq else {}; moi(viec="kiem_dinh_de", **env); kich[:] = [ok(dap(I_1=orr))]
    bc, tt, bb = goi_im(C.kiem_dinh, gia_gemini, "đề", "đáp án", ["m"], "m"); return bc, tt, bb
bc, tt, bb = kd("B", "", "B"); kt("8. kiểm định có ý kiến độc lập, ghi tên model", tt["nen_sua"] == 1 and "OpenRouter: " + LUNA in bc and "SỬA đáp án từ A thành B (2/3" in bb, bc)
kt("   không gửi đáp án của agent", "đáp án của" not in json.dumps(goi[0][1], ensure_ascii=False) and '"A"' not in goi[0][1]["messages"][0]["content"])
bc, tt, bb = kd("B", "A", "B"); kt("10. Groq và OpenRouter trái nhau: gắn cờ, không tự sửa", tt["nen_sua"] == 0 and "bất đồng" in bc and "SỬA" not in bb, bc)
kt("   đã có gpt-oss thì chọn model khác họ", goi[0][1]["model"] == DS, goi[0][1]["model"])
bc, tt, bb = kd("B", "B", "B"); kt("   cả hai cùng ý máy: 3/4 nguồn", "(3/4" in bb, bb)
bc, tt, bb = kd("", "A", "A"); kt("   máy chưa giải, hai model xác nhận", tt["dat"] == 1 and tt["chua_giai"] == 0, bc)
bc, tt, bb = kd("", "A", "C"); kt("   máy chưa giải, hai model trái nhau: không đạt", tt["dat"] == 0 and tt["chua_giai"] == 1, bc)
bc, tt, bb = kd("B", "B", "C", OPENROUTER_CHU_DONG="0"); kt("   tắt OpenRouter: đúng như bản cũ", "NÊN SỬA: Groq và máy" in bc and "(2/3" in bb and not goi, bc)
bc, tt, bb = kd("A", "", "C"); kt("   câu đã khớp mà OpenRouter ra khác: vẫn đạt, chỉ nhắc thầy, trừ điểm model", tt["dat"] == 1 and "thầy liếc lại" in bc and not bb and OR._TT["diem"] == {LUNA: [0, 1]}, bc)
bc, tt, bb = kd("A", "", "A"); kt("   một lượt gọi cho cả đề, cộng điểm model", len(goi) == 1 and OR._TT["diem"] == {LUNA: [1, 1]} and tt["dat"] == 1)
moi(viec="kiem_dinh_de"); kt("   đề lẫn đáp án thì không nhờ giải", C.giai_openrouter("x", "x", [{"so": "I.1", "dang": "TN"}]) == ({}, "") and not goi)

# Duyệt câu: chỉ bù câu khó Groq bỏ trống
import duyet_cau as D
D._tang4_groq_goc = lambda ds: ({"c1": "A"}, "openai/gpt-oss-120b")
moi(viec="duyet_cau"); kich[:] = [ok(dap(c1="C", c2="B"))]
bo = [{"ma": m, "dang": "TN", "muc_do": md, "noi_dung": "n", "phuong_an": "A. B."} for m, md in (("c1", "Vận dụng"), ("c2", "Vận dụng cao"), ("c3", "Nhận biết"))]
kq, _ = goi_im(D.tang4_groq, bo)
kt("duyệt câu: bù đúng câu khó còn thiếu, nhớ nguồn", kq == {"c1": "A", "c2": "B"} and D._NGUON_PHIEU == {"c2": DS} and "c3" not in goi[0][1]["messages"][0]["content"], kq)

kt("   câu Groq đã giải: thành phiếu riêng, không ghi đè", D._PHIEU_OR["c1"] == ("C", DS) and "c1" not in D._NGUON_PHIEU)
X1 = dict(bo[0], loi_nang=[], hoan=False, bc={"tu": "A", "may": "A"}); X2 = dict(bo[1], loi_nang=[], hoan=False, bc={"tu": "B", "may": "D"})
D.cham_openrouter([X1, X2]); kt("   chỉ chấm điểm khi hai nguồn khác đã khớp", OR._TT["diem"] == {DS: [0, 1]} and not D._PHIEU_OR, OR._TT["diem"])

# Dự phòng: Gemini hết lượt; việc chấm/duyệt vẫn không được thay model
import doc_de as X
X.time.sleep = lambda s: None
os.environ["GEMINI_API_KEY"] = "G"
g429 = R(429, {"error": {"message": "x", "details": "RequestsPerDay"}})
requests.post = lambda url, **k: post(url, **k) if "openrouter" in url else g429
def dp(viec, parts=None, **env):
    moi(viec=viec, **env); X.TRANG_THAI_KHOA.update({"tra_phi": False, "da_dung_tra_phi": 0, "het": set(), "hong": set(), "ngay": False, "model_het": set()})
    try: return goi_im(X.goi_gemini, {"contents": [{"role": "user", "parts": parts or [{"text": "x"}]}], "generationConfig": {}}, ["m"])[1]
    except X.HetHanMuc: return "HOAN"
kt("dự phòng: GPT qua OpenRouter", dp("tao_de") == "openrouter:" + LUNA)
kt("chấm/duyệt: không thay model", dp("duyet_cau") == dp("kiem_dinh_de") == "HOAN" and not goi)
AN = [{"inline_data": {"mime_type": "image/png", "data": "AA"}}, {"text": "đọc"}]
kt("ảnh: mặc định không gửi; bật OPENROUTER_DOC_ANH thì gửi", dp("doc_de", AN) == "HOAN" and dp("doc_de", AN, OPENROUTER_DOC_ANH="1") == "openrouter:" + LUNA)
kt("không còn gọi OpenAI trực tiếp", not any("api.openai.com" in open(f, encoding="utf-8").read() for f in os.listdir(".") if f.endswith(".py") and not f.startswith("kiem_thu")),
   [f for f in os.listdir(".") if f.endswith(".py") and "api.openai.com" in open(f, encoding="utf-8").read()])   # bỏ qua tệp kiểm thử cũ còn sót trong repo

# Giáo án: Groq không dùng được → OpenRouter, giữ đủ điều kiện nhận
import soan_giao_an as S
S._kiem_tra_cheo_groq_goc = lambda t: (t, False)
bai = "Nội dung giáo án. " * 60 + "[[HINH: {}]]"
moi(viec="soan_giao_an"); kich[:] = [ok(bai.replace("Nội", "NỘI"))]; t, da = goi_im(S.kiem_tra_cheo_groq, bai); kt("giáo án: nhận bản rà soát đủ", da and "NỘI" in t)
moi(viec="soan_giao_an"); kich[:] = [ok(bai.replace("[[HINH: {}]]", ""))] * 4; t, da = goi_im(S.kiem_tra_cheo_groq, bai); kt("giáo án: bản làm mất hình thì bỏ", not da and t == bai)
moi(viec="chuyen_de"); kich[:] = [ok('{"loi":[{"vi_tri":"a|b","van_de":"sai dấu"}]}')]; t = goi_im(OR.phan_bien, "Dao động", "nội dung"); kt("chuyên đề: phản biện thành bảng", "| a/b | sai dấu |" in t)

# ===== CHẾ ĐỘ MIỄN PHÍ (mặc định) =====
F = lambda i, ctx=262144, gia="0", anh=False: {"id": i, "pricing": {"prompt": gia, "completion": gia}, "context_length": ctx, "architecture": {"input_modalities": ["text"] + (["image"] if anh else [])}, "supported_parameters": ["response_format"], "top_provider": {"max_completion_tokens": 8000}}
ULTRA, GLM, GEMMA = "nvidia/nemotron-3-ultra-550b-a55b:free", "z-ai/glm-5.3:free", "google/gemma-4-31b-it:free"
MP = {"data": BANG["data"] + [F("liquid/lfm-3-1.7b:free"), F(GEMMA, anh=True), F(ULTRA, 1000000), F("la/model-la:free"), F(GLM, 1000000), F("scaledown/toolcall:free"), F("deepseek/bay:free", gia="0.000001")]}
mp = lambda viec="tao_de", **k: moi(viec=viec, che_do="mien_phi", bang=k.pop("bang", MP), **k)
os.environ.pop("GEMINI_API_KEY", None)
kt("cấu hình giao đi là miễn phí", json.load(open("openrouter_cau_hinh.json", encoding="utf-8"))["che_do"] == "mien_phi")
mp(); kt("đọc model miễn phí đang có; bỏ model yếu, model gắn nhãn free mà có giá", OR.ds_model("giai_doc_lap") == [GLM, ULTRA], OR.ds_model("giai_doc_lap"))
kt("   dự phòng rộng hơn, cuối là openrouter/free", OR.ds_model("du_phong")[:2] == [GLM, ULTRA] and OR.ds_model("du_phong")[-1] == FREE and GEMMA in OR.ds_model("du_phong") and "liquid/lfm-3-1.7b:free" not in OR.ds_model("du_phong"))
mp(OPENROUTER_MODEL_GIAI_DOC_LAP=LUNA, OPENROUTER_NGAN_SACH_NGAY="99", OPENROUTER_NGAN_SACH_LUOT="99"); r = cm("giai_doc_lap", TN); kt("   ghi nhầm model trả phí và trần 99 USD: vẫn không tiêu", r["trang_thai"] == "VUOT_NGAN_SACH" and not goi)
moi(che_do="linh tinh", bang=MP); kt("   chế độ ghi sai = miễn phí", OR.mien_phi() and OR.tran_ngay() == 0)
K3 = {"OPENROUTER1": "sk-or-A", "OPENROUTER3": "sk-or-B", "OPENROUTER4": "sk-or-C"}
mp(khoa=K3, con={"sk-or-A": 0, "sk-or-B": 3, "sk-or-C": 40}); [cm("giai_doc_lap", TN) for _ in range(3)]
kt("dùng khoá còn nhiều lượt nhất, bỏ khoá đã hết", [g[0] for g in goi] == ["sk-or-C"] * 3 and OR._TT["con_lai"]["OPENROUTER4"] == 37, goi)
mp(khoa=K3, con={k: 0 for k in K3.values()}); r = cm("giai_doc_lap", TN); kt("mọi khoá hết lượt ngày: không gửi gì", r["trang_thai"] == "HET_LUOT_NGAY" and not goi)
mp(khoa=K3); kich[:] = [loi(429, "Rate limit exceeded: free-models-per-day")]; cm("giai_doc_lap", TN); cm("giai_doc_lap", TN)
kt("429 hết ngày: đổi khoá, nhớ khoá đã hết", [g[0] for g in goi] == ["sk-or-A", "sk-or-B", "sk-or-B"] and {g[1]["model"] for g in goi} == {GLM}, goi)
mp(khoa=K3); kich[:] = [loi(429, "Provider returned error")]; cm("giai_doc_lap", TN); kt("429 do nhà cung cấp quá tải: đổi model, không đốt lượt các khoá khác", [(g[0], g[1]["model"]) for g in goi] == [("sk-or-A", GLM), ("sk-or-A", ULTRA)], goi)
mp(khoa=K3); kich[:] = [loi(429, "Rate limit exceeded", {"X-RateLimit-Limit": "20", "X-RateLimit-Remaining": "0"})]; cm("giai_doc_lap", TN); kt("429 theo phút: đổi khoá, không coi là hết ngày", goi[1][0] == "sk-or-B" and not OR._TT["khoa_het_ngay"])
ngu = []; OR.time.sleep = ngu.append; mp(); cm("giai_doc_lap", TN); cm("giai_doc_lap", TN); OR.time.sleep = lambda s: None
kt("giãn nhịp dưới 20 lượt/phút", len(ngu) == 1 and 3 < ngu[0] <= 3.2, ngu)
mp(viec="duyet_cau"); [cm("giai_doc_lap", TN) for _ in range(30)]; r = cm("giai_doc_lap", TN); n = len(goi); r2 = cm("du_phong", TN)
kt("việc nền dừng sau 15 lượt, dự phòng vẫn được dùng", n == 15 and r["trang_thai"] == "VUOT_SO_LUOT" and r2["ok"], n)
mp(); OR._TT["giay_cd"] = 481; r = cm("giai_doc_lap", TN); kt("đủ 8 phút thì dừng, giữ phút GitHub", r["trang_thai"] == "VUOT_SO_LUOT" and not goi)
mp(); kich[:] = [ok(json.dumps({"ket_qua": []}))] * 3; goi_im(OR.giai_lo, [{"ma": str(i), "dang": "TN", "noi_dung": "x"} for i in range(20)]); kt("gộp 10 câu một lượt; trần token theo model", len(goi) == 2 and goi[0][1]["max_tokens"] == 8000, len(goi))
mp(bang={"data": BANG["data"] + [F(GEMMA)]}); r = cm("giai_doc_lap", TN); kt("chỉ còn model cùng họ Gemini: không nhận làm ý kiến độc lập", r["trang_thai"] == "KHONG_CO_MODEL" and not goi)
mp(bang={}); kt("không tải được bảng model: dùng danh sách dự phòng", OR.ds_model("giai_doc_lap") == [ULTRA])
mp(khoa=K3); kich[:] = [loi(404, "No endpoints found matching your data policy")]; r = cm("giai_doc_lap", TN); kt("tài khoản chặn model miễn phí: chỉ cách mở, thử tài khoản khác", r["ok"] and goi[1][0] == "sk-or-B" and "settings/privacy" in buf.getvalue())
class Cham:                                                            # máy chủ nhỏ giọt khoảng trắng mãi không xong
    status_code, headers = 200, {}
    def iter_content(s, n):
        while True: dong_ho[0] += 50; yield b" "
    def close(s): pass
class Nhanh(Cham):
    def iter_content(s, n): yield '{"choices":[{"message":{"content":"{\\"a\\":'.encode(); yield '\\"đúng\\"}"}}]}'.encode()
    def json(s): return json.loads(s._content)
dong_ho = [1000.0]; that_time = OR.time.time
mp(); OR.time.time = lambda: dong_ho[0]; kich[:] = [lambda b: Cham(), lambda b: Nhanh()]; r = cm("giai_doc_lap", TN, json_mode=True); OR.time.time = that_time
kt("model nhỏ giọt: cắt đúng hạn tổng, sang model kế, không thử lại", r["ok"] and r["json"] == {"a": "đúng"} and [g[1]["model"] for g in goi] == [GLM, ULTRA] and dong_ho[0] < 1400, (r, dong_ho))
VL = "nvidia/nemotron-3.5-super-vl:free"
MP2 = {"data": MP["data"] + [F(VL, 1000000, anh=True)]}
mp(bang=MP2); kt("sở trường: suy luận / văn bản dài / đọc ảnh", OR.ds_model("giai_doc_lap")[:2] == [GLM, ULTRA] and OR.ds_model("phan_bien_chuyen_de")[0] == GLM and OR.ds_model("doc_anh") == [VL, GEMMA], OR.ds_model("doc_anh"))
mp(bang=MP2, CFG_OPENROUTER_DIEM=json.dumps({GLM: [10, 20], ULTRA: ["18", "20"]})); kt("xếp theo điểm thật; model dưới 60% bị loại khỏi việc giải", OR.ds_model("giai_doc_lap")[0] == ULTRA and GLM not in OR.ds_model("giai_doc_lap"), OR.ds_model("giai_doc_lap"))
mp(bang=MP2, CFG_OPENROUTER_DIEM=json.dumps({GLM: [2, 10]})); kt("   chưa đủ 15 câu thì chưa kết luận", OR.ds_model("giai_doc_lap")[0] == GLM)
mp(CFG_OPENROUTER_DIEM="hỏng"); kt("   điểm hỏng thì bỏ qua", OR.ds_model("giai_doc_lap")[0] == GLM)
cau = [{"ma": str(i), "dang": "TN", "noi_dung": "x"} for i in range(20)]
mp(viec="duyet_cau"); kich[:] = [ok('{"ket_qua": []}')] * 2; goi_im(OR.giai_lo, cau); kt("việc nền luân phiên model để chấm điểm", [g[1]["model"] for g in goi] == [GLM, ULTRA])
mp(viec="tu_giai"); kich[:] = [ok('{"ket_qua": []}')] * 2; goi_im(OR.giai_lo, cau); kt("   việc chính luôn dùng model tốt nhất", [g[1]["model"] for g in goi] == [GLM, GLM])
class WS2:
    def __init__(s): s.v = [["h"] * 5, [GLM, "150", "240", "", ""]]
    def get_all_values(s): return s.v
    def update(s, range_name, values, **k): s.v = values
class Kho2:
    ws, nk = WS2(), WS()
    def worksheet(s, t): return s.ws if t == OR.TAB_NANG_LUC else s.nk
mp(); cm("giai_doc_lap", TN); [OR.ghi_diem(GLM, i < 4) for i in range(5)]; goi_im(OR.ghi_nhat_ky, Kho2()); kt("cộng dồn điểm vào tab, giảm số cũ khi đã nhiều", Kho2.ws.v[1][:3] == [GLM, 79, 125], Kho2.ws.v)
mp(viec="gan_mo_ta_anh", bang=MP2); kich[:] = [ok('{"moTa": "xe lăn"}')]; k = goi_im(OR.mo_ta_anh, "mô tả", "AA"); kt("mô tả ảnh hằng đêm bằng model thị giác", k == {"moTa": "xe lăn"} and goi[0][1]["model"] == VL)
mp(viec="gan_mo_ta_anh"); kich[:] = [ok("không phải json")] * 9; kt("   không được thì trả None để dùng Gemini", goi_im(OR.mo_ta_anh, "mô tả", "AA") is None)
thu = []; S._kiem_tra_cheo_groq_goc = lambda t: (thu.append(1), (t, False))[1]
dai = "Nội dung. " * 1500; mp(viec="soan_giao_an"); kich[:] = [ok(dai.strip() + " ĐÃ SỬA")]; t, da = goi_im(S.kiem_tra_cheo_groq, dai); kt("giáo án dài: OpenRouter trước, khỏi thử Groq", da and "ĐÃ SỬA" in t and not thu)
mp(viec="soan_giao_an"); kich[:] = [loi(429, "Provider")] * 9; t, da = goi_im(S.kiem_tra_cheo_groq, dai); kt("   không được thì quay về Groq", not da and t == dai and thu == [1])

# Tự giải: máy và Groq lệch → OpenRouter làm trọng tài
import tu_giai as TG
class GG2:
    co_khoa = staticmethod(lambda: True)
    giai_lo = staticmethod(lambda ds: ({"T1": "C", "T2": "C"}, "openai/gpt-oss-120b"))
TG.G = GG2
TG.con_gio = lambda *a: True; TG.giai_trinh_bay = lambda *a, **k: {"so": "B", "_model": "gemini-x"}; TG.ghep_loi_giai = lambda *a: "lời giải"; TG.dap_an_ghi_cot = lambda *a: "B"
TG.D.tang4 = lambda ds, *a: ({"T1": {"phuong_an_dung": ["B"]}, "T2": {"phuong_an_dung": ["B"]}}, "gemini-x")
def tg(**env):
    mp(viec="tu_giai", **env); kich[:] = [ok(dap(T1="B", T2="D"))]
    return goi_im(TG.giai_lo, [{"ma": m, "dang": "tn", "noi_dung": "đề", "phuong_an": "A. B. C. D.", "goc": "", "link": []} for m in ("T1", "T2")], ["m"], None)
kq = tg(); kt("tự giải: OpenRouter cùng ý máy giải code thì nhận, ghi rõ Groq khác", kq["T1"].get("ok") and "OpenRouter, Groq ra khác (C)" in kq["T1"]["ghiChu"], kq)
kt("   ba nguồn ba đáp án: vẫn để thầy giải", not kq["T2"].get("ok") and "Cần thầy giải" in kq["T2"]["ghiChu"], kq["T2"])
kq = tg(OPENROUTER_CHU_DONG="0"); kt("   tắt OpenRouter: như cũ", not kq["T1"].get("ok") and not goi, kq["T1"])
import groq_xuong
for k in list(os.environ):
    if k.startswith("GROQ"): del os.environ[k]
os.environ.update({"GROQ_API_KEY_HAPHUONG8": "c", "GROQ_API_KEY_10": "b2", "GROQ_API_KEY_2": "b", "GROQ_API_KEY": "a", "GROQ_API_KEY_3": ""}); kt("Groq: nhận cả khoá tên chữ", groq_xuong._ds_khoa() == ["a", "b", "b2", "c"], groq_xuong._ds_khoa())
print("\nTẤT CẢ ĐẠT (%d kiểm tra)" % dem)
