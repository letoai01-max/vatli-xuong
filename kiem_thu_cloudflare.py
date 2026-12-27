"""kiem_thu_cloudflare.py – [27/12/2026] cổng Cloudflare: thiếu khoá thì im, trần Neuron, hết lượt, thay Groq đúng model, câu cùng ý. Không cần mạng."""
import json, os, sys
for t in [t for t in os.environ if t.startswith(("GEMINI_API", "OPENROUTER", "GROQ", "META_", "CLOUDFLARE", "CFG_"))]: del os.environ[t]
import cloudflare_xuong as CF, groq_xuong as G, chi_muc_trung as CM, gan_mo_ta_anh as GM, quota_xuong as Q
hong, goi = [], []


def kt(ten, dung, them=""):
    print(("✅ " if dung else "❌ ") + ten + ("" if dung else " %s" % (them,))); dung or hong.append(ten)


class R:
    def __init__(s, ma, d): s.status_code, s.d, s.text, s.headers = ma, d, json.dumps(d), {}
    def json(s): return s.d


chat = lambda t, vao=1000, ra=1000: R(200, {"choices": [{"message": {"content": t}, "finish_reason": "stop"}], "usage": {"prompt_tokens": vao, "completion_tokens": ra}})
TRA = {}


def post(url, headers=None, data=None, timeout=None):
    b = json.loads(data); goi.append((url, b)); f = TRA["groq" if "groq.com" in url else "cf"]
    return f(b) if callable(f) else f


CF.requests.post = post; CF.time.sleep = lambda s: None; G.time.sleep = lambda s: None
TK = "a" * 32


def moi(viec="tu_giai", khoa=True, tk=TK):
    sys.argv = ["trung_tam.py", viec + ".py"]; goi.clear(); CF.dat_lai(); G._HONG.clear(); G._HET_NGAY.clear(); G._KHOA_HONG.clear()
    for k, v in (("CLOUDFLARE_API_TOKEN", "bi-mat-123" if khoa else ""), ("CLOUDFLARE_ACCOUNT_ID", tk)): os.environ[k] = v


moi(khoa=False); kt("thiếu khoá: không gọi mạng", CF.giai("x") is None and CF.hieu_nghia(["a"]) is None and not goi)
moi(); os.environ["CLOUDFLARE_AI"] = "0"; kt("công tắc tắt", not CF.san_sang()); del os.environ["CLOUDFLARE_AI"]
moi(); TRA["cf"] = chat('{"dap_an":5}'); kt("giải: đúng model, đúng địa chỉ", CF.giai("x") == '{"dap_an":5}' and goi[0][0].endswith("/accounts/%s/ai/v1/chat/completions" % TK) and goi[0][1]["model"] == "@cf/openai/gpt-oss-120b")
kt("tính Neuron theo bảng giá", abs(CF.da_dung() - 100) < .01, CF.da_dung())
TRA["cf"] = chat("{}", 0, 30000); CF.giai("x"); n = len(goi); kt("đủ trần của lượt chạy thì dừng", not CF.san_sang() and CF.giai("x") is None and len(goi) == n)
moi(); TRA["cf"] = R(429, {"errors": [{"code": 3036, "message": "You have used up your daily free allocation"}]}); CF.giai("x"); n = len(goi); kt("hết lượt ngày: gọi một lần rồi thôi", n == 1 and CF.giai("x") is None and len(goi) == n)
moi(); lan = []; TRA["cf"] = lambda b: lan.append(1) or (R(429, {"errors": [{"code": 3040}]}) if len(lan) == 1 else chat("{}")); kt("quá tải: thử lại một lần", CF.giai("x") == "{}" and len(lan) == 2)
moi(); TRA["cf"] = lambda b: R(400, {"errors": [{"message": "bad"}]}) if "reasoning_effort" in b else chat("{}"); kt("model không nhận tham số thì bỏ tham số", CF.giai("x") == "{}")
moi(); TRA["cf"] = R(403, {}); CF.giai("x"); kt("khoá sai quyền: dừng cả lượt", not CF.san_sang())
moi(tk="sai"); kt("mã tài khoản sai dạng: không gọi", CF.giai("x") is None and not goi)
CF.requests.get = lambda *a, **k: R(200, {"result": [{"id": "b" * 32}]}); moi(tk=""); TRA["cf"] = chat("{}"); CF.giai("x"); kt("tự tìm mã tài khoản khi chỉ có một", "b" * 32 in goi[0][0])
CF.requests.get = lambda *a, **k: R(200, {"result": [{"id": "b" * 32}, {"id": "c" * 32}]}); moi(tk=""); kt("nhiều tài khoản: không đoán", CF.giai("x") is None and not goi)

