"""
tron_de_word.py – TRỘN ĐỀ TỪ FILE WORD THẦY TẢI LÊN (gói loai = "tron_de", cheDo = "docx"; chạy tron_de_word.yml).

[21/12/2026] Tệp BỔ SUNG: không sửa tron_de.py, không sửa Tron_de_docx.py. Dùng lại:
  - Tron_de_docx.py : các thao tác trên XML Word (nhận câu, sắp lại câu, trộn phương án/ý, đánh lại số, ghi mã đề).
                      Chỉ DI CHUYỂN đoạn có sẵn nên giữ nguyên công thức Word (OMML), MathType, hình, bảng, định dạng.
  - tron_de.py      : bộ hoán vị không trùng giữa các mã (tao_bo_hoan_vi), đọc đáp án (doc_dap_an_p1/p2), đọc tuỳ chọn.

GÓI (goi_de_<mã>.json)
  phienBan 2 · loai "tron_de" · cheDo "docx" · ma "TW-211226-214000"
  cauHinh   {grade, tenDe}                       (grade chỉ để qua kiểm gói chung)
  nguonDocx <fileId tệp .docx gốc>               (Apps Script lưu nguyên bản, cấp quyền cho tài khoản dịch vụ)
  dapAnNhap {p1:{"1":"A",…}, p2:{"1":"a) Đ, b) S, c) Đ, d) S"}, p3:{"1":"2,5"}}   (tuỳ chọn; khoá = thứ tự câu trong phần;
            dùng khi đề gốc không có bảng đáp án hoặc thiếu ô – ưu tiên hơn bảng trong đề)
  maDe ["101", …] · tuyChon {tronCau:{"1","2","3"}, tronPhuongAn, tronYPhan2, danhLaiSoHinh}
  dich {"101": {docxHS, docxGV}, …, "_tongHop": {docx}}   tệp Word rỗng Apps Script tạo sẵn

KẾT QUẢ: tep = dich · tomTat {soMaDe, soCau, dapAn:{mã:{p1,p2,p3}}, anhXa} · extra dapAnMaDe, anhXaMaDe, tienDo.maXong

QUY TẮC (giống taoMotMaDe của Apps Script):
  - Trộn thứ tự câu Phần I, II, III; Phần IV giữ nguyên. Câu kèm hình/bảng đi cùng câu.
  - Chỉ trộn phương án / ý khi BIẾT đáp án của câu đó (không biết thì giữ nguyên, có cảnh báo) → không bao giờ sai đáp án.
  - Mỗi mã: bản HS (bỏ phần đáp án, hướng dẫn chấm ở cuối) + bản GV (bảng đáp án ghi theo mã mới).
"""
import copy
import io
import os
import random
import re

import Tron_de_docx as TW
import tron_de as TD

W = TW.W
MIME_DOCX = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
PHAN_LA_MA = {1: "I", 2: "II", 3: "III", 4: "IV"}


def _text_phan_tu_chuan(el):
    """[21/12] Thay TW.text_phan_tu: với python-docx ≥ 1.x, itertext() của phần tử python-docx trả mỗi chữ 3 lần
    ("Câu hỏi" → "Câu hỏiCâu hỏiCâu hỏi", đáp án "A" → "AAA", số câu "1" → "111") nên đọc bảng đáp án sai.
    Ghép trực tiếp các w:t, m:t (chữ thường và chữ trong công thức) – đúng ý định của hàm gốc."""
    return "".join((t.text or "") for t in el.iter(W + "t", TW.M + "t"))


TW.text_phan_tu = _text_phan_tu_chuan      # các hàm trong Tron_de_docx gọi tên này lúc chạy → dùng bản chuẩn
RE_DAU_PHAN_DAP_AN =re.compile(r"^\s*(ĐÁP\s*ÁN|HƯỚNG\s*DẪN\s*(CHẤM|GIẢI)|LỜI\s*GIẢI)", re.I)


