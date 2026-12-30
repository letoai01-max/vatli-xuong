"""el_storyboard.py – STORYBOARD E-LEARNING từ giáo án đã duyệt (xưởng)

Luồng:
  1. Chỉ nhận giao_an_duyet.json (cổng chất lượng 1: giáo án phải được giáo viên duyệt).
  2. AI dựng storyboard theo khung tham khảo (mục 4.1 đề xuất) nhưng căn cứ giáo án;
     mỗi màn hình có mucTieuIds và nguon (mã khối d.. của giáo án đã duyệt) để truy vết.
  3. chuan_hoa(): đánh mã, điền mặc định; kiem_storyboard(): kiểm cấu trúc, tương tác,
     truy vết, biểu thức mô phỏng. Còn lỗi -> gửi AI sửa (tối đa SO_VONG_SUA vòng).
  4. cham(): bộ chấm điểm thuần, CÙNG LUẬT với player.js – kiểm định dùng để test đáp án.

Hàm thuần (test được không cần khoá): chuan_hoa, kiem_storyboard, cham, dap_an_dung.
[18/12/2026] Tạo mới.
"""
import json
import re

import el_bieu_thuc as BT
from el_ai import goi_ai_json
from el_chung import PHIEN_BAN_SCHEMA, an_toan

SO_VONG_SUA = 2
LOAI_MAN_HINH = ("mo_dau", "muc_tieu", "tinh_huong", "khai_niem", "cong_thuc", "quy_trinh",
                 "thi_nghiem", "so_sanh", "vi_du", "cau_hoi", "mo_phong", "tong_ket", "danh_gia")
LOAI_TUONG_TAC = ("mcq_mot", "mcq_nhieu", "dung_sai", "dien_so", "dien_khuyet", "noi_cap",
                  "sap_xep", "phan_loai", "phan_nhanh", "mo_phong", "phong_thi_nghiem")
KHONG_TINH_DIEM = ("phan_nhanh", "mo_phong", "phong_thi_nghiem")
LOAI_HOC_LIEU = ("anh", "so_do", "video", "am_thanh", "tep")
SO_TU_TOI_DA = 120


# ---------------------------------------------------------------- chuẩn hoá
def _mang(x):
    return x if isinstance(x, list) else []


def _chu(x):
    return str(x if x is not None else "").strip()


def _chuan_diem_dung(ds):
    """[18/12/2026] Điểm dừng câu hỏi trong video: [{t, cauHoi, phuongAn[{noiDung, dung, phanHoi}], giaiThich}]."""
    ra = []
    for d in _mang(ds):
        if not isinstance(d, dict):
            continue
        try:
            t = round(float(d.get("t") or 0), 1)
        except (TypeError, ValueError):
            t = 0.0
        ra.append({"t": t, "cauHoi": _chu(d.get("cauHoi")), "giaiThich": _chu(d.get("giaiThich")),
                   "phuongAn": [{"noiDung": _chu(p.get("noiDung")), "dung": bool(p.get("dung")), "phanHoi": _chu(p.get("phanHoi"))}
                                for p in _mang(d.get("phuongAn")) if isinstance(p, dict)]})
    return sorted(ra, key=lambda x: x["t"])


