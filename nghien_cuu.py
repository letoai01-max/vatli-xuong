"""
nghien_cuu.py – XƯỞNG CHO AGENT NGHIÊN CỨU & SÁNG KIẾN (Python, GitHub Actions) – nhận việc từ XuongNghienCuu.gs.

[21/12/2026] TỆP MỚI. Không sửa tệp nào của xưởng; chỉ DÙNG LẠI:
  - giao_thuc.Phien, doc_json_drive, ghi_docx_vao_tep, danh_dau_loi_tep (ghi kết quả có tiết chế 20 giây/lần);
  - de_cuong.ket_noi, ds_model, goi_gemini (xoay khoá miễn phí, chờ 429, xử lí 404, ghi quota – y như đề cương).

Hai loại việc (gói goi_nc_<mã>.json do Apps Script ghi lên Drive):
  1. ai_buoc  – Apps Script dựng sẵn lời nhắc từng mục (SKKN: mục 3, 4.1, 4.2, 5.1, 5.2, tóm tắt Mẫu 01; đơn TT18;
     KHKT: các giai đoạn huấn luyện). Xưởng gọi Gemini lần lượt:
       {{NOI_DUNG}} → nội dung các mục đã soạn trước đó (để tóm tắt);
       {{LIEN_KET}} → kết quả kiểm liên kết/DOI trong bài học sinh (xưởng tự kiểm bằng requests, song song).
     Sau mỗi mục: dò SỐ LIỆU LẠ (số có trong bài AI viết nhưng không có trong dữ liệu đầu vào) → soLa, để Apps Script cảnh báo.
  3. mau_02   – [21/12] điền Mẫu số 02 (công văn đề nghị cấp thành phố của đơn vị) với danh sách sáng kiến.
  2. word_mau – điền Mẫu số 01 và Mẫu số 03 (QĐ 94/2026/QĐ-UBND, tệp gốc của Sở trong mau_sang_kien/) bằng dữ liệu
     Apps Script trích từ Google Docs; ghi đè 2 tệp Word rỗng Apps Script tạo sẵn (tài khoản dịch vụ không tạo tệp mới).

Kết quả (ket_qua_nc_<mã>.json, lớp Phien): trangThai CHO|DANG_LAM|XONG|LOI|HOAN, ketQua{maMuc: chữ}, soLa{maMuc: [...]},
  lienKet[{url, ma, ketLuan}], model, tep{mau01, mau03}, canhBao[], hoanDen (khi HOAN: hết hạn mức, phần đã soạn vẫn trả về).
Apps Script luôn có đường lùi: LOI / HOAN / quá hạn chờ → tự soạn bằng cách cũ, không kẹt vì xưởng.

BẢO MẬT NHẬT KÝ: gói chứa lí lịch giáo viên và bài học sinh → nhật ký Actions chỉ in mã việc, mã mục, số kí tự; không in nội dung.
Biến môi trường: GOOGLE_CREDENTIALS, GEMINI_API_KEY[_1..9], GOI_ID, KQ_ID.
"""
import concurrent.futures as cf
import copy
import os
import re
import sys
import tempfile
import time

import giao_thuc as G

THU_MUC = os.path.dirname(os.path.abspath(__file__))
MAU_01 = os.path.join(THU_MUC, "mau_sang_kien", "Mau_01.docx")
MAU_03 = os.path.join(THU_MUC, "mau_sang_kien", "Mau_03.docx")
MAU_02 = os.path.join(THU_MUC, "mau_sang_kien", "Mau_02.docx")
LOAI = ("ai_buoc", "word_mau", "mau_02")
TOI_DA_BUOC = 8
TOI_DA_LIEN_KET = 15
GIAY_MOI_LIEN_KET = 15
TOI_DA_SO_LA = 15
PHUT_HOAN = 60


