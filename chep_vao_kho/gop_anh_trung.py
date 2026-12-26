"""
gop_anh_trung.py – GỘP ẢNH TRÙNG NỘI DUNG trong images/ (chạy tay: Actions → gop_anh_trung).   [26/12/2026]

Nhiều tệp trong images/ có cùng nội dung nhưng khác tên. Làm theo ba bước tách rời, bước sau chỉ chạy khi thầy chọn:
  xem (mặc định)  chỉ đếm và in: bao nhiêu nhóm trùng, bao nhiêu ô "Link ảnh" sẽ đổi, tiết kiệm bao nhiêu MB. Không ghi gì.
  gop             đổi các link trong cột "Link ảnh" của NganHangCauHoi từ bản trùng sang một bản giữ lại (nội dung ảnh y hệt).
                  Trước khi ghi lưu sao_luu_link_anh_<giờ>.csv (tải ở mục Artifacts của lượt chạy). KHÔNG xoá tệp nào.
  xoa             chỉ xoá các tệp trùng mà KHÔNG tab nào của Kho chung còn nhắc tới, và bản giữ lại vẫn còn trên đĩa.
Nên chạy: xem → gop → mở trang xem thử vài câu có hình → xoa. Hoàn tác "gop": chép cột link_cu trong tệp sao lưu trở lại; hoàn tác "xoa": Revert commit.
Chỉ so nội dung tuyệt đối (MD5 + kích thước); ảnh na ná nhau không bị gộp. Không gọi AI. Kiểm thử: kiem_thu_gop_anh.py.
"""
import collections, csv, datetime as dt, hashlib, json, os, re, sys, unicodedata
from urllib.parse import quote, unquote

THU_MUC = "images"
nfc = lambda s: unicodedata.normalize("NFC", s)
RE_TACH = re.compile(r"([,;\s]+)")


def tim_nhom_trung(thu_muc=THU_MUC):
    """→ ({tên trùng: tên giữ lại}, số byte thừa). Ưu tiên giữ tên fig_… (tên đặt theo nội dung), rồi tên ngắn nhất."""
    nhom = collections.defaultdict(list)
    for ten in os.listdir(thu_muc):
        p = os.path.join(thu_muc, ten)
        if os.path.isfile(p):
            with open(p, "rb") as f:
                b = f.read()
            nhom[(len(b), hashlib.md5(b).hexdigest())].append(ten)
    doi, thua = {}, 0
    for (co, _), ds in nhom.items():
        ds.sort(key=lambda t: (not t.startswith("fig_"), not t.isascii(), len(t), t))
        for t in ds[1:]:
            doi[t] = ds[0]
            thua += co
    return doi, thua


def _ten(manh):
    """Tên tệp trong một mảnh link trỏ vào images/ của kho; None nếu là link khác (Drive…)."""
    m = re.match(r"^(?:\./)?images/([^/?#]+)$|^https?://(?:raw\.githubusercontent\.com|[\w-]+\.github\.io)/.*?/images/([^/?#]+)$", manh)
    return (m.group(1) or m.group(2)) if m else None


def doi_link(o, doi):
    """Đổi tên trùng → tên giữ lại trong một ô; giữ nguyên dạng link (tương đối / http) và thứ tự, bỏ hình lặp lại do gộp. Ô không dính ảnh trùng → trả nguyên văn."""
    tra = {nfc(k): v for k, v in doi.items()} if not isinstance(doi, _Tra) else doi
    manh, thay = [m for m in RE_TACH.split(str(o or ""))], False
    ds = []
    for m in manh[::2]:
        t = _ten(m)
        moi = tra.get(nfc(unquote(t))) if t else None
        if moi:
            m = m[:len(m) - len(t)] + (quote(moi) if "%" in t or m.startswith("http") else moi)
            thay = True
        ds.append(m)
    if not thay:
        return o
    ra, co = [], set()
    for m in ds:
        khoa = nfc(unquote(_ten(m))) if _ten(m) else m
        if m and khoa not in co:
            co.add(khoa)
            ra.append(m)
    return ", ".join(ra)


class _Tra(dict):
    """Bảng tra tên (NFC) dựng sẵn một lần cho cả nghìn ô."""


