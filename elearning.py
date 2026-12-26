"""elearning.py – ĐIỂM VÀO các việc E-learning của xưởng (chạy: python trung_tam.py elearning.py)

Luồng:
  1. Đọc gói (GOI_ID) và kết quả (KQ_ID) theo giao thức v2; kiem_goi_el() báo mọi lỗi cùng lúc.
  2. Idempotency: kết quả cũ XONG cùng khoaLap -> không làm lại (ngắt rồi chạy lại không tạo
     bản phát hành trùng).
  3. Rẽ nhánh theo loai: el_phan_tich | el_nang_cap | el_ap_dung | el_storyboard | el_hoc_lieu | el_kiem_dinh | el_xuat_ban.
  4. Hết hạn mức -> HOAN (kèm tienDo để lượt sau làm tiếp). Lỗi khác -> LOI và đánh dấu "(LỖI) "
     lên các tệp đích để giáo viên thấy.

Biến môi trường: GOOGLE_CREDENTIALS, GOI_ID, KQ_ID, GEMINI_API_KEY(_<số>, _TRA_PHI), OPENROUTER* (dự phòng của doc_de),
  GROQ_API_KEY(_<số>), META_WEBAPP_URL/META_XUONG_TOKEN (quota_xuong đẩy số liệu sang Meta), THOI_GIAN_TOI_DA_PHUT (trung_tam đặt),
  CFG_EL_MODELS (tuỳ chọn), CFG_EL_BAT (công tắc từ tab CauHinhDong, mặc định bật), EL_CUC_BO (thư mục cục bộ cho kiểm thử).
Việc "elearning" khai báo trong quota_phut.CAU_HINH_VIEC + trung_tam_dieu_phoi.json (yeu_cau, mức 3, trần 40 phút):
hết ngân sách phút thì trung_tam ghi ket_qua = LOI, Apps Script báo "Thất bại/cần xử lí" để giáo viên bấm Thử lại.
Cuối lượt: quota_xuong.ghi_sheet(kho) + ghi nhịp dòng "Xưởng E-learning (Python)" ở tab Agent (như doc_de.ghi_nhip).
[18/12/2026] Tạo mới. [18/12/2026] Đối chiếu repo thật: model từ tab CauHinh, HOAN 60 phút / lỗi tạm 10 phút × 3 lần
  (như phan_tich_de.py), ghi Quota_SuDung và nhịp Agent.
[18/12/2026] Thêm el_hoc_lieu: máy tạo sơ đồ / ảnh minh hoạ còn thiếu (el_hoc_lieu.py).
[18/12/2026] Thêm el_giong_doc: lời giảng đọc tự động cho từng màn (el_giong_doc.py).
[18/12/2026] Thêm el_video: video mô phỏng có điểm dừng câu hỏi (el_video.py).
"""
import copy
import os
import time
import sys
import traceback

from el_chung import (TZ, DaHuy, DongHo, HetHanMuc, KhoaHong, KhoTep, PhienEL, kiem_goi_el, la_loi_tam, MIME_DOCX, MIME_ZIP)

TEN_AGENT = "Xưởng E-learning (Python)"
LAN_THU_LAI_TOI_DA, PHUT_CHO_LOI_TAM = 3, 10          # cùng phan_tich_de.py
VIEC_CAN_AI = ("el_nang_cap", "el_storyboard", "el_hoc_lieu", "el_giong_doc", "el_video", "el_cau_hoi", "el_lab")


def _json(kho, goi, khoa):
    """Đọc tệp JSON đầu vào bắt buộc; rỗng thì báo rõ bước nào chưa chạy."""
    obj = kho.doc_json(goi["vao"][khoa])
    if not obj:
        raise ValueError(f"Tệp đầu vào '{khoa}' rỗng – bước tạo ra nó chưa chạy xong.")
    return obj


