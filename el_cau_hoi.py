"""el_cau_hoi.py – AI ASSESSMENT: TẠO CÂU HỎI CHO NGÂN HÀNG (việc el_cau_hoi, xưởng GitHub Actions) – Quy hoạch module 06

  1. Gemini soạn câu hỏi từ GIÁO ÁN ĐÃ DUYỆT (hoặc storyboard) theo MA TRẬN số câu × mức độ (NB/TH/VD/VDC) × dạng
     (mcq_mot, dung_sai, dien_so, mcq_nhieu); mỗi câu gắn mục tiêu, có giải thích và phản hồi từng phương án.
  2. Chuẩn hoá bằng đúng bộ chuẩn của storyboard (_chuan_tuong_tac) + kiểm cấu hình (kiem_tuong_tac) + tự chấm:
     đáp án đúng phải đạt tối đa, đáp án sai mẫu không được chấm đúng.
  3. HAI BẰNG CHỨNG ĐỘC LẬP: model khác hãng (Groq) giải không thấy đáp án; khớp -> doiChieu "khop", lệch -> "lech"
     (vẫn đưa vào ngân hàng nhưng ở trạng thái chờ giáo viên xem, không tự dùng cho đề).
Câu lỗi cấu hình bị loại ngay. Hết hạn mức khi chưa soạn được câu nào -> HOAN.
[18/12/2026] Tạo mới (v2.0).
"""
import json

from el_chung import HetHanMuc, an_toan

MUC_DO = {"NB": "Nhận biết", "TH": "Thông hiểu", "VD": "Vận dụng", "VDC": "Vận dụng cao"}
DANG = ("mcq_mot", "dung_sai", "dien_so", "mcq_nhieu")
TOI_DA_CAU = 40


def _tom_tat_bai(nguon):
    """Giáo án đã duyệt (khoi) hoặc storyboard (manHinh) -> văn bản ngắn + mục tiêu."""
    if nguon.get("khoi"):
        vb = "\n".join(str(k.get("vb") or "") for k in nguon["khoi"])[:9000]
        mt = nguon.get("mucTieu") or []
    else:
        vb = "\n".join(f"[{m.get('id')}] {m.get('tieuDe', '')}: {m.get('noiDung', '')}" for m in nguon.get("manHinh", []))[:9000]
        mt = nguon.get("mucTieu") or []
    return vb, [{"id": x.get("id"), "noiDung": x.get("noiDung")} for x in mt if isinstance(x, dict)]


def ai_soan(vb, muc_tieu, ma_tran, dang, ten_bai):
    import el_ai
    yc = ", ".join(f"{n} câu {MUC_DO[k]} ({k})" for k, n in ma_tran.items() if n)
    loi_nhac = ("Bạn là giáo viên Vật lí THPT soạn câu hỏi kiểm tra cho bài \"" + str(ten_bai) + "\" theo chương trình GDPT 2018.\n"
                "SỐ CÂU: " + yc + ". Dạng được dùng: " + ", ".join(dang) + ".\n"
                "QUY TẮC: chỉ dùng kiến thức trong bài; số liệu thực tế, tính được; mỗi câu đúng MỘT mức độ; mức VD/VDC có tính toán; "
                "phương án nhiễu hợp lí (sai lầm thường gặp), dài tương đương phương án đúng; KHÔNG dùng lại nguyên số liệu của ví dụ, bài tập đã có trong bài; có giải thích ngắn; công thức viết LaTeX trong $…$.\n"
                "ĐỊNH DẠNG từng câu (JSON): {\"mucDo\": \"NB|TH|VD|VDC\", \"mucTieuId\": \"id mục tiêu\", \"loai\": \"mcq_mot|dung_sai|dien_so|mcq_nhieu\", "
                "\"cauHoi\": \"…\", \"phuongAn\": [{\"noiDung\": \"…\", \"dung\": true|false, \"phanHoi\": \"…\"}] (mcq: 4 phương án; mcq_mot đúng 1), "
                "\"menhDe\": [{\"noiDung\": \"…\", \"dung\": true|false, \"giaiThich\": \"…\"}] (dung_sai: 4 mệnh đề), "
                "\"dapAn\": số, \"donVi\": \"…\", \"saiSo\": số (dien_so), \"giaiThich\": \"…\"}.\n"
                "MỤC TIÊU: " + json.dumps(muc_tieu, ensure_ascii=False) + "\nNỘI DUNG BÀI:\n" + vb +
                "\n\nTrả về JSON: {\"cauHoi\": [ … ]}.")
    return el_ai.goi_ai_json(loi_nhac, nhiet_do=0.4, max_tokens=24000)[0].get("cauHoi") or []


