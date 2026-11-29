"""
bo_nao.py – BỘ NÃO AI, LÕI NẶNG (xưởng Python) – giai đoạn 1: SINH SỔ NĂNG LỰC (tab NangLuc) và QUÉT LỆCH.   [28/11/2026]

Chạy qua trung_tam.py (có cổng phút):  python trung_tam.py bo_nao.py        (workflow bo_nao.yml)
Chạy thử không cần khoá:               python bo_nao.py --thu               (ghi nang_luc.json + nang_luc.md, không đụng Sheet)

Việc làm (CHỈ ĐỌC repo; ghi duy nhất tab NangLuc của Kho chung nếu có GOOGLE_CREDENTIALS + SHEET_ID):
  1. Dựng một dòng cho MỖI workflow từ ba nguồn có sẵn: .github/workflows/*.yml (lịch), trung_tam_dieu_phoi.json (NGAN_SACH_PHUT.viec),
     CAU_HINH_VIEC trong quota_phut.py (mặc định trong code). Không có nguồn thứ tư, không tính lại số nào.
  2. Thêm các bước phía Apps Script mà mẫu quy trình của BoNao.gs gọi (kiểm định lớp 1/2, chuẩn hoá, ngữ cảnh Kho chung), mỗi bước kèm nguồn bằng chứng.
  3. QUÉT LỆCH: workflow thiếu khai báo trong JSON; khai báo trong JSON mà không có workflow; workflow không qua trung_tam.py.
Lỗi ghi Sheet chỉ cảnh báo, không làm hỏng lượt chạy (nguyên tắc "phần phụ không làm hỏng việc chính").
Công tắc: BO_NAO_SINH=0 → bỏ qua cả lượt (thoát êm).
"""
import datetime as dt
import json
import os
import re
import sys

GOC = os.path.dirname(os.path.abspath(__file__))
THU_MUC_WF = os.path.join(GOC, ".github", "workflows")
TAB = "NangLuc"
TIEU_DE = ["maViec", "agent", "noiChay", "workflow", "lichGioVN", "mucQuanTrong", "loai", "phutToiDa", "khaiBao",
           "quaTrungTam", "nguonBangChung", "capNhat"]
TZ = dt.timezone(dt.timedelta(hours=7))

# Workflow (khóa chuẩn hoá) → agent chịu trách nhiệm. Theo bản đồ kiến trúc; việc chưa rõ để "Kho chung / chung".
AGENT_CUA_VIEC = {
    "tai_tai_lieu": "Tải tài liệu", "tim_kiem": "Tải tài liệu", "thu_drive": "Tải tài liệu", "van_ban": "Tải tài liệu",
    "bo_nao": "Bộ não", "doc_de": "Kho chung", "duyet_cau": "Kho chung", "tu_giai": "Kho chung", "cuu_loai": "Kho chung",
    "chi_muc_trung": "Kho chung", "cau_mau": "Kho chung", "gan_mo_ta_anh": "Kho chung", "quet_anh_cron": "Kho chung",
    "do_chat_luong": "Kho chung",
    "tao_de": "Tạo đề", "tron_de": "Tạo đề", "de_cuong": "Tạo đề", "chuyen_de": "Tạo đề", "kiem_dinh_de": "Tạo đề",
    "ve_hinh": "Tạo đề", "xuat_de": "Tạo đề", "xuat_word": "Tạo đề",
    "soan_giao_an": "Giáo án", "video": "Video", "phan_tich_de": "Khảo thí và phân tích",
    "canh_gac": "Hạ tầng", "quota_phut": "Hạ tầng", "quota_gemini": "Hạ tầng", "kiem_thu": "Hạ tầng",
}
NGOAI_TRUNG_TAM = {"do_chat_luong", "kiem_thu", "quota_gemini", "thu_drive"}   # theo quét kiem_tra_xuong.py

# Bước phía Apps Script / Bộ não mà mẫu quy trình gọi. Nguồn bằng chứng = tệp:hàm (đã đối chiếu với mã).
BUOC_APPS_SCRIPT = [
    ("kho_chung_ngu_canh", "Tạo đề", "Dựng ngữ cảnh: YCCĐ, câu mẫu Kho chung", ["3_Tao_de/Mã.gs:khoiTaoTrangThaiAgent"], "co"),
    ("kiem_dinh_lop1", "Meta", "Kiểm định lớp 1 ở agent con", ["0_Meta_agent/ChucNang.gs:lop1ChayMotLuot"], "co"),
    ("kiem_dinh_lop2", "Meta", "Kiểm định lớp 2 (quét 15 phút/lần)", ["0_Meta_agent/ChucNang.gs:kdQuet"], "co"),
    ("chuan_hoa_cong_thuc", "Meta", "Chuẩn hoá công thức và văn bản", ["0_Meta_agent/ChucNang.gs:chuanHoaNgay"], "co"),
    ("bo_nao_nghiem_thu", "Bộ não", "Nghiệm thu cấp nhiệm vụ (mô-đun 5, giai đoạn 3)", ["BoNao.gs (chưa viết)"], "ke_hoach"),
]


