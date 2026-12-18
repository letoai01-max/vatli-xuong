"""el_doc_docx.py – ĐỌC GIÁO ÁN DOCX thành cấu trúc truy vết được (xưởng)

Luồng:
  1. doc_khoi(docx_bytes): duyệt thân tài liệu theo đúng thứ tự, cấp ID ổn định
     p<n> (đoạn), t<n> (bảng), t<n>.r<i>.c<j> (ô). Cùng một tệp gốc luôn cho cùng ID,
     nên bước áp dụng duyệt (el_ap_dung) đọc lại tệp gốc và khớp đúng vị trí.
  2. Công thức OMML được chuyển thành văn bản tuyến tính để AI đọc; khối có công thức
     hoặc hình bị "khoá" (AI không được sửa trực tiếp, chỉ nhận xét).
  3. nhan_dien_muc(): nhận diện mục giáo án (mục tiêu, thiết bị, hoạt động, luyện tập,
     vận dụng, đánh giá...) theo mẫu CV 5512 và các biến thể thường gặp.
  4. phan_tich_docx(): gộp thông tin chung (môn, lớp, bài, thời lượng), câu hỏi,
     thống kê, cảnh báo (thiếu mục tiêu/đánh giá, bảng vỡ, kí tự hỏng, hình thiếu mô tả,
     thuật ngữ không nhất quán, đoạn trùng).

Không cần biến môi trường; toàn bộ là hàm thuần (test được không cần khoá).
[18/12/2026] Tạo mới.
"""
import io
import re
import unicodedata
import zipfile

from el_chung import PHIEN_BAN_SCHEMA, md5_bytes

W = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
M = "http://schemas.openxmlformats.org/officeDocument/2006/math"
WP = "http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing"
NS = {"w": W, "m": M, "wp": WP}


def _q(ns, ten):
    return "{%s}%s" % (NS[ns], ten)


def bo_dau(s):
    s = unicodedata.normalize("NFD", s or "")
    s = "".join(c for c in s if unicodedata.category(c) != "Mn")
    return s.replace("đ", "d").replace("Đ", "D")


def chuan_so_sanh(s):
    return re.sub(r"\s+", " ", bo_dau(s).lower()).strip()


# ---------------------------------------------------------------- OMML -> văn bản
def omml_sang_chu(nut):
    """Chuyển cây m:oMath thành chuỗi tuyến tính gần đúng (đủ để AI hiểu)."""
    ten = nut.tag.split("}")[-1] if isinstance(nut.tag, str) else ""

    def con(t):
        x = nut.find(_q("m", t))
        return omml_sang_chu(x) if x is not None else ""

    if ten == "t":
        return nut.text or ""
    if ten == "f":
        return f"({con('num')})/({con('den')})"
    if ten == "sSup":
        return f"{con('e')}^({con('sup')})"
    if ten == "sSub":
        return f"{con('e')}_({con('sub')})"
    if ten == "sSubSup":
        return f"{con('e')}_({con('sub')})^({con('sup')})"
    if ten == "rad":
        bac = con("deg")
        return f"sqrt[{bac}]({con('e')})" if bac.strip() else f"sqrt({con('e')})"
    if ten == "d":
        return "(" + ", ".join(omml_sang_chu(e) for e in nut.findall(_q("m", "e"))) + ")"
    if ten == "nary":
        pr = nut.find(_q("m", "naryPr"))
        ky = "∫"
        if pr is not None:
            c = pr.find(_q("m", "chr"))
            if c is not None:
                ky = c.get(_q("m", "val")) or ky
        return f"{ky}_({con('sub')})^({con('sup')}) {con('e')}"
    return "".join(omml_sang_chu(c) for c in nut)


