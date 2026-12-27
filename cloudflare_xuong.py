"""
cloudflare_xuong.py – CỔNG CLOUDFLARE WORKERS AI CỦA XƯỞNG [27/12/2026]

Khoá CLOUDFLARE_API_TOKEN chỉ làm ba việc hợp thế mạnh, không thay Gemini soạn bài:
  1. hieu_nghia(ds)   bge-m3: đổi câu hỏi thành vectơ nghĩa, rất rẻ → chi_muc_trung.py tìm câu CÙNG Ý nhưng viết khác chữ.
  2. mo_ta_anh(...)   gemma-4-26b: đọc ảnh → gan_mo_ta_anh.py dùng sau OpenRouter, trước Gemini.
  3. giai(...)        gpt-oss-120b: cùng model với Groq → groq_xuong.py dùng khi Groq hết lượt, để vẫn đủ lời giải độc lập.

Miễn phí 10.000 Neuron/ngày cho cả tài khoản, đặt lại 07:00 giờ VN. Mỗi việc có trần Neuron mỗi lượt chạy (cloudflare_cau_hinh.json).
Lỗi, hết lượt, thiếu khoá → trả None; nơi gọi làm tiếp như trước. Không in giá trị khoá.

Biến môi trường: CLOUDFLARE_API_TOKEN (quyền Workers AI: Read); CLOUDFLARE_ACCOUNT_ID (nên có; thiếu thì tự hỏi Cloudflare);
  CLOUDFLARE_AI = 0 (hoặc CLOUDFLARE_AI trong tab CauHinhDong) để tắt.
Thử khoá: python cloudflare_xuong.py --thu   (workflow thu_cloudflare.yml)
"""
import json
import os
import re
import sys
import threading
import time

import requests

try:
    import quota_xuong as Q
except Exception:
    Q = None

GOC = "https://api.cloudflare.com/client/v4"
TEN_KHOA = "CLOUDFLARE_API_TOKEN"
LO_NGHIA = 50
_L = threading.RLock()
_TT = {}


def dat_lai():
    with _L:
        _TT.clear()
        _TT.update({"cfg": None, "tk": None, "het": "", "neuron": 0.0, "da_bao": set()})


dat_lai()


def cau_hinh():
    if _TT["cfg"] is None:
        try:
            with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "cloudflare_cau_hinh.json"), encoding="utf-8") as f:
                _TT["cfg"] = json.load(f)
        except Exception as e:
            print("⚠️ Không đọc được cloudflare_cau_hinh.json (%s) – không dùng Cloudflare." % type(e).__name__, flush=True)
            _TT["cfg"] = {}
    return _TT["cfg"]


def _bao(chu):
    if chu not in _TT["da_bao"]:
        _TT["da_bao"].add(chu)
        print("ℹ️ Cloudflare: " + chu, flush=True)


def _token():
    return os.environ.get(TEN_KHOA, "").strip()


def viec():
    for a in sys.argv:
        b = os.path.basename(str(a))
        if b.endswith(".py") and b not in ("trung_tam.py", "runpy.py"):
            return b[:-3]
    return ""


def tran():
    t = cau_hinh().get("tran") or {}
    return float(t.get(viec(), t.get("mac_dinh", 0)) or 0)


def san_sang():
    """Còn được gọi Cloudflare trong lượt chạy này không."""
    v = (os.environ.get("CLOUDFLARE_AI") or os.environ.get("CFG_CLOUDFLARE_AI") or "1").strip().lower()
    if not _token() or v in ("0", "false", "off", "no", "tat", "tắt") or not cau_hinh().get("bat") or _TT["het"]:
        return False
    try:
        if Q and TEN_KHOA in Q.khoa_nghi():
            return False
    except Exception:
        pass
    if _TT["neuron"] >= tran():
        _bao("đủ trần %d Neuron của lượt chạy này, để phần còn lại cho việc khác." % tran())
        return False
    return True


def _dung(li_do):
    with _L:
        _TT["het"] = li_do
    _bao(li_do + " Xưởng làm tiếp như trước.")


