"""el_kiem_dinh.py – KIỂM ĐỊNH BÀI GIẢNG trước xuất bản (xưởng)

Luồng:
  1. Kỹ thuật/tương tác: kiem_storyboard() + TEST BỘ CHẤM: với mỗi tương tác tính điểm,
     đáp án đúng phải đạt 100%, một câu trả lời sai mẫu phải KHÔNG đạt.
  2. Chuyên môn (hai bằng chứng độc lập): groq_xuong.giai_lo giải lại chỉ từ đề + phương án (không đáp án):
     mcq_mot -> TN, mcq_nhieu/dung_sai -> DS (a..d Đ/S), dien_so -> TLN. Lệch -> lỗi nghiêm trọng, trừ khi giáo viên đã xác minh
     (tuongTac.xacMinhGV = true). Màn còn canXacMinh -> nghiêm trọng.
  3. Sư phạm: mục tiêu có màn + có tương tác đánh giá; tỉ lệ màn tương tác; thời lượng.
  4. Học liệu & truy cập: học liệu chưa có tệp (chặn), thiếu alt, video thiếu phụ đề,
     thiếu nguồn/quyền sử dụng.
  5. Chấm thang 100 theo trọng số mục 7.2; chặn xuất bản khi có lỗi nghiêm trọng.
     Điểm chỉ là căn cứ tham khảo – xuất bản luôn cần giáo viên xác nhận.
[18/12/2026] Tạo mới.
"""
from el_chung import PHIEN_BAN_SCHEMA, an_toan, bay_gio_iso
from el_storyboard import cham, dap_an_dung, kiem_storyboard, soat_noi_dung, tra_loi_sai_mau

TIEU_CHI = {  # mã: (tên, trọng số)
    "chinh_xac": ("Độ chính xác kiến thức/chương trình", 20),
    "su_pham": ("Sư phạm và hoạt động học", 20),
    "giao_dien": ("Thiết kế giao diện và khả năng đọc", 15),
    "tuong_tac": ("Tương tác và phản hồi", 15),
    "danh_gia": ("Đánh giá kết quả", 10),
    "truy_cap": ("Truy cập và responsive", 10),
    "ky_thuat": ("Ổn định kỹ thuật/xuất bản", 10),
}
TRU_DIEM = {"nghiem_trong": 0.5, "canh_bao": 2.0, "goi_y": 0.5}  # nghiem_trong: tỉ lệ trọng số
NGUONG_MAC_DINH = 85


class _BaoCao:
    def __init__(self):
        self.ds = []

    def them(self, muc_do, tieu_chi, ma, noi_dung, man_hinh="", cach_sua=""):
        self.ds.append({"mucDo": muc_do, "tieuChi": tieu_chi, "ma": ma, "manHinh": man_hinh,
                        "noiDung": noi_dung, "cachSua": cach_sua})


