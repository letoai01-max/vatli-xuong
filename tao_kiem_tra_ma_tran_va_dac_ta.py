"""
tao_kiem_tra_ma_tran_va_dac_ta.py – LẬP MA TRẬN VÀ BẢN ĐẶC TẢ ĐỀ KIỂM TRA (xưởng Python, GitHub Actions) [02/12/2026]

Khung lấy từ tao_de.py (giao thức v2, giao_thuc.py): đọc gói việc, ghi tiến độ/nhật kí, hết hạn mức Gemini → HOAN (làm tiếp sau).
Khác tao_de.py: đầu ra là JSON (không có tệp Word), nên KHÔNG dùng GT.kiem_goi (hàm đó bắt loai tao_de/sua_cau/tron_de
và bắt dich.docxHS/docxGV) mà dùng kiem_goi_ma_tran bên dưới. Tệp này độc lập, không import tao_de.

LUỒNG
  1. Đọc gói v2 (loai = tao_kiem_tra_ma_tran_va_dac_ta), kiểm gói.
  2. Lấy lớp, phạm vi, cấu trúc, tỉ lệ mức độ, yêu cầu cần đạt có sẵn (nếu có).
  3. Gemini lập ma trận + đặc tả; kiểm bằng code (0 lượt Gemini): tổng câu mỗi dạng, SỐ CÂU MỖI MỨC ĐỘ theo tỉ lệ,
     mỗi dòng có yccd; sai thì soạn lại tối đa 3 lần.
  4. Ghi ket_qua: deThi.maTran, deThi.banDacTa, deThi.tongKet (khoá deThi do Phien.xong quy định).

GÓI VIỆC (Apps Script gửi)
  phienBan 2 · loai "tao_kiem_tra_ma_tran_va_dac_ta" · ma · cauHinh {grade}
  thamSo {lop, phamVi, [cauTruc {p1,p2,p3,[p4]}], [tiLe {biet,hieu,vanDung}], [yccd]}   (cũng tìm ở trangThai0 hoặc ngay cấp gói)
  Không cần dich.

Biến môi trường: GOOGLE_CREDENTIALS / đăng nhập WIF, GEMINI_API_KEY…, GOI_ID, KQ_ID.
"""
import json
import os
import re

import doc_de as X                      # goi_gemini (xoay khoá, model từ tab CauHinh), HetHanMuc, doc_cau_hinh, ID_KHO_CHUNG
import giao_thuc as GT                  # Phien, doc_json_drive

LOAI_VIEC_NAY = "tao_kiem_tra_ma_tran_va_dac_ta"
SO_LAN_SOAN = 3
CHO_HOAN_PHUT = {"phut": 3, "ngay": 8}   # như tao_de.py / ChanVongLap.gs
DUNG_SAI_MUC = 1                          # số câu mỗi mức độ được phép lệch so với mục tiêu

# Cấu trúc mặc định theo đề TN THPT: số câu mỗi dạng (Phần II đếm theo câu, mỗi câu 4 ý).
CAU_TRUC_MAC_DINH = {"p1": 18, "p2": 4, "p3": 6, "p4": 0}   # p4 = Phần IV tự luận; 0 = không có
TI_LE_MAC_DINH = {"biet": 40, "hieu": 30, "vanDung": 30}
MUC = ("biet", "hieu", "vanDung")
DANG = ("p1", "p2", "p3", "p4")
TEN_MUC = {"biet": "Biết", "hieu": "Hiểu", "vanDung": "Vận dụng"}

HE_THONG = ("Bạn là AI Agent Khảo thí môn Vật lí THPT (Chương trình GDPT 2018). Lập MA TRẬN và BẢN ĐẶC TẢ đề kiểm tra đúng chuẩn "
            "Công văn 7991: mỗi nội dung ghi yêu cầu cần đạt cụ thể (động từ hành vi), số câu theo mức Biết/Hiểu/Vận dụng và theo dạng. "
            "CHỈ trả về MỘT đối tượng JSON đúng mẫu, không bình luận, không ```.")

MAU = ('{"noiDung": [{"chuDe": "...", "noiDung": "...", "yccd": "yêu cầu cần đạt, bắt đầu bằng động từ", '
       '"p1": {"biet": 0, "hieu": 0, "vanDung": 0}, "p2": {"biet": 0, "hieu": 0, "vanDung": 0}, "p3": {"biet": 0, "hieu": 0, "vanDung": 0}, "p4": {"biet": 0, "hieu": 0, "vanDung": 0}}]}')


