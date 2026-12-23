"""kiem_thu_openai.py – dự phòng OpenAI khi Gemini hết lượt (doc_de._goi_openai_du_phong). Không gọi mạng, không cần khoá thật."""
import contextlib, io, json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
for k in list(os.environ):
    if k.startswith(("GEMINI_", "OPENROUTER", "OPENAI", "TOI_DA_LUOT")): del os.environ[k]
os.environ.update({"GEMINI_API_KEY": "G", "OPENAI_API_KEY": "sk-A-BIMAT", "OPENAI_API_KEY_1": "sk-B", "OPENROUTER1": "sk-or-1"})
import doc_de as X
X.time.sleep = lambda s: None
class R:
    def __init__(s, c, d): s.status_code, s.text = c, json.dumps(d)
    def json(s): return json.loads(s.text)
OK = R(200, {"choices": [{"message": {"content": '```json\n{"a":1}\n```'}, "finish_reason": "stop"}]})
goi, tra = [], {}
def post(url, headers=None, data=None, **k):
    ben = "openai" if "api.openai.com" in url else "or" if "openrouter" in url else "gemini"
    khoa = headers.get("Authorization", "")[7:]; goi.append((ben, khoa, json.loads(data)))
    return tra.get(khoa) or tra.get(ben) or R(429, {"error": {"message": "x", "details": "RequestsPerDay"}})
X.requests.post = post
def chay(tools=None, **t):
    goi.clear(); tra.clear(); tra.update(t.get("tra") or {})
    X.TRANG_THAI_KHOA.update({"tra_phi": False, "da_dung_tra_phi": 0, "het": set(), "hong": set(), "ngay": False, "model_het": set()})
    X.TRANG_THAI_OPENAI.update({"da_goi": t.get("da_goi", 0), "hong": set()})
    pl = {"contents": [{"role": "user", "parts": [{"text": "trả JSON"}]}], "generationConfig": {"responseMimeType": "application/json", "maxOutputTokens": 32768}}
    if tools: pl["tools"] = tools
    ra = io.StringIO()
    with contextlib.redirect_stdout(ra):
        try: kq = X.goi_gemini(pl, ["gemini-x"])
        except X.HetHanMuc: kq = None
    return kq, [g[0] for g in goi], ra.getvalue()
kq, ben, _ = chay(tra={"openai": OK})
assert kq[1] == "openai:gpt-5.6-luna" and json.loads(kq[0]["candidates"][0]["content"]["parts"][0]["text"]) == {"a": 1} and "or" not in ben
b = goi[-1][2]; assert b["max_completion_tokens"] == 32768 and "temperature" not in b and b["response_format"]["type"] == "json_object"
kq, _, ra = chay(tra={"sk-A-BIMAT": R(401, {"error": {"code": "invalid_api_key", "message": "key sk-A-BIMAT"}}), "sk-B": OK})
assert kq and "BIMAT" not in ra, ra                                                   # sang khoá kế, không lộ khoá
kq, ben, _ = chay(tra={"openai": R(429, {"error": {"code": "insufficient_quota"}}), "or": OK})
assert kq[1].startswith("openrouter:") and ben.count("openai") == 2                    # OpenAI hết tiền → OpenRouter
assert chay()[0] is None                                                              # mọi nơi đều hết → HetHanMuc như cũ
kq, ben, _ = chay(tra={"openai": OK, "or": OK}, da_goi=40); assert "openai" not in ben and kq   # trần chi phí
assert chay(tools=[{"code_execution": {}}], tra={"openai": OK})[0] is None            # có công cụ → không dùng
os.environ["OPENAI_DU_PHONG"] = "0"; assert "openai" not in chay(tra={"openai": OK})[1]
print("TẤT CẢ ĐẠT (kiem_thu_openai)")