def chuan_hoa(sb):
    sb = dict(sb or {})
    sb["phienBanSchema"] = PHIEN_BAN_SCHEMA
    sb.setdefault("cauHinh", {})
    sb["cauHinh"].setdefault("diemDat", 70)
    sb["cauHinh"].setdefault("ngonNgu", "vi")
    mt = []
    for i, m in enumerate(_mang(sb.get("mucTieu"))):
        m = m if isinstance(m, dict) else {"noiDung": _chu(m)}
        mt.append({"id": _chu(m.get("id")) or f"mt{i + 1}", "noiDung": _chu(m.get("noiDung")),
                   "nguon": [_chu(x) for x in _mang(m.get("nguon"))]})
    sb["mucTieu"] = mt
    ds, da_co = [], set()
    for i, mh in enumerate(_mang(sb.get("manHinh"))):
        if not isinstance(mh, dict):
            continue
        ma = _chu(mh.get("id"))
        if not ma or ma in da_co:
            ma = f"mh{i + 1}"
            while ma in da_co:
                ma += "b"
        da_co.add(ma)
        hl = []
        for j, h in enumerate(_mang(mh.get("hocLieu"))):
            if isinstance(h, dict):
                hl.append({"id": _chu(h.get("id")) or f"{ma}.hl{j + 1}",
                           "loai": h.get("loai") if h.get("loai") in LOAI_HOC_LIEU else "anh",
                           "moTa": _chu(h.get("moTa")), "url": _chu(h.get("url")), "alt": _chu(h.get("alt")),
                           "nguon": _chu(h.get("nguon")), "banQuyen": _chu(h.get("banQuyen")),
                           "phuDe": _chu(h.get("phuDe")),
                           "aiTao": bool(h.get("aiTao")), "cachTao": _chu(h.get("cachTao")),
                           "thoiLuong": int(h.get("thoiLuong") or 0) if str(h.get("thoiLuong") or "0").isdigit() else 0,
                           "diemDung": _chuan_diem_dung(h.get("diemDung")), "maTN": _chu(h.get("maTN"))})
        tt = mh.get("tuongTac")
        ds.append({
            "id": ma, "stt": len(ds) + 1, "ten": _chu(mh.get("ten")) or _chu(mh.get("tieuDe")) or f"Màn {len(ds) + 1}",
            "loai": mh.get("loai") if mh.get("loai") in LOAI_MAN_HINH else "khai_niem",
            "mucTieuIds": [_chu(x) for x in _mang(mh.get("mucTieuIds"))],
            "tieuDe": _chu(mh.get("tieuDe")), "noiDung": _chu(mh.get("noiDung")),
            "loiDan": _chu(mh.get("loiDan")), "hocLieu": hl,
            "loiGiang": _chu(mh.get("loiGiang")),
            "giongDoc": ({"url": _chu(mh["giongDoc"].get("url")), "bam": _chu(mh["giongDoc"].get("bam")),
                          "giong": _chu(mh["giongDoc"].get("giong")), "thoiLuong": int(mh["giongDoc"].get("thoiLuong") or 0)}
                         if isinstance(mh.get("giongDoc"), dict) and mh["giongDoc"].get("url") else None),
            "tuongTac": _chuan_tuong_tac(tt, ma) if isinstance(tt, dict) and tt.get("loai") else None,
            "thoiLuongGiay": int(mh.get("thoiLuongGiay") or 60) if str(mh.get("thoiLuongGiay") or "60").isdigit() else 60,
            "nguon": [_chu(x) for x in _mang(mh.get("nguon"))], "ghiChu": _chu(mh.get("ghiChu")),
            "canXacMinh": bool(mh.get("canXacMinh")),
            "lop": mh.get("lop") if mh.get("lop") in ("ai", "gv_sua", "gv_duyet") else "ai",   # [18/12/2026] lớp nội dung
            "nguoiDuyet": _chu(mh.get("nguoiDuyet")), "lucDuyet": _chu(mh.get("lucDuyet")),
            "nhom": "kiem_tra" if mh.get("nhom") == "kiem_tra" else "",          # [18/12/2026] v2.0 phần kiểm tra
            "maCau": _chu(mh.get("maCau")), "mucDo": _chu(mh.get("mucDo")),
        })
    sb["manHinh"] = ds
    kt = sb.get("kiemTra") if isinstance(sb.get("kiemTra"), dict) else {}
    sb["kiemTra"] = {"bat": bool(kt.get("bat")) and any(m["nhom"] == "kiem_tra" for m in ds), "soMaDe": max(1, min(24, int(kt.get("soMaDe") or 4))),
                     "xaoPhuongAn": kt.get("xaoPhuongAn") is not False, "thoiGianPhut": int(kt.get("thoiGianPhut") or 0)}
    return sb


def _chuan_tuong_tac(tt, ma):
    tt = dict(tt)
    loai = tt.get("loai")
    tt.setdefault("cauHoi", "")
    tt["diem"] = float(tt.get("diem") or 1)
    tt["tinhDiem"] = bool(tt.get("tinhDiem", loai not in KHONG_TINH_DIEM)) and loai not in KHONG_TINH_DIEM
    tt["soLanThu"] = max(1, min(5, int(tt.get("soLanThu") or 2)))
    for khoa, tien_to in (("phuongAn", "pa"), ("menhDe", "md"), ("cap", "cp"), ("buoc", "b"),
                          ("luaChon", "lc"), ("nhom", "n")):
        if khoa in tt:
            ds = []
            for i, x in enumerate(_mang(tt[khoa])):
                x = x if isinstance(x, dict) else {"noiDung": _chu(x)}
                x = dict(x)
                x["id"] = _chu(x.get("id")) or f"{tien_to}{i + 1}"
                if khoa == "nhom":
                    x["muc"] = [dict(m if isinstance(m, dict) else {"noiDung": _chu(m)},
                                     id=_chu((m if isinstance(m, dict) else {}).get("id")) or f"{x['id']}m{k + 1}")
                                for k, m in enumerate(_mang(x.get("muc")))]
                ds.append(x)
            tt[khoa] = ds
    if loai == "dien_khuyet":
        o = tt.get("oTrong") or {}
        tt["oTrong"] = {str(k): [_chu(a) for a in (v if isinstance(v, list) else [v])] for k, v in o.items()}
    tt["xacMinhGV"] = bool(tt.get("xacMinhGV"))
    return tt


# ---------------------------------------------------------------- đáp án & chấm (cùng luật player.js)
def _chuan_chu(s):
    return re.sub(r"\s+", " ", _chu(s).lower()).replace(",", ".")