def tai_khoan():
    """Mã tài khoản: lấy từ CLOUDFLARE_ACCOUNT_ID, thiếu thì hỏi Cloudflare (chỉ nhận khi khoá thấy đúng một tài khoản)."""
    with _L:
        if _TT["tk"]:
            return _TT["tk"]
        tk = os.environ.get("CLOUDFLARE_ACCOUNT_ID", "").strip()
        if tk and not re.fullmatch(r"[0-9a-fA-F]{32}", tk):
            _dung("CLOUDFLARE_ACCOUNT_ID sai dạng (cần 32 kí tự chữ số a-f).")
            return ""
        if not tk:
            try:
                r = requests.get(GOC + "/accounts", headers={"Authorization": "Bearer " + _token()}, timeout=20)
                ds = [x.get("id") for x in (r.json().get("result") or [])] if r.status_code == 200 else []
            except Exception:
                ds = []
            if len(ds) != 1:
                _dung("không tự tìm được mã tài khoản, cần thêm secret CLOUDFLARE_ACCOUNT_ID.")
                return ""
            tk = str(ds[0])
        _TT["tk"] = tk
        return tk


def _gui(model, duong, body, timeout):
    """POST một lượt. Trả dict khi HTTP 200, ngược lại None. Tự bỏ tham số model không nhận, thử lại một lần khi quá tải."""
    tk = tai_khoan()
    if not tk:
        return None
    for lan in range(4):
        ma, j, treo = 0, {}, False
        try:
            r = requests.post("%s/accounts/%s/ai/%s" % (GOC, tk, duong), timeout=timeout,
                              headers={"Authorization": "Bearer " + _token(), "Content-Type": "application/json"}, data=json.dumps(body))
            ma = r.status_code
            j = r.json()
            j = j if isinstance(j, dict) else {}
        except requests.RequestException as e:
            treo = True
            _bao("%s: %s" % (model, type(e).__name__))
        except ValueError:
            j = {}
        kq = j.get("result") if isinstance(j.get("result"), dict) else j
        u = kq.get("usage") or {}
        vao, ra = int(u.get("prompt_tokens") or 0), int(u.get("completion_tokens") or 0)
        if ma == 200 and not vao:                                 # model vectơ có thể không báo số token: ước 3 kí tự một token
            vao = sum(len(t) for t in body.get("text") or []) // 3
        if Q:
            try:
                Q.ghi_luot("xưởng cloudflare-%s [%s]" % (model.split("/")[-1], TEN_KHOA), ma, vao, ra, treo=treo)
            except Exception:
                pass
        if ma == 200:
            g = (cau_hinh().get("neuron") or {}).get(model) or [130000, 400000]       # model chưa có giá: tính theo mức đắt nhất
            with _L:
                _TT["neuron"] += (vao * g[0] + ra * g[1]) / 1e6
            return kq
        if treo:
            return None
        loi = json.dumps(j.get("errors") or j.get("error") or "", ensure_ascii=False)[:300]
        if ma in (401, 403):
            _dung("khoá bị từ chối (HTTP %d): kiểm tra quyền Workers AI và mã tài khoản." % ma)
            return None
        if ma == 429 and re.search(r"3036|daily|free allocation", loi, re.I):
            _dung("hết 10.000 Neuron miễn phí hôm nay, đặt lại lúc 07:00.")
            return None
        if ma in (400, 422):
            bo = next((k for k in ("chat_template_kwargs", "reasoning_effort", "response_format") if k in body), None)
            if bo:
                body = {k: v for k, v in body.items() if k != bo}
                continue
        if ma in (429, 500, 502, 503, 504) and lan == 0:
            time.sleep(6)
            continue
        _bao("%s lỗi HTTP %d %s" % (model, ma, loi[:160]))
        return None
    return None


def _chat(loai, messages, max_tokens, them, timeout):
    if not san_sang():
        return None
    model = (cau_hinh().get("model") or {}).get(loai)
    if not model:
        return None
    body = dict({"model": model, "messages": messages, "max_tokens": max_tokens, "temperature": 0.2, "response_format": {"type": "json_object"}}, **them)
    j = _gui(model, "v1/chat/completions", body, timeout)
    ch = ((j or {}).get("choices") or [{}])[0]
    chu = str((ch.get("message") or {}).get("content") or "").strip()
    if j is not None and (not chu or ch.get("finish_reason") == "length"):
        _bao("%s trả lời rỗng hoặc bị cắt." % model)
        return None
    return chu or None


