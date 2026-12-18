"""el_ap_dung.py – ÁP DỤNG QUYẾT ĐỊNH DUYỆT -> DOCX NÂNG CẤP + DỮ LIỆU GIÁO ÁN ĐÃ DUYỆT (xưởng)

Luồng:
  1. Kiểm MD5 tệp gốc khớp lúc phân tích (bản gốc bất biến; lệch thì dừng, không đoán).
  2. Đọc lại tệp gốc, khớp ID khối bằng el_doc_docx.duyet_than (cùng thứ tự như lúc phân tích).
  3. Chỉ áp các thay đổi trangThai = 'chap_nhan' (giáo viên có thể sửa câu chữ -> deXuatGV):
       thêm -> chèn sau khối neo (giữ kiểu đoạn), sửa -> thay chữ giữ định dạng run đầu,
       xoá -> bỏ đoạn / làm rỗng ô; nhận xét được chấp nhận -> chú thích (comment) Word.
  4. Phụ lục "Bảng thay đổi" (mọi thay đổi + trạng thái duyệt) ở cuối bản sạch.
  5. Tuỳ chọn bản đánh dấu: chữ thêm/sửa/xoá có màu KÈM NHÃN [THÊM c4] [SỬA c2] [XOÁ c7]
     (không phụ thuộc riêng vào màu).
  6. ap_dung_du_lieu(): dựng dữ liệu giáo án đã duyệt (khối d1..dn, mỗi khối ghi nguồn:
     khối gốc hoặc mã thay đổi) để storyboard truy vết được.
Tệp gốc KHÔNG bao giờ bị ghi; kết quả ghi vào tệp đích Apps Script tạo sẵn.
[18/12/2026] Tạo mới.
"""
import copy
import io

from el_chung import PHIEN_BAN_SCHEMA, bay_gio_iso, md5_bytes
from el_doc_docx import _q, doan_cap_tieu_de, duyet_than, nhan_dien_muc, trich_cau_hoi, trich_thong_tin

TEN_LOAI = {"sua": "Sửa", "them": "Thêm", "xoa": "Xoá", "nhan_xet": "Nhận xét"}
TEN_TT = {"chap_nhan": "Đã chấp nhận", "tu_choi": "Đã từ chối", "cho": "Chưa duyệt"}
MAU = {"them": "1B7F3B", "sua": "1F4E9A", "xoa": "B3261E"}


def noi_dung_cuoi(td):
    return (td.get("deXuatGV") or td.get("deXuat") or "").strip()


def thay_doi_duoc_ap(de_xuat):
    return [td for td in de_xuat.get("thayDoi", []) if td.get("trangThai") == "chap_nhan"]


# ---------------------------------------------------------------- thao tác XML
def _ban_do_phan_tu(body):
    bd = {}
    sp = st = 0
    for el in duyet_than(body):
        if el.tag == _q("w", "p"):
            sp += 1
            bd[f"p{sp}"] = el
        else:
            st += 1
            bd[f"t{st}"] = el
            for i, tr in enumerate(el.findall(_q("w", "tr"))):
                for j, tc in enumerate(tr.findall(_q("w", "tc"))):
                    bd[f"t{st}.r{i}.c{j}"] = tc
    return bd


def _rpr_dau(p):
    r = p.find(".//" + _q("w", "r"))
    if r is not None and r.find(_q("w", "rPr")) is not None:
        return copy.deepcopy(r.find(_q("w", "rPr")))
    return None


def _tao_run(van_ban, rpr=None, mau=None, gach=False, gach_chan=False, dam=False):
    """Tạo w:r; định dạng đặt qua API python-docx để đúng thứ tự phần tử trong rPr."""
    from docx.oxml import OxmlElement
    from docx.shared import RGBColor
    from docx.text.run import Run
    r = OxmlElement("w:r")
    if rpr is not None:
        r.append(copy.deepcopy(rpr))
    run = Run(r, None)
    if dam:
        run.font.bold = True
    if gach:
        run.font.strike = True
    if gach_chan:
        run.font.underline = True
    if mau:
        run.font.color.rgb = RGBColor.from_string(mau)
    for i, d in enumerate(van_ban.split("\n")):
        if i:
            r.append(OxmlElement("w:br"))
        t = OxmlElement("w:t")
        t.set("{http://www.w3.org/XML/1998/namespace}space", "preserve")
        t.text = d
        r.append(t)
    return r