def lap_thay_doi(d, doi):
    """→ [(mã câu, link cũ, link mới)] trên get_all_values() của NganHangCauHoi."""
    td = [str(t).strip().lower() for t in d[0]]
    c_ma, c_anh = td.index("mã câu"), td.index("link ảnh")
    tra = _Tra((nfc(k), v) for k, v in doi.items())
    ra = []
    for r in d[1:]:
        cu = str(r[c_anh]) if len(r) > c_anh else ""
        moi = doi_link(cu, tra) if cu else cu
        if moi != cu and r[c_ma].strip():
            ra.append((r[c_ma].strip(), cu, moi))
    return ra


def ten_con_dung(cac_bang):
    """Mọi tên tệp images/… còn được nhắc trong các bảng (list các get_all_values)."""
    ra = set()
    for d in cac_bang:
        for r in d:
            for o in r:
                for t in re.findall(r"images/([^/?#\s,;\"'()<>|]+)", str(o)) if "images/" in str(o) else ():
                    ra.add(nfc(unquote(t)))
    return ra


def main():
    che_do = (os.environ.get("CHE_DO") or "xem").strip().lower()
    if che_do not in ("xem", "gop", "xoa"):
        sys.exit("CHE_DO phải là xem | gop | xoa")
    doi, thua = tim_nhom_trung()
    print("🖼️ %d tệp trùng nội dung, thừa %.1f MB. Chế độ: %s." % (len(doi), thua / 1e6, che_do), flush=True)
    import gspread
    from google.oauth2 import service_account
    quyen = "https://www.googleapis.com/auth/spreadsheets" + ("" if che_do == "gop" else ".readonly")          # xem / xoa không có quyền ghi Sheet
    gc = gspread.authorize(service_account.Credentials.from_service_account_info(json.loads(os.environ["GOOGLE_CREDENTIALS"]), scopes=[quyen]))
    kho = gc.open_by_key(os.environ["SHEET_ID"])
    if che_do == "xoa":
        bang = []
        for ws in kho.worksheets():
            bang.append(ws.get_all_values())                                      # đọc lỗi một tab → dừng hẳn, không xoá gì
        con = ten_con_dung(bang)
        xoa = [t for t, giu in doi.items() if nfc(t) not in con and os.path.isfile(os.path.join(THU_MUC, giu))]
        for t in xoa:
            os.remove(os.path.join(THU_MUC, t))
        print("🗑️ Đã xoá %d tệp trùng; giữ %d tệp trùng vì còn được nhắc tới trong Kho chung (chạy \"gop\" trước)." % (len(xoa), len(doi) - len(xoa)), flush=True)
        return
    ws = kho.worksheet("NganHangCauHoi")
    d = ws.get_all_values()
    thay = lap_thay_doi(d, doi)
    print("🔗 %d ô Link ảnh %s đổi sang bản giữ lại." % (len(thay), "sẽ" if che_do == "xem" else "cần"), flush=True)
    for ma, cu, moi in thay[:10]:
        print("   %s: %s → %s" % (ma, cu[:90], moi[:90]), flush=True)
    if che_do == "xem" or not thay:
        return
    ten = "sao_luu_link_anh_%s.csv" % dt.datetime.now(dt.timezone(dt.timedelta(hours=7))).strftime("%Y%m%d_%H%M")
    with open(ten, "w", encoding="utf-8-sig", newline="") as f:
        csv.writer(f).writerows([("ma_cau", "link_cu", "link_moi")] + thay)
    print("💾 Sao lưu: %s" % ten, flush=True)
    td = [str(t).strip().lower() for t in d[0]]
    c_ma, c_anh = td.index("mã câu") + 1, td.index("link ảnh") + 1
    vt = {v.strip(): i for i, v in enumerate(ws.col_values(c_ma), 1) if i > 1 and v.strip()}      # đọc lại ngay trước khi ghi: thầy vừa sửa link thì không đè
    hien = ws.col_values(c_anh)
    cap = [{"range": gspread.utils.rowcol_to_a1(vt[ma], c_anh), "values": [[moi]]} for ma, cu, moi in thay
           if ma in vt and vt[ma] <= len(hien) and hien[vt[ma] - 1] == cu]
    for i in range(0, len(cap), 400):
        ws.batch_update(cap[i:i + 400], value_input_option="RAW")
    print("✅ Đã đổi %d ô (bỏ qua %d ô vừa có người sửa). Chưa xoá tệp nào." % (len(cap), len(thay) - len(cap)), flush=True)


if __name__ == "__main__":
    main()
