"""
ra_soat_ct.py – RÀ SOÁT BÙ CÂU CŨ THEO CHƯƠNG TRÌNH GDPT 2018 (GitHub Actions, xưởng Python).   [24/12/2026]

Bản Python của ratSoatCT2018 (ChucNang.gs, dự án Kho chung). Giữ NGUYÊN quy tắc:
  1. Chọn câu: Trạng thái khác "Loại" và cột Kiểm tra CHƯA có dấu "[CT2018".
  2. Gửi Gemini từng lô RA_SOAT_LO câu (mặc định 25, như CT_SO_CAU_MOI_LAN), cùng lời nhắn + schema như ctThamDinhLo_ (không gửi file).
  3. ngoai_ct2018 = true  → "Loại"; câu giáo viên "Đã duyệt" thì chỉ chuyển "Cần người xem" (không tự loại).
     ma_hop_li = false, có ma_dung hợp lệ khác mã cũ → sửa Mã YCCĐ + Mã bài + Lớp.
     ma_hop_li = false, không có mã đúng chắc chắn → "Cần người xem" (trừ câu "Đã duyệt").
     Có từ khoá nội dung chương trình cũ (tu_khoa_ct_cu) → "Cần người xem" (trừ câu "Đã duyệt").
     Không vấn đề gì → "✓ thuộc chương trình".
  4. Ghi cột Kiểm tra: "<cũ> | [CT2018 dd/mm] <kết quả>"; đổi màu nền ô trạng thái như bản Apps Script.
Khác bản Apps Script: không giới hạn 6 phút, ghi theo lô (batch_update), dò lại dòng theo Mã câu ngay trước khi ghi
(bảng có thể bị chèn/xoá dòng trong lúc chạy) và bỏ qua câu đã có dấu "[CT2018" (Apps Script vừa rà).

TRƯỚC KHI CHẠY: tắt lịch Apps Script (hàm tatRaSoatCT2018) để hai bên không cùng rà một lúc.
Hết câu → in "đã rà xong"; lần chạy sau của ratSoatCT2018 (nếu còn lịch) cũng thấy hết câu và tự tắt.

Biến môi trường: GOOGLE_CREDENTIALS, GEMINI_API_KEY[_1..9], GEMINI_API_KEY_TRA_PHI (qua doc_de.goi_gemini),
  THOI_GIAN_TOI_DA_PHUT (mặc định 100), RA_SOAT_LO (25), RA_SOAT_TOI_DA (0 = không giới hạn số câu mỗi lượt),
  RA_SOAT_GHI_MOI (4 = ghi Sheet sau mỗi 4 lô).
"""
import datetime as dt, json, os, re

import doc_de as X

try:
    import quota_xuong as Q
except Exception:      # module phụ: thiếu thì chạy không ghi số liệu hạn mức
    Q = None
try:
    import su_kien as SK             # [25/12/2026] sự kiện chuẩn cho AI Command Center (module phụ: thiếu thì chạy như cũ)
except Exception:
    SK = None


def _so(ten, mac):
    try: return int(os.environ.get(ten) or mac)
    except ValueError: return mac


LO = max(1, _so("RA_SOAT_LO", 25))
TOI_DA = max(0, _so("RA_SOAT_TOI_DA", 0))
GHI_MOI = max(1, _so("RA_SOAT_GHI_MOI", 4))
DAU = "[CT2018"
TT_LOAI, TT_XEM, TT_GV = "Loại", "Cần người xem", "Đã duyệt"
MAU_NEN = {TT_LOAI: {"red": 0.988, "green": 0.910, "blue": 0.902}, TT_XEM: {"red": 0.996, "green": 0.969, "blue": 0.878}}   # #fce8e6 / #fef7e0
COT = ["Mã câu", "Mã YCCĐ", "Mã bài", "Lớp", "Nội dung", "Phương án", "Kiểm tra", "Trạng thái duyệt"]