def kiem_tra_tu_dong(sb, giao_an=None, hoan_toan=False):
    bc = _BaoCao()
    loi, cb = kiem_storyboard(sb, giao_an)
    for x in loi:
        bc.them("nghiem_trong", "ky_thuat", "CAU_TRUC", x["noiDung"], x["manHinh"], "Sửa trong Studio.")
    for x in cb:
        tc = "giao_dien" if "Nhiều chữ" in x["noiDung"] else "su_pham"
        bc.them("canh_bao", tc, "CAU_TRUC_CB", x["noiDung"], x["manHinh"])
    for x in an_toan("soat_noi_dung", lambda: soat_noi_dung(sb), []):                      # [29/12/2026] lỗi nội dung hay lọt trên bài thật: cảnh báo, không chặn
        bc.them(x["mucDo"], x["tieuChi"], x["ma"], x["noiDung"], x["manHinh"], x["cachSua"])
    mh_ds = sb.get("manHinh", [])
    co_tt = [m for m in mh_ds if m.get("tuongTac")]
    # --- test bộ chấm
    for m in co_tt:
        tt = m["tuongTac"]
        if not tt.get("tinhDiem"):
            continue
        dung, ti_le = cham(tt, dap_an_dung(tt))
        if not dung or ti_le < 1:
            bc.them("nghiem_trong", "tuong_tac", "CHAM_SAI", "Đáp án đúng không đạt điểm tối đa – bộ chấm/khoá đáp án sai.",
                    m["id"], "Kiểm tra lại khoá đáp án.")
        sai = tra_loi_sai_mau(tt)
        if sai is not None and cham(tt, sai)[0]:
            bc.them("nghiem_trong", "tuong_tac", "CHAM_LONG", "Câu trả lời sai vẫn được chấm đúng.",
                    m["id"], "Thêm phương án/điều kiện phân biệt.")
        # phản hồi có giá trị học tập
        co_phan_hoi = bool(tt.get("giaiThich")) or (
            tt.get("phuongAn") and all(p.get("phanHoi") for p in tt["phuongAn"])) or (
            tt.get("menhDe") and all(x.get("giaiThich") for x in tt["menhDe"]))
        if not co_phan_hoi:
            bc.them("canh_bao", "tuong_tac", "THIEU_PHAN_HOI", "Thiếu giải thích/phản hồi sau khi trả lời.", m["id"])
        if tt.get("loai") == "dien_so" and not tt.get("donVi"):
            bc.them("goi_y", "chinh_xac", "THIEU_DON_VI", "Câu điền số chưa ghi đơn vị.", m["id"])
    # --- cần xác minh
    for m in mh_ds:
        if m.get("canXacMinh"):
            # [18/12/2026] chế độ tự động hoàn toàn (giáo viên chọn không duyệt): cảnh báo, không chặn
            bc.them("canh_bao" if hoan_toan else "nghiem_trong", "chinh_xac", "CAN_XAC_MINH",
                    "Màn có nội dung AI bổ sung " + ("CHƯA được giáo viên xác minh (chế độ tự động hoàn toàn)." if hoan_toan
                                                     else "cần giáo viên xác minh."),
                    m["id"], "Xác minh rồi bỏ đánh dấu 'Cần xác minh' trong Studio.")
    # --- sư phạm
    mt = sb.get("mucTieu", [])
    if not mt:
        bc.them("nghiem_trong", "su_pham", "THIEU_MUC_TIEU", "Bài giảng chưa có mục tiêu.")
    for x in mt:
        man = [m for m in mh_ds if x["id"] in m.get("mucTieuIds", [])]
        if not man:
            bc.them("canh_bao", "su_pham", "MT_KHONG_MAN", f"Mục tiêu '{x['noiDung'][:60]}' chưa có màn nào.")
        elif not any(m.get("tuongTac") and m["tuongTac"].get("tinhDiem") for m in man):
            bc.them("canh_bao", "danh_gia", "MT_KHONG_DANH_GIA", f"Mục tiêu '{x['noiDung'][:60]}' chưa được đánh giá.")
    if mh_ds and len(co_tt) / len(mh_ds) < 0.25:
        bc.them("canh_bao", "su_pham", "IT_TUONG_TAC",
                f"Chỉ {len(co_tt)}/{len(mh_ds)} màn có tương tác – nguy cơ 'nhiều chữ, ít tương tác'.")
    if not any(m.get("tuongTac", {}) and m["tuongTac"].get("tinhDiem") for m in mh_ds):
        bc.them("canh_bao", "danh_gia", "KHONG_CHAM_DIEM", "Không có tương tác tính điểm – LMS chỉ ghi nhận hoàn thành.")
    tong_giay = sum(m.get("thoiLuongGiay", 0) for m in mh_ds)
    if tong_giay > 60 * 45:
        bc.them("goi_y", "su_pham", "QUA_DAI", f"Tổng thời lượng ~{tong_giay // 60} phút – cân nhắc chia bài.")
    # --- học liệu & truy cập
    for m in mh_ds:
        for h in m.get("hocLieu", []):
            if not h.get("url"):
                bc.them("nghiem_trong", "ky_thuat", "HOC_LIEU_THIEU_TEP",
                        f"Học liệu '{h.get('moTa', '')[:60]}' chưa có tệp/đường dẫn.", m["id"],
                        "Tải tệp lên trong Studio hoặc xoá học liệu.")
            elif not (h["url"].startswith("drive:") or h["url"].startswith("https://")):
                bc.them("nghiem_trong", "ky_thuat", "HOC_LIEU_URL", "Đường dẫn học liệu phải là https:// hoặc tệp Drive.", m["id"])
            if h.get("loai") in ("anh", "so_do") and not h.get("alt"):
                bc.them("canh_bao", "truy_cap", "THIEU_ALT", "Ảnh thiếu mô tả thay thế (alt).", m["id"])
            if h.get("loai") in ("video", "am_thanh") and not h.get("phuDe"):
                bc.them("canh_bao", "truy_cap", "THIEU_PHU_DE", "Video/âm thanh thiếu phụ đề hoặc bản chữ.", m["id"])
            if not (h.get("nguon") or h.get("banQuyen")):
                bc.them("canh_bao", "chinh_xac", "THIEU_NGUON_HL", "Học liệu chưa ghi nguồn/quyền sử dụng.", m["id"])
            for k, d in enumerate(h.get("diemDung") or []):     # [18/12/2026] điểm dừng câu hỏi trong video
                pa = d.get("phuongAn") or []
                tl = h.get("thoiLuong") or 0
                if not d.get("cauHoi") or not 2 <= len(pa) <= 4 or sum(1 for p in pa if p.get("dung")) != 1:
                    bc.them("nghiem_trong", "tuong_tac", "DIEM_DUNG_LOI",
                            f"Điểm dừng {k + 1} của video '{h.get('moTa', '')[:40]}' cần câu hỏi, 2–4 phương án và đúng 1 đáp án.",
                            m["id"], "Sửa điểm dừng trong Studio.")
                elif tl and not 0 < float(d.get("t") or 0) < tl:
                    bc.them("canh_bao", "tuong_tac", "DIEM_DUNG_THOI_GIAN", f"Điểm dừng {k + 1} ở giây {d.get('t')} nằm ngoài video ({tl} s).", m["id"])
            if h.get("aiTao") and h.get("url"):          # [18/12/2026] học liệu máy tạo: nhắc xem lại, không chặn
                bc.them("goi_y", "chinh_xac", "HOC_LIEU_MAY_TAO",
                        f"Học liệu '{h.get('moTa', '')[:50]}' do máy tạo ({h.get('cachTao') or 'AI'}) – xem lại trước khi xuất bản.",
                        m["id"])
            if h.get("url", "").startswith("https://") and h.get("loai") == "video":
                bc.them("goi_y", "ky_thuat", "VIDEO_NGOAI", "Video nhúng từ ngoài cần Internet khi học.", m["id"])
    chua_duyet = [m["id"] for m in mh_ds if m.get("lop", "ai") != "gv_duyet"]
    if chua_duyet:                                   # [18/12/2026] lớp nội dung: còn màn AI Draft / chưa duyệt
        bc.them("goi_y", "chinh_xac", "MAN_CHUA_DUYET",
                f"{len(chua_duyet)}/{len(mh_ds)} màn chưa được giáo viên duyệt (AI Draft/đã sửa): {', '.join(chua_duyet[:8])}"
                + ("…" if len(chua_duyet) > 8 else ""))
    bc.them("goi_y", "ky_thuat", "THU_LMS", "Cần thử import, tiến độ, điểm và học tiếp (resume) trên LMS đích.")
    return bc