def chuan_hoa(ten):
    return re.sub(r"\.ya?ml$", "", str(ten)).lower().replace("-", "_")


def doc_workflow():
    """{khoa: {ten, lich: [giờ VN]}} – bỏ dòng cron đã bị chú thích."""
    kq = {}
    if not os.path.isdir(THU_MUC_WF):
        return kq
    for f in sorted(os.listdir(THU_MUC_WF)):
        if not f.endswith((".yml", ".yaml")):
            continue
        lich = []
        with open(os.path.join(THU_MUC_WF, f), encoding="utf-8") as fh:
            for dong in fh:
                s = dong.strip()
                if s.startswith("#"):
                    continue
                m = re.match(r"-?\s*cron:\s*['\"]([^'\"]+)['\"]", s)
                if m:
                    lich.append(cron_gio_vn(m.group(1)))
        kq[chuan_hoa(f)] = {"ten": f, "lich": lich}
    return kq


def cron_gio_vn(c):
    p = c.split()
    if len(p) < 2:
        return c
    if p[1].startswith("*/"):
        return "phút %s, mỗi %s giờ" % (p[0], p[1][2:])
    try:
        return "%02d:%02d" % ((int(p[1]) + 7) % 24, int(p[0]))
    except ValueError:
        return c


def doc_gan_trong_code(ten):
    """Đọc hằng số cấp tệp của quota_phut.py bằng ast (không import, tránh kéo thư viện). Không đọc được → None."""
    try:
        import ast
        with open(os.path.join(GOC, "quota_phut.py"), encoding="utf-8") as f:
            cay = ast.parse(f.read())
        for n in cay.body:
            if isinstance(n, ast.Assign) and any(getattr(t, "id", "") == ten for t in n.targets):
                return ast.literal_eval(n.value)
    except Exception as e:
        print("⚠️ [Bộ não]: không đọc được %s (%s)" % (ten, type(e).__name__), flush=True)
    return None


def doc_ngan_sach():
    """Khai báo trong JSON (nguồn chính) và mặc định trong code (CAU_HINH_VIEC)."""
    json_viec, code_viec = {}, {}
    try:
        with open(os.path.join(GOC, "trung_tam_dieu_phoi.json"), encoding="utf-8") as f:
            v = json.load(f).get("NGAN_SACH_PHUT", {}).get("viec", {})
        json_viec = {chuan_hoa(k): x for k, x in v.items() if not k.startswith("_") and isinstance(x, dict)}
    except Exception as e:
        print("⚠️ [Bộ não]: không đọc được trung_tam_dieu_phoi.json (%s)" % type(e).__name__, flush=True)
    cv = doc_gan_trong_code("CAU_HINH_VIEC")
    if isinstance(cv, dict):
        code_viec = {chuan_hoa(k): x for k, x in cv.items()}
    return json_viec, code_viec


# Việc chưa khai báo: lấy CAU_HINH_MAC_DINH_LA từ quota_phut.py (một nguồn sự thật); bản dưới chỉ là dự phòng khi không đọc được.
_MD = doc_gan_trong_code("CAU_HINH_MAC_DINH_LA")
MAC_DINH_LA = {k: _MD[k] for k in ("muc", "loai", "phut")} if isinstance(_MD, dict) and all(k in _MD for k in ("muc", "loai", "phut")) \
    else {"muc": 2, "loai": "dinh_ky", "phut": 30}


def sinh_nang_luc(bay_gio=None):
    """Trả (các dòng, danh sách cảnh báo lệch)."""
    bay_gio = bay_gio or dt.datetime.now(TZ)
    luc = bay_gio.isoformat(timespec="minutes")
    wf = doc_workflow()
    json_viec, code_viec = doc_ngan_sach()
    dong, canh_bao = [], []
    for khoa, w in sorted(wf.items()):
        if khoa in json_viec:
            c, kb, nguon = json_viec[khoa], "json", ["trung_tam_dieu_phoi.json:NGAN_SACH_PHUT.viec." + khoa]
        elif khoa in code_viec:
            c, kb, nguon = code_viec[khoa], "code", ["quota_phut.py:CAU_HINH_VIEC." + khoa]
            canh_bao.append("%s: chỉ khai báo trong code (quota_phut.py), chưa có trong trung_tam_dieu_phoi.json" % khoa)
        else:
            c, kb, nguon = MAC_DINH_LA, "mac_dinh", ["quota_phut.py:CAU_HINH_MAC_DINH_LA"]
            canh_bao.append("%s: chưa khai báo – đang dùng mặc định mức %s, %s, %s phút" % (khoa, c["muc"], c["loai"], c["phut"]))
        nguon.append(".github/workflows/" + w["ten"])
        dong.append({
            "maViec": khoa, "agent": AGENT_CUA_VIEC.get(khoa, "chưa phân loại"), "noiChay": "xuong_python", "workflow": w["ten"],
            "lichGioVN": ", ".join(w["lich"]) if w["lich"] else "theo yêu cầu", "mucQuanTrong": c.get("muc"), "loai": c.get("loai"),
            "phutToiDa": c.get("phut"), "khaiBao": kb, "quaTrungTam": "khong" if khoa in NGOAI_TRUNG_TAM else "co",
            "nguonBangChung": nguon, "capNhat": luc})
        if khoa not in AGENT_CUA_VIEC:
            canh_bao.append("%s: chưa có trong bản đồ AGENT_CUA_VIEC của bo_nao.py" % khoa)
    for khoa in sorted(set(json_viec) - set(wf)):
        canh_bao.append("%s: có khai báo ngân sách nhưng không có workflow tương ứng" % khoa)
    for ma, agent, mo_ta, nguon, tt in BUOC_APPS_SCRIPT:
        dong.append({"maViec": ma, "agent": agent, "noiChay": "apps_script", "workflow": "", "lichGioVN": "theo sự kiện",
                     "mucQuanTrong": "", "loai": mo_ta, "phutToiDa": 0, "khaiBao": tt, "quaTrungTam": "khong",
                     "nguonBangChung": nguon, "capNhat": luc})
    return dong, canh_bao