# ============================================================ đọc cấu trúc
def mo_docx(du_lieu):
    from docx import Document
    return Document(io.BytesIO(du_lieu))


def luu_docx(doc):
    buf = io.BytesIO()
    doc.save(buf)
    return buf.getvalue()


# ============================================================ ô đáp án: bảng dọc (Câu hỏi | Đáp án) và bảng ngang (xưởng)
RE_TIEU_DE_PHAN = re.compile(r"^\s*PHẦN\s*(III|II|I)(?![IVX])", re.I)


def _o_cua_hang(tr):
    return tr.findall(W + "tc")


def _chu_o(tc):
    return TW.text_phan_tu(tc).strip()


def tim_o_dap_an(els, ct):
    """→ {1:{so: [tc]}, 2:{so: [tc] hoặc [tc_a, tc_b, tc_c, tc_d]}, 3:{so: [tc]}}.
    Nhận 2 khuôn: bảng dọc 2 cột "Câu hỏi | Đáp án" có hàng PHẦN I/II/III (ChucNang, Tron_de_docx),
    và bảng NGANG của xưởng (xuat_de_v2): tiêu đề "Phần I" rồi bảng hàng "Câu | 1 | 2 …" + hàng "Đáp án | B | A …"
    (ngắt mỗi 10 cột thành nhiều bảng), Phần II hàng đầu "Câu | a | b | c | d", mỗi hàng "1 | Đ | S | Đ | S"."""
    o = {1: {}, 2: {}, 3: {}}
    bang_doc = TW.tim_bang_dap_an(els)
    if bang_doc is not None:
        TW._duyet_bang(bang_doc, lambda p, so, tc: o[p].setdefault(so, [tc]))
    het = max([c["end"] for p in (1, 2, 3, 4) for c in ct[p]] or [0])
    phan = 0
    for e in els[het:]:
        if e.tag == W + "p":
            m = RE_TIEU_DE_PHAN.match(TW.text_doan(e))
            if m:
                phan = {"I": 1, "II": 2, "III": 3}[m.group(1).upper()]
            continue
        if e.tag != W + "tbl" or e is bang_doc or not phan:
            continue
        hang = e.findall(W + "tr")
        if not hang:
            continue
        dau = [_chu_o(tc) for tc in _o_cua_hang(hang[0])]
        if phan == 2 and len(dau) == 5 and dau[0].lower().startswith("câu") and [x.lower() for x in dau[1:]] == list("abcd"):
            for tr in hang[1:]:
                cs = _o_cua_hang(tr)
                mso = re.match(r"\d+", _chu_o(cs[0])) if cs else None
                if mso and len(cs) == 5:
                    o[2].setdefault(int(mso.group(0)), cs[1:])
            continue
        for i in range(len(hang) - 1):
            a, b = _o_cua_hang(hang[i]), _o_cua_hang(hang[i + 1])
            if len(a) < 2 or len(a) != len(b) or not _chu_o(a[0]).lower().startswith("câu") \
                    or not re.match(r"^(đáp\s*án|đa)", _chu_o(b[0]).lower()):
                continue
            for tc_so, tc_da in zip(a[1:], b[1:]):
                mso = re.match(r"\d+", _chu_o(tc_so))
                if mso:
                    o[phan].setdefault(int(mso.group(0)), [tc_da])
    return o


def doc_o(cac_o, p):
    if p == 2 and len(cac_o) == 4:
        ds = {k: _chu_o(tc) for k, tc in zip("abcd", cac_o)}
        return ", ".join("%s) %s" % (k, ds[k]) for k in "abcd") if all(ds.values()) else ""
    return _chu_o(cac_o[0])


def ghi_o(cac_o, p, gia_tri):
    if gia_tri in (None, ""):
        return
    if p == 2 and len(cac_o) == 4:
        ds = TD.doc_dap_an_p2(gia_tri)
        if ds:
            for k, tc in zip("abcd", cac_o):
                TW._dat_text_o(tc, "Đ" if ds[k] else "S")
        return
    TW._dat_text_o(cac_o[0], str(gia_tri))