def _xoa_noi_dung_doan(p):
    for c in list(p):
        if c.tag != _q("w", "pPr"):
            p.remove(c)


def _dat_chu_doan(p, van_ban, nhan=None, mau=None):
    rpr = _rpr_dau(p)
    _xoa_noi_dung_doan(p)
    if nhan:
        p.append(_tao_run(nhan + " ", None, mau=mau, dam=True))
    p.append(_tao_run(van_ban, rpr, mau=mau, gach_chan=bool(mau)))


def _doan_moi(van_ban, ppr_mau=None, tieu_de=False, nhan=None, mau=None):
    from docx.oxml import OxmlElement
    p = OxmlElement("w:p")
    if ppr_mau is not None:
        ppr = copy.deepcopy(ppr_mau)
        for k in ppr.findall(_q("w", "numPr")):
            ppr.remove(k)
        p.append(ppr)
    if nhan:
        p.append(_tao_run(nhan + " ", None, mau=mau, dam=True))
    p.append(_tao_run(van_ban, None, mau=mau, dam=tieu_de, gach_chan=bool(mau)))
    return p


def _la_tieu_de(p):
    ppr = p.find(_q("w", "pPr"))
    if ppr is None or ppr.find(_q("w", "pStyle")) is None:
        return False
    v = (ppr.find(_q("w", "pStyle")).get(_q("w", "val")) or "").lower()
    return "heading" in v or "tieude" in v or v.startswith("title")


def _ppr_cho_them(neo, tieu_de):
    """Lấy kiểu đoạn phù hợp: đoạn thường -> pPr của neo nếu neo không phải tiêu đề."""
    if neo.tag != _q("w", "p"):
        return None
    ppr = neo.find(_q("w", "pPr"))
    if ppr is None:
        return None
    if tieu_de == _la_tieu_de(neo):
        return ppr
    return None


def _sua_o(tc, van_ban, nhan=None, mau=None):
    ps = tc.findall(_q("w", "p"))
    p0 = ps[0]
    for p in ps[1:]:
        tc.remove(p)
    _dat_chu_doan(p0, van_ban, nhan, mau)


