"""
tavily_xuong.py – KHOÁ DỰ PHÒNG CHO KHÂU TÌM KIẾM WEB [27/12/2026]

Chỉ chạy khi nguồn chính không cho kết quả:
  1. tim_kiem.py, tai_tai_lieu.py: DuckDuckGo và Brave trả rỗng hoặc bị chặn → tim(q).
  2. tao_de.py: mọi khoá Gemini hết Google Search → so_lieu(chủ đề) lấy trích đoạn CÓ NGUỒN cho câu thực tiễn.
Gói miễn phí 1.000 lượt/tháng. Mỗi lượt chạy dùng tối đa TAVILY_TRAN lượt (mặc định 12). Tắt: TAVILY = 0.
Thiếu khoá, hết lượt, lỗi → trả rỗng, xưởng chạy như trước. Không in giá trị khoá.
Khoá: TAVILY_API_KEY trong GitHub Secrets. Thử khoá: python tavily_xuong.py --thu   (workflow thu_tavily.yml)
"""
import os
import re
import sys
from urllib.parse import urlparse

import requests

try:
    import quota_xuong as Q
except Exception:
    Q = None

TEN_KHOA = "TAVILY_API_KEY"
_TT = {"goi": 0, "dung": ""}


def dat_lai():
    _TT.update(goi=0, dung="")


def _so(ten, mac_dinh):
    try:
        return int(float((os.environ.get(ten) or os.environ.get("CFG_" + ten) or mac_dinh)))
    except ValueError:
        return int(mac_dinh)


def san_sang():
    tat = (os.environ.get("TAVILY") or os.environ.get("CFG_TAVILY") or "1").strip().lower() in ("0", "false", "off", "no", "tat", "tắt")
    return bool(os.environ.get(TEN_KHOA, "").strip()) and not tat and not _TT["dung"] and _TT["goi"] < _so("TAVILY_TRAN", 12)


def tim(q, so_kq=8):
    """→ [{url, tieuDe, noiDung}] hoặc []."""
    if not san_sang() or not str(q).strip():
        return []
    _TT["goi"] += 1
    ma, treo, d = 0, False, {}
    try:
        r = requests.post("https://api.tavily.com/search", timeout=40, headers={"Authorization": "Bearer " + os.environ[TEN_KHOA].strip()},
                          json={"query": str(q)[:390], "max_results": so_kq, "search_depth": "basic", "country": "vietnam"})
        ma = r.status_code
        d = r.json() if ma == 200 else {}
    except requests.RequestException as e:
        treo = True
        print("  Tavily: %s" % type(e).__name__, flush=True)
    except ValueError:
        d = {}
    if Q:
        try:
            Q.ghi_luot("xưởng tavily-search [%s]" % TEN_KHOA, 429 if ma in (432, 433) else ma, treo=treo)
        except Exception:
            pass
    li_do = {401: "khoá bị từ chối, kiểm tra lại secret %s" % TEN_KHOA, 403: "khoá bị từ chối", 432: "hết lượt miễn phí của tháng", 433: "hết lượt"}.get(ma)
    if li_do:
        _TT["dung"] = li_do
        print("ℹ️ Tavily: %s. Xưởng làm tiếp như trước." % li_do, flush=True)
    elif ma != 200 and not treo:
        print("  Tavily lỗi HTTP %d" % ma, flush=True)
    kq = d.get("results") if isinstance(d, dict) else None
    return [{"url": str(x.get("url")), "tieuDe": str(x.get("title") or ""), "noiDung": re.sub(r"\s+", " ", str(x.get("content") or "")).strip()}
            for x in (kq or []) if isinstance(x, dict) and str(x.get("url") or "").startswith("http")]


def so_lieu(chu_de, lop="", toi_da=3):
    """Trích đoạn có con số, kèm tên miền nguồn, cho câu hỏi thực tiễn. → (đoạn chữ, [tên miền]) hoặc ('', [])."""
    dong, nguon = [], []
    for cd in list(dict.fromkeys(re.sub(r"\s+", " ", str(c)).strip()[:110] for c in chu_de if str(c).strip()))[:toi_da]:
        for r in tim("%s: thông số kĩ thuật, số liệu thực tế, ứng dụng trong đời sống" % cd, 5):
            cau = [c.strip() for c in re.split(r"(?<=[.!?])\s+", r["noiDung"]) if re.search(r"\d", c) and 20 < len(c.strip()) < 320][:2]
            if not cau:
                continue
            mien = urlparse(r["url"]).netloc.replace("www.", "")
            dong.append("- %s (nguồn: %s)" % (" ".join(cau), mien))
            nguon.append(mien)
    return "\n".join(dong)[:4000], list(dict.fromkeys(nguon))


def thu():
    if not os.environ.get(TEN_KHOA, "").strip():
        print("❌ THIẾU %s trong GitHub Secrets" % TEN_KHOA, flush=True)
        return 1
    print("✅ Có %s" % TEN_KHOA, flush=True)
    a = tim("đề thi học sinh giỏi Vật lí 12 file pdf")
    print("%s Tìm tài liệu: %d kết quả%s" % ("✅" if a else "❌", len(a), ", ví dụ " + a[0]["url"] if a else ""), flush=True)
    chu, nguon = so_lieu(["Tụ điện trong máy khử rung tim"])
    print("%s Tra số liệu thực tế: %d nguồn\n%s" % ("✅" if chu else "❌", len(nguon), chu[:600]), flush=True)
    return 0 if a and chu else 1


if __name__ == "__main__" and "--thu" in sys.argv:
    sys.exit(thu())