# =============================== KIỂM GÓI (hàm thuần) ===============================
def kiem_goi_nc(goi):
    """Danh sách lỗi của gói (rỗng = dùng được). Báo mọi lỗi cùng lúc."""
    if not isinstance(goi, dict):
        return ["gói không phải đối tượng JSON"]
    loi = []
    if goi.get("phienBan") != 1:
        loi.append("phienBan phải là 1")
    if goi.get("loai") not in LOAI:
        loi.append("loai phải là một trong %s" % ", ".join(LOAI))
    if not goi.get("ma"):
        loi.append("thiếu ma")
    if goi.get("loai") == "ai_buoc":
        ds = goi.get("buoc")
        if not isinstance(ds, list) or not ds:
            loi.append("ai_buoc cần buoc là danh sách khác rỗng")
        elif len(ds) > TOI_DA_BUOC:
            loi.append("tối đa %d bước mỗi gói" % TOI_DA_BUOC)
        else:
            for i, b in enumerate(ds):
                if not isinstance(b, dict) or not b.get("ma") or not b.get("he") or not b.get("nguoi"):
                    loi.append("buoc[%d] cần ma, he, nguoi" % i)
    if goi.get("loai") == "word_mau":
        d = goi.get("dich") or {}
        if not (d.get("mau01") and d.get("mau03")):
            loi.append("word_mau cần dich.mau01 và dich.mau03 (tệp Word rỗng do Apps Script tạo sẵn)")
        if not isinstance(goi.get("duLieu"), dict):
            loi.append("word_mau cần duLieu")
    if goi.get("loai") == "mau_02":
        if not (goi.get("dich") or {}).get("mau02"):
            loi.append("mau_02 cần dich.mau02 (tệp Word rỗng do Apps Script tạo sẵn)")
        if not isinstance((goi.get("duLieu") or {}).get("danhSach"), list):
            loi.append("mau_02 cần duLieu.danhSach")
    return loi


# =============================== LIÊN KẾT / DOI (hàm thuần + mạng tách riêng) ===============================
_RE_URL = re.compile(r"https?://[^\s<>\"')\]]+")
_RE_DOI = re.compile(r"\b10\.\d{4,9}/[^\s<>\"']+", re.I)


def tach_lien_ket(text):
    """URL và DOI (đổi thành https://doi.org/…) trong bài, giữ thứ tự, bỏ trùng, bỏ dấu câu cuối."""
    ds = []
    for u in _RE_URL.findall(text or ""):
        u = u.rstrip(".,;:")
        if u not in ds:
            ds.append(u)
    for d in _RE_DOI.findall(text or ""):
        d = d.rstrip(".,;:")
        if any(d in x for x in ds):
            continue
        u = "https://doi.org/" + d
        if u not in ds:
            ds.append(u)
    return ds


def ket_luan_ma(ma):
    if 200 <= ma < 400:
        return "✓ mở được"
    if ma in (401, 403, 429):
        return "? trang chặn kiểm tra tự động – mở tay để xác nhận"
    if ma < 0:
        return "✗ lỗi kết nối"
    return "✗ không mở được (mã %d)" % ma


def kiem_lien_ket(ds, lay=None):
    """Kiểm song song; lay(url) → mã HTTP (thay được khi test). Không đọc nội dung trang."""
    if lay is None:
        import requests

        def lay(url):
            try:
                with requests.get(url, timeout=GIAY_MOI_LIEN_KET, allow_redirects=True, stream=True,
                                  headers={"User-Agent": "Mozilla/5.0 (kiem-lien-ket; truong-hoc)"}) as r:
                    return r.status_code
            except requests.RequestException:
                return -1
    chon = ds[:TOI_DA_LIEN_KET]
    with cf.ThreadPoolExecutor(max_workers=6) as ex:
        ma = list(ex.map(lay, chon))
    kq = [{"url": u, "ma": m, "ketLuan": ket_luan_ma(m)} for u, m in zip(chon, ma)]
    if len(ds) > TOI_DA_LIEN_KET:
        kq.append({"url": "(còn %d liên kết)" % (len(ds) - TOI_DA_LIEN_KET), "ma": 0, "ketLuan": "? chưa kiểm"})
    return kq


def dong_lien_ket(kq):
    return "\n".join("- %s: %s" % (x["url"], x["ketLuan"]) for x in kq) or "- Không thấy liên kết/DOI trong bài."


# =============================== SỐ LIỆU LẠ (hàm thuần) ===============================
_RE_SO = re.compile(r"(?<![\w])(\d{1,3}(?:[.,]\d{3})+(?![\d])|\d+(?:[.,]\d+)?)(\s*%)?")
_RE_DANH_SO = re.compile(r"^\s*(?:\d+(?:\.\d+)*[.)]|[a-zđ][.)])\s")