def giai(noi_dung, max_tokens=16000, suy_nghi="medium"):
    """gpt-oss-120b, cùng model với Groq. Trả chữ (JSON) hoặc None."""
    return _chat("giai", [{"role": "user", "content": noi_dung}], min(int(max_tokens), 16000), {"reasoning_effort": suy_nghi}, 240)


def mo_ta_anh(loi_nhac, b64, mime="image/jpeg"):
    """Đọc ảnh. Trả dict hoặc None."""
    chu = _chat("anh", [{"role": "user", "content": [{"type": "text", "text": loi_nhac},
                {"type": "image_url", "image_url": {"url": "data:%s;base64,%s" % (mime, b64)}}]}], 1500, {"chat_template_kwargs": {"enable_thinking": False}}, 120)
    if not chu:
        return None
    a, b = chu.find("{"), chu.rfind("}")
    try:
        d = json.loads(chu[a:b + 1])
        return d if isinstance(d, dict) else None
    except ValueError:
        return None


def hieu_nghia(ds):
    """[chữ] → [vectơ] cùng thứ tự, hoặc None nếu thiếu bất kì lô nào."""
    model = (cau_hinh().get("model") or {}).get("nghia")
    ra = []
    for i in range(0, len(ds), LO_NGHIA):
        if not model or not san_sang():
            return None
        lo = [str(t)[:1500] or "." for t in ds[i:i + LO_NGHIA]]
        d = (_gui(model, "run/" + model, {"text": lo}, 120) or {}).get("data")
        if not isinstance(d, list) or len(d) != len(lo):
            return None
        ra += d
    return ra


def da_dung():
    return _TT["neuron"]


def thu():
    """Thử khoá thật với ba khả năng. Trả số mục hỏng."""
    print("Khoá %s: %s" % (TEN_KHOA, "có" if _token() else "CHƯA CÓ trong GitHub Secrets"), flush=True)
    if not _token() or not tai_khoan():
        return 3
    hong = 0

    def bao(ten, dat, them=""):
        nonlocal hong
        hong += 0 if dat else 1
        print("%s %s %s" % ("✅" if dat else "❌", ten, them), flush=True)

    c = ["Một vật rơi tự do từ độ cao 20 m. Tính thời gian rơi.", "Thả một hòn đá không vận tốc đầu ở độ cao 20 m, sau bao lâu nó chạm đất?", "Tính điện trở tương đương của hai điện trở mắc song song."]
    v = hieu_nghia(c)
    if v:
        cos = lambda a, b: sum(x * y for x, y in zip(a, b)) / (sum(x * x for x in a) * sum(y * y for y in b)) ** .5
        g, x = cos(v[0], v[1]), cos(v[0], v[2])
        bao("Hiểu nghĩa câu hỏi (bge-m3)", g > x, "cùng ý %.0f%%, khác ý %.0f%%" % (g * 100, x * 100))
    else:
        bao("Hiểu nghĩa câu hỏi (bge-m3)", False)
    t = giai('Vật 2 kg chịu lực 10 N, bỏ qua ma sát. Tính gia tốc theo m/s². Chỉ trả JSON {"dap_an": số}', 2000, "low")
    bao("Giải độc lập (gpt-oss-120b)", bool(t and re.search(r"\b5\b", t)), t or "")
    import base64, io
    from PIL import Image, ImageDraw
    a = Image.new("RGB", (320, 200), "white")
    ImageDraw.Draw(a).ellipse((90, 30, 230, 170), fill="red")
    f = io.BytesIO()
    a.save(f, "JPEG")
    m = mo_ta_anh('Ảnh có hình gì, màu gì? Chỉ trả JSON {"hinh":"", "mau":""}', base64.b64encode(f.getvalue()).decode())
    bao("Đọc ảnh (gemma-4-26b)", bool(m and re.search("đỏ|red", json.dumps(m, ensure_ascii=False), re.I)), json.dumps(m, ensure_ascii=False))
    print("Đã dùng khoảng %.0f / 10.000 Neuron của hôm nay." % da_dung(), flush=True)
    return hong


if __name__ == "__main__" and "--thu" in sys.argv:
    sys.exit(1 if thu() else 0)