# ------------------------------------------------------------------ đọc JSON từ Gemini (chép từ tao_de.py, không import)
_RE_ESC = re.compile(r'\\\\|\\(?=[bfnrt][a-z])|\\(?!["/bfnrtu\\]|u[0-9a-fA-F]{4})')


def _sua_escape(s):
    """Gấp đôi các dấu \\ không phải escape JSON hợp lệ (LaTeX một dấu \\); cặp \\\\ đã đúng thì giữ nguyên."""
    return _RE_ESC.sub(lambda m: m.group(0) if m.group(0) == "\\\\" else "\\\\", s)


def _doc_text(data):
    cand = (data.get("candidates") or [{}])[0]
    return "".join(x.get("text", "") for x in (cand.get("content") or {}).get("parts", []) if not x.get("thought"))


def doc_json(text):
    """Lấy ĐÚNG MỘT giá trị JSON đầu tiên trong câu trả lời; chữ hoặc khối JSON thừa phía sau bị bỏ qua."""
    s = re.sub(r"```json|```", "", str(text or "")).strip()
    vt = [p for p in (s.find("{"), s.find("[")) if p >= 0]
    s = s[min(vt):] if vt else s
    dec = json.JSONDecoder(strict=False)
    loi_goc = None
    for t in (s, _sua_escape(s)):
        try:
            return dec.raw_decode(t)[0]
        except json.JSONDecodeError as e:
            loi_goc = loi_goc or e
    raise loi_goc


def goi_json(nguoi, cac_model):
    payload = {"contents": [{"role": "user", "parts": [{"text": nguoi}]}], "systemInstruction": {"parts": [{"text": HE_THONG}]},
               "generationConfig": {"temperature": 0.2, "responseMimeType": "application/json", "maxOutputTokens": 32768}}
    data, model = X.goi_gemini(payload, cac_model)
    return doc_json(_doc_text(data)), model


# ------------------------------------------------------------------ kiểm gói (thay GT.kiem_goi cho việc này)
def kiem_goi_ma_tran(goi):
    """Danh sách lỗi của gói (rỗng = dùng được). Không đòi dich.docxHS/docxGV vì đầu ra là JSON."""
    if not isinstance(goi, dict):
        return ["gói không phải đối tượng JSON"]
    loi = []
    if goi.get("phienBan") != 2:
        loi.append("phienBan phải là 2")
    if goi.get("loai") != LOAI_VIEC_NAY:
        loi.append("loai phải là %s" % LOAI_VIEC_NAY)
    if not goi.get("ma"):
        loi.append("thiếu ma")
    return loi


# ------------------------------------------------------------------ hàm thuần (test không cần khoá)
def lay(goi, khoa, mac_dinh=None):
    """Tìm giá trị theo thứ tự: goi.thamSo → goi.trangThai0 → chính gói."""
    for nguon in (goi.get("thamSo"), goi.get("trangThai0"), goi):
        if isinstance(nguon, dict) and nguon.get(khoa) not in (None, ""):
            return nguon[khoa]
    return mac_dinh


def so_nguyen(v):
    try:
        return max(0, int(v))
    except (TypeError, ValueError):
        return 0


def tong_theo(nd, dang=None, muc=None):
    return sum(so_nguyen((r.get(d) or {}).get(m)) for r in nd for d in ([dang] if dang else DANG) for m in ([muc] if muc else MUC))


def chuan_cau_truc(ct):
    """Ép cấu trúc về {p1,p2,p3,p4} số nguyên; thiếu khoá nào dùng mặc định."""
    ct = ct if isinstance(ct, dict) else {}
    return {d: (so_nguyen(ct[d]) if d in ct else CAU_TRUC_MAC_DINH[d]) for d in DANG}


def chuan_ti_le(tl):
    """Ép tỉ lệ về {biet,hieu,vanDung} số thực; thiếu hoặc sai khoá nào dùng mặc định."""
    ti = dict(TI_LE_MAC_DINH)
    if isinstance(tl, dict):
        for k in MUC:
            try:
                if tl.get(k) not in (None, ""):
                    ti[k] = float(tl[k])
            except (TypeError, ValueError):
                pass
    if sum(ti.values()) <= 0:
        ti = dict(TI_LE_MAC_DINH)
    return ti


def muc_tieu(ti_le, tong):
    """Đổi tỉ lệ % thành số câu mỗi mức (chia phần dư lớn nhất để cộng đủ tổng). 28 câu, 40/30/30 → Biết 11, Hiểu 8, Vận dụng 9."""
    tl = {m: float(ti_le.get(m) or 0) for m in MUC}
    s = sum(tl.values()) or 1.0
    tho = {m: tong * tl[m] / s for m in MUC}
    kq = {m: int(tho[m]) for m in MUC}
    thieu = tong - sum(kq.values())
    for m in sorted(MUC, key=lambda m: (tho[m] - kq[m], m == "vanDung"), reverse=True)[:max(0, thieu)]:
        kq[m] += 1
    return kq