def viec_phan_tich(goi, kho, phien, dong_ho):
    import el_doc_docx
    phien.buoc("Tải giáo án gốc", 5)
    b = kho.doc(goi["vao"]["docxGoc"])
    md5 = goi["vao"].get("md5Goc")
    if len(b) > 20 * 1024 * 1024:
        raise ValueError("Tệp vượt 20 MB.")
    phien.buoc("Phân tích cấu trúc", 30)
    pt = el_doc_docx.phan_tich_docx(b, goi["maDuAn"], goi.get("cauHinh", {}).get("tenTep", ""))
    if md5 and md5 != pt["md5Goc"]:
        phien.canh_bao(f"MD5 xưởng tính ({pt['md5Goc']}) khác Apps Script ({md5}) – dùng giá trị của xưởng.")
    for c in pt["canhBao"][:10]:
        phien.nhat_ky("cảnh báo phân tích", c["noiDung"])
    kho.ghi_json(goi["dich"]["phanTich"], pt)
    tk = pt["thongKe"]
    return (f"{tk['soDoan']} đoạn, {tk['soBang']} bảng, {tk['soHinh']} hình, {tk['soCongThuc']} công thức; "
            f"{len(pt['canhBao'])} cảnh báo."), {"phanTich": goi["dich"]["phanTich"]}


def viec_nang_cap(goi, kho, phien, dong_ho):
    import el_nang_cap
    pt = _json(kho, goi, "phanTich")
    che_do = (goi.get("thamSo") or {}).get("cheDo", "co_kiem_soat")
    try:
        dx = el_nang_cap.nang_cap(pt, che_do, phien, dong_ho, phien.kq.get("tienDo"))
    except HetHanMuc:
        raise
    dx["tenTep"] = pt.get("tenTep", "")
    kho.ghi_json(goi["dich"]["deXuat"], dx)
    phien.kq["tienDo"] = {}
    phien.kq["model"] = dx.get("model", "")
    tk = dx["thongKe"]
    return (f"{tk['tong']} đề xuất ({', '.join(f'{k}: {v}' for k, v in tk['theoLoai'].items())}); "
            f"{tk['canXacMinh']} cần xác minh."), {"deXuat": goi["dich"]["deXuat"]}


def viec_ap_dung(goi, kho, phien, dong_ho):
    import el_ap_dung
    pt = _json(kho, goi, "phanTich")
    dx = _json(kho, goi, "deXuat")
    b = kho.doc(goi["vao"]["docxGoc"])
    loi = el_ap_dung.kiem_md5(b, pt)
    if loi:
        raise ValueError(loi)
    cho = [t["id"] for t in dx.get("thayDoi", []) if t.get("trangThai") == "cho"]
    if cho:
        phien.canh_bao(f"{len(cho)} thay đổi chưa duyệt sẽ KHÔNG được áp dụng: {', '.join(cho[:15])}")
    ts = goi.get("thamSo") or {}
    phien.buoc("Dựng DOCX nâng cấp", 30)
    sach, bo_qua = el_ap_dung.dung_docx(b, dx, danh_dau=False, phu_luc=ts.get("phuLuc", True))
    for x in bo_qua:
        phien.canh_bao(x)
    kho.ghi(goi["dich"]["docxNangCap"], sach, MIME_DOCX)
    tep = {"docxNangCap": goi["dich"]["docxNangCap"]}
    if goi["dich"].get("docxDanhDau"):
        phien.buoc("Dựng bản đánh dấu thay đổi", 55)
        dd, _ = el_ap_dung.dung_docx(b, dx, danh_dau=True, phu_luc=False)
        kho.ghi(goi["dich"]["docxDanhDau"], dd, MIME_DOCX)
        tep["docxDanhDau"] = goi["dich"]["docxDanhDau"]
    phien.buoc("Dữ liệu giáo án đã duyệt", 80)
    ga = el_ap_dung.giao_an_da_duyet(pt, dx, ts.get("nguoiDuyet"), ts.get("phienBanGiaoAn", "v1"))
    kho.ghi_json(goi["dich"]["giaoAnDuyet"], ga)
    tep["giaoAnDuyet"] = goi["dich"]["giaoAnDuyet"]
    n = len(ga["thayDoiDaAp"])
    return f"Đã áp dụng {n} thay đổi; {len(ga['conCanXacMinh'])} thay đổi còn cờ cần xác minh.", tep


