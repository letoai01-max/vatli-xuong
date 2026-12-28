"""
tavily_xuong.py – KHOÁ DỰ PHÒNG CHO KHÂU TÌM KIẾM WEB [27/12/2026]

Chỉ chạy khi nguồn chính không cho kết quả:
  1. tim_kiem.py, tai_tai_lieu.py: DuckDuckGo và Brave trả rỗng hoặc bị chặn → tim(q).
  2. tao_de.py: mọi khoá Gemini hết Google Search → so_lieu(chủ đề) lấy trích đoạn CÓ NGUỒN cho câu thực tiễn.
[28/12/2026] Ba điều chỉnh, đều nằm trong tệp này (nơi gọi không đổi):
  - Giữ nhịp tháng: lượt gọi đầu tiên hỏi Tavily còn bao nhiêu lượt, rồi chia đều cho số ngày còn lại của tháng. Không hỏi được → trần như cũ.
  - Không lấy mạng xã hội, video (exclude_domains); cùng một câu hỏi trong một lượt chạy chỉ hỏi một lần.
  - so_lieu(): Cloudflare bge-m3 (nhúng đa ngôn ngữ, dưới 1 neuron mỗi chủ đề) chọn trích đoạn sát chủ đề nhất. Không có Cloudflare → thứ tự như cũ.
Gói miễn phí 1.000 lượt/tháng. Mỗi lượt chạy dùng tối đa TAVILY_TRAN lượt (mặc định 12). Tắt: TAVILY = 0.
Thiếu khoá, hết lượt, lỗi → trả rỗng, xưởng chạy như trước. Không in giá trị khoá.
[28/12/2026] Nhiều khoá: TAVILY_API_KEY (khoá chính), TAVILY_API_KEY1, TAVILY_API_KEY2… (hoặc _1, _2). Mỗi lúc chỉ dùng MỘT khoá; khoá bị từ chối
  (hỏng, thu hồi) thì chuyển sang khoá kế. Khoá HẾT LƯỢT thì dừng, KHÔNG chuyển sang tài khoản khác: điều khoản Tavily cấm vượt hạn mức bằng nhiều
  tài khoản (tavily.com/policy). Cần thêm lượt: bật trả theo lượt dùng ở tài khoản chính.
Khoá: TAVILY_API_KEY trong GitHub Secrets. Thử khoá: python tavily_xuong.py --thu   (workflow thu_tavily.yml)
"""
import calendar
import datetime as dt
import math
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
_TT = {"goi": 0, "dung": "", "nhip": None, "da_hoi": {}, "hong": set()}
BO_MIEN = ["youtube.com", "facebook.com", "tiktok.com", "instagram.com", "x.com", "twitter.com", "pinterest.com"]
NHIP_IT_NHAT = 3         # tháng sắp cạn vẫn cho mỗi lượt chạy vài lượt


def dat_lai():
    _TT.update(goi=0, dung="", nhip=None, da_hoi={}, hong=set())


def _so(ten, mac_dinh):
    try:
        return int(float((os.environ.get(ten) or os.environ.get("CFG_" + ten) or mac_dinh)))
    except ValueError:
        return int(mac_dinh)


def ds_khoa():
    """[(tên, giá trị)]: khoá chính trước, rồi các khoá đánh số. Bỏ khoá trống, khoá trùng giá trị, khoá đã bị từ chối trong lượt chạy này."""
    ten = [(int(m.group(1) or 0), t) for t in os.environ for m in [re.fullmatch(TEN_KHOA + r"(?:_?(\d{1,2}))?", t)] if m]
    ra, thay = [], set()
    for _, t in sorted(ten):
        k = os.environ[t].strip()
        if k and k not in thay:
            thay.add(k)
            ra.append((t, k))
    if Q and hasattr(Q, "xep_nghi"):
        ra = Q.xep_nghi(ra)                      # khoá thầy cho nghỉ ở Meta - agent xuống cuối
    return [x for x in ra if x[0] not in _TT["hong"]]


def san_sang():
    tat = (os.environ.get("TAVILY") or os.environ.get("CFG_TAVILY") or "1").strip().lower() in ("0", "false", "off", "no", "tat", "tắt")
    return bool(ds_khoa()) and not tat and not _TT["dung"] and _TT["goi"] < _so("TAVILY_TRAN", 12)