CHU = "ABCD"
DS_Y = "abcd"


def de_doc_lap(tt, noi_dung_man=""):
    """Tương tác -> câu cho groq_xuong.giai_lo (không kèm đáp án), hoặc None nếu dạng/độ dài không hỗ trợ.
    mcq_mot -> TN (một chữ A-D); mcq_nhieu và dung_sai -> DS (a..d Đ/S từng ý); dien_so -> TLN (một con số)."""
    l = tt.get("loai")
    nen = (noi_dung_man + "\n" if noi_dung_man else "") + (tt.get("cauHoi") or "")
    if l == "mcq_mot" and 2 <= len(tt.get("phuongAn", [])) <= 4:
        pa = tt["phuongAn"]
        return {"dang": "TN", "noi_dung": nen, "phuong_an": "\n".join(f"{CHU[i]}. {p.get('noiDung', '')}" for i, p in enumerate(pa))}
    if l in ("mcq_nhieu", "dung_sai"):
        ds = tt.get("phuongAn" if l == "mcq_nhieu" else "menhDe", [])
        if 1 <= len(ds) <= 4:
            return {"dang": "DS", "noi_dung": nen + ("\nXét đúng/sai từng phương án." if l == "mcq_nhieu" else ""),
                    "phuong_an": "\n".join(f"{DS_Y[i]}) {x.get('noiDung', '')}" for i, x in enumerate(ds))}
    if l == "dien_so":
        return {"dang": "TLN", "noi_dung": nen + (f" (đơn vị: {tt['donVi']})" if tt.get("donVi") else ""), "phuong_an": ""}
    return None