def ghi_dap_an_moi(els, ct, dap_an):
    """Ghi đáp án theo thứ tự câu MỚI vào mọi ô đáp án tìm được (dọc hoặc ngang). → số ô đã ghi."""
    o, n = tim_o_dap_an(els, ct), 0
    for p in (1, 2, 3):
        mang = dap_an.get("p%d" % p) or []
        for so, cac_o in o[p].items():
            if 0 < so <= len(mang):
                ghi_o(cac_o, p, mang[so - 1])
                n += 1
    return n


# ============================================================ phương án / ý xuống dòng trong CÙNG một đoạn (khuôn xưởng)
def _la_run_ngat_dong(c):
    if c.tag != W + "r":
        return False
    br = c.findall(W + "br")
    return bool(br) and all(b.get(W + "type") in (None, "textWrapping") for b in br) and not c.findall(W + "t")


def _chu_khuc(khuc):
    return "".join((t.text or "") for e in khuc for t in e.iter(W + "t", TW.M + "t"))


def _doi_nhan(khuc, mau, nhan_moi):
    for e in khuc:
        for t in e.iter(W + "t"):
            if (t.text or "").strip():
                m = mau.match(t.text)
                if not m:
                    return False
                t.text = t.text[:m.start(2)] + nhan_moi + t.text[m.end(2):]
                return True
    return False


def tron_khuc_xuong_dong(els, cau, q, nhan="ABCD", mau=r"^(\s*)([A-D])\.", kiem_khong_tron=True):
    """Trộn 4 khúc nhãn A–D (hoặc a–d) nằm sau các ngắt dòng <w:br/> trong một đoạn của câu. q[k] = khúc gốc ở vị trí k.
    Chỉ làm khi nhận ra ĐÚNG 4 khúc liên tiếp theo thứ tự nhãn; không chắc thì trả False, không đụng đề."""
    if all(v == i for i, v in enumerate(q)):
        return False
    re_nhan = re.compile(mau)
    for i in range(cau["start"], cau["end"]):
        p = els[i]
        if p.tag != W + "p":
            continue
        con = [c for c in p if c.tag != W + "pPr"]
        if not any(_la_run_ngat_dong(c) for c in con):
            continue
        khuc, ngat = [[]], []
        for c in con:
            if _la_run_ngat_dong(c):
                ngat.append(c)
                khuc.append([])
            else:
                khuc[-1].append(c)
        nhan_khuc = []
        for k in khuc:
            m = re_nhan.match(_chu_khuc(k))
            nhan_khuc.append(m.group(2) if m else "")
        vt = "".join(x or "_" for x in nhan_khuc).find(nhan)
        if vt < 0:
            continue
        nhom = khuc[vt:vt + 4]
        if kiem_khong_tron and RE_KHONG_TRON_PA_CHU.search(" | ".join(re_nhan.sub("", _chu_khuc(k), count=1) for k in nhom)):
            return False
        moi = []
        for k in range(4):
            ban = [copy.deepcopy(e) for e in nhom[q[k]]]
            if not _doi_nhan(ban, re_nhan, nhan[k]):
                return False
            moi.append(ban)
        khuc[vt:vt + 4] = moi
        for c in con:
            p.remove(c)
        for j, k in enumerate(khuc):
            for e in k:
                p.append(e)
            if j < len(ngat):
                p.append(ngat[j])
        return True
    return False


RE_KHONG_TRON_PA_CHU = TW.RE_KHONG_TRON_PA


