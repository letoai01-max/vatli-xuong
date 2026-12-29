"""
kiem_thu_nen_xuong.py – kiểm thử phần NỀN mà mọi việc của xưởng đi qua: thử lại Google, đóng ket_qua dở dang, giờ ở tab Agent.   [29/12/2026]
Không mạng, không khoá. In "TẤT CẢ ĐẠT" và thoát 0 khi mọi ca đạt.
"""
import datetime as dt
import json
import os
import subprocess
import sys
import tempfile

import requests
import gspread
import googleapiclient.http as H
from gspread.http_client import HTTPClient

import canh_gac as CG
import suc_khoe as SK
import thu_lai_google as TL

DAY = os.path.dirname(os.path.abspath(__file__))
loi = []


def kiem(ten, dk, them=""):
    print(("  ✅ " if dk else "  ❌ ") + ten + ((" – " + str(them)) if (them != "" and not dk) else ""), flush=True)
    if not dk:
        loi.append(ten)


# ---------- 1. Thử lại Google Sheet ----------
print("Thử lại Google")
TL._ngu = lambda s: None
TL.cai(); TL.cai()


def ph(ma):
    r = requests.Response(); r.status_code = ma
    r._content = json.dumps({"error": {"code": ma, "message": "giả lập", "status": "X"}}).encode()
    return r


class Phien:
    def __init__(self, ds): self.ds, self.goi = list(ds), 0
    def request(self, **k):
        self.goi += 1
        x = self.ds.pop(0)
        if isinstance(x, Exception): raise x
        return ph(x)


def goi(pt, ds):
    TL._da_cho[0] = 0
    c = HTTPClient.__new__(HTTPClient); c.session, c.timeout = Phien(ds), None
    try: ma = c.request(pt, "http://x").status_code
    except Exception as e: ma = type(e).__name__
    return ma, c.session.goi


kiem("GET gặp 503 rồi 429 → tự thử lại và đọc được", goi("get", [503, 429, 200]) == (200, 3))
kiem("GET rớt mạng → tự thử lại", goi("get", [requests.ConnectionError("x"), 200]) == (200, 2))
kiem("PUT (ghi đè ô) gặp 500 → thử lại", goi("put", [500, 200]) == (200, 2))
kiem("POST (thêm dòng) gặp 503 → KHÔNG thử lại, tránh ghi trùng", goi("post", [503, 200]) == ("APIError", 1))
kiem("POST rớt mạng → KHÔNG thử lại", goi("post", [requests.ConnectionError("x"), 200])[1] == 1)
kiem("POST gặp 429 (Google chưa nhận) → thử lại", goi("post", [429, 200]) == (200, 2))
kiem("403, 404 → báo ngay, không chờ", goi("get", [403, 200]) == ("APIError", 1) and goi("get", [404, 200]) == ("APIError", 1))
kiem("bận mãi → dừng sau 5 lần, vẫn báo đúng lỗi gốc", goi("get", [503] * 9) == ("APIError", 5))
TL._da_cho[0] = TL.TONG_CHO_TOI_DA
c = HTTPClient.__new__(HTTPClient); c.session, c.timeout = Phien([503, 200]), None
try: c.request("get", "http://x")
except gspread.exceptions.APIError: pass
kiem("hết ngân sách chờ của cả lượt → thôi thử lại", c.session.goi == 1)

ghi = []
bao = TL._boc_drive(lambda self, http=None, num_retries=0: ghi.append(num_retries))
for pt, k in (("GET", {}), ("PATCH", {}), ("POST", {}), ("GET", {"num_retries": 1})):
    bao(type("R", (), {"method": pt})(), **k)
kiem("Drive: đọc/cập nhật có thử lại, tạo mới thì không, tham số sẵn có được giữ", ghi == [4, 4, 0, 1], ghi)
kiem("gắn nhiều lần chỉ bọc một lớp", not getattr(HTTPClient.request.__wrapped__, "__thu_lai__", False) and H.HttpRequest.execute.__thu_lai__)

# ---------- 2. trung_tam: việc sập giữa chừng ----------
print("Đóng ket_qua dở dang")
VO = '''
import sys, os, json, io
sys.path.insert(0, %r)
import trung_tam as T
kho = {"nd": json.loads(os.environ["ND"])}
class Yc:
    def __init__(s, f): s.f = f
    def execute(s, *a, **k): return s.f()
class Tep:
    def get_media(s, fileId): return Yc(lambda: json.dumps(kho["nd"]).encode())
    def update(s, fileId, media_body): return Yc(lambda: kho.update(nd=json.loads(media_body.getbytes(0, media_body.size()))))
import googleapiclient.discovery as GD, google.oauth2.service_account as SA
GD.build = lambda *a, **k: type("D", (), {"files": lambda s: Tep()})()
SA.Credentials.from_service_account_info = staticmethod(lambda *a, **k: None)
T._nap_dieu_phoi = lambda: None
T.CRED_OK = True; os.environ["GOOGLE_CREDENTIALS"] = "{}"
try: T.chay_viec("v.py", os.environ["VIEC"]); ma = 0
except SystemExit as e: ma = e.code
except BaseException as e: ma = type(e).__name__
print("KQ=" + json.dumps([ma, kho["nd"]], ensure_ascii=False))
''' % DAY