def so_khop(tt, dap):
    """So đáp án độc lập (chữ) với khoá. True/False; None nếu không đọc được."""
    import re
    l, dap = tt.get("loai"), str(dap or "").strip()
    if not dap:
        return None
    if l == "mcq_mot":
        m = re.search(r"\b([A-D])\b", dap.upper())
        if not m:
            return None
        return tt["phuongAn"][CHU.index(m.group(1))].get("dung") is True if CHU.index(m.group(1)) < len(tt["phuongAn"]) else False
    if l in ("mcq_nhieu", "dung_sai"):
        ds = tt.get("phuongAn" if l == "mcq_nhieu" else "menhDe", [])
        doc = {m.group(1).lower(): m.group(2)[0].lower() == "đ"
               for m in re.finditer(r"([a-d])\s*\)?\s*[:.\-]?\s*(Đúng|Sai|Đ|S)(?![A-Za-zÀ-ỹ])", dap, re.I)}
        if len(doc) < len(ds):
            return None
        return all(doc.get(DS_Y[i]) == bool(x.get("dung")) for i, x in enumerate(ds))
    if l == "dien_so":
        m = re.search(r"-?\d+(?:[.,]\d+)?(?:[eE][-+]?\d+)?", dap)
        if not m:
            return None
        try:
            x, d = float(m.group(0).replace(",", ".")), float(tt.get("dapAn"))
        except (TypeError, ValueError):
            return None
        ss = float(tt.get("saiSo") or 0)
        nguong = max(abs(d) * ss / 100 if tt.get("saiSoTuongDoi") else ss, abs(d) * 0.01)   # tối thiểu 1% vì làm tròn
        return abs(x - d) <= nguong + 1e-9
    return None