# ---------------------------------------------------------------- đoạn văn
def _doc_doan(p):
    """Trả (văn bản, có_công_thức, danh_sách_hình, kiểu_đoạn)."""
    phan, hinh, co_ct = [], [], False
    for el in p.iter():
        tag = el.tag
        if tag == _q("w", "t"):
            # bỏ chữ nằm trong m:oMath (đã lấy ở nhánh OMML)
            phan.append(el.text or "")
        elif tag == _q("w", "tab"):
            phan.append("\t")
        elif tag in (_q("w", "br"), _q("w", "cr")):
            phan.append("\n")
        elif tag == _q("m", "oMath"):
            co_ct = True
            # chỉ lấy oMath ngoài cùng
            cha = el.getparent()
            long_nhau = False
            while cha is not None and cha is not p:
                if cha.tag == _q("m", "oMath"):
                    long_nhau = True
                    break
                cha = cha.getparent()
            if not long_nhau:
                phan.append(" $" + omml_sang_chu(el).strip() + "$ ")
        elif tag == _q("wp", "docPr"):
            hinh.append({"ten": el.get("name") or "", "moTa": (el.get("descr") or el.get("title") or "").strip()})
    # w:t bên trong m:r cũng là tag w:t? Không: trong OMML là m:t, nên không bị trùng.
    kieu = ""
    ppr = p.find(_q("w", "pPr"))
    if ppr is not None:
        ps = ppr.find(_q("w", "pStyle"))
        if ps is not None:
            kieu = ps.get(_q("w", "val")) or ""
    vb = re.sub(r"[ \u00a0]+", " ", "".join(phan)).strip()
    return vb, co_ct, hinh, kieu


def _ten_kieu(doc, ma_kieu):
    if not ma_kieu:
        return ""
    try:
        return doc.styles.get_by_id(ma_kieu, 1).name or ma_kieu  # 1 = PARAGRAPH
    except (KeyError, ValueError, AttributeError):
        return ma_kieu


MAU_TIEU_DE = re.compile(
    r"^(?:[IVX]{1,4}[.)]|\d{1,2}[.)]|[a-hđ][.)]|hoat dong\s*\d*|phan\s+\d|chu de|bai\s+\d)", re.I)


def doan_cap_tieu_de(vb, ten_kieu):
    """Đoán cấp tiêu đề 1–3 (0 = đoạn thường)."""
    tk = chuan_so_sanh(ten_kieu)
    m = re.search(r"(heading|tieu de|title)\s*(\d)?", tk)
    if m:
        return int(m.group(2) or 1) if m.group(1) != "title" else 1
    if not vb or len(vb) > 160:
        return 0
    c = chuan_so_sanh(vb)
    if re.match(r"^[ivx]{1,4}[.)]\s", c):
        return 1
    if re.match(r"^hoat dong\s*\d*\s*[:.]", c):
        return 2
    if re.match(r"^\d{1,2}[.)]\s", c) and len(vb) < 100:
        return 3
    if vb.isupper() and len(vb) > 4 and len(vb) < 120:
        return 1
    return 0


# ---------------------------------------------------------------- duyệt thân tài liệu
def duyet_than(body):
    """Sinh w:p / w:tbl theo thứ tự, đi xuyên vào w:sdt (content control). Dùng chung với el_ap_dung."""
    for el in body.iterchildren():
        if el.tag in (_q("w", "p"), _q("w", "tbl")):
            yield el
        elif el.tag == _q("w", "sdt"):
            nd = el.find(_q("w", "sdtContent"))
            if nd is not None:
                yield from duyet_than(nd)