def _gia_tri(s):
    """'1.234' → {1.234, 1234}; '0,50' → {0.5}."""
    out = set()
    s = s.strip()
    for t in (s.replace(",", "."), s.replace(".", "").replace(",", "."), s.replace(",", "")):
        try:
            out.add(round(float(t), 6))
        except ValueError:
            pass
    return out


def tap_so(text):
    tap = set()
    for m in _RE_SO.finditer(text or ""):
        tap |= _gia_tri(m.group(1))
    return tap


def so_la(viet, nguon):
    """Số trong bài AI viết mà không có trong nguồn (lời nhắc + dữ liệu). Bỏ số thứ tự đầu dòng, số nguyên 0–10 không kèm %."""
    co = tap_so(nguon)
    la = []
    for dong in (viet or "").splitlines():
        bo = _RE_DANH_SO.match(dong)
        phan = dong[bo.end():] if bo else dong
        for m in _RE_SO.finditer(phan):
            gt = _gia_tri(m.group(1))
            if not gt:
                continue
            v = min(gt)
            if not m.group(2) and float(v).is_integer() and 0 <= v <= 10:
                continue
            if gt & co:
                continue
            chu = (m.group(1) + (m.group(2) or "")).strip()
            if chu not in la:
                la.append(chu)
            if len(la) >= TOI_DA_SO_LA:
                return la
    return la


def thay_cho(nguoi, da_soan, lien_ket_chu):
    if "{{NOI_DUNG}}" in nguoi:
        nguoi = nguoi.replace("{{NOI_DUNG}}", "\n\n".join("[%s]\n%s" % (k, v) for k, v in da_soan.items())[:60000])
    if "{{LIEN_KET}}" in nguoi:
        nguoi = nguoi.replace("{{LIEN_KET}}", lien_ket_chu or "- Không thấy liên kết/DOI trong bài.")
    return nguoi


# =============================== ĐIỀN MẪU WORD (python-docx) ===============================
def _doan_bat_dau(doc, dau, sau=None):
    """Đoạn đầu tiên trong thân văn bản bắt đầu bằng `dau` (bỏ khoảng trắng đầu), nằm sau đoạn `sau` nếu có."""
    gap = sau is None
    for p in doc.paragraphs:
        if not gap:
            gap = p._p is sau._p
            continue
        if p.text.strip().startswith(dau):
            return p
    return None


def _dat_chu(p, text, dam=None):
    """Giữ định dạng lần chạy đầu, bỏ các lần chạy sau (kể cả dấu chú thích hướng dẫn điền mẫu)."""
    runs = p.runs
    if not runs:
        r = p.add_run(text)
    else:
        r = runs[0]
        for x in runs[1:]:
            x._r.getparent().remove(x._r)
        for fn in p._p.xpath(".//w:footnoteReference"):
            fn.getparent().getparent().remove(fn.getparent())
        r.text = text
    if dam is not None:
        r.bold = dam
    return p


def _xoa(el):
    e = el._p if hasattr(el, "_p") else (el._tbl if hasattr(el, "_tbl") else el)
    e.getparent().remove(e)


def _doan_moi_sau(moc, mau, text, dam=None):
    """Thêm đoạn chép định dạng của đoạn `mau` ngay sau phần tử `moc` (đoạn hoặc bảng). Trả đoạn mới."""
    from docx.text.paragraph import Paragraph
    moi = copy.deepcopy(mau._p)
    for r in moi.xpath("./w:r|./w:hyperlink"):
        moi.remove(r)
    (moc._p if hasattr(moc, "_p") else moc._tbl).addnext(moi)
    p = Paragraph(moi, mau._parent)
    goc = mau.runs[0] if mau.runs else None
    r = p.add_run(text)
    if goc is not None and goc._r.rPr is not None:
        r._r.insert(0, copy.deepcopy(goc._r.rPr))
    if dam is not None:
        r.bold = dam
    if goc is not None and goc.italic:
        r.italic = False
    return p


