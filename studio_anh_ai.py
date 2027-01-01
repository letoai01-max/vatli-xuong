"""studio_anh_ai.py - ảnh minh hoạ sinh bằng Gemini (TỐN TIỀN). Khoá ba lớp, không tự thử lại. [01/01/2027]"""
import base64, json, os, urllib.error, urllib.request

TOI_DA = 3  # số ảnh tối đa mỗi lần dựng
MODEL = "gemini-3.1-flash-lite-image"


def kiem_phep(so_anh, env=os.environ):
    if env.get("STUDIO_ANH_AI_BAT") != "1":
        raise ValueError("Ảnh AI đang TẮT. Bật bằng biến repo STUDIO_ANH_AI = 1 (dùng sẽ tốn tiền).")
    if env.get("STUDIO_ANH_AI_XAC_NHAN") != "co":
        raise ValueError("Gói có ảnh AI (tốn tiền): khi Run workflow phải chọn anh_ai = co.")
    if so_anh > TOI_DA:
        raise ValueError("Tối đa %d ảnh AI mỗi lần dựng." % TOI_DA)
    if not env.get("STUDIO_GEMINI_KEY"):
        raise ValueError("Thiếu secret STUDIO_GEMINI_KEY.")


def tao(mo_ta, tep, ti_le):
    model = os.environ.get("STUDIO_ANH_MODEL") or MODEL
    than = {"contents": [{"parts": [{"text": "Ảnh minh hoạ giáo dục, không chữ, không người thật, tỉ lệ %s. %s" % (ti_le, mo_ta[:800])}]}],
            "generationConfig": {"responseModalities": ["IMAGE"]}}
    yc = urllib.request.Request("https://generativelanguage.googleapis.com/v1beta/models/%s:generateContent" % model,
                                json.dumps(than).encode(), {"Content-Type": "application/json", "x-goog-api-key": os.environ["STUDIO_GEMINI_KEY"]})
    try:
        with urllib.request.urlopen(yc, timeout=120) as r:
            kq = json.load(r)
    except urllib.error.HTTPError as e:
        goi_y = {400: "Khoá hoặc yêu cầu không hợp lệ.", 402: "Chưa thanh toán được: mở AI Studio, thiết lập thanh toán (prepay) cho dự án của khoá.",
                 403: "Khoá không có quyền dùng mẫu ảnh.", 404: "Không có mẫu ảnh %s." % model, 429: "Hết hạn mức, thử lại sau."}
        raise ValueError("Google từ chối tạo ảnh (mã %d). %s" % (e.code, goi_y.get(e.code, "")))
    for ung in kq.get("candidates", []):
        for p in ung.get("content", {}).get("parts", []):
            du = p.get("inlineData", {}).get("data")
            if du and not p.get("thought"):
                with open(tep, "wb") as f:
                    f.write(base64.b64decode(du))
                return "Minh hoạ tạo bởi AI (%s)" % model
    raise ValueError("AI không trả ảnh (có thể vẫn bị tính tiền). Hãy sửa mô tả.")
