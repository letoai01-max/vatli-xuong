"""
cloudflare_xuong.py – HAI VIỆC THÊM CHO KHOÁ CLOUDFLARE [27/12/2026]. Mọi lượt gọi đi qua cổng cf_ai.py (khoá, trần neuron, sổ CF_SuDung).

  1. giai(...)        gpt-oss-120b: cùng model với Groq → groq_xuong.py dùng khi Groq hết lượt, để vẫn đủ lời giải độc lập.
  2. mo_ta_anh(...)   gemma-4-26b: đọc ảnh → gan_mo_ta_anh.py dùng sau OpenRouter, trước Gemini.
Tìm câu cùng ý và làm trọng tài đã có sẵn trong chi_muc_ngu_nghia.py và tu_giai.py, tệp này không làm lại.

Lỗi, hết trần, thiếu khoá → trả None, nơi gọi làm tiếp như trước. Trần mỗi lượt chạy: cloudflare_cau_hinh.json. Tắt: CF_AI = 0.
Thử khoá: python cloudflare_xuong.py --thu   (workflow thu_cloudflare.yml)
"""
import json
import os
import re
import sys

import cf_ai as CF

_TT = {}


def dat_lai():
    _TT.clear()
    _TT.update({"cfg": None, "da_bao": set(), "dung": 0.0, "hong": set()})


dat_lai()


def cau_hinh():
    if _TT["cfg"] is None:
        try:
            with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "cloudflare_cau_hinh.json"), encoding="utf-8") as f:
                _TT["cfg"] = json.load(f)
        except Exception as e:
            print("⚠️ Không đọc được cloudflare_cau_hinh.json (%s) – bỏ hai việc thêm của Cloudflare." % type(e).__name__, flush=True)
            _TT["cfg"] = {}
    return _TT["cfg"]


def _bao(chu):
    if chu not in _TT["da_bao"]:
        _TT["da_bao"].add(chu)
        print("ℹ️ Cloudflare: " + chu, flush=True)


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
    if not cau_hinh().get("bat") or not CF.co_khoa() or CF._TT["het_ngay"] or CF.con_lai("giai") < 60:
        return False
    if _TT["dung"] >= tran():
        _bao("đủ trần %d neuron của lượt chạy này, để phần còn lại cho việc khác." % tran())
        return False
    return True


def _hoi(loai, messages, max_tokens, them, timeout, tk_vao):
    model = (cau_hinh().get("model") or {}).get(loai)
    if not model or model in _TT["hong"] or not san_sang():
        return None
    body = dict({"model": model, "messages": messages, "max_tokens": max_tokens, "temperature": 0.2, "response_format": {"type": "json_object"}}, **them)
    for _ in range(4):
        ma, than = CF._post("/v1/chat/completions", body, timeout=timeout)
        if ma == 200:
            chu, u = CF._noi_dung(than)
            _TT["dung"] += CF._ghi_dung("giai", model, int(u.get("prompt_tokens") or tk_vao), int(u.get("completion_tokens") or CF.uoc_token(chu)), 200)
            cat = isinstance(than, dict) and ((than.get("choices") or [{}])[0] or {}).get("finish_reason") == "length"
            if not chu.strip() or cat:
                _bao("%s trả lời rỗng hoặc bị cắt." % CF.ten_ngan(model))
                return None
            return chu
        if ma in (400, 422):                                       # model không nhận một tham số: bỏ dần rồi hỏi lại
            bo = next((k for k in ("chat_template_kwargs", "reasoning_effort", "response_format") if k in body), None)
            if bo:
                body.pop(bo)
                continue
        if ma == 429 and re.search(r'"code":\s*3040|capacity', json.dumps(than), re.I):      # quá tải tạm thời, không phải hết hạn mức ngày
            _bao("%s đang quá tải, bỏ qua lượt này." % CF.ten_ngan(model))
            return None
        try:
            CF._xu_ly_loi(ma, than, model, "giai")
        except CF.HetNganSach:
            return None
        if ma in (401, 403, 404, 400, 422):
            _TT["hong"].add(model)
        return None
    return None