SCHEMA = {"type": "OBJECT", "properties": {"ket_qua": {"type": "ARRAY", "items": {"type": "OBJECT", "properties": {
    "ma_cau": {"type": "STRING"}, "ngoai_ct2018": {"type": "BOOLEAN"}, "ma_hop_li": {"type": "BOOLEAN"},
    "ma_dung": {"type": "STRING"}, "ly_do": {"type": "STRING"}},
    "required": ["ma_cau", "ngoai_ct2018", "ma_hop_li"]}}}, "required": ["ket_qua"]}


def rut_gon(s, n):
    s = str(s or "")
    return s[:n] + "…" if len(s) > n else s


def tach_ma(s):
    return [m for m in re.split(r"[,;\s]+", str(s or "")) if m]


# ───────────── hàm thuần (kiểm thử không cần mạng) ─────────────
def chon_cau(d, c):
    """Các câu cần rà: chưa Loại, chưa có dấu [CT2018."""
    ds = []
    for i, r in enumerate(d[1:], start=2):
        r = r + [""] * (max(c.values()) + 1 - len(r))
        tt = r[c["Trạng thái duyệt"]].strip()
        if tt == TT_LOAI or DAU in r[c["Kiểm tra"]]:
            continue
        ds.append({"dong": i, "ma": r[c["Mã câu"]].strip(), "tt": tt, "ma_yccd": r[c["Mã YCCĐ"]], "nd": r[c["Nội dung"]],
                   "pa": r[c["Phương án"]], "kt": r[c["Kiểm tra"]]})
    return [x for x in ds if x["ma"]]


def loi_nhan(lo, yccd):
    du_lieu = [{"ma_cau": x["ma"], "noi_dung": rut_gon(x["nd"], 900), "phuong_an": rut_gon(x["pa"], 400),
                "ma_yccd_da_gan": ["%s: %s" % (m, yccd.get(m, "(không có)")) for m in tach_ma(x["ma_yccd"])]} for x in lo]
    return ("Bạn là chuyên gia chương trình GDPT 2018 môn Vật lí (Vật lí 10, 11, 12, sách Kết nối tri thức).\n"
            "Với MỖI câu hỏi, xác định:\n"
            "- ngoai_ct2018: true nếu kiến thức câu hỏi kiểm tra KHÔNG thuộc nội dung cốt lõi chương trình 2018 (không khớp yêu cầu cần đạt nào), "
            "kể cả khi đã bị gắn mã gượng ép. Đặc biệt nội dung chương trình 2006: " + X.CT_CU_MO_TA + "\n"
            "- ma_hop_li: false nếu mã YCCĐ đã gán không khớp kiến thức câu; khi đó ma_dung là MỘT mã đúng (dạng VL12-B11-VD1) nếu chắc chắn, không chắc để rỗng.\n"
            "- ly_do: tối đa 100 kí tự, chỉ khi có vấn đề.\nCHỈ đánh giá theo nội dung kiến thức, không xét đáp án.\n\nCÁC CÂU:\n"
            + json.dumps(du_lieu, ensure_ascii=False))


def ket_luan(x, g, yccd, ngay, tu_khoa=X.tu_khoa_ct_cu):
    """Áp quy tắc của ratSoatCT2018 cho MỘT câu. Trả {"tt": trạng thái mới, "kt": Kiểm tra mới, "sua_ma": mã mới hoặc "", "nhom": dat/sua/xem/loai}."""
    ghi, tt_moi, sua_ma, nhom = [], x["tt"], "", "dat"
    tk = tu_khoa(x["nd"], x["pa"])
    if g.get("ngoai_ct2018"):
        tt_moi = TT_XEM if x["tt"] == TT_GV else TT_LOAI
        ghi.append("✗ ngoài chương trình" + (": " + g["ly_do"] if g.get("ly_do") else ""))
        nhom = "loai" if tt_moi == TT_LOAI else "xem"
    else:
        ma_cu = tach_ma(x["ma_yccd"])
        goi_y = str(g.get("ma_dung") or "").strip().upper()
        if g.get("ma_hop_li") is False and goi_y and goi_y in yccd and goi_y not in ma_cu:
            sua_ma = goi_y
            ghi.append("sửa mã %s → %s" % (", ".join(ma_cu) or "(trống)", goi_y)); nhom = "sua"
        elif g.get("ma_hop_li") is False:
            if x["tt"] != TT_GV: tt_moi = TT_XEM
            ghi.append("mã YCCĐ có thể gượng ép"); nhom = "xem"
        if tk and tt_moi != TT_LOAI and x["tt"] != TT_GV:
            tt_moi = TT_XEM; ghi.append('từ khoá nội dung cũ "%s" – GV xác nhận' % tk); nhom = "xem"
        if not ghi: ghi.append("✓ thuộc chương trình")
    kt = (x["kt"] + " | " if x["kt"] else "") + "%s %s] %s" % (DAU, ngay, "; ".join(ghi))
    return {"tt": tt_moi, "kt": kt, "sua_ma": sua_ma, "nhom": nhom}