def dap_an_dung(tt):
    """Câu trả lời đúng theo khoá đáp án (để test bộ chấm)."""
    l = tt.get("loai")
    if l in ("mcq_mot", "mcq_nhieu"):
        return sorted(p["id"] for p in tt.get("phuongAn", []) if p.get("dung"))
    if l == "dung_sai":
        return {m["id"]: bool(m.get("dung")) for m in tt.get("menhDe", [])}
    if l == "dien_so":
        return tt.get("dapAn")
    if l == "dien_khuyet":
        return {k: (v[0] if v else "") for k, v in tt.get("oTrong", {}).items()}
    if l == "noi_cap":
        return {c["id"]: c["id"] for c in tt.get("cap", [])}
    if l == "sap_xep":
        return [b["id"] for b in tt.get("buoc", [])]
    if l == "phan_loai":
        return {m["id"]: n["id"] for n in tt.get("nhom", []) for m in n.get("muc", [])}
    return None


def cham(tt, tra_loi):
    """Trả (dung: bool, ti_le: 0..1). Luật GIỐNG HỆT ELPlayer.cham trong player.js."""
    l = tt.get("loai")
    if l in ("phan_nhanh", "mo_phong", "phong_thi_nghiem"):
        return True, 1.0
    if tra_loi is None:
        return False, 0.0
    if l in ("mcq_mot", "mcq_nhieu"):
        dung = sorted(p["id"] for p in tt.get("phuongAn", []) if p.get("dung"))
        chon = sorted(set(tra_loi if isinstance(tra_loi, list) else [tra_loi]))
        return chon == dung, 1.0 if chon == dung else 0.0
    if l == "dung_sai":
        md = tt.get("menhDe", [])
        so = sum(1 for m in md if isinstance(tra_loi, dict) and tra_loi.get(m["id"]) is bool(m.get("dung")))
        return so == len(md), so / len(md) if md else 0.0
    if l == "dien_so":
        try:
            x = float(str(tra_loi).replace(",", "."))
            d = float(tt.get("dapAn"))
        except (TypeError, ValueError):
            return False, 0.0
        sai_so = float(tt.get("saiSo") or 0)
        nguong = abs(d) * sai_so / 100 if tt.get("saiSoTuongDoi") else sai_so
        ok = abs(x - d) <= nguong + 1e-9
        return ok, 1.0 if ok else 0.0
    if l == "dien_khuyet":
        o = tt.get("oTrong", {})
        so = sum(1 for k, v in o.items() if isinstance(tra_loi, dict)
                 and _chuan_chu(tra_loi.get(k)) in {_chuan_chu(a) for a in v})
        return so == len(o), so / len(o) if o else 0.0
    if l == "noi_cap":
        c = tt.get("cap", [])
        so = sum(1 for x in c if isinstance(tra_loi, dict) and tra_loi.get(x["id"]) == x["id"])
        return so == len(c), so / len(c) if c else 0.0
    if l == "sap_xep":
        dung = [b["id"] for b in tt.get("buoc", [])]
        return list(tra_loi) == dung, 1.0 if list(tra_loi) == dung else 0.0
    if l == "phan_loai":
        dung = dap_an_dung(tt)
        so = sum(1 for k, v in dung.items() if isinstance(tra_loi, dict) and tra_loi.get(k) == v)
        return so == len(dung), so / len(dung) if dung else 0.0
    return False, 0.0


def tra_loi_sai_mau(tt):
    """Một câu trả lời sai điển hình (để kiểm bộ chấm không chấm nhầm đúng)."""
    l = tt.get("loai")
    if l in ("mcq_mot", "mcq_nhieu"):
        sai = [p["id"] for p in tt.get("phuongAn", []) if not p.get("dung")]
        return sai[:1] if sai else []
    if l == "dung_sai":
        return {m["id"]: not bool(m.get("dung")) for m in tt.get("menhDe", [])}
    if l == "dien_so":
        try:
            d = float(tt.get("dapAn"))
        except (TypeError, ValueError):
            return "x"
        return d + max(1.0, abs(d)) * 10 + float(tt.get("saiSo") or 0) * 10 + 1
    if l == "dien_khuyet":
        return {k: "___sai___" for k in tt.get("oTrong", {})}
    if l == "noi_cap":
        ids = [c["id"] for c in tt.get("cap", [])]
        return {a: b for a, b in zip(ids, ids[1:] + ids[:1])}
    if l == "sap_xep":
        return list(reversed([b["id"] for b in tt.get("buoc", [])]))
    if l == "phan_loai":
        nh = [n["id"] for n in tt.get("nhom", [])]
        return {m["id"]: nh[(nh.index(n["id"]) + 1) % len(nh)] for n in tt.get("nhom", []) for m in n.get("muc", [])}
    return None


