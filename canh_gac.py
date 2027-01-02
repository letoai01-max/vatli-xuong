"""
canh_gac.py – NGƯỜI CANH GÁC NGOÀI (GitHub Actions, độc lập hoàn toàn với Google Apps Script)

Mỗi sáng 7h20 (giờ Việt Nam) chỉ ĐỌC Kho chung bằng tài khoản dịch vụ:
  1. Tab Agent: agent có "Chu kì tối đa (giờ)" mà quá hạn → báo; lỗi trong 2 ngày gần nhất → báo.
  2. Tab ThoiGianChay: Meta-agent phải ghi dòng TỔNG của hôm qua (lúc 6h). Không có → Meta có thể đã ngừng.
     Có thì so tổng phút trigger với trần 90 phút/ngày.
  3. Phút GitHub Actions (quota_phut.py): đã dùng bao nhiêu trong tháng, hôm qua, từng việc, việc nào đang bị tạm dừng; gửi tóm tắt Telegram mỗi sáng.
     ≥90% hạn mức tháng → báo ĐỎ.
Có vấn đề → lượt chạy báo ĐỎ và GitHub tự gửi email cho chủ kho. Không có vấn đề → lượt chạy XANH.
Báo cáo đầy đủ nằm ở trang tóm tắt (Summary) của lượt chạy trong tab Actions.
"""
import datetime as dt, json, os, re, sys

import gspread
from google.oauth2 import service_account

ID_KHO_CHUNG = os.environ.get("SHEET_ID") or "1o49XTyBaxqT4NNR2TvRWSW5C2PPHKamRv8MTSeqdsQc"
TZ = dt.timezone(dt.timedelta(hours=7))
DU_PHONG_GIO = 3
NGAY_CHAY_THEO_YEU_CAU = 7
CHAY_THEO_YEU_CAU = {"Xưởng E-learning (Python)"}
NGAY_LOI_GAN_DAY = 2


def doc_ngay(s):
    m = re.search(r"(\d{1,2})/(\d{1,2})/(\d{4})(?:\s+(\d{1,2}):(\d{2}))?", str(s or ""))
    if not m:
        return None
    # không có giờ → coi là cuối ngày, tránh báo quá hạn sớm
    return dt.datetime(int(m[3]), int(m[2]), int(m[1]), int(m[4] or 23), int(m[5] or 59), tzinfo=TZ)


def doc_tab_agent(kho):
    """[29/12/2026] Đọc tab Agent, bù GIỜ cho cột E, F khi ô chỉ hiện ngày. Trước đây lỗi buổi sáng rồi chạy tốt buổi chiều cùng ngày
    vẫn bị coi là "lần gần nhất bị lỗi" suốt 2 ngày, vì hai ô hiện cùng một ngày. Không lấy được giờ thì trả đúng như get_all_values()."""
    tab = kho.worksheet("Agent")
    dong = tab.get_all_values()
    try:
        so = tab.get("E1:F%d" % max(len(dong), 1), value_render_option="UNFORMATTED_VALUE", date_time_render_option="SERIAL_NUMBER")
        for r, s in zip(dong, so):
            for cot, gia in zip((4, 5), s):
                if len(r) > cot and re.fullmatch(r"\d{1,2}/\d{1,2}/\d{4}", str(r[cot]).strip()) and isinstance(gia, (int, float)) and gia % 1:
                    r[cot] = (dt.datetime(1899, 12, 30) + dt.timedelta(days=gia)).strftime("%d/%m/%Y %H:%M")
    except Exception as e:
        print("Không đọc được giờ ở tab Agent (%s), dùng ngày như cũ." % type(e).__name__, flush=True)
    return dong


def cong_tac_bat(ten="CANH_GAC_TU_DONG"):
    """Công tắc trong trung_tam_dieu_phoi.json (mặc định bật)."""
    try:
        with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "trung_tam_dieu_phoi.json"), encoding="utf-8") as f:
            return bool(json.load(f).get("CONG_TAC", {}).get(ten, True))
    except Exception:
        return True