def viec(ma_nguon, nd, kq="id"):
    with tempfile.TemporaryDirectory() as d:
        p = os.path.join(d, "v.py"); open(p, "w", encoding="utf-8").write(ma_nguon)
        r = subprocess.run([sys.executable, "-c", VO], capture_output=True, text=True, encoding="utf-8",
                           env=dict(os.environ, ND=json.dumps(nd), VIEC=p, KQ_ID=kq, PYTHONUTF8="1", GOOGLE_CREDENTIALS=""))
    dong = [x for x in r.stdout.split("\n") if x.startswith("KQ=")]
    return json.loads(dong[0][3:]) if dong else [r.stderr[-300:], {}]


ma, nd = viec("raise RuntimeError('hỏng')", {"trangThai": "DANG_LAM", "tienDo": "2/5"})
kiem("việc sập khi đang làm → LOI, giữ tiến độ, lượt chạy vẫn đỏ", ma == "RuntimeError" and nd["trangThai"] == "LOI" and "hỏng" in nd["loi"] and nd["tienDo"] == "2/5", (ma, nd))
kiem("việc sập trước khi kịp báo gì (CHO) → LOI", viec("raise SystemExit('thiếu gói')", {"trangThai": "CHO"})[1]["trangThai"] == "LOI")
for tt in ("XONG", "HOAN", "LOI", "HUY"):
    cu = {"trangThai": tt, "loi": "cũ"}
    kiem("ket_qua đã là %s → giữ nguyên" % tt, viec("raise RuntimeError('x')", cu)[1] == cu)
kiem("việc chạy xong bình thường → không đụng ket_qua", viec("print(1)", {"trangThai": "DANG_LAM"}) == [0, {"trangThai": "DANG_LAM"}])
kiem("sys.exit(0) → không phải lỗi", viec("import sys; sys.exit(0)", {"trangThai": "DANG_LAM"})[1]["trangThai"] == "DANG_LAM")
kiem("việc định kì (không có KQ_ID) → không đụng Drive", viec("raise RuntimeError('x')", {"trangThai": "CHO"}, kq="")[1]["trangThai"] == "CHO")

# ---------- 3. Giờ ở tab Agent ----------
print("Trạng thái agent theo giờ thật")
so = lambda *a: (dt.datetime(*a) - dt.datetime(1899, 12, 30)).total_seconds() / 86400
BAY = dt.datetime(2026, 12, 29, 17, 0, tzinfo=CG.TZ)
DAU = ["Tên", "", "", "Chu kì", "OK", "LOI", "Ghi chú", ""]


class Tab:
    def __init__(s, hien, that): s.h, s.t = hien, that
    def get_all_values(s): return [list(r) for r in s.h]
    def get(s, *a, **k):
        if isinstance(s.t, Exception): raise s.t
        return s.t


def xet(ok, lo, that):
    kho = type("K", (), {"worksheet": lambda s, n: Tab([DAU, ["Agent tạo đề", "", "", "", ok, lo, "x", ""]], that)})()
    return SK.lap(CG.doc_tab_agent(kho), BAY)["agent"][1]


D = "29/12/2026"
kiem("lỗi 8h, chạy tốt 15h cùng ngày → tốt", xet(D, D, [["", ""], [so(2026, 12, 29, 15), so(2026, 12, 29, 8)]])["trang_thai"] == "tot")
kiem("chạy tốt 8h, lỗi 15h cùng ngày → vẫn báo lỗi", xet(D, D, [["", ""], [so(2026, 12, 29, 8), so(2026, 12, 29, 15)]])["trang_thai"] == "chua_tot")
kiem("ô không có giờ → xét như cũ (báo lỗi)", xet(D, D, [["", ""], [so(2026, 12, 29), so(2026, 12, 29)]])["trang_thai"] == "chua_tot")
kiem("không đọc được giờ → xét như cũ, không sập", xet(D, D, RuntimeError("x"))["trang_thai"] == "chua_tot")
kiem("ô đã có giờ sẵn → giữ nguyên", xet(D + " 15:00", D + " 08:00", [["", ""], ["", ""]])["trang_thai"] == "tot")

print("CÓ %d CA HỎNG: %s" % (len(loi), "; ".join(loi)) if loi else "TẤT CẢ ĐẠT")
sys.exit(1 if loi else 0)