# ---------------------------------------------------------------- kiểm
def kiem_tuong_tac(tt):
    """Trả danh sách lỗi cấu hình (rỗng = hợp lệ)."""
    loi = []
    l = tt.get("loai")
    if l not in LOAI_TUONG_TAC:
        return [f"Loại tương tác lạ '{l}'."]
    if l not in ("mo_phong", "phan_nhanh", "dien_khuyet", "phong_thi_nghiem") and not _chu(tt.get("cauHoi")):
        loi.append("Thiếu câu hỏi.")
    if l in ("mcq_mot", "mcq_nhieu"):
        pa = tt.get("phuongAn", [])
        so_dung = sum(1 for p in pa if p.get("dung"))
        if len(pa) < 2:
            loi.append("Cần ít nhất 2 phương án.")
        if any(not _chu(p.get("noiDung")) for p in pa):
            loi.append("Có phương án rỗng.")
        if len({_chuan_chu(p.get("noiDung")) for p in pa}) < len(pa):
            loi.append("Có phương án trùng nhau.")
        if l == "mcq_mot" and so_dung != 1:
            loi.append(f"Trắc nghiệm một lựa chọn phải có đúng 1 đáp án (đang có {so_dung}).")
        if l == "mcq_nhieu" and so_dung < 1:
            loi.append("Chưa có đáp án đúng.")
    elif l == "dung_sai":
        if not tt.get("menhDe"):
            loi.append("Chưa có mệnh đề.")
        if any("dung" not in m for m in tt.get("menhDe", [])):
            loi.append("Mệnh đề thiếu khoá Đúng/Sai.")
    elif l == "dien_so":
        try:
            float(tt.get("dapAn"))
        except (TypeError, ValueError):
            loi.append("Đáp án số không hợp lệ.")
        try:
            if float(tt.get("saiSo") or 0) < 0:
                loi.append("Sai số âm.")
        except (TypeError, ValueError):
            loi.append("Sai số không hợp lệ.")
    elif l == "dien_khuyet":
        dv = _chu(tt.get("doanVan"))
        cho = set(re.findall(r"\[\[(\w+)\]\]", dv))
        o = set(tt.get("oTrong", {}).keys())
        if not cho:
            loi.append("Đoạn văn chưa có chỗ trống [[1]].")
        if cho != o:
            loi.append(f"Chỗ trống {sorted(cho)} không khớp đáp án {sorted(o)}.")
        if any(not v or not any(_chu(a) for a in v) for v in tt.get("oTrong", {}).values()):
            loi.append("Có chỗ trống chưa có đáp án.")
    elif l == "noi_cap":
        c = tt.get("cap", [])
        if len(c) < 2:
            loi.append("Cần ít nhất 2 cặp.")
        if len({_chuan_chu(x.get("phai")) for x in c}) < len(c):
            loi.append("Vế phải trùng nhau – không chấm được.")
    elif l == "sap_xep":
        if len(tt.get("buoc", [])) < 2:
            loi.append("Cần ít nhất 2 bước.")
    elif l == "phan_loai":
        if len(tt.get("nhom", [])) < 2:
            loi.append("Cần ít nhất 2 nhóm.")
        if sum(len(n.get("muc", [])) for n in tt.get("nhom", [])) < 2:
            loi.append("Cần ít nhất 2 mục để phân loại.")
    elif l == "phan_nhanh":
        if len(tt.get("luaChon", [])) < 2:
            loi.append("Tình huống phân nhánh cần ít nhất 2 lựa chọn.")
        if any(not _chu(x.get("phanHoi")) for x in tt.get("luaChon", [])):
            loi.append("Mỗi lựa chọn cần phản hồi.")
    elif l == "mo_phong":
        loi += kiem_mo_phong(tt)
    elif l == "phong_thi_nghiem":                 # [18/12/2026] v2.0 Virtual Lab
        import el_lab
        loi += el_lab.kiem_lab(tt)
    return loi


def kiem_mo_phong(tt):
    loi = []
    bien = tt.get("bien") or []
    if not bien:
        loi.append("Mô phỏng cần ít nhất 1 biến điều khiển.")
    gia_tri = {}
    for b in bien:
        ky = _chu(b.get("kyHieu"))
        if not re.match(r"^[A-Za-z_][A-Za-z0-9_]*$", ky):
            loi.append(f"Kí hiệu biến '{ky}' không hợp lệ (chỉ chữ, số, _).")
            continue
        try:
            mn, mx, md = float(b["min"]), float(b["max"]), float(b.get("macDinh", b["min"]))
            if not mn < mx or not mn <= md <= mx or float(b.get("buoc") or 1) <= 0:
                loi.append(f"Miền giá trị biến {ky} không hợp lệ.")
            gia_tri[ky] = md
        except (KeyError, TypeError, ValueError):
            loi.append(f"Biến {ky} thiếu min/max số.")
    dau_ra = tt.get("dauRa") or []
    if not dau_ra:
        loi.append("Mô phỏng cần ít nhất 1 đại lượng đầu ra.")
    for d in dau_ra:
        try:
            cay = BT.phan_tich(d.get("bieuThuc"))
            thieu = BT.ds_bien(cay) - set(gia_tri)
            if thieu:
                loi.append(f"Đầu ra {d.get('kyHieu')}: biến chưa khai báo {sorted(thieu)}.")
            else:
                BT.tinh(cay, gia_tri)
        except BT.LoiBieuThuc as e:
            loi.append(f"Biểu thức '{d.get('bieuThuc')}' lỗi: {e}")
    if not _chu(tt.get("gioiHanMoHinh")):
        loi.append("Mô phỏng cần ghi giới hạn mô hình (giả thiết, bỏ qua yếu tố nào).")
    return loi