def _tran_theo_nhip(con, hom_nay=None):
    """Số lượt mỗi lượt chạy được dùng khi tháng còn `con` lượt (hàm thuần, kiểm thử được)."""
    n = hom_nay or dt.date.today()
    ngay_con = calendar.monthrange(n.year, n.month)[1] - n.day + 1
    return max(0, min(con, _so("TAVILY_TRAN", 12), max(NHIP_IT_NHAT, math.ceil(con / ngay_con))))


def _xem_nhip():
    """Hỏi số lượt còn lại đúng một lần mỗi lượt chạy. Lỗi hoặc dữ liệu lạ → giữ trần TAVILY_TRAN."""
    if _TT["nhip"] is not None:
        return
    _TT["nhip"] = _so("TAVILY_TRAN", 12)
    try:
        r = requests.get("https://api.tavily.com/usage", timeout=15, headers={"Authorization": "Bearer " + ds_khoa()[0][1]})
        d = r.json() if r.status_code == 200 else {}
        k, a = d.get("key") or {}, d.get("account") or {}
        con = [int(g) - int(u or 0) for g, u in ((k.get("limit"), k.get("usage")), (a.get("plan_limit"), a.get("plan_usage"))) if g is not None]
        if con:
            _TT["nhip"] = _tran_theo_nhip(max(0, min(con)))
            print("ℹ️ Tavily còn %d lượt trong tháng, lượt chạy này dùng tối đa %d." % (max(0, min(con)), _TT["nhip"]), flush=True)
    except Exception as e:
        print("ℹ️ Không xem được hạn mức Tavily (%s), dùng trần %d." % (type(e).__name__, _TT["nhip"]), flush=True)


def tim(q, so_kq=8):
    """→ [{url, tieuDe, noiDung}] hoặc []."""
    khoa_hoi = (str(q).strip()[:390], so_kq)
    if khoa_hoi in _TT["da_hoi"]:
        return list(_TT["da_hoi"][khoa_hoi])
    if not san_sang() or not khoa_hoi[0]:
        return []
    _xem_nhip()
    if _TT["goi"] >= _TT["nhip"]:
        return []
    ten, khoa = ds_khoa()[0]
    _TT["goi"] += 1
    ma, treo, d = 0, False, {}
    try:
        r = requests.post("https://api.tavily.com/search", timeout=40, headers={"Authorization": "Bearer " + khoa},
                          json={"query": str(q)[:390], "max_results": so_kq, "search_depth": "basic", "country": "vietnam", "exclude_domains": BO_MIEN})
        ma = r.status_code
        d = r.json() if ma == 200 else {}
    except requests.RequestException as e:
        treo = True
        print("  Tavily: %s" % type(e).__name__, flush=True)
    except ValueError:
        d = {}
    if Q:
        try:
            Q.ghi_luot("xưởng tavily-search [%s]" % ten, 429 if ma in (432, 433) else ma, treo=treo)
        except Exception:
            pass
    if ma in (401, 403):
        _TT["hong"].add(ten)
        if ds_khoa():                            # khoá hỏng: hỏi lại bằng khoá dự phòng, xem lại hạn mức của khoá đó
            print("ℹ️ Tavily: %s bị từ chối, chuyển sang %s." % (ten, ds_khoa()[0][0]), flush=True)
            _TT["nhip"] = None
            return tim(q, so_kq)
    li_do = {401: "khoá bị từ chối, kiểm tra lại secret %s" % ten, 403: "khoá bị từ chối", 432: "hết lượt miễn phí của tháng", 433: "hết lượt"}.get(ma)
    if li_do:
        _TT["dung"] = li_do
        print("ℹ️ Tavily: %s. Xưởng làm tiếp như trước." % li_do, flush=True)
    elif ma != 200 and not treo:
        print("  Tavily lỗi HTTP %d" % ma, flush=True)
    kq = d.get("results") if isinstance(d, dict) else None
    ra = [{"url": str(x.get("url")), "tieuDe": str(x.get("title") or ""), "noiDung": re.sub(r"\s+", " ", str(x.get("content") or "")).strip()}
            for x in (kq or []) if isinstance(x, dict) and str(x.get("url") or "").startswith("http")]
    if ra:
        _TT["da_hoi"][khoa_hoi] = ra
    return list(ra)