# ───────────── gọi Gemini (lô lỗi → chia đôi) ─────────────
def tham_dinh(lo, yccd, cac_model):
    payload = {"contents": [{"role": "user", "parts": [{"text": loi_nhan(lo, yccd)}]}],
               "generationConfig": {"responseMimeType": "application/json", "responseSchema": SCHEMA, "temperature": 0.1, "maxOutputTokens": 20000}}
    data, _ = X.goi_gemini(payload, cac_model)
    j = json.loads("".join(p.get("text", "") for p in data["candidates"][0]["content"]["parts"]))
    return {str(g.get("ma_cau")).strip(): g for g in j.get("ket_qua", [])}


def an_toan(lo, yccd, cac_model):
    try:
        return tham_dinh(lo, yccd, cac_model)
    except X.HetHanMuc:
        raise
    except Exception as e:                      # JSON cụt, mạng… → chia đôi; còn 1 câu vẫn lỗi thì để lượt sau
        if len(lo) == 1:
            print("⚠️ Câu %s chưa thẩm định được, để lượt sau: %s" % (lo[0]["ma"], str(e)[:120]), flush=True)
            return {}
        g = len(lo) // 2
        kq = an_toan(lo[:g], yccd, cac_model)
        kq.update(an_toan(lo[g:], yccd, cac_model))
        return kq


# ───────────── ghi Sheet ─────────────
def a1(cot, dong):
    s = ""
    while cot:
        cot, r = divmod(cot - 1, 26); s = chr(65 + r) + s
    return "%s%d" % (s, dong)


def ghi(tab, c, cho_ghi, tk):
    """Dò lại dòng theo Mã câu, bỏ câu đã có dấu (bên khác vừa rà), ghi một lần."""
    if not cho_ghi: return 0
    ma_cot = tab.col_values(c["Mã câu"] + 1)
    kt_cot = tab.col_values(c["Kiểm tra"] + 1)
    dong_cua = {v.strip(): i + 1 for i, v in enumerate(ma_cot) if i > 0 and v.strip()}
    cap, mau, n = [], [], 0
    for x, kq in cho_ghi:
        dong = dong_cua.get(x["ma"])
        if not dong: continue
        if DAU in (kt_cot[dong - 1] if dong - 1 < len(kt_cot) else ""): continue
        cap.append({"range": a1(c["Kiểm tra"] + 1, dong), "values": [[kq["kt"][:45000]]]})
        if kq["sua_ma"]:
            m = kq["sua_ma"]
            cap += [{"range": a1(c["Mã YCCĐ"] + 1, dong), "values": [[m]]},
                    {"range": a1(c["Mã bài"] + 1, dong), "values": [["-".join(m.split("-")[:2])]]},
                    {"range": a1(c["Lớp"] + 1, dong), "values": [[int(m[2:4]) if m[2:4].isdigit() else ""]]}]
        if kq["tt"] != x["tt"]:
            o = a1(c["Trạng thái duyệt"] + 1, dong)
            cap.append({"range": o, "values": [[kq["tt"]]]})
            if kq["tt"] in MAU_NEN: mau.append({"range": o, "format": {"backgroundColor": MAU_NEN[kq["tt"]]}})
        tk[kq["nhom"]] += 1; n += 1
    if cap: tab.batch_update(cap, value_input_option="RAW")      # RAW: chữ không bị hiểu thành công thức, số Lớp vẫn là số
    if mau:
        try: tab.batch_format(mau)
        except Exception as e: print("⚠️ Không đổi được màu nền (bỏ qua, dữ liệu đã ghi):", str(e)[:120], flush=True)
    return n


