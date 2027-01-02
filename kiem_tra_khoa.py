"""kiem_tra_khoa.py – kiểm tra khoá của xưởng. Không in giá trị khoá. Có khoá hỏng/thiếu thì thoát mã 1."""
import base64
import hashlib
import json
import os
import sys
import urllib.error
import urllib.request

BAT_BUOC = ["GEMINI_API_KEY", "GOOGLE_CREDENTIALS"]
LA_KHOA = ("KEY", "TOKEN", "GEMINI", "GROQ", "OPENROUTER", "OPENAI", "CREDENTIALS")


def doc_khoa():
    """Lấy mọi secret của repo (ALL_SECRETS) để không sót tên nào; không có thì đọc biến môi trường."""
    nguon = json.loads(os.environ.get("ALL_SECRETS") or "null") or dict(os.environ)
    return {t: str(v).strip() for t, v in nguon.items()
            if t.lower() != "github_token" and any(c in t for c in LA_KHOA)}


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
    if ma == 403:
        return "KHÔNG ĐỦ QUYỀN", "mã 403"
    return ("HỎNG" if ma in (400, 401) else "KHÔNG RÕ"), f"mã {ma}"


def thu(ten, v):
    if ten.startswith("GEMINI"):
        return goi("https://generativelanguage.googleapis.com/v1beta/models?pageSize=1", {"x-goog-api-key": v})
    if ten.startswith("GROQ"):
        return goi("https://api.groq.com/openai/v1/models", {"Authorization": f"Bearer {v}"})
    if ten.startswith("TELEGRAM"):
        return goi(f"https://api.telegram.org/bot{v}/getMe", {})
    if ten.startswith("OPENROUTER") or v.startswith("sk-or-"):
        return goi("https://openrouter.ai/api/v1/key", {"Authorization": f"Bearer {v}"})
    if ten.startswith("OPENAI"):
        return goi("https://api.openai.com/v1/models", {"Authorization": f"Bearer {v}"})
    if "CREDENTIALS" not in ten:
        return "CHƯA KIỂM", "không rõ dịch vụ"
    try:
        d = json.loads(v if v.lstrip().startswith("{") else base64.b64decode(v))
        if d.get("client_email") and d.get("private_key"):
            return "ĐÚNG DẠNG", "chưa thử đăng nhập"
    except (ValueError, AttributeError):
        pass
    return "HỎNG", "không đọc được JSON tài khoản dịch vụ"


def ghi_kho(hang):
    """Ghi kết quả vào Kho chung (tuỳ chọn): lỗi thì cảnh báo rồi bỏ qua."""
    kho, cred = os.environ.get("KHO_CHUNG_ID"), os.environ.get("GOOGLE_CREDENTIALS", "").strip()
    if not kho or not cred:
        return
    try:
        import datetime
        import gspread
        d = json.loads(cred if cred.startswith("{") else base64.b64decode(cred))
        luc = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=7))).isoformat(timespec="seconds")
        sh = gspread.service_account_from_dict(d).open_by_key(kho).worksheet("KiemTraKhoa")
        cu = [r for r in sh.get_all_values()[1:] if r[1] != "Xưởng Python"]
        moi = [["Lúc", "Agent", "Tên khoá", "Tình trạng", "Chi tiết", "Dấu vết"], *cu,
               *[[luc, "Xưởng Python", *h] for h in hang]]
        sh.clear()
        sh.update(values=moi, range_name="A1")
    except Exception as e:
        print("[bỏ qua] không ghi được Kho chung:", type(e).__name__)


def main():
    dong, loi = ["| Khoá | Tình trạng | Chi tiết | Dấu vết |", "|---|---|---|---|"], 0
    khoa, hang = doc_khoa(), []
    for ten in sorted(set(khoa) | set(BAT_BUOC)):
        v = khoa.get(ten, "")
        if v:
            tt, ct = thu(ten, v)
        else:
            tt, ct = ("THIẾU" if ten in BAT_BUOC else "không đặt"), ""
        dau = hashlib.sha256(v.encode()).hexdigest()[:8] if v and "CREDENTIALS" not in ten else ""
        loi += tt in ("HỎNG", "THIẾU")
        dong.append(f"| {ten} | {tt} | {ct} | {dau} |")
        if tt != "không đặt":
            hang.append([ten, tt, ct, dau])
    ghi_kho(hang)
    bang = "\n".join(dong)
    print(bang)
    if os.environ.get("GITHUB_STEP_SUMMARY"):
        with open(os.environ["GITHUB_STEP_SUMMARY"], "a", encoding="utf-8") as f:
            f.write(bang + "\n")
    return 1 if loi else 0


if __name__ == "__main__":
    sys.exit(main())
