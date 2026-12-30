"""el_chung.py – LÕI CHUNG cho các việc E-learning của xưởng (chạy trên GitHub Actions)

Dùng chung cho elearning.py và các module el_*.py:
  1. Hằng số: loại việc, trạng thái kết quả, trạng thái dự án, phiên bản schema.
  2. kiem_goi_el(goi): kiểm gói việc E-learning, trả về DANH SÁCH mọi lỗi cùng lúc.
  3. KhoTep: đọc/ghi tệp theo ID trên Drive (tài khoản dịch vụ) – hoặc thư mục cục bộ
     khi đặt EL_CUC_BO=<thư mục> (dùng cho kiểm thử, không cần khoá).
  4. PhienEL: ghi tiến độ vào tệp ket_qua_*.json theo giao thức kết quả v2
     (CHO | DANG_LAM | XONG | LOI | HOAN), không ghi Drive dày hơn 20 giây/lần.

Biến môi trường cần: GOOGLE_CREDENTIALS (trung_tam.py đã chuẩn hoá), GOI_ID, KQ_ID.
Tuỳ chọn: EL_CUC_BO (chế độ cục bộ cho test).

Quy tắc giữ nguyên từ giao thức chung:
  - Tệp đích do thầy sở hữu: chỉ CẬP NHẬT (files().update), không tạo mới.
  - Tệp đích lỗi: đổi tên thêm tiền tố "(LỖI) " và ghi lí do vào mô tả.
  - phanTram không giảm, tối đa 99 khi đang làm; nhatKy giữ 300 dòng cuối.
[18/12/2026] Tạo mới cho Agent E-learning.
[18/12/2026] Đối chiếu repo thật: hằng số lấy từ giao_thuc.py (một nguồn sự thật); HOAN theo số phút chờ như
  giao_thuc.Phien.hoan; lỗi tạm (503/quá tải) nhận diện như phan_tich_de.la_loi_tam; đồng hồ đọc THOI_GIAN_TOI_DA_PHUT
  (trung_tam.py hạ trần theo quota_phut). PhienEL giữ riêng vì cần chạy cả trên thư mục cục bộ (EL_CUC_BO) khi kiểm thử.
"""
import hashlib
import json
import os
import time
from datetime import datetime, timedelta, timezone

try:   # giao_thuc.py chỉ dùng thư viện chuẩn → luôn nạp được
    from giao_thuc import KHOANG_GHI_GIAY, NHAT_KY_TOI_DA, TRANG_THAI as TRANG_THAI_KQ
except ImportError:  # chạy tách khỏi repo xưởng (kiểm thử riêng)
    KHOANG_GHI_GIAY, NHAT_KY_TOI_DA, TRANG_THAI_KQ = 20, 300, ("CHO", "DANG_LAM", "XONG", "LOI", "HOAN")

TZ = timezone(timedelta(hours=7))
PHIEN_BAN_GOI = 2
PHIEN_BAN_SCHEMA = 1

LOAI_VIEC = (
    "el_phan_tich",   # đọc DOCX -> cấu trúc giáo án + cảnh báo
    "el_nang_cap",    # cấu trúc -> danh sách thay đổi đề xuất + báo cáo
    "el_ap_dung",     # quyết định duyệt -> DOCX nâng cấp + dữ liệu giáo án đã duyệt
    "el_storyboard",  # giáo án đã duyệt -> storyboard theo màn hình
    "el_lab",         # [18/12/2026] v2.0: phòng thí nghiệm ảo (AI thiết kế hoặc mẫu)
    "el_cau_hoi",     # [18/12/2026] v2.0: AI soạn câu hỏi cho ngân hàng (có giải độc lập)
    "el_video",       # [18/12/2026] video mô phỏng (dựng bằng code) có điểm dừng câu hỏi
    "el_giong_doc",   # [18/12/2026] lời giảng: AI viết kịch bản nói + đọc thành MP3 cho từng màn
    "el_hoc_lieu",    # [18/12/2026] học liệu ảnh/sơ đồ còn thiếu tệp -> PNG (vẽ bằng code / ảnh tự do / ảnh AI)
    "el_kiem_dinh",   # storyboard -> báo cáo kiểm định + điểm
    "el_xuat_ban",    # storyboard đạt -> gói HTML5 / SCORM 1.2
)