def _bang_sau(doc, moc, hang):
    """Bảng kẻ ô (Table Grid) ngay sau phần tử `moc`; dòng đầu in đậm."""
    n = max(len(h) for h in hang)
    t = doc.add_table(rows=len(hang), cols=n)
    try:
        t.style = doc.styles["Table Grid"]
    except KeyError:
        pass
    for i, h in enumerate(hang):
        for j in range(n):
            c = t.rows[i].cells[j]
            c.text = h[j] if j < len(h) else ""
            if i == 0:
                for r in c.paragraphs[0].runs:
                    r.bold = True
    (moc._p if hasattr(moc, "_p") else moc._tbl).addnext(t._tbl)
    return t


def chia_khoi(dong):
    """Dòng có ' | ' liền nhau → bảng; còn lại → đoạn. Bỏ dòng kẻ markdown (|---|)."""
    khoi = []
    for s in dong:
        s = str(s).strip()
        if not s or (re.fullmatch(r"[\s|:\-]+", s) and "-" in s):
            continue
        if " | " in s:
            o = [x.strip() for x in s.strip("|").split("|")]
            if khoi and khoi[-1][0] == "bang" and len(khoi[-1][1][0]) == len(o):
                khoi[-1][1].append(o)
            else:
                khoi.append(("bang", [o]))
        else:
            khoi.append(("chu", s))
    return [("chu", " | ".join(k[1][0])) if k[0] == "bang" and len(k[1]) == 1 else k for k in khoi]


def _ghi_noi_dung(doc, moc, mau, dong):
    """Ghi các dòng sau `moc` theo định dạng `mau`; trả phần tử cuối cùng đã ghi."""
    cuoi = moc
    for loai, gt in chia_khoi(dong):
        if loai == "chu":
            cuoi = _doan_moi_sau(cuoi, mau, gt, dam=bool(re.match(r"^[a-zđ]\)\s", gt) and len(gt) < 140))
        else:
            cuoi = _bang_sau(doc, cuoi, gt)
    return cuoi


def _dien_bang(t, hang_du_lieu, tu_dong=1):
    """Điền bảng từ dòng `tu_dong`; thêm dòng bằng cách chép dòng cuối, bớt dòng thừa."""
    can = tu_dong + max(1, len(hang_du_lieu))
    while len(t.rows) < can:
        t._tbl.append(copy.deepcopy(t.rows[-1]._tr))
    while len(t.rows) > can:
        t._tbl.remove(t.rows[-1]._tr)
    for i, h in enumerate(hang_du_lieu):
        for j, c in enumerate(t.rows[tu_dong + i].cells):
            gt = str(h[j]) if j < len(h) else ""
            p = c.paragraphs[0]
            for x in c.paragraphs[1:]:
                x._p.getparent().remove(x._p)
            _dat_chu(p, gt)


def _them_ten_ky(cell, ten, cach=3):
    """Thêm `cach` dòng trống (chỗ kí) rồi họ tên in đậm vào cuối ô chữ kí."""
    if not ten:
        return None
    cuoi = mau = cell.paragraphs[-1]
    for _ in range(cach):
        cuoi = _doan_moi_sau(cuoi, mau, "")
    return _doan_moi_sau(cuoi, mau, ten, dam=True)


