"""
chi_muc_trung.py – CHỈ MỤC CHỐNG TRÙNG CHO NGÂN HÀNG CÂU HỎI (Python, GitHub Actions, mỗi đêm) – CHỈ ĐỌC NganHangCauHoi.

Với MỖI câu (trừ câu "Loại"), tìm tối đa 3 câu GIỐNG NHẤT trong toàn ngân hàng, tính 2 điểm (0–100%):
  • Giống chữ: so cả đề + phương án, KỂ CẢ số liệu → gần 100% là chép lại.
  • Giống dạng: bỏ hết số liệu rồi so → cao mà "giống chữ" thấp là CÙNG DẠNG, KHÁC SỐ LIỆU (đổi số).
Cách tính: chuỗi 3 từ liên tiếp (bỏ dấu, bỏ lệnh LaTeX), chỉ so những câu có chung đủ nhiều cụm (chỉ mục ngược) → chạy vài
chục giây cho hàng chục nghìn câu, không gọi Gemini.
Ghi tab ChiMucTrung của Kho chung (ghi đè mỗi đêm): Mã câu | Giống nhất | Giống chữ | Giống dạng | Câu 2 | … | Cập nhật.
Dùng ở đâu: duyet_cau.py (tầng 1) đọc tab này → câu gần trùng câu đã có trong kho được ghi chú / chuyển "Cần người xem".
Biến môi trường: GOOGLE_CREDENTIALS; tuỳ chọn NGUONG_GHI (mặc định 60: chỉ ghi cặp giống từ 60% trở lên).
"""
import datetime as dt, json, os, re, sys, time
from collections import Counter, defaultdict

import doc_de as X

TAB_NH, TAB_CM = "NganHangCauHoi", "ChiMucTrung"
TIEU_DE = ["Mã câu", "Giống nhất", "Giống chữ (%)", "Giống dạng (%)", "Câu 2", "Chữ 2 (%)", "Dạng 2 (%)",
           "Câu 3", "Chữ 3 (%)", "Dạng 3 (%)", "Cập nhật"]
NGUONG_GHI = float(os.environ.get("NGUONG_GHI", "60"))
DF_TOI_DA = 300            # cụm từ xuất hiện ở hơn 300 câu (câu chữ chung kiểu "một vật có khối lượng") không dùng để tìm ứng viên
CHUNG_TOI_THIEU = 3        # hai câu phải chung ít nhất 3 cụm mới đem so
UNG_VIEN_TOI_DA = 40


def chuan_chu(s, bo_so=False):
    s = X.bo_dau(s)                                    # bỏ dấu, bỏ $ và lệnh LaTeX, chỉ còn a-z0-9
    if bo_so:
        s = re.sub(r"\b\d+[a-z]{0,3}\b", " ", s)             # cả số dính đơn vị: 10cm, 5kg, 2s
    return re.sub(r"\s+", " ", s).strip().split(" ")


def cum(tu, n=3):
    tu = [t for t in tu if t]
    if len(tu) < n:
        return {" ".join(tu)} if tu else set()
    return {" ".join(tu[i:i + n]) for i in range(len(tu) - n + 1)}


def jaccard(a, b):
    return len(a & b) / len(a | b) if a and b else 0.0


def doc_nut(kho):
    """Đọc tab CauHinh (cột A = tên nút, cột B = giá trị)."""
    try:
        return {str(r[0]).strip(): (str(r[1]).strip() if len(r) > 1 else "")
                for r in kho.worksheet(X.TAB_CAU_HINH).get_all_values()[1:] if r and str(r[0]).strip()}
    except Exception:
        return {}


