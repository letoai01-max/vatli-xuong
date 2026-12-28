"""kiem_thu_goi_gemini.py – giả lập 429 theo phút / theo ngày, 404, phản hồi rỗng, khoá hỏng (400 API_KEY_INVALID) để kiểm tra de_cuong.goi_gemini / doc_de.goi_gemini.
Chạy: python kiem_thu_goi_gemini.py (không cần khoá thật). Sai kết quả mong đợi → thoát mã khác 0 (GitHub Actions báo đỏ)."""
import os as _os; _os.environ["SO_HET_LUOT"] = "0"      # [28/12] bài này kiểm phần không có sổ chung; sổ chung: kiem_thu_so_het_luot.py
import sys, types, os, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
for ten in ("gspread", "googleapiclient", "googleapiclient.http", "googleapiclient.discovery", "google", "google.oauth2", "google.oauth2.service_account"):
    try: __import__(ten)
    except ImportError:
        m = types.ModuleType(ten); m.MediaFileUpload = m.MediaIoBaseDownload = m.MediaIoBaseUpload = object
        m.build = lambda *a, **k: None; m.service_account = types.ModuleType("sa"); m.Credentials = object
        sys.modules[ten] = m
try: import sympy
except ImportError:
    sympy = types.ModuleType("sympy"); sympy.Symbol = lambda x: x; sympy.Lambda = lambda *a: None
    for n in "sqrt sin cos tan asin acos atan exp log pi E".split(): setattr(sympy, n, None)
    sys.modules["sympy"] = sympy
import requests, time
time.sleep = lambda s: print("   (ngủ %.0fs)" % s)
import doc_de as X, de_cuong as DC
assert DC.HetHanMuc is X.HetHanMuc, "khác lớp HetHanMuc"
print("OK: cùng lớp HetHanMuc")

class R:
    def __init__(s, code, body): s.status_code, s._b = code, body; s.text = json.dumps(body)
    def json(s): return s._b
def ok(t): return R(200, {"candidates": [{"content": {"parts": [{"text": t}]}, "finishReason": "STOP"}]})
def e429(kind): 
    return R(429, {"error": {"message": "Quota exceeded for metric ... %s" % kind, "details": [{"retryDelay": "3s"}]}})

def chay(ten, kich_ban, khoa, models=("m1", "m2")):
    """Chạy một kịch bản; trả (kết quả, lỗi, danh sách lượt gọi). Không tự nuốt lỗi: nơi gọi tự assert."""
    print("\n==", ten)
    for k in list(os.environ):
        if k.startswith("GEMINI_API_KEY"): del os.environ[k]
    os.environ.update(khoa)
    X.TRANG_THAI_KHOA.update({"tra_phi": False, "da_dung_tra_phi": 0, "het": set(), "hong": set(), "ngay": False, "model_het": set()})   # [19/12] mỗi kịch bản là một lượt chạy mới
    goi = []
    def post(url, headers=None, data=None, timeout=0):
        goi.append((url.split("/models/")[1].split(":")[0], headers["x-goog-api-key"]))
        return kich_ban(goi[-1], len(goi))
    requests.post = post
    kq, loi = None, None
    try:
        kq = DC.goi_gemini("he", "nguoi", False, list(models))
        print("   KQ:", kq)
    except Exception as e:
        loi = e
        print("   NÉM:", type(e).__name__, str(e)[:100])
    print("   Lượt gọi:", goi)
    return kq, loi, goi

def e400_khoa():
    return R(400, {"error": {"code": 400, "message": "API key not valid. Please pass a valid API key.", "status": "INVALID_ARGUMENT",
                             "details": [{"@type": "type.googleapis.com/google.rpc.ErrorInfo", "reason": "API_KEY_INVALID"}]}})

kq, loi, goi = chay("1. 429 theo phút → chờ rồi thử lại cùng khoá",
     lambda c, n: e429("PerMinute") if n == 1 else ok("xin chào"), {"GEMINI_API_KEY": "K1"})
assert kq == ("xin chào", "m1") and goi == [("m1", "K1"), ("m1", "K1")], (kq, goi)

kq, loi, goi = chay("2. khoá 1 hết NGÀY → sang khoá 2",
     lambda c, n: e429("PerDay") if c[1] == "K1" else ok("từ khoá 2"), {"GEMINI_API_KEY": "K1", "GEMINI_API_KEY_2": "K2"})