# vào (ID tệp nguồn) và đích (ID tệp Apps Script tạo sẵn) bắt buộc cho từng loại
YEU_CAU_VAO = {
    "el_phan_tich": ("docxGoc",),
    "el_nang_cap": ("phanTich",),
    "el_ap_dung": ("docxGoc", "phanTich", "deXuat"),
    "el_storyboard": ("giaoAnDuyet",),
    "el_hoc_lieu": ("storyboard",),
    "el_giong_doc": ("storyboard",),
    "el_video": ("storyboard",),
    "el_cau_hoi": ("nguon",),
    "el_lab": ("storyboard",),
    "el_kiem_dinh": ("storyboard",),
    "el_xuat_ban": ("storyboard", "kiemDinh"),
}
YEU_CAU_DICH = {
    "el_phan_tich": ("phanTich",),
    "el_nang_cap": ("deXuat",),
    "el_ap_dung": ("docxNangCap", "giaoAnDuyet"),
    "el_storyboard": ("storyboard",),
    "el_video": (),      # tuỳ danh sách
    "el_cau_hoi": ("cauHoi",),
    "el_lab": ("lab",),
    "el_giong_doc": (),  # tuỳ danh sách: thamSo.ds[i].khoa -> dich[khoa]
    "el_hoc_lieu": (),   # tuỳ danh sách: thamSo.ds[i].khoa -> dich[khoa]
    "el_kiem_dinh": ("kiemDinh",),
    "el_xuat_ban": (),  # tuỳ định dạng: html5Zip / scormZip
}

CHE_DO_NANG_CAP = ("ra_soat", "co_kiem_soat", "chuyen_sau")
DINH_DANG_XUAT = ("html5", "scorm12")


# Trạng thái dự án (mục 9.1 đề xuất) – Apps Script giữ, xưởng chỉ đọc để kiểm cổng
TRANG_THAI_DU_AN = (
    "BAN_NHAP", "DANG_PHAN_TICH", "CHO_DUYET_GIAO_AN", "DA_DUYET_GIAO_AN",
    "DANG_TAO_BAI_GIANG", "DANG_BIEN_TAP", "CHO_KIEM_DINH", "DAT_KIEM_DINH",
    "DA_XUAT_BAN", "THAT_BAI",
)

MIME_JSON = "application/json"
MIME_DOCX = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
MIME_ZIP = "application/zip"


class LoiGoi(ValueError):
    """Gói việc không hợp lệ (đã gom đủ mọi lỗi)."""


def dang_bat(ten):
    """[29/12/2026] Công tắc từng phần nâng cấp, không cần sửa mã: GitHub > Settings > Secrets and variables > Actions > Variables > EL_TAT.
    EL_TAT = "tat_ca" (về hành vi trước 29/12) hoặc danh sách cách nhau dấu phẩy: soat_hinh, so_do_thay_anh, soat_noi_dung, don_hoc_lieu, sua_khoa."""
    tat = {x.strip() for x in os.environ.get("EL_TAT", "").lower().split(",")}
    return not ({"tat_ca", ten} & tat)


def an_toan(ten, ham, du_phong):
    """Chạy một phần nâng cấp: đang tắt hoặc gặp lỗi bất ngờ thì dùng du_phong, việc chính vẫn chạy như bản cũ."""
    if not dang_bat(ten):
        return du_phong
    try:
        return ham()
    except Exception as e:  # noqa: BLE001 – phần phụ không được làm hỏng việc chính
        print(f"  [bỏ qua lỗi] phần nâng cấp '{ten}': {type(e).__name__}: {str(e)[:160]}", flush=True)
        return du_phong


class HetHanMuc(RuntimeError):
    """Hết hạn mức AI – lượt dừng, Apps Script gửi lại sau hoanDen (mặc định 60 phút như phan_tich_de.py)."""

    def __init__(self, thong_diep, hoan_den=None, phut_cho=60):
        super().__init__(thong_diep)
        self.hoan_den = hoan_den
        self.phut_cho = phut_cho


_DAU_LOI_TAM = ("503", "502", "504", "high demand", "unavailable", "overloaded", "timed out", "timeout",
                "connection reset", "temporarily")


def la_loi_tam(e):
    """Cùng luật phan_tich_de.la_loi_tam: lỗi quá tải/mạng tạm thời của Gemini, không phải lỗi dữ liệu."""
    t = (type(e).__name__ + " " + str(e)).lower()
    return any(k in t for k in _DAU_LOI_TAM)


class DaHuy(RuntimeError):
    """[18/12/2026] Giáo viên đã huỷ việc (Apps Script ghi trangThai HUY vào tệp kết quả) – dừng, không ghi đè."""