def doc_cau_truc(du_lieu, dap_an_nhap=None):
    """Đọc đề gốc → {soCau:{p1..p4}, dapAn:{1:[..],2:[..],3:[..]} theo thứ tự câu, coBang, nguonDapAn, canhBao[]}."""
    doc = mo_docx(du_lieu)
    els = TW.danh_sach_khoi(doc.element.body)
    ct = TW.phan_tich_cau_truc(els)
    o = tim_o_dap_an(els, ct)
    goc = {p: {so: doc_o(v, p) for so, v in o[p].items()} for p in (1, 2, 3)}
    co_bang = any(o[p] for p in (1, 2, 3))
    nhap = dap_an_nhap or {}
    dap_an, nguon, canh_bao = {}, {"bang": 0, "nhap": 0}, []
    for p in (1, 2, 3):
        ds, tu_nhap = [], nhap.get("p%d" % p) or {}
        for k, c in enumerate(ct[p]):
            v = str(tu_nhap.get(str(k + 1), "") or "").strip()
            if v:
                nguon["nhap"] += 1
            else:
                v = str(goc[p].get(c["so"], "") or "").strip()
                if v:
                    nguon["bang"] += 1
            ds.append(v)
        dap_an[p] = ds
    so_cau = {"p%d" % p: len(ct[p]) for p in (1, 2, 3, 4)}
    # cảnh báo đọc được
    for p in (1, 2, 3, 4):
        so = [c["so"] for c in ct[p]]
        if so and so != list(range(so[0], so[0] + len(so))):
            canh_bao.append("Phần %s: số câu không liên tục (%s) – kiểm tra có dòng \"Câu n:\" bị dính chữ khác." % (PHAN_LA_MA[p], ", ".join(map(str, so[:12]))))
    for k, v in enumerate(dap_an[1]):
        if not TD.doc_dap_an_p1(v):
            canh_bao.append("Phần I câu %d: chưa có đáp án A/B/C/D → giữ nguyên thứ tự phương án." % (k + 1))
    return {"soCau": so_cau, "dapAn": dap_an, "coBang": co_bang, "nguonDapAn": nguon, "canhBao": canh_bao, "ct": ct}


# ============================================================ phần đáp án / bảng
def _cat_phan_dap_an(body):
    """Bản HS: bỏ bảng đáp án / mục "ĐÁP ÁN", "HƯỚNG DẪN CHẤM" và mọi thứ sau đó (giữ sectPr)."""
    els = TW.danh_sach_khoi(body)
    bat_dau = 0
    for i, e in enumerate(els):
        if "Họ, tên thí sinh" in TW.text_phan_tu(e):
            bat_dau = i + 1
            break
    cat = None
    for i in range(bat_dau, len(els)):
        e = els[i]
        if TW.la_bang_dap_an(e) or (e.tag == W + "p" and RE_DAU_PHAN_DAP_AN.match(TW.text_doan(e))):
            cat = i
            break
    if cat is None:
        return False
    while cat > bat_dau and TW.la_doan_trong(els[cat - 1]):        # dòng trống / ngắt trang ngay trước phần đáp án
        cat -= 1
    for e in els[cat:]:
        body.remove(e)
    return True


def _o_vien(bang_el):
    tbl_pr = bang_el.find(W + "tblPr")
    if tbl_pr is None:
        tbl_pr = bang_el.makeelement(W + "tblPr", {})
        bang_el.insert(0, tbl_pr)
    vien = tbl_pr.makeelement(W + "tblBorders", {})
    for canh in ("top", "left", "bottom", "right", "insideH", "insideV"):
        vien.append(vien.makeelement(W + canh, {W + "val": "single", W + "sz": "4", W + "space": "0", W + "color": "000000"}))
    tbl_pr.append(vien)


def _dam(o):
    for r in o.paragraphs[0].runs:
        r.bold = True