def kiem_storyboard(sb, giao_an=None):
    """Trả (loi[], canh_bao[]) – mỗi mục: {manHinh, noiDung}."""
    loi, cb = [], []
    mh_ds = sb.get("manHinh", [])
    if not mh_ds:
        loi.append({"manHinh": "", "noiDung": "Storyboard chưa có màn hình."})
        return loi, cb
    ma_mt = {m["id"] for m in sb.get("mucTieu", [])}
    ma_kh = {k["id"] for k in (giao_an or {}).get("khoi", [])} if giao_an else None
    ma_mh = {m["id"] for m in mh_ds}
    for mh in mh_ds:
        ma = mh["id"]
        if not (mh.get("tieuDe") or mh.get("noiDung") or mh.get("tuongTac") or mh.get("hocLieu")):
            loi.append({"manHinh": ma, "noiDung": "Màn hình rỗng."})
        for x in mh.get("mucTieuIds", []):
            if x not in ma_mt:
                cb.append({"manHinh": ma, "noiDung": f"Mục tiêu '{x}' không tồn tại."})
        if ma_kh is not None:
            if not mh.get("nguon") and mh.get("nhom") != "kiem_tra":    # câu kiểm tra lấy từ ngân hàng (có mã câu)
                cb.append({"manHinh": ma, "noiDung": "Chưa truy vết về khối giáo án nguồn."})
            for x in mh.get("nguon", []):
                if x not in ma_kh:
                    cb.append({"manHinh": ma, "noiDung": f"Nguồn '{x}' không có trong giáo án đã duyệt."})
        so_tu = len(re.sub(r"\$[^$]*\$", "x", mh.get("noiDung", "")).split())
        if so_tu > SO_TU_TOI_DA:
            cb.append({"manHinh": ma, "noiDung": f"Nhiều chữ ({so_tu} từ > {SO_TU_TOI_DA}) – nên chia màn."})
        if mh.get("noiDung", "").count("$") % 2:
            loi.append({"manHinh": ma, "noiDung": "Công thức thiếu dấu $ đóng."})
        tt = mh.get("tuongTac")
        if tt:
            for e in kiem_tuong_tac(tt):
                loi.append({"manHinh": ma, "noiDung": e})
            for x in tt.get("luaChon", []) if tt.get("loai") == "phan_nhanh" else []:
                if x.get("denManHinh") and x["denManHinh"] not in ma_mh:
                    loi.append({"manHinh": ma, "noiDung": f"Nhánh dẫn tới màn '{x['denManHinh']}' không tồn tại."})
    return loi, cb


# ---------------------------------------------------------------- AI dựng storyboard
HE_THONG = (
    "Bạn là nhà thiết kế bài giảng E-learning cho học sinh THPT Việt Nam. Chuyển giáo án ĐÃ ĐƯỢC "
    "GIÁO VIÊN DUYỆT thành storyboard tương tác. KHÔNG bịa dữ kiện, số liệu, thí nghiệm, đáp án ngoài "
    "giáo án; điều gì phải bổ sung mà thiếu căn cứ thì đặt canXacMinh = true. Mỗi tương tác phải gắn "
    "mục tiêu, có phản hồi giải thích (không chỉ báo đúng/sai). Công thức viết LaTeX trong $...$. "
    "Chỉ trả JSON đúng khuôn."
)