def doc_khoi(docx_bytes):
    """Trả danh sách khối theo thứ tự thân tài liệu, ID ổn định."""
    import docx  # python-docx, nạp muộn
    doc = docx.Document(io.BytesIO(docx_bytes))
    khoi = []
    sp = st = 0
    for el in duyet_than(doc.element.body):
        if el.tag == _q("w", "p"):
            sp += 1
            vb, co_ct, hinh, ma_kieu = _doc_doan(el)
            ten_kieu = _ten_kieu(doc, ma_kieu)
            k = {"id": f"p{sp}", "kieu": "doan", "vb": vb, "kieuDang": ten_kieu,
                 "capDo": doan_cap_tieu_de(vb, ten_kieu), "coCongThuc": co_ct,
                 "hinh": [dict(h, id=f"p{sp}.h{i + 1}") for i, h in enumerate(hinh)]}
            k["khoa"] = bool(co_ct or hinh)
            khoi.append(k)
        elif el.tag == _q("w", "tbl"):
            st += 1
            hang = []
            for i, tr in enumerate(el.findall(_q("w", "tr"))):
                o_hang = []
                for j, tc in enumerate(tr.findall(_q("w", "tc"))):
                    vb_o, ct_o, hinh_o = [], False, []
                    for p in tc.findall(_q("w", "p")):
                        vb, ct, h, _ = _doc_doan(p)
                        vb_o.append(vb)
                        ct_o = ct_o or ct
                        hinh_o += h
                    tcpr = tc.find(_q("w", "tcPr"))
                    gop = 1
                    if tcpr is not None and tcpr.find(_q("w", "gridSpan")) is not None:
                        gop = int(tcpr.find(_q("w", "gridSpan")).get(_q("w", "val")) or 1)
                    o_hang.append({"id": f"t{st}.r{i}.c{j}", "vb": "\n".join(v for v in vb_o if v),
                                   "coCongThuc": ct_o, "coHinh": bool(hinh_o), "gop": gop,
                                   "khoa": bool(ct_o or hinh_o or tc.find(_q("w", "tbl")) is not None)})
                hang.append(o_hang)
            vb_bang = "\n".join(" | ".join(o["vb"].replace("\n", " / ") for o in h) for h in hang)
            khoi.append({"id": f"t{st}", "kieu": "bang", "hang": hang, "vb": vb_bang, "capDo": 0,
                         "coCongThuc": any(o["coCongThuc"] for h in hang for o in h),
                         "hinh": [], "khoa": False})
    return khoi


# ---------------------------------------------------------------- mục giáo án
VAI_TRO_MUC = [
    ("muc_tieu", r"muc tieu|yeu cau can dat"),
    ("kien_thuc", r"^\d?[.)]?\s*(ve )?kien thuc"),
    ("nang_luc", r"nang luc"),
    ("pham_chat", r"pham chat"),
    ("thiet_bi", r"thiet bi|hoc lieu|chuan bi"),
    ("tien_trinh", r"tien trinh|to chuc cac hoat dong|cac hoat dong day hoc"),
    ("khoi_dong", r"khoi dong|mo dau|xac dinh van de|dat van de|tinh huong xuat phat"),
    ("hinh_thanh_kien_thuc", r"hinh thanh kien thuc|kham pha|tim hieu|nghien cuu"),
    ("luyen_tap", r"luyen tap|bai tap"),
    ("van_dung", r"van dung|mo rong|tim toi"),
    ("danh_gia", r"danh gia|kiem tra|tieu chi|huong dan cham"),
    ("cung_co", r"cung co|tong ket|ghi nho|huong dan ve nha|dan do"),
    ("tham_khao", r"tai lieu tham khao|phu luc"),
]


def vai_tro_tieu_de(vb):
    c = chuan_so_sanh(vb)
    c = re.sub(r"^([ivx]{1,4}|\d{1,2}|[a-h])[.)]\s*", "", c)
    if re.match(r"^hoat dong\s*\d*", c):
        sau = re.sub(r"^hoat dong\s*\d*\s*[:.\-–]?\s*", "", c)
        for vt, mau in VAI_TRO_MUC[6:]:
            if re.search(mau, sau):
                return vt
        return "hoat_dong"
    for vt, mau in VAI_TRO_MUC:
        if re.search(mau, c):
            return vt
    return "khac"


def nhan_dien_muc(khoi):
    muc = []
    hien = None
    for k in khoi:
        if k["kieu"] == "doan" and k.get("capDo"):
            hien = {"id": f"m{len(muc) + 1}", "tieuDe": k["vb"][:160], "capDo": k["capDo"],
                    "vaiTro": vai_tro_tieu_de(k["vb"]), "khoi": [k["id"]]}
            muc.append(hien)
        else:
            if hien is None:
                hien = {"id": "m0", "tieuDe": "(Phần đầu)", "capDo": 0, "vaiTro": "thong_tin", "khoi": []}
                muc.append(hien)
            hien["khoi"].append(k["id"])
        k["muc"] = hien["id"]
    return muc