def main():
    global NGUONG_GHI
    t0 = time.time()
    gc, _, sa = X.ket_noi()
    print("Tài khoản dịch vụ:", sa, flush=True)
    kho = gc.open_by_key(X.ID_KHO_CHUNG)
    nut = doc_nut(kho)
    if nut.get("KIEM_TRA_TRUNG_LAP", "true").lower() in ("false", "0", "no", "off", "tat", "tắt"):
        print("⏹️ KIEM_TRA_TRUNG_LAP đang tắt – nghỉ lượt này.")
        nhip(kho, "Lượt %s: công tắc KIEM_TRA_TRUNG_LAP đang tắt, không lập chỉ mục." % dt.datetime.now(X.TZ).strftime("%d/%m/%Y %H:%M"))
        return
    try:
        NGUONG_GHI = min(100.0, max(30.0, float(nut["NGUONG_GHI"])))
    except (KeyError, ValueError):
        pass
    d = kho.worksheet(TAB_NH).get_all_values()
    td = [t.strip() for t in d[0]]
    c = {t: td.index(t) for t in ["Mã câu", "Nội dung", "Phương án", "Trạng thái duyệt"] if t in td}
    cau = []
    for r in d[1:]:
        r = r + [""] * (len(td) - len(r))
        ma, nd = r[c["Mã câu"]].strip(), r[c["Nội dung"]].strip()
        if not ma or len(nd) < 15 or r[c["Trạng thái duyệt"]].strip() == "Loại":
            continue
        van = nd + " " + r[c["Phương án"]]
        cau.append({"ma": ma, "van": van, "chu": cum(chuan_chu(van)), "dang": cum(chuan_chu(van, bo_so=True))})
    print("Đọc %d câu (bỏ câu Loại, câu quá ngắn)." % len(cau), flush=True)

    # chỉ mục ngược trên cụm "dạng" (bỏ số) – tìm được cả câu đổi số liệu
    df = Counter(g for x in cau for g in x["dang"])
    chi_muc = defaultdict(list)
    for i, x in enumerate(cau):
        for g in x["dang"]:
            if df[g] <= DF_TOI_DA:
                chi_muc[g].append(i)

    dong, so_cap = [TIEU_DE], 0
    luc = dt.datetime.now(X.TZ).strftime("%d/%m/%Y %H:%M")
    for i, x in enumerate(cau):
        dem = Counter()
        for g in x["dang"]:
            for j in chi_muc.get(g, ()):
                if j != i:
                    dem[j] += 1
        ket = []
        for j, n in dem.most_common(UNG_VIEN_TOI_DA):
            if n < CHUNG_TOI_THIEU:
                break
            s_dang = jaccard(x["dang"], cau[j]["dang"]) * 100
            if s_dang < NGUONG_GHI:
                continue
            ket.append((s_dang, jaccard(x["chu"], cau[j]["chu"]) * 100, cau[j]["ma"]))
        if not ket:
            continue
        ket.sort(key=lambda k: (-k[1], -k[0]))
        hang = [x["ma"]]
        for s_dang, s_chu, ma in ket[:3]:
            hang += [ma, round(s_chu), round(s_dang)]
        hang += [""] * (len(TIEU_DE) - 1 - len(hang)) + [luc]
        dong.append(hang)
        so_cap += 1

    try:
        tab = kho.worksheet(TAB_CM)
    except Exception:
        tab = kho.add_worksheet(TAB_CM, rows=max(100, len(dong) + 10), cols=len(TIEU_DE))
    if tab.row_count < len(dong) + 5:
        tab.add_rows(len(dong) + 5 - tab.row_count)
    tab.update(range_name="A1", values=dong, value_input_option="RAW")
    if tab.row_count > len(dong):          # xoá phần dư của đêm trước SAU khi đã ghi xong
        tab.batch_clear(["A%d:K%d" % (len(dong) + 1, tab.row_count)])
    rat_giong = sum(1 for h in dong[1:] if isinstance(h[2], int) and h[2] >= 90)
    doi_so = sum(1 for h in dong[1:] if isinstance(h[2], int) and isinstance(h[3], int) and h[3] >= 85 and h[2] < 90)
    tom = "Chỉ mục %s: %d câu, %d câu có câu giống ≥%d%%; %d gần như chép lại (chữ ≥90%%), %d cùng dạng đổi số liệu. %.0f giây." % (
        luc, len(cau), so_cap, NGUONG_GHI, rat_giong, doi_so, time.time() - t0)
    try:                                   # [27/12/2026] phần thêm: hỏng thì bỏ qua, chỉ mục chính ở trên đã ghi xong
        tom += trung_nghia(kho, cau, nut, luc)
    except Exception as e:
        print("ℹ️ Bỏ qua phần tìm câu cùng ý: %s" % type(e).__name__, flush=True)
    print("📊 " + tom, flush=True)
    nhip(kho, tom)