def them_bang_dap_an(doc, tieu_de, dap_an):
    """Bảng 2 cột "Câu hỏi | Đáp án" có hàng PHẦN I/II/III – đúng khuôn mà Tron_de_docx/ChucNang đọc lại được."""
    doc.add_paragraph()
    p = doc.add_paragraph()
    p.add_run(tieu_de).bold = True
    hang = [("Câu hỏi", "Đáp án", True)]
    for so in (1, 2, 3):
        ds = dap_an.get("p%d" % so) or []
        if not ds:
            continue
        hang.append(("PHẦN %s" % PHAN_LA_MA[so], "", True))
        hang += [(str(k + 1), str(v or ""), False) for k, v in enumerate(ds)]
    bang = doc.add_table(rows=len(hang), cols=2)
    _o_vien(bang._tbl)
    for i, (a, b, dam) in enumerate(hang):
        bang.cell(i, 0).text, bang.cell(i, 1).text = a, b
        if dam:
            _dam(bang.cell(i, 0))
            _dam(bang.cell(i, 1))
    return bang


def them_doi_chieu(doc, ma, anh_xa):
    """Bản GV: câu ở mã này ứng với câu nào của đề gốc (lời giải, hướng dẫn chấm phía trên vẫn theo số câu đề gốc)."""
    doc.add_paragraph()
    p = doc.add_paragraph()
    p.add_run("ĐỐI CHIẾU MÃ %s VỚI ĐỀ GỐC" % ma).bold = True
    doc.add_paragraph("Lời giải, hướng dẫn chấm (nếu có) ở trên giữ số câu của đề gốc; tra bảng này để đổi.").runs[0].italic = True
    for so in (1, 2, 3):
        ds = anh_xa.get("p%d" % so) or []
        if not ds:
            continue
        doc.add_paragraph("Phần %s: " % PHAN_LA_MA[so] + " · ".join(
            "câu %d ← gốc %d%s" % (x["moi"], x["goc"], (" (%s)" % "".join(x["phuongAn"])) if x.get("phuongAn") else
                                  ((" (%s)" % "".join(x["y"])) if x.get("y") else "")) for x in ds))


def tao_bang_tong_hop(ten_de, ds_ma, dap_an_ma, so_cau):
    """Tệp Word: một bảng cho mỗi phần, cột = mã đề, hàng = câu."""
    from docx import Document
    doc = Document()
    doc.add_heading("Bảng đáp án các mã đề", level=1)
    doc.add_paragraph(ten_de)
    for p in (1, 2, 3):
        n = so_cau.get("p%d" % p, 0)
        if not n:
            continue
        doc.add_paragraph().add_run("PHẦN %s" % PHAN_LA_MA[p]).bold = True
        bang = doc.add_table(rows=n + 1, cols=len(ds_ma) + 1)
        _o_vien(bang._tbl)
        bang.cell(0, 0).text = "Câu"
        _dam(bang.cell(0, 0))
        for j, ma in enumerate(ds_ma):
            bang.cell(0, j + 1).text = "Mã " + ma
            _dam(bang.cell(0, j + 1))
        for k in range(n):
            bang.cell(k + 1, 0).text = str(k + 1)
            for j, ma in enumerate(ds_ma):
                mang = ((dap_an_ma.get(ma) or {}).get("p%d" % p)) or []
                bang.cell(k + 1, j + 1).text = str(mang[k]) if k < len(mang) else ""
    return luu_docx(doc)


