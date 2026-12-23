"""kiem_thu_tim_kiem.py – bước tra số liệu bằng Google Search của tao_de (tra_so_lieu_thuc_te). Không gọi mạng, không cần khoá thật."""
import contextlib, io, json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
for k in list(os.environ):
    if k.startswith(("GEMINI_", "OPENROUTER", "OPENAI", "TIM_KIEM", "MODEL_TIM")): del os.environ[k]
os.environ.update({"GEMINI_API_KEY": "G0", "GEMINI_API_KEY_1": "G1"})
import tao_de as T
X = T.X; X.time.sleep = lambda s: None
class R:
    def __init__(s, c, d): s.status_code, s.text = c, json.dumps(d)
    def json(s): return json.loads(s.text)
def tl(chu, nguon=()):
    return R(200, {"candidates": [{"content": {"parts": [{"text": chu}]}, "groundingMetadata": {"groundingChunks": [{"web": {"title": n}} for n in nguon]}}]})
goi_ra = []
def dat(ham):
    def post(url, headers=None, data=None, **k):
        d = json.loads(data); m = url.split("models/")[1].split(":")[0]; ts = bool(d.get("tools")); goi_ra.append((headers["x-goog-api-key"], m, ts, d))
        return ham(headers["x-goog-api-key"], m, ts)
    T.requests.post = post; goi_ra.clear(); T._TRA_CUU_BO_QUA.clear(); T._TRA_CUU_DA_CO.clear(); T._xoa_dau_het_luot()
def viec(tt=True):
    return {"cauHinh": {"grade": "11", "subject": "Vật lí"}, "trangThai0": {"yc": {"p1": 1, "p2": 0, "p3": 0, "p4": 0}, "dm": {"p1": ["Tụ điện"]}, "vtThucTien": {"p1": [1]} if tt else {}}}
def soan(tt=True):
    ra = io.StringIO()
    with contextlib.redirect_stdout(ra): kq = T.soan_phan(viec(tt), 1, ["gemini-3.5-flash-lite"])
    return kq, ra.getvalue()
DE = tl('{"phan1":[{"cauHoi":"x"}]}'); HET = R(429, {"error": {"message": "RequestsPerDay"}})
loi_nhac = lambda: goi_ra[-1][3]["contents"][0]["parts"][0]["text"]
# 1. Search bằng 2.5, soạn bằng model chính KHÔNG kèm công cụ, số liệu có trong lời nhắc
dat(lambda k, m, ts: tl("Tụ máy khử rung – 32 μF", ["vinmec.com"]) if ts else DE)
(mang, model), ra = soan()
assert mang and model == "gemini-3.5-flash-lite" and [g[1:3] for g in goi_ra] == [("gemini-2.5-flash", True), ("gemini-3.5-flash-lite", False)]
assert "32 μF" in loi_nhac() and "🔎" in ra
soan(); assert sum(g[2] for g in goi_ra) == 1                       # soạn lại phần đó: không tra lại
# 2. khoá đầu hết lượt Search → khoá sau; khoá đầu vẫn được dùng để soạn
dat(lambda k, m, ts: (HET if k == "G0" else tl("a – 1 V", ["b.vn"])) if ts else DE)
soan(); assert goi_ra[-1][0] == "G0" and not goi_ra[-1][2] and "1 V" in loi_nhac()
# 3. mọi khoá hết Search → vẫn soạn được, không ném HetHanMuc
dat(lambda k, m, ts: HET if ts else DE)
(mang, _), ra = soan(); assert mang and "không tra được" in ra and "ĐÃ TRA TRÊN WEB" not in loi_nhac() and not X.TRANG_THAI_KHOA["het"]
# 4. trả lời không có nguồn web → không coi là số liệu tra được
dat(lambda k, m, ts: tl("bịa – 9 V") if ts else DE); soan(); assert "9 V" not in loi_nhac()
# 5. không có câu thực tiễn → không gọi Search
dat(lambda k, m, ts: DE); soan(False); assert not any(g[2] for g in goi_ra)
# 6. MODEL_TIM_KIEM = "-" → cách cũ (Search ngay lúc soạn)
cu, T.MODEL_TIM_KIEM = T.MODEL_TIM_KIEM, []; dat(lambda k, m, ts: DE); soan(); assert goi_ra[0][1:3] == ("gemini-3.5-flash-lite", True); T.MODEL_TIM_KIEM = cu
print("TẤT CẢ ĐẠT (kiem_thu_tim_kiem)")