assert kq == ("từ khoá 2", "m1") and goi[-1] == ("m1", "K2"), (kq, goi)

kq, loi, goi = chay("3. mọi khoá miễn phí hết ngày, có khoá trả phí → dùng trả phí",
     lambda c, n: e429("PerDay") if c[1] in ("K1", "K2") else ok("trả phí"),
     {"GEMINI_API_KEY": "K1", "GEMINI_API_KEY_2": "K2", "GEMINI_API_KEY_TRA_PHI": "KP"})
assert kq == ("trả phí", "m1") and goi[-1] == ("m1", "KP"), (kq, goi)

kq, loi, goi = chay("4. hết sạch → HetHanMuc",
     lambda c, n: e429("PerDay"), {"GEMINI_API_KEY": "K1"})
assert isinstance(loi, X.HetHanMuc), loi

kq, loi, goi = chay("5. phản hồi rỗng ở model 1 → model 2",
     lambda c, n: R(200, {"candidates": [{"content": {"parts": []}, "finishReason": "SAFETY"}]}) if c[0] == "m1" else ok("model 2"),
     {"GEMINI_API_KEY": "K1"})
assert kq == ("model 2", "m2"), (kq, goi)

kq, loi, goi = chay("6. 404 model ngừng → lấy model Google gợi ý",
     lambda c, n: R(404, {"error": {"message": "models/m1 is not found. Try models/gemini-9.9-flash"}}) if c[0] == "m1" else ok("model gợi ý"),
     {"GEMINI_API_KEY": "K1"}, models=("m1",))
assert kq == ("model gợi ý", "gemini-9.9-flash"), (kq, goi)

kq, loi, goi = chay("7. khoá 1 HỎNG (400 API_KEY_INVALID) → bỏ khoá, sang khoá 2, không thử model 2 bằng khoá hỏng",
     lambda c, n: e400_khoa() if c[1] == "K1" else ok("từ khoá 2"), {"GEMINI_API_KEY": "K1", "GEMINI_API_KEY_2": "K2"})
assert kq == ("từ khoá 2", "m1") and goi == [("m1", "K1"), ("m1", "K2")], (kq, loi, goi)
assert X.TRANG_THAI_KHOA["hong"] == {"GEMINI_API_KEY"}, X.TRANG_THAI_KHOA

n0 = len(goi)
X.goi_gemini({"contents": [], "generationConfig": {}}, ["m1", "m2"])
assert goi[n0:] == [("m1", "K2")], "lượt gọi sau vẫn đụng khoá hỏng: %s" % goi[n0:]
print("\nOK 8: lượt gọi sau không đụng lại khoá hỏng")

kq, loi, goi = chay("9. mọi khoá miễn phí hỏng, không có khoá trả phí → KhoaHong (không giả làm hết hạn mức)",
     lambda c, n: e400_khoa(), {"GEMINI_API_KEY": "K1", "GEMINI_API_KEY_2": "K2"})
assert isinstance(loi, X.KhoaHong) and not isinstance(loi, X.HetHanMuc), repr(loi)

kq, loi, goi = chay("10. khoá miễn phí hỏng + khoá 2 hết NGÀY → dùng khoá trả phí",
     lambda c, n: e400_khoa() if c[1] == "K1" else (e429("PerDay") if c[1] == "K2" else ok("trả phí")),
     {"GEMINI_API_KEY": "K1", "GEMINI_API_KEY_2": "K2", "GEMINI_API_KEY_TRA_PHI": "KP"})
assert kq == ("trả phí", "m1") and goi[-1] == ("m1", "KP"), (kq, goi)

kq, loi, goi = chay("11. 400 KHÔNG liên quan khoá (thinking) vẫn xử lý như cũ, không đánh dấu khoá hỏng",
     lambda c, n: R(400, {"error": {"message": "Thinking config is not supported for this model"}}) if n == 1 else ok("đã bỏ thinking"),
     {"GEMINI_API_KEY": "K1"})
assert kq == ("đã bỏ thinking", "m1") and not X.TRANG_THAI_KHOA["hong"], (kq, X.TRANG_THAI_KHOA)
assert X.la_loi_khoa(400, "API key not valid") and X.la_loi_khoa(403, "Your API key was reported as leaked.")
assert not X.la_loi_khoa(400, "Thinking config") and not X.la_loi_khoa(429, "API key")