def dien_mau_01(duong_mau, d, duong_ra):
    """Điền Mẫu số 01. Trả danh sách cảnh báo (mục không tìm thấy trong mẫu)."""
    import docx
    doc, cb = docx.Document(duong_mau), []

    def dat(dau, chu, dam=None):
        p = _doan_bat_dau(doc, dau)
        if p is None:
            cb.append("Mẫu 01: không thấy dòng '%s'" % dau)
        else:
            _dat_chu(p, chu, dam)
        return p

    dat("VÀ KHẢ NĂNG NHÂN RỘNG", "VÀ KHẢ NĂNG NHÂN RỘNG %s CỦA SÁNG KIẾN" % (d.get("cap") or "CẤP CƠ SỞ"), True)
    dat("Kính gửi:", "Kính gửi: " + (d.get("kinhGui") or "……………………………"))
    tg = d.get("tacGia") or []
    hang = [[i + 1, x[0], x[1], x[2], x[3]] for i, x in enumerate(tg)]
    if doc.tables:
        _dien_bang(doc.tables[0], hang or [["1", "", "", "", ""]])
    dat("Là tác giả", "Là tác giả (nhóm tác giả) của sáng kiến: " + (d.get("ten") or ""))
    dat("1. Lĩnh vực", "1. Lĩnh vực áp dụng sáng kiến: " + (d.get("linhVuc") or ""))
    dat("2. Ngày sáng kiến", "2. Ngày sáng kiến được áp dụng lần đầu hoặc áp dụng thử: " + (d.get("ngayApDung") or ""))
    p3 = dat("3. Nội dung", "3. Nội dung, hiệu quả áp dụng và khả năng nhân rộng của sáng kiến (tóm tắt):")
    if p3 is not None:
        _ghi_noi_dung(doc, p3, p3, d.get("tomTat") or [])
    dat("4. Những thông tin", "4. Những thông tin cần được bảo mật (nếu có): " + (d.get("baoMat") or "Không"))
    p5 = dat("5. Các tài liệu", "5. Các tài liệu kèm theo:")
    if p5 is not None:
        _ghi_noi_dung(doc, p5, p5, ["- " + str(x).lstrip("-• ").strip() for x in (d.get("taiLieu") or [])])
    dat("6. Cam kết", "6. Cam kết không sao chép hoặc vi phạm bản quyền: " + (d.get("camKet") or ""))
    ptp = _doan_bat_dau(doc, "Đối với hồ sơ đề nghị công nhận cấp thành phố")
    if ptp is not None:
        if d.get("cap") == "CẤP THÀNH PHỐ":
            _dat_chu(ptp, "Đối với hồ sơ đề nghị công nhận cấp thành phố: Hiệu quả áp dụng và khả năng nhân rộng cấp cơ sở "
                          "của sáng kiến đã được công nhận tại văn bản " + (d.get("vbCoSo") or "……") + ".")
        else:
            _xoa(ptp)
    if len(doc.tables) > 1:
        _them_ten_ky(doc.tables[-1].rows[0].cells[0], d.get("tenKy"))
    doc.save(duong_ra)
    return cb