# ============================================================ trộn một mã
def tron_mot_ma_docx(du_lieu, ma, hv, cfg, dap_an_goc):
    """du_lieu: bytes .docx gốc. dap_an_goc: {1:[..],2:[..],3:[..]} theo thứ tự câu gốc.
    → (bytes_gv, bytes_hs, dap_an_moi {p1,p2,p3}, anh_xa {p1,p2,p3}, ghi_chu[])."""
    doc = mo_docx(du_lieu)
    body = doc.element.body
    els, ct = TW.cau_truc_hien_tai(body)
    ghi_chu = []

    # 1. thứ tự câu – làm từ phần dưới lên để chỉ số phần trên không đổi
    P = {}
    for p in (3, 2, 1):
        n, thu_tu = len(ct[p]), hv["thuTu"][p]
        P[p] = list(range(n))
        if n > 1 and cfg["tronCau"].get(p, True) and thu_tu != list(range(n)):
            try:
                TW.sap_lai_cau(body, els, ct[p], thu_tu)
                P[p] = list(thu_tu)
            except Exception as e:
                ghi_chu.append("Phần %s: giữ nguyên thứ tự câu (%s)" % (PHAN_LA_MA[p], e))
    els, ct = TW.cau_truc_hien_tai(body)
    for p in (1, 2, 3, 4):
        if len(ct[p]) != len(P.get(p, ct[p])):
            raise RuntimeError("Phần %s đổi số câu sau khi sắp lại – dừng để không sai đề." % PHAN_LA_MA[p])

    # 2. phương án Phần I (chỉ khi biết đáp án)
    da1, ax1 = [], []
    for k, g in enumerate(P[1]):
        goc = dap_an_goc[1][g] if g < len(dap_an_goc[1]) else ""
        dung = TD.doc_dap_an_p1(goc)
        moi, pa = (dung or goc), None
        if cfg["tronPhuongAn"] and dung:
            q = hv["pa"][g]
            if TW.tron_phuong_an(els, ct[1][k], q) or tron_khuc_xuong_dong(els, ct[1][k], q):
                moi = TD.CHU[q.index(TD.CHU.index(dung))]
                pa = [TD.CHU[i] for i in q]
        da1.append(moi)
        ax1.append({"moi": k + 1, "goc": g + 1, **({"phuongAn": pa} if pa else {})})

    # 3. ý a–d Phần II (tuỳ chọn, chỉ khi đọc đủ 4 ý Đ/S)
    da2, ax2 = [], []
    for k, g in enumerate(P[2]):
        goc = dap_an_goc[2][g] if g < len(dap_an_goc[2]) else ""
        ds = TD.doc_dap_an_p2(goc)
        moi, y = (TD.ghi_dap_an_p2(ds) if ds else goc), None
        if cfg["tronYPhan2"] and ds:
            q = hv["y"][g]
            if TW.tron_y_phan_ii(els, ct[2][k], q) or \
                    tron_khuc_xuong_dong(els, ct[2][k], q, nhan="abcd", mau=r"^(\s*)([a-d])\)", kiem_khong_tron=False):
                moi = TD.ghi_dap_an_p2({"abcd"[j]: ds["abcd"[q[j]]] for j in range(4)})
                y = ["abcd"[i] for i in q]
        da2.append(moi)
        ax2.append({"moi": k + 1, "goc": g + 1, **({"y": y} if y else {})})

    da3 = [(dap_an_goc[3][g] if g < len(dap_an_goc[3]) else "") for g in P[3]]
    ax3 = [{"moi": k + 1, "goc": g + 1} for k, g in enumerate(P[3])]

    # 4. đánh lại số câu, số hình/bảng, mã đề
    els, ct = TW.cau_truc_hien_tai(body)
    for p in (1, 2, 3, 4):
        for k, c in enumerate(ct[p]):
            TW.danh_lai_so_cau(els[c["start"]], k + 1)
    if cfg.get("danhLaiSoHinh", True):
        TW.danh_lai_so_hinh(els, ct)
    TW.ghi_ma_de(doc, body, ma)

    dap_an = {"p1": da1, "p2": da2, "p3": da3}
    # 5. bản GV: ghi bảng đáp án theo mã mới (không có bảng thì thêm cuối đề)
    els, ct = TW.cau_truc_hien_tai(body)
    if not ghi_dap_an_moi(els, ct, dap_an):
        them_bang_dap_an(doc, "ĐÁP ÁN MÃ ĐỀ " + ma, dap_an)
    anh_xa = {"p1": ax1, "p2": ax2, "p3": ax3}
    them_doi_chieu(doc, ma, anh_xa)
    gv = luu_docx(doc)
    # 6. bản HS: bỏ phần đáp án, hướng dẫn chấm
    doc_hs = mo_docx(gv)
    _cat_phan_dap_an(doc_hs.element.body)
    hs = luu_docx(doc_hs)
    return gv, hs, dap_an, anh_xa, ghi_chu