os.environ["GROQ_API_KEY"] = "g"; DE = [{"ma": "C1", "dang": "TN", "noi_dung": "đề", "phuong_an": "A.."}]; KQ = '{"ket_qua":[{"ma_cau":"C1","dap_an":"B"}]}'
for tm in (False, True):
    G.THONG_MINH = tm; HET = R(429, {"error": {"message": "requests per day (RPD)"}})
    moi(); TRA.update(groq=HET, cf=chat(KQ)); r = G.giai_lo(DE); kt("Groq hết ngày → Cloudflare trả lời, thông minh=%s" % tm, r == ({"C1": "B"}, "openai/gpt-oss-120b"), r)
    r = G.giai_lo(DE); kt("  lượt sau vẫn dùng được", r[0] == {"C1": "B"}, r)
    moi(); r = G.giai_lo(DE, models=["qwen/qwen3.8-27b"]); kt("  phiếu cần họ khác: KHÔNG dùng Cloudflare", r == ({}, "") and not any("cloudflare" in u for u, _ in goi), r)
moi(); TRA.update(groq=chat(KQ), cf=chat("{}")); G.giai_lo(DE); kt("Groq còn lượt: không đụng Cloudflare", not any("cloudflare" in u for u, _ in goi))
moi(khoa=False); TRA["groq"] = HET; kt("không có khoá Cloudflare: Groq xử lí như cũ", G.giai_lo(DE)[0] == {})

moi("gan_mo_ta_anh"); TRA["cf"] = chat('```json\n{"soHinh":"26.1","noiDung":"Con lắc đơn dao động","bai":"Dao động","tuKhoa":["con lắc"]}\n```'); m = CF.mo_ta_anh("mô tả", "QUJD")
kt("đọc ảnh: gửi ảnh, nhận mô tả", GM.tao_mo_ta(m).startswith("Hình 26.1") and goi[0][1]["messages"][0]["content"][1]["image_url"]["url"] == "data:image/jpeg;base64,QUJD")
TRA["cf"] = chat("không phải json"); kt("đọc ảnh: JSON hỏng thì trả None", CF.mo_ta_anh("a", "QQ==") is None)


class Tab:
    row_count = 320
    def update(s, range_name, values, value_input_option): s.v = values
    def batch_clear(s, x): pass


class Kho:
    t = Tab()
    def worksheet(s, n): assert n == "TrungNghia"; return s.t


def cau(ma, van): return {"ma": ma, "van": van, "chu": CM.cum(CM.chuan_chu(van)), "dang": CM.cum(CM.chuan_chu(van, bo_so=True))}


moi("chi_muc_trung"); VT = {"Thả": [1, 0, .1], "Một": [1, 0, 0], "Điện": [0, 1, 0]}
TRA["cf"] = lambda b: R(200, {"result": {"data": [VT[t.split()[0]] for t in b["text"]]}})
ds = [cau("A", "Một vật rơi tự do từ độ cao 20 m, tính thời gian rơi"), cau("B", "Thả hòn đá ở 20 m sau bao lâu nó chạm đất"), cau("C", "Điện trở tương đương của hai điện trở mắc song song là bao nhiêu"), cau("D", "Một vật rơi tự do từ độ cao 45 m, tính thời gian rơi")]
c = CM.trung_nghia(Kho(), ds, {}, "nay"); cap = {(r[0], r[1]) for r in Kho.t.v[1:]}
kt("câu cùng ý khác chữ: bắt đúng cặp, bỏ cặp đổi số đã có ở ChiMucTrung", cap == {("A", "B"), ("B", "D")}, cap); kt("  có câu tóm tắt", "2 cặp" in c, c)
kt("công tắc TRUNG_NGHIA", CM.trung_nghia(Kho(), ds, {"TRUNG_NGHIA": "tắt"}, "") == "")
nhan = [k for k in Q._TONG if "cloudflare" in k]; kt("ghi lượt theo tên khoá, không lộ giá trị", nhan and all("[CLOUDFLARE_API_TOKEN]" in k and "bi-mat" not in k for k in nhan), nhan)
print("\n%s" % ("TẤT CẢ ĐẠT" if not hong else "HỎNG: %s" % hong)); sys.exit(1 if hong else 0)