def dien_mau_03(duong_mau, d, duong_ra):
    """Điền Mẫu số 03. Trả danh sách cảnh báo."""
    import docx
    doc, cb = docx.Document(duong_mau), []
    ly = d.get("ly") or {}

    def dat(dau, chu, dam=None):
        p = _doan_bat_dau(doc, dau)
        if p is None:
            cb.append("Mẫu 03: không thấy dòng '%s'" % dau)
        else:
            _dat_chu(p, chu, dam)
        return p

    dat("- Họ và tên:", "- Họ và tên: %s        Giới tính: %s" % (ly.get("hoTen") or "……", ly.get("gioiTinh") or "……"))
    dat("- Sinh ngày:", "- Sinh ngày: " + (ly.get("ngaySinh") or "……"))
    dat("- Chức vụ, đơn vị công tác:", "- Chức vụ, đơn vị công tác: " + (ly.get("chucVuDonVi") or "……"))
    dat("- Trình độ chuyên môn", "- Trình độ chuyên môn, nghiệp vụ: " + (ly.get("trinhDo") or "……"))
    dat("- Học hàm, học vị:", "- Học hàm, học vị: " + (ly.get("hocVi") or "……"))
    dat("- Số điện thoại:", "- Số điện thoại: " + (ly.get("sdt") or "……"))
    nhom = d.get("nhom") or []
    p_nhom = _doan_bat_dau(doc, "* Nếu là nhóm tác giả")
    bang_nhom = doc.tables[0] if len(doc.tables) > 1 else None
    if nhom and bang_nhom is not None:
        if p_nhom is not None:
            _dat_chu(p_nhom, "* Nhóm tác giả:")
        _dien_bang(bang_nhom, [[i + 1] + list(x) for i, x in enumerate(nhom)])
    else:
        if p_nhom is not None:
            _xoa(p_nhom)
        if bang_nhom is not None:
            _xoa(bang_nhom)
    p1 = dat("1. Tên sáng kiến:", "1. Tên sáng kiến: " + (d.get("tenII") or d.get("ten") or ""))
    if p1 is not None:
        hd = _doan_bat_dau(doc, "(Ghi rõ tên sáng kiến", p1)
        if hd is not None:
            _xoa(hd)
    dat("2. Lĩnh vực áp dụng:", "2. Lĩnh vực áp dụng: " + (d.get("linhVucII") or d.get("linhVuc") or ""))
    muc = d.get("muc") or {}
    for tieu_de, huong_dan, ma in (("3. Nội dung của sáng kiến", "Nêu giải pháp", "II_3"),
                                   ("4.1. Kết quả áp dụng thực tế", "Nêu địa điểm", "IV_1"),
                                   ("4.2. Lợi ích thiết thực", "Nêu lợi ích", "IV_2"),
                                   ("5.1. Đối tượng và phạm vi nhân rộng", "Xác định đối tượng", "V_1"),
                                   ("5.2. Điều kiện và phương án nhân rộng", "Trình bày quy trình", "V_2")):
        td = _doan_bat_dau(doc, tieu_de)
        if td is None:
            cb.append("Mẫu 03: không thấy mục '%s'" % tieu_de)
            continue
        hd = _doan_bat_dau(doc, huong_dan, td)
        cho = _doan_bat_dau(doc, "………", td)
        mau = hd or cho or td
        dong = muc.get(ma) or []
        if not dong:
            cb.append("Mẫu 03: mục '%s' chưa có nội dung trong Google Docs" % tieu_de)
            continue
        _ghi_noi_dung(doc, cho or hd or td, mau, dong)
        for x in (hd, cho):
            if x is not None:
                _xoa(x)
    p6 = dat("6. Danh sách tập thể", "6. Danh sách tập thể, cá nhân đã tham gia áp dụng thử hoặc áp dụng sáng kiến (nếu có):")
    if p6 is not None:
        hd = _doan_bat_dau(doc, "Ghi rõ tên, địa chỉ", p6)
        dong = ["- " + str(x).lstrip("-• ").strip() for x in (d.get("dsApDung") or [])] or ["Không."]
        _ghi_noi_dung(doc, hd or p6, hd or p6, dong)
        if hd is not None:
            _xoa(hd)
    # chữ kí
    if len(doc.tables) >= 1:
        cell = doc.tables[-1].rows[0].cells[-1]
        ps = cell.paragraphs
        i_dong = next((i for i, p in enumerate(ps) if p.text.startswith("ĐỒNG TÁC GIẢ")), None)
        if nhom and len(nhom) > 1 and i_dong is not None:
            if d.get("tenKy") and i_dong >= 1 and not ps[i_dong - 1].text.strip():
                _dat_chu(ps[i_dong - 1], d["tenKy"], True)       # tên tác giả ngay trên khối đồng tác giả
            cuoi = ps[-1]
            for _ in range(3):
                cuoi = _doan_moi_sau(cuoi, ps[i_dong], "", dam=False)
            for ten in d.get("dongTacGiaKy") or []:
                cuoi = _doan_moi_sau(cuoi, ps[i_dong], ten, dam=True)
        else:
            if i_dong is not None:
                for p in ps[i_dong:]:
                    _xoa(p)
            _them_ten_ky(cell, d.get("tenKy"))
    doc.save(duong_ra)
    return cb