def viec_storyboard(goi, kho, phien, dong_ho):
    import el_storyboard
    ga = _json(kho, goi, "giaoAnDuyet")
    sb = el_storyboard.tao_storyboard(ga, goi.get("thamSo") or {}, phien)
    sb["phienBan"] = 1
    kho.ghi_json(goi["dich"]["storyboard"], sb)
    phien.kq["model"] = sb.get("model", "")
    for x in sb.get("loiConLai", [])[:10]:
        phien.canh_bao(f"[{x['manHinh']}] {x['noiDung']}")
    co_tt = sum(1 for m in sb["manHinh"] if m.get("tuongTac"))
    return (f"{len(sb['manHinh'])} màn hình, {co_tt} tương tác, {len(sb['mucTieu'])} mục tiêu; "
            f"{len(sb.get('loiConLai', []))} lỗi còn lại cần sửa trong Studio."), {"storyboard": goi["dich"]["storyboard"]}


def viec_kiem_dinh(goi, kho, phien, dong_ho):
    import el_ai
    import el_kiem_dinh
    import el_storyboard
    from el_xuat_ban import bam_storyboard
    goc = _json(kho, goi, "storyboard")
    sb = el_storyboard.chuan_hoa(copy.deepcopy(goc))
    ga = kho.doc_json(goi["vao"]["giaoAnDuyet"]) if goi["vao"].get("giaoAnDuyet") else None
    ts = goi.get("thamSo") or {}
    phien.buoc("Kiểm tra tự động + đối chiếu độc lập", 20)
    kd = el_kiem_dinh.kiem_dinh(sb, ga, el_ai.giai_doc_lap_groq, ts.get("nguongDiem", 85), phien, bool(ts.get("hoanToan")))
    kd["hoanToan"] = bool(ts.get("hoanToan"))
    dc = kd.get("doiChieuDocLap") or {}
    if dc.get("model"):
        phien.kq["model"] = dc["model"]
    kd["maBam"] = bam_storyboard(goc)
    kd["phienBanStoryboard"] = goc.get("phienBan")
    kho.ghi_json(goi["dich"]["kiemDinh"], kd)
    return (f"Điểm {kd['diem']['tong']}/100, {kd['soChan']} lỗi chặn – "
            f"{'ĐẠT' if kd['datKiemDinh'] else 'CHƯA ĐẠT'}."), {"kiemDinh": goi["dich"]["kiemDinh"]}


def viec_xuat_ban(goi, kho, phien, dong_ho):
    import el_xuat_ban
    sb = _json(kho, goi, "storyboard")
    kd = _json(kho, goi, "kiemDinh")
    ts = goi.get("thamSo") or {}
    phien.buoc("Kiểm cổng xuất bản + thu học liệu", 20)
    goi_zip, tt, loi = el_xuat_ban.xuat_ban(sb, kd, ts, kho.doc)
    if loi:
        raise ValueError("Không xuất bản: " + " | ".join(loi[:12]))
    tep = {}
    for d, z in goi_zip.items():
        khoa = "html5Zip" if d == "html5" else "scormZip"
        phien.buoc(f"Ghi gói {d}", 70)
        kho.ghi(goi["dich"][khoa], z, MIME_ZIP)
        tep[khoa] = goi["dich"][khoa]
    phien.kq["phatHanh"] = tt
    return (f"Bản phát hành {tt['maPhatHanh']}: {', '.join(f'{d} {n // 1024} KB' for d, n in tt['kichThuoc'].items())}."), tep


def viec_hoc_lieu(goi, kho, phien, dong_ho):
    """[18/12/2026] Máy vẽ sơ đồ / tìm–tạo ảnh cho học liệu còn thiếu tệp; ghi vào tệp PNG Apps Script dựng sẵn."""
    import el_hoc_lieu
    ts = goi.get("thamSo") or {}
    ds = [dict(m, tenBai=ts.get("tenBai", "")) for m in ts.get("ds") or []]
    kq = el_hoc_lieu.tao_hoc_lieu(ds, phien, dong_ho)
    tep = {}
    for r in kq:
        du_lieu = r.pop("du_lieu", None)
        if r["ok"] and du_lieu:
            kho.ghi(goi["dich"][r["khoa"]], du_lieu, "image/png")
            tep[r["khoa"]] = goi["dich"][r["khoa"]]
    phien.kq["hocLieu"] = kq
    n = sum(1 for r in kq if r["ok"])
    cach = {}
    for r in kq:
        if r["ok"]:
            cach[r["cach"]] = cach.get(r["cach"], 0) + 1
    ten = {"ve_code": "vẽ bằng code", "web": "ảnh giấy phép tự do", "ai_anh": "ảnh AI tạo"}
    return (f"Tạo được {n}/{len(kq)} học liệu" + (" (" + ", ".join(f"{v} {ten.get(k, k)}" for k, v in cach.items()) + ")" if cach else "")
            + (f"; {len(kq) - n} học liệu để thầy/cô tự đưa vào." if n < len(kq) else ".")), tep