def giai(noi_dung, max_tokens=16000, suy_nghi="medium"):
    """gpt-oss-120b, cùng model với Groq. Trả chữ (JSON) hoặc None."""
    return _hoi("giai", [{"role": "user", "content": noi_dung}], min(int(max_tokens), 16000), {"reasoning_effort": suy_nghi}, 240, CF.uoc_token(noi_dung))


def mo_ta_anh(loi_nhac, b64, mime="image/jpeg"):
    """Đọc ảnh. Trả dict hoặc None."""
    chu = _hoi("anh", [{"role": "user", "content": [{"type": "text", "text": loi_nhac},
               {"type": "image_url", "image_url": {"url": "data:%s;base64,%s" % (mime, b64)}}]}], 1500,
               {"chat_template_kwargs": {"enable_thinking": False}}, 120, CF.uoc_token(loi_nhac) + 1000)
    d = CF.doc_json(chu) if chu else None
    return d if isinstance(d, dict) else None


def thu():
    """Thử khoá thật với ba khả năng. Trả số mục hỏng."""
    for t in ("CF_API_TOKEN", "CF_ACCOUNT_ID"):
        print("%s %s" % ("✅" if CF._bien(t) else "❌ THIẾU", t), flush=True)
    if not CF.co_khoa():
        return 3
    hong = 0

    def bao(ten, dat, them=""):
        nonlocal hong
        hong += 0 if dat else 1
        print("%s %s %s" % ("✅" if dat else "❌", ten, them), flush=True)

    try:
        v = CF.nhung(["Một vật rơi tự do từ độ cao 20 m. Tính thời gian rơi.", "Thả một hòn đá không vận tốc đầu ở độ cao 20 m, sau bao lâu nó chạm đất?",
                      "Tính điện trở tương đương của hai điện trở mắc song song."])
        cos = lambda a, b: sum(x * y for x, y in zip(a, b)) / (sum(x * x for x in a) * sum(y * y for y in b)) ** .5
        g, x = cos(v[0], v[1]), cos(v[0], v[2])
        bao("Hiểu nghĩa câu hỏi (bge-m3)", g > x, "cùng ý %.0f%%, khác ý %.0f%%" % (g * 100, x * 100))
    except Exception as e:
        bao("Hiểu nghĩa câu hỏi (bge-m3)", False, str(e)[:200])
    t = giai('Vật 2 kg chịu lực 10 N, bỏ qua ma sát. Tính gia tốc theo m/s². Chỉ trả JSON {"dap_an": số}', 2000, "low")
    bao("Giải độc lập (gpt-oss-120b)", bool(t and re.search(r"\b5\b", t)), t or "")
    import base64
    import io
    from PIL import Image, ImageDraw
    a = Image.new("RGB", (320, 200), "white")
    ImageDraw.Draw(a).ellipse((90, 30, 230, 170), fill="red")
    f = io.BytesIO()
    a.save(f, "JPEG")
    m = mo_ta_anh('Ảnh có hình gì, màu gì? Chỉ trả JSON {"hinh":"", "mau":""}', base64.b64encode(f.getvalue()).decode())
    bao("Đọc ảnh (gemma-4-26b)", bool(m and re.search("đỏ|red", json.dumps(m, ensure_ascii=False), re.I)), json.dumps(m, ensure_ascii=False))
    print("Lượt thử này dùng khoảng %.0f neuron." % CF.da_dung(), flush=True)
    if not (os.environ.get("META_WEBAPP_URL") and os.environ.get("META_XUONG_TOKEN")):
        print("ℹ️ Thiếu META_WEBAPP_URL hoặc META_XUONG_TOKEN: Meta - agent sẽ không thấy lượt thử này.", flush=True)
    return hong


if __name__ == "__main__" and "--thu" in sys.argv:
    sys.exit(1 if thu() else 0)