TAB_NGHIA = "TrungNghia"
COT_NGHIA = ["Mã câu", "Câu gần nghĩa", "Gần nghĩa (%)", "Giống chữ (%)", "Nội dung câu 1", "Nội dung câu 2", "Cập nhật"]


def trung_nghia(kho, cau, nut, luc):
    """[27/12/2026] Cặp câu CÙNG Ý nhưng viết khác chữ, cách so chữ ở trên không bắt được. Vectơ nghĩa của Cloudflare (bge-m3).
    Chỉ ghi tab TrungNghia để thầy xem; KHÔNG đổi trạng thái duyệt câu nào. Tắt: TRUNG_NGHIA = false trong tab CauHinh.
    NGUONG_GAN_NGHIA (mặc định 90): thấy nhiều cặp không trùng thì tăng lên."""
    if nut.get("TRUNG_NGHIA", "true").lower() in ("false", "0", "no", "off", "tat", "tắt"):
        return ""
    import numpy as np
    import cloudflare_xuong as CF
    if not CF.san_sang() or len(cau) < 2:
        return ""
    try:
        nguong = min(99.0, max(75.0, float(nut["NGUONG_GAN_NGHIA"].replace(",", "."))))
    except (KeyError, ValueError):
        nguong = 90.0
    v = CF.hieu_nghia([x["van"] for x in cau])
    if v is None:
        return ""
    v = np.asarray(v, dtype=np.float32)
    v /= np.maximum(np.linalg.norm(v, axis=1, keepdims=True), 1e-9)
    cap = []
    for i in range(0, len(cau), 500):
        d = v[i:i + 500] @ v.T
        for a, b in np.argwhere(d >= nguong / 100):
            p, q = i + int(a), int(b)
            if p < q and jaccard(cau[p]["dang"], cau[q]["dang"]) * 100 < NGUONG_GHI:       # cặp giống chữ đã có trong tab ChiMucTrung
                cap.append((float(d[a, b]) * 100, p, q))
        if len(cap) > 20000:
            cap = sorted(cap, reverse=True)[:1000]
    cap.sort(reverse=True)
    dong = [COT_NGHIA] + [[cau[p]["ma"], cau[q]["ma"], round(s), round(jaccard(cau[p]["chu"], cau[q]["chu"]) * 100),
                          cau[p]["van"][:300], cau[q]["van"][:300], luc] for s, p, q in cap[:300]]
    try:
        tab = kho.worksheet(TAB_NGHIA)
    except Exception:
        tab = kho.add_worksheet(TAB_NGHIA, rows=320, cols=len(COT_NGHIA))
    tab.update(range_name="A1", values=dong, value_input_option="RAW")
    if tab.row_count > len(dong):
        tab.batch_clear(["A%d:G%d" % (len(dong) + 1, tab.row_count)])
    return " Cùng ý khác chữ: %d cặp (tab %s, khoảng %d Neuron Cloudflare)." % (len(cap), TAB_NGHIA, CF.da_dung())


def nhip(kho, ghi_chu):
    try:
        t = kho.worksheet(X.TAB_AGENT)
        ten, ten_agent = t.col_values(1), "Xưởng chỉ mục trùng (Python)"
        luc = dt.datetime.now(X.TZ).strftime("%d/%m/%Y %H:%M")
        if ten_agent in ten:
            dong = ten.index(ten_agent) + 1
        else:
            dong = len(ten) + 1
            t.update(range_name="A%d:D%d" % (dong, dong), values=[[ten_agent, "Miễn phí", "", 26]], value_input_option="USER_ENTERED")
        t.update(range_name="E%d" % dong, values=[[luc]], value_input_option="USER_ENTERED")
        t.update(range_name="G%d" % dong, values=[[ghi_chu[:300]]], value_input_option="RAW")
    except Exception as e:
        print("Không ghi được nhịp chạy:", e)


if __name__ == "__main__":
    main()
