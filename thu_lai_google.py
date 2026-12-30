"""
thu_lai_google.py – TỰ THỬ LẠI KHI GOOGLE SHEET / DRIVE LỖI TẠM THỜI.   [29/12/2026]

Trước đây một lần Google trả 429/500/502/503 (bận, quá nhịp phút) hoặc rớt mạng là cả lượt chạy của xưởng sập.
trung_tam.py gọi cai() một lần trước khi chạy việc; các tệp việc không phải sửa gì.

NGUYÊN TẮC (không bao giờ ghi trùng):
  - GET (đọc) và PUT (ghi đè đúng ô): thử lại khi 429, 500, 502, 503, 504 hoặc rớt mạng.
  - POST (thêm dòng, xoá, định dạng…): CHỈ thử lại khi 429, vì 429 nghĩa là Google chưa nhận lệnh. Lỗi khác thì báo như cũ.
  - Lỗi thật (403 thiếu quyền, 404 sai ID, 400 sai lệnh) báo ngay, không chờ.
  - Mỗi lệnh chờ tối đa khoảng 65 giây; cả lượt chờ tối đa TONG_CHO_TOI_DA giây rồi thôi thử lại, không ăn hết phút GitHub.
Tắt: CONG_TAC.THU_LAI_GOOGLE = false trong trung_tam_dieu_phoi.json.
"""
import functools
import random
import time

CHO = (3, 10, 20, 32)            # giây chờ trước lần thử 2, 3, 4, 5 (hạn mức Google Sheet tính theo phút)
TONG_CHO_TOI_DA = 300
MA_TAM = (429, 500, 502, 503, 504)
SO_LAN_DRIVE = 4
_da_cho = [0.0]


def _ngu(giay):
    time.sleep(giay)


def nen_thu_lai(phuong_thuc, ma=None, rot_mang=False):
    pt = str(phuong_thuc or "").upper()
    if pt in ("GET", "PUT"):
        return rot_mang or ma in MA_TAM
    return ma == 429


def _boc_gspread(goc):
    import requests

    @functools.wraps(goc)
    def request(self, method, endpoint, *a, **k):
        for lan in range(len(CHO) + 1):
            try:
                return goc(self, method, endpoint, *a, **k)
            except Exception as e:
                ma = getattr(getattr(e, "response", None), "status_code", None)
                rot = isinstance(e, (requests.ConnectionError, requests.Timeout))
                if lan >= len(CHO) or not nen_thu_lai(method, ma, rot):
                    raise
                cho = CHO[lan] * random.uniform(0.9, 1.1)
                if _da_cho[0] + cho > TONG_CHO_TOI_DA:
                    raise
                _da_cho[0] += cho
                print("🔁 Google Sheet lỗi tạm (%s), chờ %.0f giây rồi thử lại lần %d." % (ma or type(e).__name__, cho, lan + 2), flush=True)
                _ngu(cho)
    request.__thu_lai__ = True
    return request


def _boc_drive(goc, luon_doc=False):
    @functools.wraps(goc)
    def chay(self, *a, **k):
        vi_tri = 0 if luon_doc else 1                      # next_chunk(num_retries) / execute(http, num_retries)
        if len(a) <= vi_tri and "num_retries" not in k and (luon_doc or str(getattr(self, "method", "")).upper() in ("GET", "PUT", "PATCH")):
            k["num_retries"] = SO_LAN_DRIVE                # chờ tăng dần có sẵn trong thư viện của Google
        return goc(self, *a, **k)
    chay.__thu_lai__ = True
    return chay


def cai():
    """Gắn phần thử lại vào gspread và googleapiclient. Gọi nhiều lần cũng chỉ gắn một lần. Trả về danh sách nơi đã gắn; không bao giờ ném lỗi."""
    xong = []
    try:
        from gspread.http_client import HTTPClient
        if not getattr(HTTPClient.request, "__thu_lai__", False):
            HTTPClient.request = _boc_gspread(HTTPClient.request)
        xong.append("Sheet")
    except Exception as e:
        print("⚠️ Không gắn được thử lại cho Google Sheet (%s) – chạy như cũ." % type(e).__name__, flush=True)
    try:
        import googleapiclient.http as H
        if not getattr(H.HttpRequest.execute, "__thu_lai__", False):
            H.HttpRequest.execute = _boc_drive(H.HttpRequest.execute)
        if not getattr(H.MediaIoBaseDownload.next_chunk, "__thu_lai__", False):
            H.MediaIoBaseDownload.next_chunk = _boc_drive(H.MediaIoBaseDownload.next_chunk, True)
        xong.append("Drive")
    except Exception as e:
        print("⚠️ Không gắn được thử lại cho Google Drive (%s) – chạy như cũ." % type(e).__name__, flush=True)
    return xong