def viec_giong_doc(goi, kho, phien, dong_ho):
    """[18/12/2026] Lời giảng: AI viết kịch bản nói cho màn chưa có, edge-tts đọc thành MP3 (tệp Apps Script dựng sẵn)."""
    import el_giong_doc
    ts = goi.get("thamSo") or {}
    kq = el_giong_doc.tao_giong_doc(ts.get("ds") or [], ts, phien, dong_ho)
    tep = {}
    for r in kq:
        du_lieu = r.pop("du_lieu", None)
        if r["ok"] and du_lieu:
            kho.ghi(goi["dich"][r["khoa"]], du_lieu, "audio/mpeg")
            tep[r["khoa"]] = goi["dich"][r["khoa"]]
    phien.kq["giongDoc"] = kq
    n = sum(1 for r in kq if r["ok"])
    giay = sum(r.get("thoiLuong") or 0 for r in kq if r["ok"])
    return (f"Đọc lời giảng {n}/{len(kq)} màn (~{giay // 60} phút {giay % 60} giây, giọng {ts.get('giong', 'Nữ')})"
            + (f"; {len(kq) - n} màn lỗi – bấm đọc lại." if n < len(kq) else ".")), tep


def viec_video(goi, kho, phien, dong_ho):
    """[18/12/2026] Video mô phỏng: lấp video còn thiếu + AI chọn màn nên có video; dựng MP4 bằng code, có điểm dừng hỏi."""
    import el_video
    ts = goi.get("thamSo") or {}
    kq = el_video.tao_video(ts.get("ds") or [], ts, phien, dong_ho)
    tep = {}
    for r in kq:
        du_lieu = r.pop("du_lieu", None)
        if r["ok"] and du_lieu:
            kho.ghi(goi["dich"][r["khoa"]], du_lieu, "video/mp4")
            tep[r["khoa"]] = goi["dich"][r["khoa"]]
    phien.kq["video"] = kq
    n = sum(1 for r in kq if r["ok"])
    dd = sum(len(r.get("diemDung") or []) for r in kq if r["ok"])
    if not kq:
        return "AI thấy bài không cần thêm video mô phỏng.", tep
    return f"Dựng {n}/{len(kq)} video mô phỏng, {dd} điểm dừng câu hỏi" + (f"; {len(kq) - n} video lỗi." if n < len(kq) else "."), tep


def viec_cau_hoi(goi, kho, phien, dong_ho):
    """[18/12/2026] v2.0 Assessment: AI soạn câu hỏi theo ma trận + giải độc lập -> tệp cauHoi (Apps Script nạp vào ngân hàng)."""
    import el_cau_hoi
    nguon = _json(kho, goi, "nguon")
    kq = el_cau_hoi.tao_cau_hoi(nguon, goi.get("thamSo") or {}, phien)
    if not kq["cauHoi"]:
        raise ValueError("Không soạn được câu hợp lệ nào: " + "; ".join(phien.kq.get("canhBao", [])[:3]))
    kho.ghi_json(goi["dich"]["cauHoi"], kq)
    tk = kq["thongKe"]
    return (f"{tk['hopLe']}/{tk['yeuCau']} câu hợp lệ ({tk['loai']} câu bị loại); giải độc lập khớp {tk['khop']}, lệch {tk['lech']}."), \
        {"cauHoi": goi["dich"]["cauHoi"]}