kq, loi, goi = chay("12. đọc đủ GEMINI_API_KEY_1 … _5, bỏ khoá trùng giá trị",
     lambda c, n: e429("PerDay") if c[1] in ("K0", "K1", "K2") else ok("từ khoá 4"),
     {"GEMINI_API_KEY": "K0", "GEMINI_API_KEY_1": "K1", "GEMINI_API_KEY_2": "K2", "GEMINI_API_KEY_3": "K0", "GEMINI_API_KEY_4": "K4", "GEMINI_API_KEY_5": "K5"}, models=("m1",))
assert [k for _, k in X.ds_khoa_mien_phi()] == ["K0", "K1", "K2", "K4", "K5"], X.ds_khoa_mien_phi()
assert kq == ("từ khoá 4", "m1"), (kq, goi)

kq, loi, goi = chay("13. [30/11] nhận mọi GEMINI_API_KEY_<số> (kể cả _6…_12), đúng thứ tự số, không lấy khoá trả phí",
     lambda c, n: e429("PerDay") if c[1] != "K12" else ok("từ khoá 12"),
     {"GEMINI_API_KEY": "K0", "GEMINI_API_KEY_12": "K12", "GEMINI_API_KEY_2": "K2", "GEMINI_API_KEY_9": "K9", "GEMINI_API_KEY_TRA_PHI": "KP"}, models=("m1",))
assert [k for _, k in X.ds_khoa_mien_phi()] == ["K0", "K2", "K9", "K12"], X.ds_khoa_mien_phi()
assert kq == ("từ khoá 12", "m1"), (kq, goi)

# ---- [15/11] phân loại HOAN theo ngày / theo phút (lỗi "gửi lại 11 lần": thông báo không có chữ "ngày" nên luôn bị coi là theo phút)
kq, loi, goi = chay("13. mọi khoá hết NGÀY, không có khoá trả phí → HetHanMuc.theo_ngay=True",
     lambda c, n: e429("PerDay"), {"GEMINI_API_KEY": "K1", "GEMINI_API_KEY_2": "K2"})
assert isinstance(loi, X.HetHanMuc) and loi.theo_ngay is True, (repr(loi), getattr(loi, "theo_ngay", None))

kq, loi, goi = chay("14. 429 theo PHÚT mãi không hết → HetHanMuc.theo_ngay=False (không hoãn cả ngày oan)",
     lambda c, n: e429("PerMinute"), {"GEMINI_API_KEY": "K1"})
assert isinstance(loi, X.HetHanMuc) and loi.theo_ngay is False, (repr(loi), getattr(loi, "theo_ngay", None))

print("\n== 15. chạm trần chi phí khoá trả phí → HetHanMuc.theo_ngay=True (chạy lại ngay chỉ tốn thêm tiền)")
X.TRANG_THAI_KHOA.update({"tra_phi": True, "da_dung_tra_phi": X.TOI_DA_LUOT_TRA_PHI, "het": {"GEMINI_API_KEY"}, "hong": set(), "ngay": True, "model_het": set()})
os.environ["GEMINI_API_KEY"] = "K1"; os.environ["GEMINI_API_KEY_TRA_PHI"] = "KP"
try:
    DC.goi_gemini("he", "nguoi", False, ["m1"]); raise SystemExit("phải ném HetHanMuc khi chạm trần trả phí")
except X.HetHanMuc as e:
    assert e.theo_ngay is True, repr(e)
    print("   NÉM đúng:", str(e)[:80])


# ---- [04/12/2026] DỰ PHÒNG OPENROUTER: Gemini hết lượt → OpenRouter, giữ cấu trúc JSON ----
def chay_or(ten, payload, tep="tao_de", loai_tru=None, tra_loi=None):
    """Mọi khoá Gemini hết NGÀY; OpenRouter giả lập. Trả (kết quả, lỗi, các body gửi OpenRouter)."""
    print("\n==", ten)
    for k in list(os.environ):
        if k.startswith(("GEMINI_API_KEY", "OPENROUTER")): del os.environ[k]
    os.environ.update({"GEMINI_API_KEY": "K1", "OPENROUTER1": "sk-or-v1-thu"})
    if loai_tru is not None: os.environ["OPENROUTER_LOAI_TRU"] = loai_tru
    X.TRANG_THAI_KHOA.update({"tra_phi": False, "da_dung_tra_phi": 0, "het": set(), "hong": set(), "ngay": False, "model_het": set()})   # [19/12] mỗi kịch bản là một lượt chạy mới
    gui = []
    def post(url, headers=None, data=None, timeout=0, **k):
        if "openrouter.ai" in url:
            gui.append(json.loads(data))
            return R(200, {"model": "x/free", "choices": [{"message": {"content": tra_loi}, "finish_reason": "stop"}]})
        return e429("PerDay")
    requests.post = post
    requests.get = lambda *a, **k: R(500, {})                          # [25/12] bảng model và hạn mức OpenRouter: không gọi mạng khi kiểm thử
    X.OR.dat_lai()
    sys.argv = ["trung_tam.py", tep + ".py"]
    try:
        kq, loi = X.goi_gemini(payload, ["m1"]), None
    except Exception as e:
        kq, loi = None, e
    print("   KQ:", kq if kq is None else kq[1], "| NÉM:", type(loi).__name__ if loi else "-", "| gửi OpenRouter:", len(gui))
    os.environ.pop("OPENROUTER_LOAI_TRU", None)
    return kq, loi, gui