def ghi_tep(dong, canh_bao):
    with open(os.path.join(GOC, "nang_luc.json"), "w", encoding="utf-8") as f:
        json.dump({"capNhat": dt.datetime.now(TZ).isoformat(timespec="minutes"), "dong": dong, "canhBao": canh_bao}, f, ensure_ascii=False, indent=1)
    md = ["# Sổ năng lực (sinh tự động bởi bo_nao.py)", "", "| maViec | agent | nơi chạy | lịch (giờ VN) | mức | loại | phút tối đa | khai báo |", "|---|---|---|---|---|---|---|---|"]
    for d in dong:
        md.append("| %s | %s | %s | %s | %s | %s | %s | %s |" % (d["maViec"], d["agent"], d["noiChay"], d["lichGioVN"], d["mucQuanTrong"], d["loai"], d["phutToiDa"], d["khaiBao"]))
    md += ["", "## Cảnh báo lệch (%d)" % len(canh_bao)] + ["- " + c for c in canh_bao]
    with open(os.path.join(GOC, "nang_luc.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(md) + "\n")
    if os.environ.get("GITHUB_STEP_SUMMARY"):
        try:
            with open(os.environ["GITHUB_STEP_SUMMARY"], "a", encoding="utf-8") as f:
                f.write("\n".join(md) + "\n")
        except Exception:
            pass


def ghi_sheet(dong):
    """Ghi đè tab NangLuc. Mọi lỗi chỉ cảnh báo."""
    raw, sid = os.environ.get("GOOGLE_CREDENTIALS", "").strip(), os.environ.get("SHEET_ID", "").strip()
    if not (raw and sid):
        print("ℹ️ [Bộ não]: thiếu GOOGLE_CREDENTIALS/SHEET_ID – chỉ ghi nang_luc.json / nang_luc.md.", flush=True)
        return False
    try:
        import gspread
        from google.oauth2 import service_account
        cred = service_account.Credentials.from_service_account_info(
            json.loads(raw), scopes=["https://www.googleapis.com/auth/spreadsheets"])
        kho = gspread.authorize(cred).open_by_key(sid)
        try:
            ws = kho.worksheet(TAB)
        except gspread.WorksheetNotFound:
            ws = kho.add_worksheet(title=TAB, rows=max(60, len(dong) + 10), cols=len(TIEU_DE))
        bang = [TIEU_DE] + [[(" | ".join(d[k]) if isinstance(d[k], list) else d[k]) for k in TIEU_DE] for d in dong]
        ws.clear()
        ws.update(range_name="A1", values=bang)
        print("✅ [Bộ não]: đã ghi %d dòng vào tab %s." % (len(dong), TAB), flush=True)
        return True
    except Exception as e:
        print("⚠️ [Bộ não]: không ghi được tab %s (%s: %s). Việc chính không bị ảnh hưởng." % (TAB, type(e).__name__, str(e)[:120]), flush=True)
        return False


def main(argv=None):
    argv = argv or sys.argv[1:]
    if os.environ.get("BO_NAO_SINH", "1").strip() in ("0", "false", "tat"):
        print("ℹ️ [Bộ não]: BO_NAO_SINH tắt – bỏ qua.", flush=True)
        return 0
    dong, canh_bao = sinh_nang_luc()
    ghi_tep(dong, canh_bao)
    print("📋 [Bộ não]: %d dòng sổ năng lực, %d cảnh báo lệch." % (len(dong), len(canh_bao)), flush=True)
    for c in canh_bao:
        print("  - " + c, flush=True)
    if "--thu" not in argv:
        ghi_sheet(dong)
    return 0


if __name__ == "__main__":
    sys.exit(main())
