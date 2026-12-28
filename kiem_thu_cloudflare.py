"""kiem_thu_cloudflare.py – [27/12/2026] cổng Cloudflare: thiếu khoá thì im, trần Neuron, hết lượt, thay Groq đúng model, đọc ảnh. Không cần mạng."""
import os as _os; _os.environ["SO_HET_LUOT"] = "0"      # [28/12] bài này kiểm phần không có sổ chung; sổ chung: kiem_thu_so_het_luot.py
import json, os, sys
for t in [t for t in os.environ if t.startswith(("GEMINI_API", "OPENROUTER", "GROQ", "META_", "CLOUDFLARE", "CF_", "CFG_"))]: del os.environ[t]
import cf_ai as C0, cloudflare_xuong as CF, groq_xuong as G, trung_tam as TT, gan_mo_ta_anh as GM, quota_xuong as Q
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


C0.requests.post = post; C0.time.sleep = lambda s: None; G.time.sleep = lambda s: None
TK = "a" * 32


def moi(viec="tu_giai", khoa=True, tk=TK):
    sys.argv = ["trung_tam.py", viec + ".py"]; goi.clear(); CF.dat_lai(); C0.dat_lai(); G._HONG.clear(); G._HET_NGAY.clear(); G._KHOA_HONG.clear()
    for k, v in (("CLOUDFLARE_API_TOKEN", "bi-mat-123" if khoa else ""), ("CLOUDFLARE_ACCOUNT_ID", tk)): os.environ[k] = v


moi(khoa=False); kt("thiếu khoá: không gọi mạng", CF.giai("x") is None and not goi)
moi(); os.environ["CF_AI"] = "0"; kt("công tắc tắt", not CF.san_sang()); del os.environ["CF_AI"]
moi(); TRA["cf"] = chat('{"dap_an":5}'); kt("giải: đúng model, đúng địa chỉ", CF.giai("x") == '{"dap_an":5}' and goi[0][0].endswith("/accounts/%s/ai/v1/chat/completions" % TK) and goi[0][1]["model"] == "@cf/openai/gpt-oss-120b")
kt("tính Neuron theo bảng giá", abs(C0.da_dung() - 100) < .01, C0.da_dung())
TRA["cf"] = chat("{}", 0, 30000); CF.giai("x"); n = len(goi); kt("đủ trần của lượt chạy thì dừng", not CF.san_sang() and CF.giai("x") is None and len(goi) == n)
moi(); TRA["cf"] = R(429, {"errors": [{"code": 3036, "message": "You have used up your daily free allocation"}]}); CF.giai("x"); n = len(goi); kt("hết lượt ngày: gọi một lần rồi thôi", n == 1 and CF.giai("x") is None and len(goi) == n)
moi(); TRA["cf"] = R(429, {"errors": [{"code": 3040, "message": "Capacity temporarily exceeded"}]}); kt("quá tải tạm thời: bỏ lượt này, KHÔNG coi là hết ngày", CF.giai("x") is None and CF.san_sang())
moi(); TRA["cf"] = lambda b: R(400, {"errors": [{"message": "bad"}]}) if "reasoning_effort" in b else chat("{}"); kt("model không nhận tham số thì bỏ tham số", CF.giai("x") == "{}")
moi(); TRA["cf"] = R(403, {}); CF.giai("x"); n = len(goi); kt("khoá sai quyền: gọi một lần rồi thôi", n == 1 and CF.giai("x") is None and len(goi) == n)
moi(tk=""); kt("thiếu mã tài khoản: không gọi", CF.giai("x") is None and not goi)
moi(); os.environ["CF_API_TOKEN"], os.environ["CF_ACCOUNT_ID"] = "ten-moi", "c" * 32; TRA["cf"] = chat("{}"); CF.giai("x"); kt("tên CF_* được ưu tiên, tên CLOUDFLARE_* vẫn nhận", "c" * 32 in goi[0][0]); del os.environ["CF_API_TOKEN"], os.environ["CF_ACCOUNT_ID"]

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


class CFgia:
    da = []
    def tom_tat(): return {"goi": 2, "loi": 0}
    def ghi_so(kho): CFgia.da.append(kho)


import types
X = types.ModuleType("doc_de"); X.ID_KHO_CHUNG = "id"; X.ket_noi = lambda: (types.SimpleNamespace(open_by_key=lambda i: "KHO"), 0, 0)
cu = {k: sys.modules.get(k) for k in ("cf_ai", "doc_de")}; sys.modules.update(cf_ai=CFgia, doc_de=X); TT.CRED_OK = True; TT._ghi_not_cloudflare(); sys.modules.update({k: v for k, v in cu.items() if v})
kt("cuối lượt chạy: số neuron được ghi vào sổ chung", CFgia.da == ["KHO"], CFgia.da)
nhan = [k for k in Q._TONG if "cloudflare" in k]; kt("ghi lượt theo tên khoá, không lộ giá trị", nhan and all("[CLOUDFLARE_API_TOKEN]" in k and "bi-mat" not in k for k in nhan), nhan)
print("\n%s" % ("TẤT CẢ ĐẠT" if not hong else "HỎNG: %s" % hong)); sys.exit(1 if hong else 0)
