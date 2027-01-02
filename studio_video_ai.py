"""studio_video_ai.py - clip sinh bằng Gemini Omni Flash (TỐN TIỀN). Một yêu cầu, không tự sinh lại. [01/01/2027]"""
import base64, json, os, time, urllib.error, urllib.request

MODEL = "gemini-omni-1.2-flash"
GOC = "https://generativelanguage.googleapis.com/v1beta/"


def kiem_phep(so, env=os.environ):
    if env.get("STUDIO_VIDEO_AI_BAT") != "1":
        raise ValueError("Video AI đang TẮT. Bật bằng biến repo STUDIO_VIDEO_AI = 1 (dùng sẽ tốn tiền).")
    if env.get("STUDIO_VIDEO_AI_XAC_NHAN") != "co":
        raise ValueError("Gói có video AI (tốn tiền): khi Run workflow phải chọn video_ai = co.")
    if so > 1:
        raise ValueError("Chỉ 1 cảnh video AI mỗi lần dựng.")
    if not env.get("STUDIO_GEMINI_KEY"):
        raise ValueError("Thiếu secret STUDIO_GEMINI_KEY.")


def tim_video(x):
    """Tìm khối video trong phản hồi (base64 hoặc uri)."""
    if isinstance(x, dict):
        if str(x.get("mime_type") or x.get("mimeType") or "").startswith("video/") and (x.get("data") or x.get("uri")):
            return x
        x = list(x.values())
    if isinstance(x, list):
        for v in x:
            kq = tim_video(v)
            if kq:
                return kq
    return None


def _mo(url, than=None):
    yc = urllib.request.Request(url, json.dumps(than).encode() if than else None,
                                {"Content-Type": "application/json", "x-goog-api-key": os.environ["STUDIO_GEMINI_KEY"]})
    return urllib.request.urlopen(yc, timeout=600)


def tao(mo_ta, tep, ti_le, giay):
    model = os.environ.get("STUDIO_VIDEO_MODEL") or MODEL
    loi_nhac = "Video minh hoạ giáo dục, không chữ, không người thật, tỉ lệ %s, dài %d giây, 720p. %s" % (
        "9:16" if ti_le == "9:16" else "16:9", max(3, min(10, round(giay))), mo_ta[:800])
    try:
        with _mo(GOC + "interactions", {"model": model, "input": loi_nhac}) as r:
            v = tim_video(json.load(r))
        if not v:
            raise ValueError("AI không trả video (có thể vẫn bị tính tiền).")
        if v.get("data"):
            du = base64.b64decode(v["data"])
        else:  # chỉ tải lại tệp, không sinh lại
            for lan in range(30):
                try:
                    with _mo(v["uri"]) as r:
                        du = r.read()
                    break
                except urllib.error.HTTPError:
                    if lan == 29:
                        raise
                    time.sleep(10)
    except urllib.error.HTTPError as e:
        goi_y = {402: "Chưa thanh toán được.", 403: "Khoá không có quyền.", 404: "Không có mẫu %s." % model, 429: "Hết hạn mức."}
        raise ValueError("Google từ chối tạo video (mã %d). %s" % (e.code, goi_y.get(e.code, "")))
    with open(tep, "wb") as f:
        f.write(du)
    return "AI tạo (%s), minh hoạ, không phải mô phỏng khoa học" % model