def phan_phut(van, ghi_chu):
    """Mục phút GitHub Actions: tháng, hôm qua, từng việc. Trả (đoạn markdown, các dòng tóm tắt); thêm cảnh báo vào van/ghi_chu."""
    try:
        import quota_phut as QP
        doan, muc, ngan = QP.bao_cao_markdown()
    except Exception as e:
        ghi_chu.append("Không tính được phút GitHub Actions (%s)." % type(e).__name__)
        return "", []
    if doan is None:
        ghi_chu.append("Không đọc được số phút GitHub Actions: canh_gac.yml cần permissions: actions: read và env GITHUB_TOKEN.")
        return "", []
    if muc >= 90:
        van.append("**Phút GitHub Actions đã dùng ≥%d%% hạn mức tháng** – các việc nhẹ tự hoãn, việc theo yêu cầu bị cắt trần; xem tab Quota_Phut." % muc)
    return doan, ngan


def main():
    if not cong_tac_bat():
        print("Công tắc CANH_GAC_TU_DONG đang TẮT – bỏ qua lượt canh gác.", flush=True)
        return
    tt = json.loads(os.environ["GOOGLE_CREDENTIALS"])
    print("Tài khoản dịch vụ đang dùng:", tt.get("client_email"), flush=True)
    cred = service_account.Credentials.from_service_account_info(tt, scopes=["https://www.googleapis.com/auth/spreadsheets.readonly"])
    print("1/3 Kết nối Google bằng tài khoản dịch vụ…", flush=True)
    gc = gspread.authorize(cred)
    try:
        gc.set_timeout(60)          # mỗi lệnh gọi Google tối đa 60 giây, không treo cả lượt
    except Exception:
        pass
    try:
        kho = gc.open_by_key(ID_KHO_CHUNG)
    except Exception as e:
        sys.exit("Không mở được Kho chung (%s). Hãy CHIA SẺ Kho chung cho email %s (quyền Người chỉnh sửa)." % (type(e).__name__, tt.get("client_email")))
    print("2/3 Đã mở Kho chung, đọc tab ThoiGianChay và Agent…", flush=True)
    bay = dt.datetime.now(TZ)
    van, ghi_chu, tot = [], [], []

    # ---- 1. Meta-agent còn sống: dòng TỔNG của hôm qua; so với các ngày trước (không dùng trần cố định) ----
    try:
        tg = kho.worksheet("ThoiGianChay").get_all_values()[1:]
        hom_qua = (bay - dt.timedelta(days=1)).strftime("%d/%m/%Y")
        so = lambda x: float(str(x).replace(",", ".") or 0)
        tong = {doc_ngay(r[0]).strftime("%d/%m/%Y"): r for r in tg if len(r) >= 7 and r[1] == "TỔNG" and doc_ngay(r[0])}
        if hom_qua not in tong:
            van.append("**Meta-agent không ghi thống kê ngày %s** (tab ThoiGianChay). Meta có thể đã ngừng, mất trigger "
                       "hoặc lỗi quyền script.processes – mở Meta-agent → Lượt thực thi, tìm TG_hangNgay." % hom_qua)
        else:
            phut, loi_tg = so(tong[hom_qua][4]), int(so(tong[hom_qua][6]))
            truoc = [so(r[4]) for k, r in tong.items() if k != hom_qua][-7:]
            tb = sorted(truoc)[len(truoc) // 2] if truoc else None
            if tb and phut > tb * 1.5 and phut - tb > 60:
                van.append("Thời gian chạy trigger ngày %s tăng đột biến: **%.0f phút** (các ngày trước khoảng %.0f phút)." % (hom_qua, phut, tb))
            if loi_tg >= 20:
                van.append("Ngày %s có **%d lượt chạy lỗi hoặc quá giờ** – xem tab ThoiGianChay, cột Lỗi." % (hom_qua, loi_tg))
            tot.append("trigger hôm qua %.0f phút, %d lượt lỗi" % (phut, loi_tg))
    except gspread.WorksheetNotFound:
        ghi_chu.append("Chưa có tab ThoiGianChay (chưa cài ThoiGianChay.gs trong Meta).")

    # ---- 2. Nhịp chạy và lỗi của từng agent ----
    dung_nhip = 0
    for r in doc_tab_agent(kho)[1:]:
        r = (r + [""] * 8)[:8]
        ten = r[0].strip()
        if not ten:
            continue
        chu_ki = float(r[3] or 0) if re.match(r"^\d+(\.\d+)?$", str(r[3]).strip()) else 0
        if ten in CHAY_THEO_YEU_CAU:                         # [26/12] chỉ chạy khi được giao việc: không tính quá hạn
            chu_ki = 0
        ok, loi, note = doc_ngay(r[4]), doc_ngay(r[5]), r[6]
        gio_ok = (bay - ok).total_seconds() / 3600 if ok else float("inf")
        if chu_ki:
            if gio_ok > chu_ki + DU_PHONG_GIO:
                van.append("**%s** quá hạn: lần chạy tốt cuối %s (chu kì tối đa %g giờ)." % (ten, r[4] or "chưa có", chu_ki))
            else:
                dung_nhip += 1
        elif gio_ok > NGAY_CHAY_THEO_YEU_CAU * 24:
            ghi_chu.append("%s: chưa chạy từ %s (chạy theo yêu cầu – bình thường nếu không giao việc)." % (ten, r[4] or "chưa từng"))
        else:
            dung_nhip += 1
        if loi and (not ok or loi >= ok) and (bay - loi).total_seconds() < NGAY_LOI_GAN_DAY * 86400:
            ngan = re.sub(r"\s+", " ", note)[:160]
            (ghi_chu if re.search(r"HET_LUOT|429|quota", note, re.I) else van).append("%s lỗi lúc %s: %s" % (ten, r[5], ngan))
    tot.append("%d agent đúng nhịp" % dung_nhip)

    # ---- 3. Phút GitHub Actions (tháng, hôm qua, từng việc) ----
    doan_phut, ngan_phut = phan_phut(van, ghi_chu)

    # ---- Báo cáo ----
    dong = ["# 🛡️ Canh gác hệ thống agent – %s" % bay.strftime("%H:%M %d/%m/%Y"), ""]
    dong += ["## ⚠️ Cần xem ngay"] + ["- " + x for x in van] + [""] if van else ["## ✅ Không phát hiện sự cố", ""]
    if ghi_chu:
        dong += ["## Ghi chú"] + ["- " + x for x in ghi_chu] + [""]
    dong += ["**Đang ổn:** " + " · ".join(tot), ""]
    if doan_phut:
        dong += [doan_phut]
    print("3/3 Đã đọc xong, lập báo cáo.", flush=True)
    bao_cao = "\n".join(dong)
    print(bao_cao)
    if os.environ.get("GITHUB_STEP_SUMMARY"):
        with open(os.environ["GITHUB_STEP_SUMMARY"], "a", encoding="utf-8") as f:
            f.write(bao_cao + "\n")
    if ngan_phut and cong_tac_bat("BAO_PHUT_HANG_NGAY"):
        try:
            import thong_bao
            thong_bao.gui_telegram("🛡️ Canh gác %s\n%s" % (bay.strftime("%d/%m"), "\n".join(ngan_phut + (["⚠️ " + x.replace("**", "") for x in van] if van else []))))
        except Exception as e:
            print("Telegram bỏ qua (%s)." % type(e).__name__, flush=True)
    if van:
        sys.exit("Phát hiện %d vấn đề – xem trang Summary của lượt chạy." % len(van))


if __name__ == "__main__":
    main()