SCHEMA_THU = {"type": "OBJECT", "properties": {"ds": {"type": "ARRAY", "items": {"type": "STRING"}}}, "required": ["ds"]}
def payload_json(): return {"systemInstruction": {"parts": [{"text": "HE"}]}, "contents": [{"role": "user", "parts": [{"text": "nguoi"}]}],
                            "generationConfig": {"responseMimeType": "application/json", "responseSchema": SCHEMA_THU, "temperature": 0.1, "maxOutputTokens": 1000}}

kq, loi, gui = chay_or("16. Gemini hết lượt + yêu cầu JSON có schema → OpenRouter, schema nằm trong tin nhắn hệ thống, rào ``` được gỡ",
                       payload_json(), tra_loi='```json\n{"ds": ["a"]}\n```')
assert loi is None and kq[1].startswith("openrouter:"), (loi, kq)
assert kq[0]["candidates"][0]["content"]["parts"][0]["text"] == '{"ds": ["a"]}', kq
sysmsg = gui[0]["messages"][0]
assert sysmsg["role"] == "system" and sysmsg["content"].startswith("HE") and '"type": "object"' in sysmsg["content"] and '"required": ["ds"]' in sysmsg["content"], sysmsg
assert gui[0]["response_format"] == {"type": "json_object"}

p = payload_json(); p["generationConfig"]["responseSchema"]["type"] = "OBJECT"
chay_or("16b. payload gốc không bị sửa (schema vẫn viết hoa cho Gemini)", p, tra_loi="{}")
assert p["generationConfig"]["responseSchema"]["type"] == "OBJECT" and p["systemInstruction"]["parts"][0]["text"] == "HE"

kq, loi, gui = chay_or("17. Yêu cầu chữ thường (không JSON) → OpenRouter trả nguyên văn, KHÔNG gỡ ``` trong bài",
                       {"systemInstruction": {"parts": [{"text": "HE"}]}, "contents": [{"role": "user", "parts": [{"text": "nguoi"}]}],
                        "generationConfig": {"temperature": 0.4}}, tra_loi="```python\nprint(1)\n```")
assert kq[0]["candidates"][0]["content"]["parts"][0]["text"] == "```python\nprint(1)\n```" and "response_format" not in gui[0], (kq, gui)

kq, loi, gui = chay_or("18. Có tệp/ảnh đính kèm → KHÔNG dùng OpenRouter, ném lại HetHanMuc",
                       {"contents": [{"role": "user", "parts": [{"inline_data": {"mime_type": "image/png", "data": "AA"}}, {"text": "x"}]}],
                        "generationConfig": {}}, tra_loi="{}")
assert isinstance(loi, X.HetHanMuc) and not gui, (repr(loi), gui)

kq, loi, gui = chay_or("19. Tệp chấm/duyệt (duyet_cau) bị loại trừ mặc định → HetHanMuc; OPENROUTER_LOAI_TRU=- thì được dùng",
                       payload_json(), tep="duyet_cau", tra_loi="{}")
assert isinstance(loi, X.HetHanMuc) and not gui, (repr(loi), gui)
kq, loi, gui = chay_or("19b. OPENROUTER_LOAI_TRU=- → duyet_cau cũng dùng được OpenRouter",
                       payload_json(), tep="duyet_cau", loai_tru="-", tra_loi='{"ds": []}')
assert loi is None and gui, (repr(loi), gui)

print("\nTẤT CẢ ĐẠT (15 kịch bản gọi Gemini + 6 kịch bản dự phòng OpenRouter)")