def doi_chieu_doc_lap(sb, bc, giai_fn, phien=None):
    """giai_fn(ds) -> ({ma: đáp án chữ}, model) (groq_xuong.giai_lo). Một lượt gọi cho cả bài. Trả thống kê."""
    ds, tra = [], {}
    for m in sb.get("manHinh", []):
        tt = m.get("tuongTac") or {}
        cau = de_doc_lap(tt, m.get("noiDung", "")) if tt.get("tinhDiem") else None
        if cau:
            cau["ma"] = m["id"]
            ds.append(cau)
            tra[m["id"]] = (m, tt)
    so_tt = len(ds)
    for m in sb.get("manHinh", []):               # [18/12/2026] câu hỏi điểm dừng video cũng được giải độc lập
        for h in m.get("hocLieu", []):
            for k, d in enumerate(h.get("diemDung") or []):
                tt = {"loai": "mcq_mot", "cauHoi": d.get("cauHoi", ""), "phuongAn": d.get("phuongAn") or [], "xacMinhGV": d.get("xacMinhGV")}
                cau = de_doc_lap(tt, (m.get("noiDung", "") + "\n" + (h.get("phuDe") or "")).strip())
                if cau:
                    ma = f"{m['id']}@{h.get('id', '')}#{k + 1}"
                    cau["ma"] = ma
                    ds.append(cau)
                    tra[ma] = ({"id": m["id"]}, tt)
    tk = {"daGiai": 0, "khop": 0, "lech": 0, "khongCo": 0, "khongHoTro": 0, "model": ""}
    tk["khongHoTro"] = sum(1 for m in sb.get("manHinh", []) if (m.get("tuongTac") or {}).get("tinhDiem")) - so_tt
    kq, model = (giai_fn(ds) if ds else ({}, "")) or ({}, "")
    tk["model"] = model
    for ma, (m, tt) in tra.items():
        khop = so_khop(tt, kq.get(ma))
        ma_man = m["id"]
        if khop is None:
            tk["khongCo"] += 1
            continue
        tk["daGiai"] += 1
        if khop:
            tk["khop"] += 1
            continue
        tk["lech"] += 1
        bc.them("canh_bao" if tt.get("xacMinhGV") else "nghiem_trong", "chinh_xac", "DAP_AN_LECH",
                f"Lời giải độc lập ({model or 'Groq'}) trả '{str(kq.get(ma))[:60]}', khác khoá đáp án."
                + (" Giáo viên đã xác minh." if tt.get("xacMinhGV") else ""),
                ma_man, "Giáo viên kiểm tra đáp án, sửa hoặc đánh dấu 'Đã xác minh'.")
        if phien:
            phien.nhat_ky("đối chiếu lệch", f"{ma}: {kq.get(ma)}")
    if tk["daGiai"] == 0:
        bc.them("canh_bao", "chinh_xac", "CHUA_DOI_CHIEU",
                "Chưa có lời giải độc lập (Groq chưa sẵn sàng / công tắc VONG_KIEM_TRA_THU_HAI_GROQ tắt / không có câu hỗ trợ) "
                "– giáo viên duyệt đáp án.")
    return tk


def cham_diem(ds_loi):
    theo = {}
    for ma, (ten, ts) in TIEU_CHI.items():
        tru = 0.0
        for x in ds_loi:
            if x["tieuChi"] != ma:
                continue
            tru += ts * TRU_DIEM["nghiem_trong"] if x["mucDo"] == "nghiem_trong" else TRU_DIEM[x["mucDo"]]
        theo[ma] = {"ten": ten, "trongSo": ts, "diem": round(max(0.0, ts - tru), 1)}
    return theo, round(sum(v["diem"] for v in theo.values()), 1)


def kiem_dinh(sb, giao_an=None, giai_fn=None, nguong=NGUONG_MAC_DINH, phien=None, hoan_toan=False):
    bc = kiem_tra_tu_dong(sb, giao_an, hoan_toan)
    doi_chieu = doi_chieu_doc_lap(sb, bc, giai_fn, phien) if giai_fn else {}
    if not giai_fn:
        bc.them("canh_bao", "chinh_xac", "CHUA_DOI_CHIEU", "Chưa bật vòng giải độc lập.")
    theo, tong = cham_diem(bc.ds)
    chan = [x for x in bc.ds if x["mucDo"] == "nghiem_trong"]
    return {
        "phienBanSchema": PHIEN_BAN_SCHEMA, "maDuAn": sb.get("maDuAn"), "luc": bay_gio_iso(),
        "phienBanStoryboard": sb.get("phienBan"), "maBam": sb.get("_bam"),
        "diem": {"tong": tong, "theoTieuChi": theo, "nguong": nguong},
        "loi": bc.ds, "soChan": len(chan), "datNguong": tong >= nguong,
        "datKiemDinh": tong >= nguong and not chan, "doiChieuDocLap": doi_chieu,
        "ghiChu": "Điểm do máy tính dựa trên kiểm tra tự động; xuất bản luôn cần giáo viên/tổ chuyên môn xác nhận.",
    }