def dien_mau_02(duong_mau, d, duong_ra):
    """[21/12] Điền Mẫu số 02 (công văn đề nghị cấp thành phố của đơn vị). Trả danh sách cảnh báo."""
    import docx
    doc, cb = docx.Document(duong_mau), []
    nam = d.get("nam") or "…"

    def dat(dau, chu, dam=None):
        p = _doan_bat_dau(doc, dau)
        if p is None:
            cb.append("Mẫu 02: không thấy dòng '%s'" % dau)
        else:
            _dat_chu(p, chu, dam)
        return p

    if doc.tables:
        dau = doc.tables[0]
        o = dau.rows[0].cells[0].paragraphs
        if d.get("donViCapTren") and len(o) > 0:
            _dat_chu(o[0], d["donViCapTren"].upper())
        if d.get("donViCoSo") and len(o) > 1:
            _dat_chu(o[1], d["donViCoSo"].upper(), True)
        for p in dau.rows[1].cells[0].paragraphs:
            if p.text.strip().startswith("Số:") and d.get("soCV"):
                _dat_chu(p, "Số: " + d["soCV"])
        for p in dau.rows[1].cells[-1].paragraphs:      # mẫu gốc in sẵn "năm 2026"
            if "Hải Phòng, ngày" in p.text and d.get("nam"):
                _dat_chu(p, re.sub(r"năm\s*\d{4}\s*$", "năm " + d["nam"], p.text))
    dat("Kính gửi:", "Kính gửi: " + (d.get("kinhGui") or "…………………"))
    dat("I. KẾT QUẢ XÉT", "I. KẾT QUẢ XÉT, CÔNG NHẬN HIỆU QUẢ ÁP DỤNG VÀ KHẢ NĂNG NHÂN RỘNG CẤP CƠ SỞ NĂM " + nam)
    dat("- Số lượng sáng kiến được đề nghị", "- Số lượng sáng kiến được đề nghị công nhận hiệu quả áp dụng và khả năng nhân rộng cấp cơ sở: %s sáng kiến." % (d.get("soDeNghiCS") or "…"))
    dat("- Số lượng sáng kiến được công nhận", "- Số lượng sáng kiến được công nhận hiệu quả áp dụng và khả năng nhân rộng cấp cơ sở: %s sáng kiến." % (d.get("soCongNhanCS") or "…"))
    dat("- Văn bản công nhận", "- Văn bản công nhận (số, ký hiệu, ngày, tháng, năm, cơ quan ban hành): " + (d.get("vbCongNhanCS") or "……………"))
    dat("II. ĐỀ NGHỊ XÉT", "II. ĐỀ NGHỊ XÉT, CÔNG NHẬN HIỆU QUẢ ÁP DỤNG VÀ KHẢ NĂNG NHÂN RỘNG CẤP THÀNH PHỐ NĂM " + nam)
    ds = d.get("danhSach") or []
    dat("Đề nghị Sở", "Đề nghị Sở %s tổng hợp, tổ chức đánh giá, công nhận hiệu quả áp dụng và khả năng nhân rộng cấp thành phố "
                     "đối với %d sáng kiến, cụ thể như sau:" % (d.get("soNhan") or "…………", len(ds)))
    if len(doc.tables) > 1:
        _dien_bang(doc.tables[1], [[i + 1] + list(x)[:3] for i, x in enumerate(ds)] or [["1", "", "", ""]])
    if len(doc.tables) > 2 and d.get("thuTruong"):
        _them_ten_ky(doc.tables[-1].rows[0].cells[-1], d["thuTruong"], cach=0)
    doc.save(duong_ra)
    return cb


# =============================== CHẠY VIỆC ===============================
def chay_ai_buoc(ph, goi, goi_gemini, cac_model, lay=None):
    """Trả (ketQua, soLa, lienKet, model). goi_gemini(he, nguoi, co_code, cac_model) → (chữ, model)."""
    ket_qua, so_la_moi, model = {}, {}, ""
    lien_ket, lien_ket_chu = [], ""
    if goi.get("kiemLienKet"):
        ds = tach_lien_ket(goi["kiemLienKet"])
        ph.tien_do("kiểm liên kết", 3, "%d liên kết/DOI" % len(ds))
        lien_ket = kiem_lien_ket(ds, lay) if ds else []
        lien_ket_chu = dong_lien_ket(lien_ket)
        ph.extra["lienKet"] = lien_ket
    tong = len(goi["buoc"])
    for i, b in enumerate(goi["buoc"]):
        ma = str(b["ma"])
        nguoi = thay_cho(b["nguoi"], ket_qua, lien_ket_chu)
        ph.tien_do("soạn " + ma, 5 + 90 * i / tong, "bước %d/%d" % (i + 1, tong))
        t0 = time.time()
        text, model = goi_gemini(b["he"], nguoi, False, cac_model)
        ket_qua[ma] = text
        la = so_la(text, b["he"] + "\n" + nguoi)
        if la:
            so_la_moi[ma] = la
            ph.them_canh_bao("Mục %s có %d số liệu không thấy trong dữ liệu đầu vào" % (ma, len(la)))
        ph.extra.update({"ketQua": ket_qua, "soLa": so_la_moi, "model": model})
        ph.ghi_nhat_ky("xong " + ma, "%.0f giây, %d kí tự" % (time.time() - t0, len(text)))
    return ket_qua, so_la_moi, lien_ket, model