KHUON = """{
 "tieuDe": "...", "mucTieu": [{"id": "mt1", "noiDung": "...", "nguon": ["d6"]}],
 "manHinh": [{
   "id": "mh1", "ten": "...", "loai": "mo_dau|muc_tieu|tinh_huong|khai_niem|cong_thuc|quy_trinh|thi_nghiem|so_sanh|vi_du|cau_hoi|mo_phong|tong_ket|danh_gia",
   "mucTieuIds": ["mt1"], "tieuDe": "...", "noiDung": "văn bản ngắn, gạch đầu dòng bằng '- ', **đậm**, $công thức$",
   "loiDan": "lời dẫn/hướng dẫn đọc", "thoiLuongGiay": 60, "nguon": ["d12", "d13"], "canXacMinh": false,
   "hocLieu": [{"loai": "anh|so_do|video", "moTa": "học liệu cần có", "alt": "mô tả thay thế", "nguon": "", "banQuyen": ""}],
   "tuongTac": null HOẶC một trong:
     {"loai": "mcq_mot"|"mcq_nhieu", "cauHoi": "...", "phuongAn": [{"noiDung": "...", "dung": true, "phanHoi": "vì sao đúng/sai"}], "goiY": "...", "giaiThich": "..."}
     {"loai": "dung_sai", "cauHoi": "...", "menhDe": [{"noiDung": "...", "dung": true, "giaiThich": "..."}]}
     {"loai": "dien_so", "cauHoi": "...", "dapAn": 20, "saiSo": 0.5, "saiSoTuongDoi": false, "donVi": "m", "goiY": "...", "giaiThich": "lời giải từng bước"}
     {"loai": "dien_khuyet", "cauHoi": "...", "doanVan": "Vận tốc theo phương ngang [[1]].", "oTrong": {"1": ["không đổi"]}, "giaiThich": "..."}
     {"loai": "noi_cap", "cauHoi": "...", "cap": [{"trai": "...", "phai": "..."}], "giaiThich": "..."}
     {"loai": "sap_xep", "cauHoi": "...", "buoc": [{"noiDung": "bước 1"}, {"noiDung": "bước 2"}], "giaiThich": "..."}
     {"loai": "phan_loai", "cauHoi": "...", "nhom": [{"ten": "...", "muc": [{"noiDung": "..."}]}], "giaiThich": "..."}
     {"loai": "phan_nhanh", "cauHoi": "tình huống", "luaChon": [{"noiDung": "...", "phanHoi": "...", "denManHinh": ""}]}
     {"loai": "mo_phong", "cauHoi": "nhiệm vụ quan sát", "bien": [{"ten": "Vận tốc đầu", "kyHieu": "v0", "min": 0, "max": 30, "buoc": 1, "macDinh": 10, "donVi": "m/s"}],
      "dauRa": [{"ten": "Tầm xa", "kyHieu": "L", "bieuThuc": "v0*sqrt(2*h/g)", "donVi": "m", "soLe": 2}],
      "doThi": {"x": "v0", "y": "L"}, "gioiHanMoHinh": "Bỏ qua sức cản không khí."}
 }]
}"""


def loi_nhac_storyboard(giao_an, tham_so):
    tt = giao_an.get("thongTin", {})
    dong = []
    for k in giao_an["khoi"]:
        if k["kieu"] == "bang":
            dong.append(f"[{k['id']}|BẢNG] " + " // ".join(" | ".join(h) for h in k["hang"]))
        elif k.get("vb"):
            dong.append(f"[{k['id']}{'|H' + str(k['capDo']) if k.get('capDo') else ''}] {k['vb']}")
    so_mh = int(tham_so.get("soManHinhToiDa") or 18)
    return f"""Giáo án đã duyệt: môn {tt.get('mon')}, lớp {tt.get('lop')}, bài "{tt.get('tenBai')}", thời lượng {tt.get('thoiLuong')}.
Thời lượng bài E-learning mong muốn: khoảng {tham_so.get('thoiLuongPhut') or 20} phút; tối đa {so_mh} màn hình.
Khung tham khảo (KHÔNG phải khuôn cứng): giới thiệu & mục tiêu -> tình huống khởi động -> các đơn vị kiến thức
-> khám phá/thí nghiệm/mô phỏng khi phù hợp -> luyện tập có phản hồi -> vận dụng -> tổng kết, tự đánh giá.
Yêu cầu: ít nhất 1/3 số màn có tương tác; mỗi mục tiêu có ít nhất một tương tác đánh giá; mỗi màn ≤ {SO_TU_TOI_DA} từ;
đáp án lấy từ giáo án hoặc tính đúng từ dữ kiện giáo án; mô phỏng chỉ dùng công thức có trong giáo án;
nguon dùng mã khối [d..] bên dưới. Học liệu: mô tả cụ thể hình cần thấy gì, KHÔNG tự đặt url, nguon, banQuyen. Chọn loai "so_do" cho đồ thị, bảng, thí nghiệm, dụng cụ, quy trình; "anh" chỉ cho cảnh thật ngoài đời;
Câu hỏi: trắc nghiệm 4 phương án dài tương đương, phương án nhiễu là sai lầm thường gặp; phân loại thì mỗi nhóm ít nhất 2 mục; lời giải viết cho học sinh đọc,
dứt khoát, kết quả cuối trùng dapAn; mo_phong thì doThi.x là kyHieu một biến, doThi.y là kyHieu một đầu ra.
Cần tương tác tham số thì dùng tuongTac mo_phong, không yêu cầu tệp GeoGebra hay phần mềm ngoài.

GIÁO ÁN:
{chr(10).join(dong)}

Trả JSON theo khuôn:
{KHUON}"""


def loi_nhac_sua(sb, loi):
    return ("Storyboard sau còn lỗi. Sửa ĐÚNG các lỗi, giữ nguyên phần khác, trả lại toàn bộ JSON cùng khuôn.\n"
            "LỖI:\n" + "\n".join(f"- [{x['manHinh']}] {x['noiDung']}" for x in loi) +
            "\n\nSTORYBOARD:\n" + json.dumps(sb, ensure_ascii=False))