def viec_lab(goi, kho, phien, dong_ho):
    """[18/12/2026] v2.0 Virtual Lab: AI thiết kế (hoặc mẫu) phòng thí nghiệm ảo, kiểm nghiêm mọi công thức."""
    import el_lab
    ts = goi.get("thamSo") or {}
    kq = el_lab.tao_lab(ts.get("dsMan") or [], ts, phien)
    kho.ghi_json(goi["dich"]["lab"], kq)
    if not kq["ok"]:
        return "Không tạo phòng thí nghiệm: " + kq.get("loi", ""), {"lab": goi["dich"]["lab"]}
    tt = kq["man"]["tuongTac"]
    return (f"Phòng thí nghiệm ảo sau màn {kq['sauMan'] or '(cuối)'}: {len(tt.get('thamSo', []))} tham số, "
            f"{len(tt.get('doDac', []))} đại lượng đo."), {"lab": goi["dich"]["lab"]}


VIEC = {"el_phan_tich": viec_phan_tich, "el_hoc_lieu": viec_hoc_lieu, "el_giong_doc": viec_giong_doc, "el_video": viec_video, "el_cau_hoi": viec_cau_hoi, "el_lab": viec_lab, "el_nang_cap": viec_nang_cap, "el_ap_dung": viec_ap_dung,
        "el_storyboard": viec_storyboard, "el_kiem_dinh": viec_kiem_dinh, "el_xuat_ban": viec_xuat_ban}


def _mo_kho_chung(kho_tep):
    """Mở Kho chung (gspread) để đọc model, ghi hạn mức, ghi nhịp. Chế độ cục bộ / lỗi -> None (việc chính vẫn chạy)."""
    if kho_tep.cuc_bo or not os.environ.get("GOOGLE_CREDENTIALS"):
        return None
    try:
        import json
        import gspread
        from google.oauth2 import service_account
        cred = service_account.Credentials.from_service_account_info(
            json.loads(os.environ["GOOGLE_CREDENTIALS"]), scopes=["https://www.googleapis.com/auth/spreadsheets"])
        import doc_de as X
        return gspread.authorize(cred).open_by_key(os.environ.get("SHEET_ID") or X.ID_KHO_CHUNG)
    except Exception as e:  # noqa: BLE001 – Kho chung là phần phụ của việc E-learning
        print(f"[cảnh báo] không mở được Kho chung ({type(e).__name__}: {str(e)[:100]}).", flush=True)
        return None


def ghi_nhip(kho, ok, ghi_chu):
    """Như doc_de.ghi_nhip nhưng cho dòng TEN_AGENT của E-learning. Lỗi thì bỏ qua."""
    if kho is None:
        return
    try:
        from datetime import datetime
        tab = kho.worksheet("Agent")
        ten = tab.col_values(1)
        luc = datetime.now(TZ).strftime("%d/%m/%Y %H:%M")
        if TEN_AGENT in ten:
            dong = ten.index(TEN_AGENT) + 1
        else:
            dong = len(ten) + 1
            tab.update(range_name="A%d:D%d" % (dong, dong), values=[[TEN_AGENT, "Miễn phí", "", ""]], value_input_option="USER_ENTERED")
        tab.update(range_name="D%d" % dong, values=[[""]], value_input_option="RAW")     # [26/12] chỉ chạy khi thầy giao việc nên không có chu kì; để 26 giờ thì bị báo đỏ oan
        tab.update(range_name=("E%d" if ok else "F%d") % dong, values=[[luc]], value_input_option="USER_ENTERED")
        tab.update(range_name="G%d" % dong, values=[[str(ghi_chu)[:300]]], value_input_option="RAW")
    except Exception as e:  # noqa: BLE001
        print(f"[cảnh báo] không ghi được nhịp chạy: {e}", flush=True)


def _su_dung(bat_dau):
    """[18/12/2026] Lượng dùng của lượt: số lượt gọi AI, token, ảnh AI, kí tự đọc, giây video, thời gian chạy."""
    try:
        import el_ai
        d = {k: v for k, v in el_ai.DO_LUONG.items() if k != "model"}
        d["model"] = dict(el_ai.DO_LUONG.get("model") or {})
    except ImportError:
        d = {}
    d["giayChay"] = round(time.time() - bat_dau)
    return d