# ---------------------------------------------------------------- thông tin chung
def trich_thong_tin(khoi):
    dau = "\n".join(k["vb"] for k in khoi[:40] if k["vb"])
    c = bo_dau(dau)
    tt = {"mon": "", "lop": "", "tenBai": "", "chuDe": "", "thoiLuong": ""}
    m = re.search(r"mon(?: hoc)?\s*[:：]\s*([^\n|;]{2,40})", c, re.I)
    if m:
        tt["mon"] = _lay_goc(dau, c, m.start(1), m.end(1)).strip(" .")
    elif re.search(r"vat l[iy]", c, re.I):
        tt["mon"] = "Vật lí"
    m = re.search(r"lop\s*[:：]?\s*(\d{1,2}[a-z0-9]*)", c, re.I)
    if m:
        tt["lop"] = m.group(1)
    m = re.search(r"(?:^|\n)\s*(?:ten bai(?: day)?|bai\s*\d+)\s*[:.]\s*([^\n]{3,160})", c, re.I)
    if m:
        tt["tenBai"] = _lay_goc(dau, c, m.start(1), m.end(1)).strip()
    m = re.search(r"chu de\s*(?:\d+)?\s*[:.]\s*([^\n]{3,160})", c, re.I)
    if m:
        tt["chuDe"] = _lay_goc(dau, c, m.start(1), m.end(1)).strip()
    m = re.search(r"(?:thoi gian(?: thuc hien)?|thoi luong|so tiet)\s*[:：]?\s*([^\n]{1,40}?tiet[^\n]{0,20}|\d+\s*phut)",
                  c, re.I)
    if m:
        tt["thoiLuong"] = _lay_goc(dau, c, m.start(1), m.end(1)).strip(" .()")
    return tt


def _lay_goc(goc, khong_dau, dau, cuoi):
    """bo_dau giữ nguyên độ dài với tiếng Việt dựng sẵn NFC -> cắt được theo chỉ số."""
    goc_nfc = unicodedata.normalize("NFC", goc)
    if len(goc_nfc) == len(khong_dau):
        return goc_nfc[dau:cuoi]
    return khong_dau[dau:cuoi]


# ---------------------------------------------------------------- câu hỏi
MAU_CAU = re.compile(r"^\s*(?:câu|cau|bài tập|bai tap)\s*(\d{1,3})\s*[:.)]", re.I)
MAU_PA = re.compile(r"(?:^|\s)([A-D])[.)]\s+")


def trich_cau_hoi(khoi):
    ds, hien = [], None
    for k in khoi:
        if k["kieu"] != "doan" or not k["vb"]:
            continue
        m = MAU_CAU.match(k["vb"])
        if m:
            hien = {"id": f"q{len(ds) + 1}", "so": int(m.group(1)), "khoi": [k["id"]],
                    "de": k["vb"], "phuongAn": []}
            ds.append(hien)
            phan = MAU_PA.split(k["vb"])
            if len(phan) > 2:
                hien["de"] = phan[0].strip()
                hien["phuongAn"] = [phan[i + 1].strip() for i in range(1, len(phan) - 1, 2)]
            continue
        if hien is not None and len(hien["khoi"]) < 8:
            phan = MAU_PA.split(" " + k["vb"])
            if len(phan) > 2 and not phan[0].strip():
                hien["khoi"].append(k["id"])
                hien["phuongAn"] += [phan[i + 1].strip() for i in range(1, len(phan) - 1, 2)]
            elif k.get("capDo"):
                hien = None
    return ds


# ---------------------------------------------------------------- cảnh báo
CAP_THUAT_NGU = [("vật lí", "vật lý"), ("kĩ năng", "kỹ năng"), ("kĩ thuật", "kỹ thuật"),
                 ("lí thuyết", "lý thuyết"), ("địa lí", "địa lý"), ("mĩ thuật", "mỹ thuật"),
                 ("li độ", "ly độ")]


