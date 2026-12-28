"""
suc_khoe.py – XUẤT TRẠNG THÁI THẬT CỦA 11 AGENT ra suc_khoe_agent.json cho trang điều khiển index.html.   [26/12/2026]

CHỈ ĐỌC tab Agent của Kho chung (Tên agent | … | D: chu kì tối đa (giờ) | E: lần chạy tốt cuối | F: lần lỗi cuối | G: ghi chú), không ghi gì vào Sheet,
không đụng agent con nào. Cách xét giống canh_gac.py (dùng chung doc_ngay, DU_PHONG_GIO, NGAY_LOI_GAN_DAY):
  tot = chạy đúng nhịp · chua_tot = quá chu kì tối đa hoặc lần gần nhất bị lỗi trong 2 ngày · chua_ro = không có dòng / chưa từng ghi nhịp.
Tệp công khai nên chỉ ghi tên agent, trạng thái, giờ và lí do chung; KHÔNG chép nội dung cột Ghi chú.
Gọi từ xuat_de.py (Xuat_de.yml, quet-anh-cron.yml). Tắt: công tắc CONG_TAC.SUC_KHOE_AGENT = false trong trung_tam_dieu_phoi.json.
Ghép nhầm / không ghép được dòng: ghi tên đúng ở cột A tab Agent vào SUC_KHOE_AGENT của trung_tam_dieu_phoi.json, ví dụ {"4": "Agent tải tài liệu"}.
"""
import datetime as dt, json, os, re, unicodedata

import canh_gac as CG

TEP = os.environ.get("SUC_KHOE_JSON", "suc_khoe_agent.json")
# số hiệu → (tên hiện, mẫu nhận tên ở cột A sau khi bỏ dấu). Xét theo thứ tự này; dòng "Xưởng …" không tính cho agent con.
AGENT = ((7, "Meta-Agent", r"\bmeta\b"), (6, "Bảo vệ & Sao lưu", r"sao luu|bao ve|backup"), (9, "Video bài giảng", r"\bvideo\b"),
         (8, "Nghiên cứu & Sáng kiến", r"khkt|skkn|nghien cuu|sang kien"), (5, "STEM & Thí nghiệm", r"\bstem\b|thi nghiem"), (3, "Ôn thi HSG", r"\bhsg\b|hoc sinh gioi"),
         (2, "Giáo án", r"giao an|bai day|khbd"), (4, "Thu thập tài liệu", r"tai tai lieu|thu thap|download"), (0, "Kho chung", r"kho chung"),
         (10, "E-learning", r"e ?learning"),          # [28/12/2026] xét trước Khảo thí; dòng của agent trên Apps Script
         (1, "Khảo thí & Ôn tập", r"tao de|khao thi|ra de|on tap"))
# [28/12/2026] agent 10 chưa có dòng riêng thì lấy dòng nhịp của xưởng (elearning.py tự ghi sau mỗi lượt)
DONG_XUONG = {10: "xuong e learning python"}


def khong_dau(s):
    s = unicodedata.normalize("NFD", str(s or "").lower().replace("đ", "d"))
    return re.sub(r"[\W_]+", " ", "".join(c for c in s if unicodedata.category(c) != "Mn")).strip()


def xet(r, bay):
    """Một dòng tab Agent → (trạng thái, lí do ngắn, lần chạy tốt cuối dạng ISO hoặc None, hạn ISO hoặc None)."""
    r = (list(r) + [""] * 8)[:8]
    chu_ki = float(str(r[3]).strip().replace(",", ".")) if re.match(r"^\d+([.,]\d+)?$", str(r[3]).strip()) else 0
    if r[0].strip() in CG.CHAY_THEO_YEU_CAU: chu_ki = 0
    ok, loi = CG.doc_ngay(r[4]), CG.doc_ngay(r[5])
    iso = ok.isoformat() if ok else None
    han = (ok + dt.timedelta(hours=chu_ki + CG.DU_PHONG_GIO)).isoformat() if ok and chu_ki else None
    if loi and (not ok or loi >= ok) and (bay - loi).total_seconds() < CG.NGAY_LOI_GAN_DAY * 86400:
        if not re.search(r"HET_LUOT|429|quota", str(r[6]), re.I): return "chua_tot", "lần chạy gần nhất bị lỗi", iso, han
    if not ok:
        return ("chua_tot", "chưa có lần chạy tốt nào", None, None) if chu_ki else ("chua_ro", "chưa ghi nhịp chạy", None, None)
    if chu_ki and (bay - ok).total_seconds() / 3600 > chu_ki + CG.DU_PHONG_GIO:
        return "chua_tot", "quá chu kì %g giờ" % chu_ki, iso, han
    return "tot", "đúng nhịp" if chu_ki else "chạy theo yêu cầu", iso, han


def lap(dong, bay, chi_dinh=None):
    """dong = get_all_values() của tab Agent → dict ghi ra tệp. Nhiều dòng cùng khớp một agent thì lấy tình trạng xấu nhất."""
    hang = [r for r in dong[1:] if r and str(r[0]).strip()]
    chi_dinh = {str(k): khong_dau(v) for k, v in (chi_dinh or {}).items() if str(v).strip()}
    da_dung, ra = set(), {}
    for so, _, _ in AGENT:                                                        # tên chỉ định rõ được xét trước
        if str(so) in chi_dinh:
            ra[so] = [i for i, r in enumerate(hang) if khong_dau(r[0]) == chi_dinh[str(so)]]
            da_dung |= set(ra[so])
    for so, _, mau in AGENT:
        if so in ra: continue
        ra[so] = [i for i, r in enumerate(hang) if i not in da_dung and not khong_dau(r[0]).startswith("xuong ") and re.search(mau, khong_dau(r[0]))]
        if not ra[so] and so in DONG_XUONG: ra[so] = [i for i, r in enumerate(hang) if khong_dau(r[0]) == DONG_XUONG[so]]
        da_dung |= set(ra[so])
    kq = []
    for so, ten, _ in sorted(AGENT):
        cac = [xet(hang[i], bay) for i in ra[so]] or [("chua_ro", "không thấy dòng của agent trong tab Agent", None, None)]
        tt, ly, ok, han = min(cac, key=lambda x: ("chua_tot", "chua_ro", "tot").index(x[0]))
        kq.append({"so": so, "ten": ten, "trang_thai": tt, "ly_do": ly, "chay_tot_cuoi": ok, "han": han})
    return {"cap_nhat": bay.isoformat(timespec="seconds"), "agent": kq}


def xuat(kho, duong_dan=None):
    if not CG.cong_tac_bat("SUC_KHOE_AGENT"):
        print("ℹ️ Công tắc SUC_KHOE_AGENT đang tắt – không xuất trạng thái agent.", flush=True)
        return None
    try:
        with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "trung_tam_dieu_phoi.json"), encoding="utf-8") as f:
            chi_dinh = json.load(f).get("SUC_KHOE_AGENT") or {}
    except Exception:
        chi_dinh = {}
    d = lap(kho.worksheet("Agent").get_all_values(), dt.datetime.now(CG.TZ), chi_dinh)
    tam = (duong_dan or TEP) + ".tam"
    with open(tam, "w", encoding="utf-8") as f:
        json.dump(d, f, ensure_ascii=False, indent=2)
    os.replace(tam, duong_dan or TEP)
    print("🩺 Đã xuất trạng thái agent: " + "; ".join("%d. %s = %s (%s)" % (a["so"], a["ten"], a["trang_thai"], a["ly_do"]) for a in d["agent"]), flush=True)
    return d