def kiem_tra(nd, ct, ti_le=None, dung_sai=DUNG_SAI_MUC):
    """Kiểm bằng code: tổng câu mỗi dạng, số câu mỗi mức độ (lệch tối đa dung_sai câu), mỗi dòng có yccd. Trả danh sách lỗi."""
    if not nd:
        return ["Chưa có dòng nội dung nào."]
    loi = []
    for d in DANG:
        if tong_theo(nd, d) != ct[d]:
            loi.append("Dạng %s đang có %d câu, cần ĐÚNG %d câu." % (d, tong_theo(nd, d), ct[d]))
    if ti_le:
        mt = muc_tieu(ti_le, sum(ct.values()))
        for m in MUC:
            co = tong_theo(nd, None, m)
            if abs(co - mt[m]) > dung_sai:
                loi.append("Mức %s đang có %d câu, cần khoảng %d câu (%s%%)." % (TEN_MUC[m], co, mt[m], ti_le[m]))
    for i, r in enumerate(nd, 1):
        if not str(r.get("yccd") or "").strip():
            loi.append("Dòng %d (%s): thiếu yêu cầu cần đạt." % (i, r.get("noiDung", "")))
    return loi


def dung_ket_qua(nd, ct, lop, pham_vi):
    tong = sum(ct.values())
    ma_tran, dac_ta = [], []
    for r in nd:
        dong = {"chuDe": r.get("chuDe", ""), "noiDung": r.get("noiDung", "")}
        for d in DANG:
            dong[d] = {m: so_nguyen((r.get(d) or {}).get(m)) for m in MUC}
        dong["tongCau"] = tong_theo([r])
        ma_tran.append(dong)
        dac_ta.append({"chuDe": r.get("chuDe", ""), "noiDung": r.get("noiDung", ""), "yccd": str(r.get("yccd", "")).strip(),
                       "soCau": {m: tong_theo([r], None, m) for m in MUC}})
    ti = {m: (round(100.0 * tong_theo(nd, None, m) / tong, 1) if tong else 0) for m in MUC}
    return {"lop": lop, "phamVi": pham_vi, "cauTruc": ct, "maTran": ma_tran, "banDacTa": dac_ta,
            "tongKet": {"tongCau": tong, "tiLeMucDo": ti, "theoDang": {d: tong_theo(nd, d) for d in DANG}}}


# ------------------------------------------------------------------ gọi Gemini
def lap(lop, pham_vi, ct, ti_le, yccd_goc, cac_model, loi_truoc=None, nd_cu=None):
    mt = muc_tieu(ti_le, sum(ct.values()))
    nguoi = ("Lập ma trận và bản đặc tả đề kiểm tra Vật lí lớp %s, phạm vi: %s.\n\n"
             "CẤU TRÚC BẮT BUỘC: Phần I (TNNLC) %d câu; Phần II (Đúng/Sai) %d câu; Phần III (trả lời ngắn) %d câu; Phần IV (tự luận) %d câu%s.\n"
             "SỐ CÂU THEO MỨC ĐỘ (cộng tất cả các dạng): Biết %s%% ≈ %d câu, Hiểu %s%% ≈ %d câu, Vận dụng %s%% ≈ %d câu. "
             "Mức Vận dụng KHÔNG được ít hơn %d câu.\n"
             "Trong ma trận, mỗi ô là SỐ CÂU (Phần II đếm theo câu, không đếm ý). Chia nội dung theo đúng phạm vi, không thêm chủ đề ngoài phạm vi.\n"
             "%s\nMẫu JSON:\n%s%s") % (
        lop, pham_vi, ct["p1"], ct["p2"], ct["p3"], ct["p4"], ("" if ct["p4"] else " (không có Phần IV: để p4 toàn 0)"),
        ti_le["biet"], mt["biet"], ti_le["hieu"], mt["hieu"], ti_le["vanDung"], mt["vanDung"], max(0, mt["vanDung"] - DUNG_SAI_MUC),
        ("YÊU CẦU CẦN ĐẠT CÓ SẴN (bám sát, không bịa thêm):\n" + yccd_goc[:6000]) if yccd_goc else "",
        MAU,
        ("\n\nLƯU Ý SỬA LỖI LẦN TRƯỚC:\n- " + "\n- ".join(loi_truoc) + "\nBản trước:\n" + json.dumps(nd_cu, ensure_ascii=False)) if loi_truoc else "")
    kq, model = goi_json(nguoi, cac_model)
    nd = kq.get("noiDung") if isinstance(kq, dict) else kq
    return ([r for r in nd if isinstance(r, dict)] if isinstance(nd, list) else []), model