KHOA_BIET = ("loai", "cauHoi", "phuongAn", "noiDung", "dung", "phanHoi", "goiY", "giaiThich", "menhDe", "dapAn", "saiSo", "saiSoTuongDoi", "donVi", "doanVan", "oTrong", "cap", "trai", "phai",
             "buoc", "nhom", "ten", "muc", "luaChon", "denManHinh", "bien", "kyHieu", "min", "max", "macDinh", "dauRa", "bieuThuc", "soLe", "doThi", "gioiHanMoHinh", "thamSo", "hangSo", "nen", "vat",
             "doDac", "nhiemVu", "duDoan", "ketLuan", "tKetThuc", "vecto", "mau", "vet", "kieu", "tiLe", "nhan")


def sua_khoa(o):
    """[29/12/2026] AI gõ sai tên trường (vd "giaiThisch") làm mất lời giải mà không ai biết: đổi về tên đúng khi chỉ sai chút ít và tên đúng chưa có."""
    import difflib
    if isinstance(o, list):
        return [sua_khoa(x) for x in o]
    if not isinstance(o, dict):
        return o
    ra = {}
    for k, v in o.items():
        if isinstance(k, str) and len(k) > 5 and k not in KHOA_BIET:
            gan = difflib.get_close_matches(k, KHOA_BIET, 1, 0.88)
            if gan and gan[0] not in o:
                k = gan[0]
        ra[k] = sua_khoa(v)
    return ra


RE_LOI_THUA = re.compile(r"giáo\s*án|làm tròn hoặc|giá trị chuẩn|theo khuôn|\bJSON\b|\bAI\b", re.I)


def _cac_so(s):
    s = re.sub(r"\\frac\{([^{}]*)\}\{([^{}]*)\}", r"\1/\2", str(s or ""))
    return [float(x.replace(",", ".")) for x in re.findall(r"(?<![\w.,])\d+(?:[.,]\d+)?", s)]


def soat_noi_dung(sb):
    """[29/12/2026] Lỗi nội dung hay lọt trên bài thật. Trả [{ma, mucDo, tieuChi, manHinh, noiDung, cachSua}] – không chặn, chỉ cảnh báo."""
    import difflib
    ra, tn, dai, luyen, kt = [], 0, 0, [], []

    def them(ma, muc, tc, m, nd, sua=""):
        ra.append({"ma": ma, "mucDo": muc, "tieuChi": tc, "manHinh": m["id"] if m else "", "noiDung": nd, "cachSua": sua})
    for m in sb.get("manHinh", []):
        tt = m.get("tuongTac") or {}
        l = tt.get("loai")
        if not l:
            continue
        gt = str(tt.get("giaiThich") or "")
        if RE_LOI_THUA.search(gt):
            them("LOI_THUA", "canh_bao", "chinh_xac", m, "Lời giải có câu ghi chú nội bộ, học sinh không nên thấy: '" + gt[-90:] + "'.", "Viết lại lời giải gọn, dứt khoát.")
        if l == "dien_so" and _cac_so(gt):
            try:
                d = float(tt.get("dapAn"))
            except (TypeError, ValueError):
                d = None
            if d is not None and not any(abs(abs(d) - x) <= max(1e-9, abs(d) * 0.003) for x in _cac_so(gt)):
                them("DAP_AN_KHAC_LOI_GIAI", "canh_bao", "chinh_xac", m, f"Đáp án {str(tt.get('dapAn')).replace('.', ',')} không xuất hiện trong lời giải.", "Tính lại, ghi đáp án đúng bằng kết quả trong lời giải và đặt sai số cho phép.")
        if l == "mo_phong" and tt.get("doThi"):
            dt = tt["doThi"] if isinstance(tt["doThi"], dict) else {}
            if dt.get("x") not in [b.get("kyHieu") for b in tt.get("bien") or []] or dt.get("y") not in [b.get("kyHieu") for b in tt.get("dauRa") or []]:
                them("DO_THI_MO_PHONG", "canh_bao", "tuong_tac", m, f"Đồ thị mô phỏng trỏ tới đại lượng chưa khai báo ({dt.get('y')} theo {dt.get('x')}) nên sẽ không vẽ đúng.", "doThi.x phải là một biến điều khiển, doThi.y phải là một đại lượng đầu ra.")
        if l == "phan_loai" and tt.get("nhom") and all(len(n.get("muc") or []) <= 1 for n in tt["nhom"]):
            them("PHAN_LOAI_MONG", "goi_y", "danh_gia", m, "Mỗi nhóm chỉ có một mục, học sinh dễ đoán.", "Thêm để mỗi nhóm có ít nhất 2 mục.")
        if l in ("mcq_mot", "mcq_nhieu"):
            pa = tt.get("phuongAn") or []
            if l == "mcq_mot" and len(pa) < 4:
                them("IT_PHUONG_AN", "goi_y", "danh_gia", m, f"Câu trắc nghiệm chỉ có {len(pa)} phương án.", "Thêm phương án nhiễu dựa trên sai lầm thường gặp.")
            if l == "mcq_mot" and len(pa) >= 3:
                dg, sai = [len(str(p.get("noiDung"))) for p in pa if p.get("dung")], [len(str(p.get("noiDung"))) for p in pa if not p.get("dung")]
                if dg and sai:
                    tn += 1
                    dai += dg[0] > 1.25 * max(sai)
        (kt if m.get("nhom") == "kiem_tra" else luyen).append((m, tt, str(m.get("noiDung") or "") + " " + str(tt.get("cauHoi") or "")))
    if tn >= 4 and dai / tn >= 0.6:
        them("DAP_AN_DAI_NHAT", "goi_y", "danh_gia", None, f"{dai}/{tn} câu trắc nghiệm có phương án đúng dài hơn hẳn, học sinh đoán được.", "Viết các phương án dài tương đương.")
    for m, tt, vb in kt:
        for m2, t2, v2 in luyen:
            if tt.get("loai") != t2.get("loai"):
                continue
            so = {x for x in _cac_so(vb) if x not in (9.8, 9.81, 10.0)}
            if (tt["loai"] == "dien_so" and str(tt.get("dapAn")) == str(t2.get("dapAn")) and so and so <= set(_cac_so(v2))) or \
                    difflib.SequenceMatcher(None, str(tt.get("cauHoi")).lower(), str(t2.get("cauHoi")).lower()).ratio() > 0.85:
                them("TRUNG_CAU_LUYEN", "canh_bao", "danh_gia", m, f"Câu kiểm tra trùng bài đã luyện ở màn {m2['id']}, không đo được mức hiểu.", "Đổi số liệu hoặc thay câu khác trong ngân hàng.")
                break
    return ra