class KhoaHong(RuntimeError):
    """Khoá API hỏng/thu hồi."""


def bay_gio():
    return datetime.now(TZ)


def bay_gio_iso():
    return bay_gio().isoformat(timespec="seconds")


def md5_bytes(du_lieu):
    return hashlib.md5(du_lieu).hexdigest()


def bam_ngan(*phan):
    h = hashlib.sha256()
    for p in phan:
        if not isinstance(p, (bytes, bytearray)):
            p = json.dumps(p, ensure_ascii=False, sort_keys=True).encode("utf-8")
        h.update(p)
    return h.hexdigest()[:12]


def _nap(ten):
    """Nạp module tuỳ chọn; lỗi thì trả None và in cảnh báo (không làm sập việc chính)."""
    try:
        return __import__(ten)
    except ImportError as e:
        print(f"[cảnh báo] không nạp được module tuỳ chọn {ten}: {e}", flush=True)
        return None


# ---------------------------------------------------------------- kiểm gói
def kiem_goi_el(goi):
    """Trả về danh sách lỗi (rỗng = hợp lệ). Báo mọi lỗi cùng lúc."""
    loi = []
    if not isinstance(goi, dict):
        return ["Gói không phải đối tượng JSON."]
    if goi.get("phienBan") != PHIEN_BAN_GOI:
        loi.append(f"phienBan phải là {PHIEN_BAN_GOI} (đang là {goi.get('phienBan')!r}).")
    loai = goi.get("loai")
    if loai not in LOAI_VIEC:
        loi.append(f"loai '{loai}' không thuộc {', '.join(LOAI_VIEC)}.")
    for k in ("ma", "maDuAn"):
        if not str(goi.get(k) or "").strip():
            loi.append(f"Thiếu '{k}'.")
    vao = goi.get("vao") or {}
    dich = goi.get("dich") or {}
    if not isinstance(vao, dict):
        loi.append("'vao' phải là đối tượng.")
        vao = {}
    if not isinstance(dich, dict):
        loi.append("'dich' phải là đối tượng.")
        dich = {}
    if loai in YEU_CAU_VAO:
        for k in YEU_CAU_VAO[loai]:
            if not vao.get(k):
                loi.append(f"Thiếu vao.{k} cho việc {loai}.")
        for k in YEU_CAU_DICH[loai]:
            if not dich.get(k):
                loi.append(f"Thiếu dich.{k} cho việc {loai}.")
    ts = goi.get("thamSo") or {}
    if loai == "el_nang_cap" and ts.get("cheDo", "co_kiem_soat") not in CHE_DO_NANG_CAP:
        loi.append(f"thamSo.cheDo phải thuộc {CHE_DO_NANG_CAP}.")
    if loai in ("el_hoc_lieu", "el_giong_doc", "el_video"):
        ds = ts.get("ds")
        if not isinstance(ds, list) or not ds:
            loi.append("thamSo.ds phải là danh sách học liệu cần tạo (không rỗng).")
        else:
            for i, m in enumerate(ds):
                if not isinstance(m, dict) or not m.get("khoa") or not dich.get(m.get("khoa")):
                    loi.append(f"thamSo.ds[{i}] thiếu khoa hoặc dich tương ứng.")
                elif loai == "el_hoc_lieu" and not m.get("hlId"):
                    loi.append(f"thamSo.ds[{i}] thiếu hlId.")
                elif loai != "el_video" and not m.get("manHinh"):
                    loi.append(f"thamSo.ds[{i}] thiếu manHinh.")
    if loai == "el_xuat_ban":
        dd = ts.get("dinhDang") or []
        if not dd or any(d not in DINH_DANG_XUAT for d in dd):
            loi.append(f"thamSo.dinhDang phải là danh sách con của {DINH_DANG_XUAT}.")
        for d in dd:
            khoa = "html5Zip" if d == "html5" else "scormZip"
            if d in DINH_DANG_XUAT and not dich.get(khoa):
                loi.append(f"Thiếu dich.{khoa} cho định dạng {d}.")
        xn = ts.get("xacNhanGV") or {}
        if not (xn.get("email") and xn.get("luc")):
            loi.append("Xuất bản cần thamSo.xacNhanGV {email, luc} – giáo viên chưa xác nhận.")
    return loi