# ---------------------------------------------------------------- dựng DOCX
def dung_docx(docx_goc, de_xuat, danh_dau=False, phu_luc=True, tac_gia="Agent E-learning"):
    import docx
    doc = docx.Document(io.BytesIO(docx_goc))
    bd = _ban_do_phan_tu(doc.element.body)
    ap = thay_doi_duoc_ap(de_xuat)
    bo_qua = []
    # 1) thêm (theo thứ tự, nhiều thay đổi cùng neo nối tiếp nhau)
    cuoi_neo = {}
    for td in ap:
        if td["loai"] != "them":
            continue
        neo_id = td["viTri"]
        neo = bd.get(neo_id)
        if neo is None or neo.tag == _q("w", "tc"):
            bo_qua.append(f"{td['id']}: neo {neo_id} không hợp lệ.")
            continue
        sau = cuoi_neo.get(neo_id, neo)
        tieu_de = td.get("kieuMoi") == "tieu_de"
        ppr = _ppr_cho_them(neo, tieu_de)
        for i, doan in enumerate([d for d in noi_dung_cuoi(td).split("\n") if d.strip()]):
            p = _doan_moi(doan.strip(), ppr, tieu_de,
                          nhan=f"[THÊM {td['id']}]" if (danh_dau and i == 0) else None,
                          mau=MAU["them"] if danh_dau else None)
            sau.addnext(p)
            sau = p
        cuoi_neo[neo_id] = sau
    # 2) sửa
    for td in ap:
        if td["loai"] != "sua":
            continue
        el = bd.get(td["viTri"])
        if el is None or el.tag == _q("w", "tbl"):
            bo_qua.append(f"{td['id']}: không sửa được {td['viTri']}.")
            continue
        nhan, mau = (f"[SỬA {td['id']}]", MAU["sua"]) if danh_dau else (None, None)
        if el.tag == _q("w", "tc"):
            _sua_o(el, noi_dung_cuoi(td), nhan, mau)
        else:
            _dat_chu_doan(el, noi_dung_cuoi(td), nhan, mau)
    # 3) nhận xét -> comment Word (việc phụ: lỗi thì bỏ qua)
    for td in ap:
        if td["loai"] != "nhan_xet":
            continue
        el = bd.get(td["viTri"])
        try:
            from docx.text.paragraph import Paragraph
            p_el = el if el.tag == _q("w", "p") else el.find(".//" + _q("w", "p"))
            par = Paragraph(p_el, doc.part)
            if not par.runs:
                par.add_run("")
            doc.add_comment(par.runs, text=f"[{td['id']}] {noi_dung_cuoi(td) or td.get('lyDo', '')}",
                            author=tac_gia, initials="AI")
        except (AttributeError, TypeError, ValueError) as e:
            bo_qua.append(f"{td['id']}: không gắn được chú thích ({e}).")
    # 4) xoá
    for td in ap:
        if td["loai"] != "xoa":
            continue
        el = bd.get(td["viTri"])
        if el is None:
            continue
        if danh_dau:
            if el.tag == _q("w", "p"):
                goc = td.get("goc", "")
                _xoa_noi_dung_doan(el)
                el.append(_tao_run(f"[XOÁ {td['id']}] ", None, mau=MAU["xoa"], dam=True))
                el.append(_tao_run(goc, None, mau=MAU["xoa"], gach=True))
            continue
        if el.tag == _q("w", "tc"):
            _sua_o(el, "")
        elif el.tag == _q("w", "p"):
            el.getparent().remove(el)
        else:
            bo_qua.append(f"{td['id']}: không xoá cả bảng tự động.")
    if phu_luc:
        _them_phu_luc(doc, de_xuat)
    cp = doc.core_properties
    cp.comments = (f"Nâng cấp từ {de_xuat.get('tenTep', 'giáo án gốc')} (MD5 {de_xuat.get('md5Goc', '')}) "
                   f"lúc {bay_gio_iso()} bởi Agent E-learning; {len(ap)} thay đổi được chấp nhận.")
    out = io.BytesIO()
    doc.save(out)
    return out.getvalue(), bo_qua


def _them_phu_luc(doc, de_xuat):
    from docx.enum.text import WD_BREAK
    doc.add_paragraph().add_run().add_break(WD_BREAK.PAGE)
    doc.add_heading("PHỤ LỤC: BẢNG THAY ĐỔI SO VỚI GIÁO ÁN GỐC", level=2)
    ds = de_xuat.get("thayDoi", [])
    doc.add_paragraph(f"Chế độ nâng cấp: {de_xuat.get('cheDo', '')}. Tổng số đề xuất: {len(ds)}; "
                      f"chấp nhận: {sum(1 for t in ds if t.get('trangThai') == 'chap_nhan')}; "
                      f"từ chối: {sum(1 for t in ds if t.get('trangThai') == 'tu_choi')}.")
    bang = doc.add_table(rows=1, cols=6)
    try:
        bang.style = "Table Grid"
    except (KeyError, ValueError):
        pass
    for o, chu in zip(bang.rows[0].cells, ("Mã", "Loại", "Vị trí", "Nội dung", "Lí do / căn cứ", "Trạng thái")):
        o.text = chu
        for r in o.paragraphs[0].runs:
            r.bold = True
    for td in ds:
        hang = bang.add_row().cells
        nd = noi_dung_cuoi(td) if td["loai"] != "xoa" else f"(bỏ) {td.get('goc', '')[:300]}"
        ly_do = td.get("lyDo", "")
        if td.get("canCu"):
            ly_do += f" Căn cứ: {td['canCu']}"
        if td.get("canXacMinh"):
            ly_do += " ⚠ Cần giáo viên xác minh."
        for o, chu in zip(hang, (td["id"], TEN_LOAI.get(td["loai"], td["loai"]), td["viTri"],
                                 nd[:600], ly_do.strip(), TEN_TT.get(td.get("trangThai"), ""))):
            o.text = chu