def tao_canh_bao(khoi, muc, cau_hoi, thong_tin):
    cb = []

    def them(ma, loai, nd, vi_tri=()):
        cb.append({"ma": ma, "loai": loai, "noiDung": nd, "viTri": list(vi_tri)})

    vai_tro = {m["vaiTro"] for m in muc}
    if "muc_tieu" not in vai_tro:
        them("THIEU_MUC_TIEU", "thieu_thong_tin", "Không tìm thấy mục Mục tiêu / Yêu cầu cần đạt.")
    if "danh_gia" not in vai_tro and not cau_hoi and "luyen_tap" not in vai_tro:
        them("THIEU_DANH_GIA", "thieu_thong_tin", "Không thấy phần đánh giá, luyện tập hoặc câu hỏi kiểm tra.")
    if not any(v in vai_tro for v in ("hoat_dong", "khoi_dong", "hinh_thanh_kien_thuc", "luyen_tap", "van_dung")):
        them("THIEU_HOAT_DONG", "thieu_thong_tin", "Không nhận diện được các hoạt động học.")
    for k, ten in (("mon", "môn học"), ("lop", "lớp"), ("thoiLuong", "thời lượng")):
        if not thong_tin.get(k):
            them("THIEU_" + k.upper(), "thieu_thong_tin", f"Không đọc được {ten} trong phần đầu giáo án.")
    for k in khoi:
        if "\ufffd" in k.get("vb", "") or re.search(r"[\x00-\x08\x0b\x0c\x0e-\x1f]", k.get("vb", "")):
            them("KI_TU_HONG", "trinh_bay", "Có kí tự không đọc được.", [k["id"]])
        for h in k.get("hinh", []):
            if not h.get("moTa"):
                them("HINH_THIEU_MO_TA", "trinh_bay", "Hình chưa có mô tả (alt text).", [h["id"]])
        if k.get("coCongThuc"):
            them("CONG_THUC_CAN_KIEM", "can_xac_minh", "Có công thức – cần kiểm tra lại sau chuyển đổi.", [k["id"]])
        if k["kieu"] == "bang":
            do_rong = {sum(o.get("gop", 1) for o in h) for h in k["hang"]}
            if len(do_rong) > 1:
                them("BANG_VO", "trinh_bay", "Bảng có số cột không đều giữa các hàng (có thể bị vỡ).", [k["id"]])
    # thuật ngữ không nhất quán
    toan_van = "\n".join(k.get("vb", "") for k in khoi).lower()
    for a, b in CAP_THUAT_NGU:
        if a in toan_van and b in toan_van:
            them("THUAT_NGU", "trinh_bay", f"Dùng lẫn '{a}' và '{b}'.")
    # đoạn trùng
    gap = {}
    for k in khoi:
        c = chuan_so_sanh(k.get("vb", ""))
        if len(c) >= 40:
            gap.setdefault(c, []).append(k["id"])
    for ids in gap.values():
        if len(ids) > 1:
            them("DOAN_TRUNG", "trinh_bay", "Nội dung lặp lại.", ids)
    for q in cau_hoi:
        if q["phuongAn"] and len(q["phuongAn"]) not in (2, 3, 4, 5):
            them("CAU_HOI_LA", "can_xac_minh", f"Câu {q['so']} có {len(q['phuongAn'])} phương án.", q["khoi"])
    return cb


def phan_tich_docx(docx_bytes, ma_du_an="", ten_tep=""):
    if not zipfile.is_zipfile(io.BytesIO(docx_bytes)):
        raise ValueError("Tệp không phải DOCX hợp lệ (không phải gói ZIP).")
    khoi = doc_khoi(docx_bytes)
    muc = nhan_dien_muc(khoi)
    tt = trich_thong_tin(khoi)
    ch = trich_cau_hoi(khoi)
    cb = tao_canh_bao(khoi, muc, ch, tt)
    so_tu = sum(len(k.get("vb", "").split()) for k in khoi)
    return {
        "phienBanSchema": PHIEN_BAN_SCHEMA, "maDuAn": ma_du_an, "tenTep": ten_tep,
        "md5Goc": md5_bytes(docx_bytes), "thongTin": tt, "khoi": khoi, "muc": muc,
        "cauHoi": ch, "canhBao": cb,
        "thongKe": {"soDoan": sum(1 for k in khoi if k["kieu"] == "doan"),
                    "soBang": sum(1 for k in khoi if k["kieu"] == "bang"),
                    "soHinh": sum(len(k.get("hinh", [])) for k in khoi),
                    "soCongThuc": sum(1 for k in khoi if k.get("coCongThuc")),
                    "soTu": so_tu, "soCauHoi": len(ch)},
    }


def tra_khoi(phan_tich):
    """Bảng tra id -> khối/ô (gồm cả ô bảng)."""
    bang = {}
    for k in phan_tich["khoi"]:
        bang[k["id"]] = k
        if k["kieu"] == "bang":
            for h in k["hang"]:
                for o in h:
                    bang[o["id"]] = dict(o, kieu="o")
    return bang