def doc_cau_hinh_word(goi):
    cfg = TD.doc_cau_hinh(goi)
    cfg["danhLaiSoHinh"] = (goi.get("tuyChon") or {}).get("danhLaiSoHinh") is not False
    return cfg


def kiem_goi_word(goi):
    loi = []
    if goi.get("loai") != "tron_de" or goi.get("cheDo") != "docx":
        loi.append("tron_de_word.py chỉ nhận loai = tron_de, cheDo = docx")
    if not goi.get("nguonDocx"):
        loi.append("thiếu nguonDocx (ID tệp Word gốc)")
    ds = goi.get("maDe")
    if not isinstance(ds, list) or not ds or len(set(map(str, ds))) != len(ds):
        loi.append("maDe phải là danh sách mã không rỗng, không trùng")
        ds = []
    dich = goi.get("dich") or {}
    for ma in ds:
        d = dich.get(str(ma)) or {}
        if not (d.get("docxHS") and d.get("docxGV")):
            loi.append("dich thiếu docxHS/docxGV cho mã %s" % ma)
    return loi


def tai_bytes(drive, file_id, lan_thu=4, cho_giay=15):
    """Tải tệp từ Drive. [22/12] 404 (quyền vừa cấp chưa kịp có hiệu lực) → chờ rồi thử lại; vẫn 404 → báo lỗi dễ hiểu."""
    import time
    from googleapiclient.errors import HttpError
    from googleapiclient.http import MediaIoBaseDownload
    for lan in range(1, lan_thu + 1):
        try:
            buf = io.BytesIO()
            tai = MediaIoBaseDownload(buf, drive.files().get_media(fileId=file_id, supportsAllDrives=True))
            xong = False
            while not xong:
                _, xong = tai.next_chunk()
            return buf.getvalue()
        except HttpError as e:
            if getattr(e, "status_code", None) != 404 and "404" not in str(e)[:40]:
                raise
            if lan == lan_thu:
                raise RuntimeError("Xưởng không đọc được tệp Word gốc (%s): tài khoản xưởng chưa có quyền hoặc tệp đã bị xoá. "
                                   "Cài bản Apps Script mới (chép tệp vào thư mục xưởng) rồi gửi trộn lại." % file_id) from None
            time.sleep(cho_giay)


def ghi_bytes(drive, file_id, du_lieu):
    from googleapiclient.http import MediaIoBaseUpload
    media = MediaIoBaseUpload(io.BytesIO(du_lieu), mimetype=MIME_DOCX)
    drive.files().update(fileId=file_id, media_body=media, supportsAllDrives=True).execute()