def chay(goi_id, kq_id, kho=None):
    kho = kho or KhoTep()
    goi = kho.doc_json(goi_id) or {}
    phien = PhienEL(kho, kq_id, goi)
    loi = kiem_goi_el(goi)
    if loi:
        phien.loi("Gói không hợp lệ: " + " | ".join(loi))
        return 2
    if os.environ.get("CFG_EL_BAT", "1").strip().lower() in ("0", "false", "tat", "tắt", "off"):
        phien.loi("Agent E-learning đang TẮT (khoá EL_BAT ở tab CauHinhDong).")
        return 0
    if phien.ket_qua_cu.get("trangThai") == "HUY":
        print("[bỏ qua] Việc đã bị huỷ trước khi xưởng nhận.", flush=True)
        return 0
    if phien.da_xong_cung_khoa():
        print("[bỏ qua] Việc này đã XONG với cùng khoaLap – không làm lại.", flush=True)
        return 0
    phien.buoc(f"Bắt đầu {goi['loai']}", 1, f"dự án {goi['maDuAn']}, lượt {phien.kq['luot']}")
    kho_chung = _mo_kho_chung(kho)
    ma_thoat, ok, ghi_chu = 1, False, ""
    try:
        if goi["loai"] in VIEC_CAN_AI:
            import el_ai
            el_ai.dat_ds_model(el_ai.ds_model(kho_chung))
        bat_dau = time.time()
        tom_tat, tep = VIEC[goi["loai"]](goi, kho, phien, DongHo())
        phien.kiem_huy()
        phien.kq["suDung"] = _su_dung(bat_dau)
        phien.xong(tom_tat, tep)
        ma_thoat, ok, ghi_chu = 0, True, f"{goi['loai']} {goi['maDuAn']}: {tom_tat}"
    except DaHuy:
        print("[huỷ] Giáo viên đã huỷ việc – dừng, không ghi kết quả.", flush=True)
        ma_thoat, ok, ghi_chu = 0, True, f"{goi['loai']} đã huỷ"
    except HetHanMuc as e:
        phien.hoan(str(e), getattr(e, "hoan_den", None), getattr(e, "phut_cho", 60))
        ma_thoat, ok, ghi_chu = 0, True, f"{goi['loai']} hoãn: {str(e)[:120]}"
    except KhoaHong as e:
        phien.loi(f"Khoá API hỏng: {e}")
        ghi_chu = f"{goi['loai']} lỗi khoá"
    except Exception as e:  # noqa: BLE001 – báo lỗi cuối cùng cho Apps Script, không để kẹt
        td = phien.kq.get("tienDo") if isinstance(phien.kq.get("tienDo"), dict) else {}
        if la_loi_tam(e) and td.get("loi_tam", 0) < LAN_THU_LAI_TOI_DA:
            td["loi_tam"] = td.get("loi_tam", 0) + 1
            phien.kq["tienDo"] = td
            phien.hoan(f"Gemini quá tải tạm thời ({str(e)[:120]}) – thử lại lần {td['loi_tam']}/{LAN_THU_LAI_TOI_DA}",
                       phut_cho=PHUT_CHO_LOI_TAM)
            ma_thoat, ok, ghi_chu = 0, True, f"{goi['loai']} hoãn (lỗi tạm)"
        else:
            traceback.print_exc()
            phien.loi(f"{type(e).__name__}: {e}")
            for ma in (goi.get("dich") or {}).values():
                if ma:
                    kho.danh_dau_loi(ma, f"{goi['loai']} lỗi: {e}")
            ghi_chu = f"{goi['loai']} lỗi: {str(e)[:150]}"
    finally:
        if kho_chung is not None:
            try:
                import quota_xuong as Q
                Q.ghi_sheet(kho_chung)
            except Exception as e:  # noqa: BLE001 – ghi hạn mức không làm hỏng việc chính
                print(f"[cảnh báo] không ghi hạn mức: {e}", flush=True)
        ghi_nhip(kho_chung, ok, ghi_chu)
    return ma_thoat


def main():
    goi_id, kq_id = os.environ.get("GOI_ID", ""), os.environ.get("KQ_ID", "")
    if not goi_id or not kq_id:
        print("Thiếu GOI_ID/KQ_ID.", flush=True)
        sys.exit(2)
    sys.exit(chay(goi_id, kq_id))


if __name__ == "__main__":
    main()