def giai_doc_lap(ds):
    import el_ai
    return el_ai.giai_doc_lap_groq(ds)


CONG_CU = {"soan": ai_soan, "giai": giai_doc_lap}


def tao_cau_hoi(nguon, ts, phien, cong_cu=None):
    """-> {"cauHoi": [{maTam, mucDo, mucTieuId, tuongTac, doiChieu, ghiChu}], "loai": n, "thongKe": {...}}."""
    import el_kiem_dinh as KD
    import el_storyboard as SB
    cc = dict(CONG_CU, **(cong_cu or {}))
    ma_tran = {k: max(0, min(TOI_DA_CAU, int((ts.get("maTran") or {}).get(k) or 0))) for k in MUC_DO}
    if not sum(ma_tran.values()):
        ma_tran = {"NB": 3, "TH": 3, "VD": 2, "VDC": 0}
    dang = [d for d in (ts.get("dang") or DANG) if d in DANG] or list(DANG)
    vb, mt = _tom_tat_bai(nguon)
    phien.buoc("AI soạn câu hỏi theo ma trận", 15, json.dumps(ma_tran))
    tho = cc["soan"](vb, mt, ma_tran, dang, ts.get("tenBai", ""))
    ra, loai_bo = [], []
    for i, c in enumerate(tho if isinstance(tho, list) else []):
        if not isinstance(c, dict) or c.get("loai") not in DANG:
            loai_bo.append(f"câu {i + 1}: dạng không hỗ trợ")
            continue
        c = an_toan("sua_khoa", lambda: SB.sua_khoa(c), c)
        tt = SB._chuan_tuong_tac(dict(c, tinhDiem=True), f"q{i + 1}")
        loi = SB.kiem_tuong_tac(tt)
        dung, ti_le = SB.cham(tt, SB.dap_an_dung(tt))
        sai = SB.tra_loi_sai_mau(tt)
        if loi or not dung or ti_le < 1 or (sai is not None and SB.cham(tt, sai)[0]):
            loai_bo.append(f"câu {i + 1}: " + ("; ".join(loi) if loi else "khoá đáp án/bộ chấm không nhất quán"))
            continue
        for k in ("mucDo", "mucTieuId"):
            tt.pop(k, None)
        ra.append({"maTam": f"q{i + 1}", "mucDo": c.get("mucDo") if c.get("mucDo") in MUC_DO else "TH",
                   "mucTieuId": str(c.get("mucTieuId") or ""), "tuongTac": tt, "doiChieu": "chua", "ghiChu": ""})
    for x in loai_bo[:15]:
        phien.canh_bao("loại: " + x)
    phien.buoc("Giải độc lập (model khác hãng) để đối chiếu đáp án", 60, f"{len(ra)} câu")
    ds = []
    for c in ra:
        cau = KD.de_doc_lap(c["tuongTac"])
        if cau:
            cau["ma"] = c["maTam"]
            ds.append(cau)
    try:
        kq, model = cc["giai"](ds) if ds else ({}, "")
    except HetHanMuc:
        kq, model = {}, ""
    for c in ra:
        khop = KD.so_khop(c["tuongTac"], kq.get(c["maTam"]))
        c["doiChieu"] = "chua" if khop is None else ("khop" if khop else "lech")
        if khop is False:
            c["ghiChu"] = f"Lời giải độc lập ({model or 'Groq'}) trả '{str(kq.get(c['maTam']))[:40]}' – giáo viên kiểm tra."
    tk = {"yeuCau": sum(ma_tran.values()), "soan": len(tho) if isinstance(tho, list) else 0, "hopLe": len(ra), "loai": len(loai_bo),
          "khop": sum(1 for c in ra if c["doiChieu"] == "khop"), "lech": sum(1 for c in ra if c["doiChieu"] == "lech"), "model": model}
    return {"cauHoi": ra, "thongKe": tk, "maTran": ma_tran}