def _xep_sat_chu_de(chu_de, ds):
    """Xếp [(câu, miền)] theo độ sát nghĩa với chủ đề bằng bge-m3. Thiếu khoá, hết ngân sách, lỗi → giữ nguyên thứ tự."""
    if len(ds) < 2:
        return ds
    try:
        import cloudflare_xuong as CFX
        if not CFX.san_sang():
            return ds
        v = CFX.CF.nhung([chu_de] + [c for c, _ in ds])
        do = lambda a, b: sum(x * y for x, y in zip(a, b)) / ((math.sqrt(sum(x * x for x in a)) * math.sqrt(sum(y * y for y in b))) or 1.0)
        diem = [do(v[0], x) for x in v[1:]]
        return [ds[i] for i in sorted(range(len(ds)), key=lambda i: -diem[i])]
    except Exception as e:
        print("ℹ️ Không xếp được trích đoạn bằng Cloudflare (%s), giữ thứ tự của Tavily." % type(e).__name__, flush=True)
        return ds


def so_lieu(chu_de, lop="", toi_da=3):
    """Trích đoạn có con số, kèm tên miền nguồn, cho câu hỏi thực tiễn. → (đoạn chữ, [tên miền]) hoặc ('', [])."""
    dong, nguon = [], []
    for cd in list(dict.fromkeys(re.sub(r"\s+", " ", str(c)).strip()[:110] for c in chu_de if str(c).strip()))[:toi_da]:
        ung = []
        for r in tim("%s: thông số kĩ thuật, số liệu thực tế, ứng dụng trong đời sống" % cd, 8):
            cau = [c.strip() for c in re.split(r"(?<=[.!?])\s+", r["noiDung"]) if re.search(r"\d", c) and 20 < len(c.strip()) < 320][:2]
            if not cau:
                continue
            ung.append((" ".join(cau), urlparse(r["url"]).netloc.replace("www.", "")))
        for cau, mien in _xep_sat_chu_de(cd, ung)[:5]:
            dong.append("- %s (nguồn: %s)" % (cau, mien))
            nguon.append(mien)
    return "\n".join(dong)[:4000], list(dict.fromkeys(nguon))


def thu():
    if not ds_khoa():
        print("❌ THIẾU %s trong GitHub Secrets" % TEN_KHOA, flush=True)
        return 1
    for ten, k in ds_khoa():                     # xem từng khoá còn sống không; lệnh này không tìm kiếm
        try:
            r = requests.get("https://api.tavily.com/usage", timeout=15, headers={"Authorization": "Bearer " + k})
            if Q:
                Q.ghi_luot("xưởng tavily-kiem-tra [%s]" % ten, r.status_code)       # để khoá dự phòng hiện trên Bản đồ khoá của Meta - agent
            u = (r.json().get("key") or {}) if r.status_code == 200 else {}
            print("%s %s: %s" % ("✅" if r.status_code == 200 else "❌", ten, "dùng được, đã dùng %s/%s lượt tháng này" % (u.get("usage"), u.get("limit") or "không giới hạn riêng")
                                 if r.status_code == 200 else "HTTP %d" % r.status_code), flush=True)
        except Exception as e:
            print("⚠️ %s: không kiểm được (%s)" % (ten, type(e).__name__), flush=True)
    a = tim("đề thi học sinh giỏi Vật lí 12 file pdf")
    print("%s Tìm tài liệu: %d kết quả%s" % ("✅" if a else "❌", len(a), ", ví dụ " + a[0]["url"] if a else ""), flush=True)
    chu, nguon = so_lieu(["Tụ điện trong máy khử rung tim"])
    print("%s Tra số liệu thực tế: %d nguồn\n%s" % ("✅" if chu else "❌", len(nguon), chu[:600]), flush=True)
    return 0 if a and chu else 1


if __name__ == "__main__" and "--thu" in sys.argv:
    sys.exit(thu())