# ============================================================ chạy
def main():
    import google.auth
    from googleapiclient.discovery import build
    import giao_thuc as GT

    cred, _ = google.auth.default(scopes=["https://www.googleapis.com/auth/drive"])
    drive = build("drive", "v3", credentials=cred, cache_discovery=False)
    goi_id, kq_id = os.environ["GOI_ID"], os.environ["KQ_ID"]
    goi = GT.doc_json_drive(drive, goi_id)
    ph = GT.Phien(drive, kq_id, goi)
    loi_goi = GT.kiem_goi(goi) + kiem_goi_word(goi)
    if loi_goi:
        ph.loi("Gói việc không hợp lệ: " + "; ".join(loi_goi))
        raise SystemExit(1)

    cu = GT.doc_json_drive(drive, kq_id)
    da_lam = set((cu.get("tienDo") or {}).get("maXong") or [])
    ph.luot = int(cu.get("luot", 0) or 0) + 1
    ph.tien_do("đọc gói", 3, "trộn đề từ Word · lượt %d" % ph.luot)
    try:
        du_lieu = tai_bytes(drive, goi["nguonDocx"])
        ph.tien_do("đọc cấu trúc đề", 6, "%d KB" % (len(du_lieu) // 1024))
        ct = doc_cau_truc(du_lieu, goi.get("dapAnNhap"))
        sc = ct["soCau"]
        if sc["p1"] + sc["p2"] + sc["p3"] == 0:
            raise ValueError('Không nhận ra câu hỏi (cần dòng "PHẦN I…" và "Câu 1: …" sau dòng "Họ, tên thí sinh").')
        ph.ghi_nhat_ky("cấu trúc", "I: %(p1)d · II: %(p2)d · III: %(p3)d · IV: %(p4)d câu" % sc)
        for c in ct["canhBao"][:20]:
            ph.them_canh_bao(c)

        cfg = doc_cau_hinh_word(goi)
        de_gia = {"phan%d" % p: [None] * sc["p%d" % p] for p in (1, 2, 3)}
        ds = [str(m) for m in goi["maDe"]]
        rng = random.Random(goi["ma"])
        da_dung = set()
        dap_an_all, anh_xa_all = dict(cu.get("dapAnMaDe") or {}), dict(cu.get("anhXaMaDe") or {})
        tien = dict(cu.get("tienDo") or {})
        for i, ma in enumerate(ds):
            hv, khac = TD.tao_bo_hoan_vi(de_gia, cfg, rng, da_dung)    # luôn gọi để dãy ngẫu nhiên giống nhau khi chạy lại
            if not khac:
                ph.them_canh_bao("Mã %s có bộ hoán vị trùng mã khác (đề quá ít câu)." % ma)
            if ma in da_lam:
                continue
            ph.tien_do("trộn mã %s" % ma, 10 + 80 * i // len(ds), "%d/%d" % (i + 1, len(ds)))
            gv, hs, dap_an, anh_xa, ghi_chu = tron_mot_ma_docx(du_lieu, ma, hv, cfg, ct["dapAn"])
            for g in ghi_chu:
                ph.them_canh_bao("Mã %s: %s" % (ma, g))
            d = goi["dich"][ma]
            ghi_bytes(drive, d["docxHS"], hs)
            ghi_bytes(drive, d["docxGV"], gv)
            dap_an_all[ma], anh_xa_all[ma] = dap_an, anh_xa
            da_lam.add(ma)
            tien["maXong"] = sorted(da_lam)
            ph.extra.update({"dapAnMaDe": dap_an_all, "anhXaMaDe": anh_xa_all, "tienDo": tien})
            ph.ghi("DANG_LAM", ep=True)

        th = (goi.get("dich") or {}).get("_tongHop") or {}
        if th.get("docx"):
            ph.tien_do("bảng đáp án tổng hợp", 95)
            ghi_bytes(drive, th["docx"], tao_bang_tong_hop((goi.get("cauHinh") or {}).get("tenDe", ""), ds, dap_an_all, sc))
        ph.extra.update({"dapAnMaDe": dap_an_all, "anhXaMaDe": anh_xa_all})
        tom_tat = {"soMaDe": len(da_lam), "soCau": sc, "dapAn": dap_an_all, "anhXa": anh_xa_all,
                   "nguonDapAn": ct["nguonDapAn"], "soCanhBao": len(ph.canh_bao)}
        ph.xong({}, tep=goi["dich"], tom_tat=tom_tat)
        print("✅ Xong trộn đề Word %s: %d mã" % (goi["ma"], len(da_lam)), flush=True)
    except Exception as e:
        ph.loi(str(e))
        for ma_d, d in (goi.get("dich") or {}).items():
            if ma_d in da_lam:
                continue
            for k in ("docxHS", "docxGV", "docx"):
                if (d or {}).get(k):
                    GT.danh_dau_loi_tep(drive, d[k], str(e))
        raise


if __name__ == "__main__":
    main()
