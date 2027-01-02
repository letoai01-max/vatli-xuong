"""kiem_tra_khoa.py: kiểm tra khoá của xưởng. Không in giá trị khoá. Có khoá hỏng/thiếu thì thoát mã 1."""
import base64
import hashlib
import json
import os
import sys
import urllib.error
import urllib.request

BAT_BUOC = ["GEMINI_API_KEY", "GOOGLE_CREDENTIALS"]
TEN_KHOA = ["GEMINI_API_KEY", *[f"GEMINI_API_KEY_{i}" for i in range(1, 6)], "GEMINI_API_KEY_TRA_PHI",
            "GROQ_API_KEY", "TELEGRAM_BOT_TOKEN", "GOOGLE_CREDENTIALS"]


def goi(url, headers):
    try:
        yeu_cau = urllib.request.Request(url, headers={"User-Agent": "xuong", **headers})
        with urllib.request.urlopen(yeu_cau, timeout=20) as r:
            ma = r.status
    except urllib.error.HTTPError as e:
        ma = e.code
    except Exception as e:
        return "KHÔNG RÕ", type(e).__name__
    if ma == 200:
        return "SỐNG", ""
    if ma == 429:
        return "QUÁ NHỊP", "429"
    return ("HỎNG" if ma in (400, 401, 403, 404) else "KHÔNG RÕ"), f"mã {ma}"


def thu(ten, v):
    if ten.startswith("GEMINI"):
        return goi("https://generativelanguage.googleapis.com/v1beta/models?pageSize=1", {"x-goog-api-key": v})
    if ten.startswith("GROQ"):
        return goi("https://api.groq.com/openai/v1/models", {"Authorization": f"Bearer {v}"})
    if ten.startswith("TELEGRAM"):
        return goi(f"https://api.telegram.org/bot{v}/getMe", {})
    try:
        d = json.loads(v if v.lstrip().startswith("{") else base64.b64decode(v))
        if d.get("client_email") and d.get("private_key"):
            return "ĐÚNG DẠNG", "chưa thử đăng nhập"
    except (ValueError, AttributeError):
        pass
    return "HỎNG", "không đọc được JSON tài khoản dịch vụ"


def main():
    dong, loi = ["| Khoá | Tình trạng | Chi tiết | Dấu vết |", "|---|---|---|---|"], 0
    for ten in TEN_KHOA:
        v = os.environ.get(ten, "").strip()
        if v:
            tt, ct = thu(ten, v)
        else:
            tt, ct = ("THIẾU" if ten in BAT_BUOC else "không đặt"), ""
        dau = hashlib.sha256(v.encode()).hexdigest()[:8] if v and ten != "GOOGLE_CREDENTIALS" else ""
        loi += tt in ("HỎNG", "THIẾU")
        dong.append(f"| {ten} | {tt} | {ct} | {dau} |")
    bang = "\n".join(dong)
    print(bang)
    if os.environ.get("GITHUB_STEP_SUMMARY"):
        with open(os.environ["GITHUB_STEP_SUMMARY"], "a", encoding="utf-8") as f:
            f.write(bang + "\n")
    return 1 if loi else 0


if __name__ == "__main__":
    sys.exit(main())