def main():
    gc, _drive, _sa = X.ket_noi()
    kho = gc.open_by_key(X.ID_KHO_CHUNG)
    tab = kho.worksheet(X.TAB_NGAN_HANG)
    d = tab.get_all_values()
    td = d[0]
    thieu = [t for t in COT if t not in td]
    if thieu: raise SystemExit("Bảng NganHangCauHoi thiếu cột: " + ", ".join(thieu))
    c = {t: td.index(t) for t in COT}
    yccd = {str(r[0]).strip(): str(r[6] if len(r) > 6 else "")[:200] for r in kho.worksheet(X.TAB_YCCD).get_all_values()[1:] if r and str(r[0]).strip()}
    cac_model = X.doc_cau_hinh(kho)

    cho = chon_cau(d, c)
    print("Còn %d câu cần rà soát theo CT 2018." % len(cho), flush=True)
    if not cho:
        print("✅ Đã rà soát xong toàn kho theo chương trình 2018. Có thể tắt lịch Apps Script (tatRaSoatCT2018).", flush=True)
        return
    if TOI_DA: cho = cho[:TOI_DA]
    if SK: SK.bat_dau(kho, "raSoat", "Bắt đầu rà soát CT 2018 (xưởng): %d câu" % len(cho), {"so_cau": len(cho)})

    ngay = dt.datetime.now(X.TZ).strftime("%d/%m")
    tk = {"dat": 0, "sua": 0, "xem": 0, "loai": 0}
    cho_ghi, da_ghi, het_han_muc = [], 0, False
    for k in range(0, len(cho), LO):
        if not X.con_thoi_gian(150):
            print("⏱️ Gần hết thời gian lượt này – dừng, phần còn lại để lượt sau.", flush=True); break
        lo = cho[k:k + LO]
        try:
            kq = an_toan(lo, yccd, cac_model)
        except X.HetHanMuc:
            het_han_muc = True
            print("⏸️ Hết hạn mức Gemini – dừng, phần còn lại để lượt sau.", flush=True); break
        cho_ghi += [(x, ket_luan(x, kq[x["ma"]], yccd, ngay)) for x in lo if x["ma"] in kq]
        if (k // LO + 1) % GHI_MOI == 0:
            da_ghi += ghi(tab, c, cho_ghi, tk); cho_ghi = []
            print("Đã rà %d/%d câu (đã ghi %d)." % (min(k + LO, len(cho)), len(cho), da_ghi), flush=True)
            if SK: SK.ghi("progress_updated", "running", "Đã rà %d/%d câu" % (min(k + LO, len(cho)), len(cho)), dict(tk)); SK.day()
    da_ghi += ghi(tab, c, cho_ghi, tk)
    print("📊 Rà soát CT 2018: %d thuộc CT 2018, %d sửa mã, %d cần người xem, %d loại (đã ghi %d câu%s)."
          % (tk["dat"], tk["sua"], tk["xem"], tk["loai"], da_ghi, "; dừng do hết hạn mức" if het_han_muc else ""), flush=True)
    if Q: Q.ghi_sheet(kho)
    if SK: SK.ket_thuc(True, "Rà soát CT 2018: %d thuộc CT, %d sửa mã, %d cần xem, %d loại" % (tk["dat"], tk["sua"], tk["xem"], tk["loai"]), dict(tk), het_han_muc)


if __name__ == "__main__":
    try:
        main()
    except Exception as loi:
        if Q: Q.ghi_sheet()
        if SK: SK.loi_cuoi(loi)
        raise