def don_hoc_lieu_ai(sb):
    """[29/12/2026] Dọn học liệu AI đề xuất (chưa có tệp): bỏ loại xưởng không làm được (tệp GeoGebra, âm thanh rời) vì chỉ gây lỗi chặn khi kiểm định;
    xoá nguồn / bản quyền AI tự ghi (mã khối d25, "SGK…") để khi hình có thật mới ghi nguồn thật. Trả danh sách đã bỏ."""
    bo = []
    for m in sb.get("manHinh", []):
        giu = []
        for h in m.get("hocLieu", []):
            if not h.get("url") and h.get("loai") in ("tep", "am_thanh"):
                bo.append((m["id"], h.get("moTa", "")))
                m["ghiChu"] = (m.get("ghiChu", "") + " Gợi ý học liệu (thầy/cô tự thêm nếu có): " + h.get("moTa", "")).strip()
                continue
            if not h.get("url"):
                h["nguon"] = h["banQuyen"] = ""
            giu.append(h)
        m["hocLieu"] = giu
    return bo


def tao_storyboard(giao_an, tham_so, phien=None):
    if not giao_an or not giao_an.get("duyet"):
        raise ValueError("Giáo án chưa có thông tin duyệt – không được tạo storyboard (cổng chất lượng 1).")
    if phien:
        phien.buoc("AI dựng storyboard", 15)
    tho, model = goi_ai_json(loi_nhac_storyboard(giao_an, tham_so), HE_THONG, nhiet_do=0.4, phien=phien)
    sb = chuan_hoa(an_toan("sua_khoa", lambda: sua_khoa(tho), tho))
    loi, cb = kiem_storyboard(sb, giao_an)
    them, vong = an_toan("soat_noi_dung", lambda: soat_noi_dung(sb), []), 0
    while (loi or (vong == 0 and any(x["mucDo"] == "canh_bao" for x in them))) and vong < SO_VONG_SUA:      # lỗi nội dung: tự sửa một vòng
        vong += 1
        if phien:
            phien.buoc(f"Tự sửa storyboard vòng {vong}", 50 + 15 * vong, f"{len(loi)} lỗi")
        tho, model = goi_ai_json(loi_nhac_sua(sb, loi + [{"manHinh": x["manHinh"], "noiDung": x["noiDung"] + " " + x["cachSua"]} for x in them]), HE_THONG, nhiet_do=0.2, phien=phien)
        sb = chuan_hoa(an_toan("sua_khoa", lambda: sua_khoa(tho), tho))
        loi, cb = kiem_storyboard(sb, giao_an)
        them = an_toan("soat_noi_dung", lambda: soat_noi_dung(sb), [])
    if phien and them:
        phien.nhat_ky("soát nội dung", f"còn {len(them)} gợi ý, sẽ nhắc lại khi kiểm định")
    for ma, mo in an_toan("don_hoc_lieu", lambda: don_hoc_lieu_ai(sb), []):
        if phien:
            phien.canh_bao(f"[{ma}] Bỏ học liệu xưởng không tạo được: {mo[:80]} (đã ghi vào ghi chú màn).")
    tt = giao_an.get("thongTin", {})
    sb.update({"maDuAn": giao_an.get("maDuAn"), "mon": tt.get("mon"), "lop": tt.get("lop"),
               "tenBai": tt.get("tenBai"), "nguonGiaoAn": giao_an.get("phienBanGiaoAn"), "model": model,
               "tieuDe": sb.get("tieuDe") or tt.get("tenBai") or "Bài giảng E-learning",
               "loiConLai": loi, "canhBao": cb})
    return sb