def chay_word_mau(ph, goi, drive=None, ghi=None):
    """Điền 2 mẫu; ghi(file_id, đường_dẫn, tên) ghi đè tệp đích. Trả {mau01, mau03} và cảnh báo."""
    d = goi["duLieu"]
    cb = []
    with tempfile.TemporaryDirectory() as tm:
        r1, r3 = os.path.join(tm, "mau01.docx"), os.path.join(tm, "mau03.docx")
        ph.tien_do("điền Mẫu 01", 20)
        cb += dien_mau_01(MAU_01, d, r1)
        ph.tien_do("điền Mẫu 03", 50)
        cb += dien_mau_03(MAU_03, d, r3)
        ph.tien_do("ghi Word lên Drive", 80)
        dich = goi["dich"]
        ghi(dich["mau01"], r1, "Mẫu 01 - Đơn đề nghị - %s.docx" % goi["ma"])
        ghi(dich["mau03"], r3, "Mẫu 03 - Bản thuyết minh - %s.docx" % goi["ma"])
    for x in cb:
        ph.them_canh_bao(x)
    if any("[CẦN BỔ SUNG" in " ".join(map(str, v)) if isinstance(v, list) else "[CẦN BỔ SUNG" in str(v) for v in d.values()):
        ph.them_canh_bao("Hồ sơ còn chỗ [CẦN BỔ SUNG]: bản Word giữ nguyên các chỗ này để thầy điền.")
    return {"mau01": goi["dich"]["mau01"], "mau03": goi["dich"]["mau03"]}


def chay_mau_02(ph, goi, ghi=None):
    with tempfile.TemporaryDirectory() as tm:
        r2 = os.path.join(tm, "mau02.docx")
        ph.tien_do("điền Mẫu 02", 30)
        for x in dien_mau_02(MAU_02, goi["duLieu"], r2):
            ph.them_canh_bao(x)
        ph.tien_do("ghi Word lên Drive", 80)
        ghi(goi["dich"]["mau02"], r2, "Mẫu 02 - Công văn đề nghị cấp thành phố.docx")
    return {"mau02": goi["dich"]["mau02"]}


def main():
    import de_cuong as DC   # nạp muộn: dùng lại ket_noi / ds_model / goi_gemini của đề cương (không sửa tệp đó)
    gc, drive = DC.ket_noi()
    goi_id, kq_id = os.environ["GOI_ID"], os.environ["KQ_ID"]
    goi = G.doc_json_drive(drive, goi_id)
    ph = G.Phien(drive, kq_id, goi)
    loi = kiem_goi_nc(goi)
    if loi:
        ph.loi("Gói không hợp lệ: " + "; ".join(loi))
        print("❌ Gói %s không hợp lệ: %s" % (goi.get("ma"), "; ".join(loi)), flush=True)
        return
    print("🔬 Việc %s – loại %s" % (goi["ma"], goi["loai"]), flush=True)
    ph.ghi("DANG_LAM", ep=True)
    try:
        if goi["loai"] == "ai_buoc":
            cac_model = DC.ds_model(gc)
            kq, la, lk, model = chay_ai_buoc(ph, goi, DC.goi_gemini, cac_model)
            ph.phan_tram, ph.buoc = 100, "xong"
            ph.ghi("XONG", ep=True, ketQua=kq, soLa=la, lienKet=lk, model=model)
        elif goi["loai"] == "mau_02":
            tep = chay_mau_02(ph, goi, ghi=lambda fid, duong, ten: G.ghi_docx_vao_tep(drive, fid, duong, ten))
            ph.phan_tram, ph.buoc = 100, "xong"
            ph.ghi("XONG", ep=True, tep=tep)
        else:
            tep = chay_word_mau(ph, goi, ghi=lambda fid, duong, ten: G.ghi_docx_vao_tep(drive, fid, duong, ten))
            ph.phan_tram, ph.buoc = 100, "xong"
            ph.ghi("XONG", ep=True, tep=tep)
        print("📦 Xong %s." % goi["ma"], flush=True)
    except DC.HetHanMuc as e:
        ph.hoan("Hết hạn mức Gemini của xưởng: " + str(e)[:200], PHUT_HOAN)    # phần đã soạn nằm trong ketQua (extra)
        print("⏸️ Hết hạn mức – trả phần đã soạn, Apps Script tự soạn phần còn lại.", flush=True)
    except Exception as e:
        ph.loi(type(e).__name__ + ": " + str(e)[:300])
        if goi["loai"] in ("word_mau", "mau_02"):
            for fid in (goi.get("dich") or {}).values():
                G.danh_dau_loi_tep(drive, fid, e)
        raise


if __name__ == "__main__":
    main()