def main():
    import google.auth
    import gspread
    from googleapiclient.discovery import build
    cred, _ = google.auth.default(scopes=["https://www.googleapis.com/auth/spreadsheets", "https://www.googleapis.com/auth/drive"])
    gc, drive = gspread.authorize(cred), build("drive", "v3", credentials=cred, cache_discovery=False)
    goi_id, kq_id = os.environ["GOI_ID"], os.environ["KQ_ID"]
    goi = GT.doc_json_drive(drive, goi_id)
    ph = GT.Phien(drive, kq_id, goi)
    loi_goi = kiem_goi_ma_tran(goi)
    if loi_goi:
        ph.loi("Gói việc không hợp lệ: " + "; ".join(loi_goi))
        raise SystemExit(1)
    cu = GT.doc_json_drive(drive, kq_id)      # lần chạy lại sau HOAN: tính số lượt
    ph.luot = int(cu.get("luot", 0) or 0) + 1

    lop = str(lay(goi, "lop", "") or lay(goi.get("cauHinh") or {}, "grade", "")).strip()
    pham_vi = str(lay(goi, "phamVi", "")).strip()
    if not lop or not pham_vi:
        ph.loi("Thiếu lớp hoặc phạm vi trong gói việc (lop, phamVi).")
        raise SystemExit(1)
    ct = chuan_cau_truc(lay(goi, "cauTruc"))
    ti_le = chuan_ti_le(lay(goi, "tiLe"))
    yccd_goc = lay(goi, "yccd", "")
    if not isinstance(yccd_goc, str):
        yccd_goc = json.dumps(yccd_goc, ensure_ascii=False)
    ph.tien_do("đọc gói", 5, "lớp %s · phạm vi %s · lượt %d · tỉ lệ %s/%s/%s"
               % (lop, pham_vi, ph.luot, ti_le["biet"], ti_le["hieu"], ti_le["vanDung"]))

    try:
        kho = gc.open_by_key(X.ID_KHO_CHUNG)
        cac_model = X.doc_cau_hinh(kho)
        tot, loi_tot, model = [], None, cac_model[0]     # bản tốt nhất đến lúc này và danh sách lỗi của nó
        for lan in range(1, SO_LAN_SOAN + 1):
            ph.tien_do("lập ma trận và đặc tả", 15 + 25 * lan, "lần %d/%d" % (lan, SO_LAN_SOAN))
            try:
                moi, model = lap(lop, pham_vi, ct, ti_le, yccd_goc, cac_model, loi_tot, tot or None)
            except X.HetHanMuc:
                raise
            except Exception as e:      # lỗi đọc JSON của một lần soạn: tính là lần hỏng, thử lại
                print("⚠️ Lần %d lỗi: %s" % (lan, str(e)[:200]), flush=True)
                if loi_tot is None:
                    loi_tot = ["Lần soạn đầu không đọc được JSON."]
                continue
            ds = kiem_tra(moi, ct, ti_le)
            if not tot or len(ds) <= len(loi_tot):
                tot, loi_tot = moi, ds
            if not loi_tot:
                break
        if not tot:
            raise RuntimeError("Cả %d lần soạn đều không cho ra ma trận hợp lệ." % SO_LAN_SOAN)
        if loi_tot:
            ph.them_canh_bao("Ma trận còn %d lỗi sau %d lần soạn: %s" % (len(loi_tot), SO_LAN_SOAN, " | ".join(loi_tot[:4])))
        kq = dung_ket_qua(tot, ct, lop, pham_vi)
        ph.tien_do("hoàn tất", 95)
        ph.xong(kq, tep={}, tom_tat=kq["tongKet"], model=model)
        print("✅ Xong ma trận %s: %s" % (goi.get("ma", ""), json.dumps(kq["tongKet"], ensure_ascii=False)), flush=True)
    except X.HetHanMuc as e:
        theo_ngay = bool(getattr(e, "theo_ngay", False)) or bool(re.search(r"ngày|day|RPD", str(e), re.I))
        ph.hoan(str(e), CHO_HOAN_PHUT["ngay" if theo_ngay else "phut"])
        print("⏸️ Hết hạn mức Gemini – Apps Script sẽ gửi lại:", str(e)[:150], flush=True)
    except Exception as e:
        ph.loi(str(e))
        raise


if __name__ == "__main__":
    main()