# ---------------------------------------------------------------- dữ liệu giáo án đã duyệt
def ap_dung_du_lieu(phan_tich, de_xuat):
    """Hàm thuần: danh sách khối sau duyệt, mỗi khối có 'nguon' truy vết."""
    ap = thay_doi_duoc_ap(de_xuat)
    sua = {td["viTri"]: td for td in ap if td["loai"] == "sua"}
    xoa = {td["viTri"] for td in ap if td["loai"] == "xoa"}
    them = {}
    for td in ap:
        if td["loai"] == "them":
            them.setdefault(td["viTri"], []).append(td)
    ra = []

    def moi(**kw):
        kw["id"] = f"d{len(ra) + 1}"
        ra.append(kw)

    for k in phan_tich["khoi"]:
        if k["kieu"] == "bang":
            hang = []
            for h in k["hang"]:
                hh = []
                for o in h:
                    if o["id"] in xoa:
                        hh.append("")
                    elif o["id"] in sua:
                        hh.append(noi_dung_cuoi(sua[o["id"]]))
                    else:
                        hh.append(o["vb"])
                hang.append(hh)
            nguon = [k["id"]] + [sua[o["id"]]["id"] for h in k["hang"] for o in h if o["id"] in sua]
            moi(kieu="bang", hang=hang, vb="\n".join(" | ".join(h) for h in hang), capDo=0,
                coCongThuc=k.get("coCongThuc", False), hinh=[], nguon=nguon)
        elif k["id"] not in xoa:
            if k["id"] in sua:
                vb, nguon = noi_dung_cuoi(sua[k["id"]]), [k["id"], sua[k["id"]]["id"]]
            else:
                vb, nguon = k["vb"], [k["id"]]
            moi(kieu="doan", vb=vb, capDo=k.get("capDo", 0), coCongThuc=k.get("coCongThuc", False),
                hinh=k.get("hinh", []), nguon=nguon)
        for td in them.get(k["id"], []):
            for doan in [d.strip() for d in noi_dung_cuoi(td).split("\n") if d.strip()]:
                moi(kieu="doan", vb=doan, capDo=2 if td.get("kieuMoi") == "tieu_de" else doan_cap_tieu_de(doan, ""),
                    coCongThuc="$" in doan, hinh=[], nguon=[td["id"]], canXacMinh=td.get("canXacMinh", False))
    return ra


def giao_an_da_duyet(phan_tich, de_xuat, nguoi_duyet=None, phien_ban="v1"):
    khoi = ap_dung_du_lieu(phan_tich, de_xuat)
    muc = nhan_dien_muc(khoi)
    tt = trich_thong_tin(khoi)
    for k, v in (phan_tich.get("thongTin") or {}).items():
        tt[k] = tt.get(k) or v
    ds = de_xuat.get("thayDoi", [])
    return {
        "phienBanSchema": PHIEN_BAN_SCHEMA, "maDuAn": phan_tich.get("maDuAn"),
        "phienBanGiaoAn": phien_ban, "md5Goc": phan_tich.get("md5Goc"),
        "thongTin": tt, "khoi": khoi, "muc": muc, "cauHoi": trich_cau_hoi(khoi),
        "duyet": nguoi_duyet or {}, "luc": bay_gio_iso(),
        "thayDoiDaAp": [t["id"] for t in ds if t.get("trangThai") == "chap_nhan"],
        "conCanXacMinh": [t["id"] for t in ds if t.get("trangThai") == "chap_nhan" and t.get("canXacMinh")],
    }


def kiem_md5(docx_goc, phan_tich):
    thuc = md5_bytes(docx_goc)
    if phan_tich.get("md5Goc") and thuc != phan_tich["md5Goc"]:
        return f"Tệp gốc đã thay đổi sau khi phân tích (MD5 {thuc} ≠ {phan_tich['md5Goc']}). Hãy phân tích lại."
    return ""