# ---------------------------------------------------------------- kho tệp
class KhoTep:
    """Đọc/ghi tệp theo ID. Drive thật hoặc thư mục cục bộ (EL_CUC_BO)."""

    def __init__(self, thu_muc_cuc_bo=None):
        self.cuc_bo = thu_muc_cuc_bo or os.environ.get("EL_CUC_BO") or None
        self._dv = None

    # -- Drive
    def _drive(self):
        if self._dv is None:
            # nạp muộn để module chạy được khi chưa cài thư viện Google
            from google.oauth2 import service_account
            from googleapiclient.discovery import build
            thong_tin = os.environ.get("GOOGLE_CREDENTIALS", "")
            if not thong_tin:
                raise RuntimeError("Thiếu GOOGLE_CREDENTIALS (chạy qua trung_tam.py).")
            cred = service_account.Credentials.from_service_account_info(
                json.loads(thong_tin), scopes=["https://www.googleapis.com/auth/drive"])
            self._dv = build("drive", "v3", credentials=cred, cache_discovery=False)
        return self._dv

    def _duong_dan(self, ma):
        return os.path.join(self.cuc_bo, ma)

    def doc(self, ma):
        if self.cuc_bo:
            with open(self._duong_dan(ma), "rb") as f:
                return f.read()
        from googleapiclient.http import MediaIoBaseDownload
        import io
        yc = self._drive().files().get_media(fileId=ma, supportsAllDrives=True)
        buf = io.BytesIO()
        tai = MediaIoBaseDownload(buf, yc)
        xong = False
        while not xong:
            _, xong = tai.next_chunk()
        return buf.getvalue()

    def doc_json(self, ma, mac_dinh=None):
        du_lieu = self.doc(ma)
        if not du_lieu.strip():
            return mac_dinh
        return json.loads(du_lieu.decode("utf-8-sig"))

    def ghi(self, ma, du_lieu, mime):
        """Chỉ cập nhật tệp đã có (Apps Script tạo sẵn)."""
        if isinstance(du_lieu, str):
            du_lieu = du_lieu.encode("utf-8")
        if self.cuc_bo:
            p = self._duong_dan(ma)
            if not os.path.exists(p):
                raise FileNotFoundError(f"Tệp đích {ma} chưa được tạo sẵn (không được tạo mới).")
            with open(p, "wb") as f:
                f.write(du_lieu)
            return
        from googleapiclient.http import MediaInMemoryUpload
        self._drive().files().update(
            fileId=ma, media_body=MediaInMemoryUpload(du_lieu, mimetype=mime, resumable=False),
            supportsAllDrives=True).execute()

    def ghi_json(self, ma, obj):
        self.ghi(ma, json.dumps(obj, ensure_ascii=False, indent=1), MIME_JSON)

    def danh_dau_loi(self, ma, li_do):
        """Đổi tên thêm '(LỖI) ' + ghi lí do vào mô tả để thầy thấy."""
        li_do = str(li_do)[:900]
        if self.cuc_bo:
            with open(self._duong_dan(ma) + ".LOI.txt", "w", encoding="utf-8") as f:
                f.write(li_do)
            return
        try:
            dv = self._drive()
            ten = dv.files().get(fileId=ma, fields="name", supportsAllDrives=True).execute()["name"]
            if not ten.startswith("(LỖI) "):
                ten = "(LỖI) " + ten
            dv.files().update(fileId=ma, body={"name": ten, "description": li_do},
                              supportsAllDrives=True).execute()
        except Exception as e:  # noqa: BLE001 – việc phụ, không làm sập luồng báo lỗi
            print(f"[cảnh báo] không đánh dấu lỗi được tệp {ma}: {e}", flush=True)


# ---------------------------------------------------------------- phiên ghi kết quả
class PhienEL:
    """Ghi tiến độ vào ket_qua_*.json theo giao thức kết quả v2."""

    GIAN_CACH = KHOANG_GHI_GIAY  # giây – không ghi Drive dày hơn (giao_thuc.KHOANG_GHI_GIAY)

    def __init__(self, kho, kq_id, goi):
        self.kho = kho
        self.kq_id = kq_id
        self._lan_ghi = 0.0
        cu = {}
        if kq_id:
            try:
                cu = kho.doc_json(kq_id, {}) or {}
            except (OSError, ValueError) as e:
                print(f"[cảnh báo] không đọc được kết quả cũ: {e}", flush=True)
        self.kq = {
            "phienBan": PHIEN_BAN_GOI, "loai": goi.get("loai"), "ma": goi.get("ma"),
            "maDuAn": goi.get("maDuAn"), "khoaLap": goi.get("khoaLap"),
            "trangThai": "DANG_LAM", "buoc": "", "phanTram": 0,
            "luot": int(cu.get("luot") or 0) + 1, "nhatKy": list(cu.get("nhatKy") or [])[-NHAT_KY_TOI_DA:],
            "canhBao": [], "model": "", "tomTat": "", "tep": {}, "loi": "",
            "luc": bay_gio_iso(), "tienDo": cu.get("tienDo") or {},
        }
        self.ket_qua_cu = cu

    def da_xong_cung_khoa(self):
        """Idempotency: lượt trước đã XONG với cùng khoaLap -> không làm lại."""
        cu = self.ket_qua_cu
        return (cu.get("trangThai") == "XONG" and cu.get("khoaLap")
                and cu.get("khoaLap") == self.kq.get("khoaLap"))

    def nhat_ky(self, buoc, chi_tiet=""):
        t = bay_gio().strftime("%H:%M:%S")
        self.kq["nhatKy"].append({"t": t, "b": str(buoc)[:80], "c": str(chi_tiet)[:400]})
        self.kq["nhatKy"] = self.kq["nhatKy"][-NHAT_KY_TOI_DA:]
        print(f"[{t}] {buoc} {chi_tiet}", flush=True)

    def buoc(self, ten, phan_tram, chi_tiet=""):
        self.kq["buoc"] = ten
        self.kq["phanTram"] = max(self.kq["phanTram"], min(99, int(phan_tram)))
        self.nhat_ky(ten, chi_tiet)
        self.ghi()

    def canh_bao(self, noi_dung):
        if noi_dung not in self.kq["canhBao"]:
            self.kq["canhBao"].append(noi_dung)
        self.nhat_ky("cảnh báo", noi_dung)

    def kiem_huy(self):
        """Đọc tệp kết quả: Apps Script đã ghi HUY -> ném DaHuy (dừng sạch, không ghi đè)."""
        if not self.kq_id:
            return
        try:
            hien = self.kho.doc_json(self.kq_id, {}) or {}
        except (OSError, ValueError):
            return
        if hien.get("trangThai") == "HUY":
            raise DaHuy("Giáo viên đã huỷ việc.")

    def ghi(self, ep=False):
        if not self.kq_id:
            return
        now = time.time()
        if not ep and now - self._lan_ghi < self.GIAN_CACH:
            return
        if not ep:
            self.kiem_huy()
        self.kq["luc"] = bay_gio_iso()
        try:
            self.kho.ghi_json(self.kq_id, self.kq)
            self._lan_ghi = now
        except Exception as e:  # noqa: BLE001 – ghi tiến độ là việc phụ
            print(f"[cảnh báo] ghi tiến độ lỗi: {e}", flush=True)
            if ep:
                raise

    def xong(self, tom_tat, tep=None):
        self.kq.update(trangThai="XONG", phanTram=100, tomTat=tom_tat, tep=tep or {}, loi="")
        self.nhat_ky("xong", tom_tat)
        self.ghi(ep=True)

    def loi(self, thong_diep):
        self.kq.update(trangThai="LOI", loi=str(thong_diep)[:2000])
        self.nhat_ky("lỗi", thong_diep)
        self.ghi(ep=True)

    def hoan(self, thong_diep, hoan_den=None, phut_cho=60):
        if not hoan_den:
            hoan_den = (bay_gio() + timedelta(minutes=phut_cho)).isoformat(timespec="seconds")
        self.kq.update(trangThai="HOAN", hoanDen=hoan_den, loi=str(thong_diep)[:500])
        self.nhat_ky("hoãn", f"{thong_diep} – thử lại sau {hoan_den}")
        self.ghi(ep=True)


class DongHo:
    """Tự kiểm thời gian để dừng sớm. Trần lấy từ THOI_GIAN_TOI_DA_PHUT (trung_tam.py đặt theo quota_phut)."""

    def __init__(self, toi_da_giay=None):
        self.bat_dau = time.time()
        if toi_da_giay is None:
            try:
                toi_da_giay = float(os.environ.get("THOI_GIAN_TOI_DA_PHUT") or 40) * 60
            except ValueError:
                toi_da_giay = 40 * 60
        self.toi_da = toi_da_giay

    def con_gio(self, can_giay=0):
        return time.time() - self.bat_dau + can_giay < self.toi_da
