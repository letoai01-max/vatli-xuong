"""
tai_thang.py – XƯỞNG TẢI THẲNG TÀI LIỆU VÀO DRIVE CỦA THẦY.   [30/12/2026]

Tài khoản dịch vụ không có dung lượng Drive nên không tạo được tệp. Vì vậy Apps Script (XuongTaiThang.gs) tạo sẵn tệp RỖNG
trong thư mục _Cho_xuong và ghi mã vào tab TepRong; xưởng tải tài liệu rồi GHI ĐÈ vào tệp rỗng. Mỗi giờ Apps Script xếp tệp về đúng thư mục.

Thứ tự kiểm tra giống download_document_ của agent: trùng URL → tải an toàn → đúng định dạng → môn, phạm vi → trùng MD5 → quét macro/JavaScript → ghi → đọc lại đối chiếu.
Ghi tab DaTai đúng 13 cột như agent, nên Thư viện, Bản đồ, xưởng đọc đề… dùng tiếp như cũ.

KHÔNG BẬT ĐƯỢC THÌ CHẠY NHƯ CŨ: chưa có tab TepRong, hết tệp rỗng, công tắc tắt → link nằm lại "Chờ" cho Apps Script tải.
Tắt: CONG_TAC.TAI_THANG_VAO_DRIVE = false trong trung_tam_dieu_phoi.json.
"""
import hashlib
import io
import ipaddress
import json
import os
import re
import socket
import time
from urllib.parse import urljoin, urlsplit

import requests

TAB_TEP_RONG = "TepRong"           # ID | Trạng thái | Lúc | Thư mục đích | Tên tệp
TRONG, DANG_GHI, CHO_XEP = "Trống", "Đang ghi", "Chờ xếp"
DANG_TAI = "Xưởng đang tải"         # trạng thái ở SanSangTai: Apps Script chỉ nhận "Chờ"/"Lỗi" nên không tranh việc
SO_LAN_TAI_TOI_DA = 3               # bằng TaiTuSanSang.gs
MB_TOI_DA = 35                      # bằng AT.MB_TOI_DA của agent
CHUYEN_HUONG_TOI_DA = 5
NHIP_GIAY = 12                      # tối thiểu mỗi tệp: các xưởng dùng chung hạn mức Google Sheets 60 lần ghi/phút, chừa phần cho việc khác
MIME = {"pdf": "application/pdf", "docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        "xlsx": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        "pptx": "application/vnd.openxmlformats-officedocument.presentationml.presentation", "zip": "application/zip",
        "doc": "application/msword", "xls": "application/vnd.ms-excel", "ppt": "application/vnd.ms-powerpoint",
        "rar": "application/vnd.rar", "7z": "application/x-7z-compressed", "jpg": "image/jpeg", "png": "image/png"}


class LoiTai(Exception):
    pass


def cong_tac():
    try:
        with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "trung_tam_dieu_phoi.json"), encoding="utf-8-sig") as f:
            return bool(json.load(f).get("CONG_TAC", {}).get("TAI_THANG_VAO_DRIVE", True))
    except Exception:
        return True


# ---------------- tải an toàn ----------------
def url_an_toan(url):
    """Chỉ http/https, cổng web thường, và mọi địa chỉ IP của tên miền đều là IP công khai."""
    u = urlsplit(str(url))
    if u.scheme not in ("http", "https") or not u.hostname or u.username or u.password:
        raise LoiTai("Địa chỉ không hợp lệ.")
    try:
        cong = u.port or (443 if u.scheme == "https" else 80)
    except ValueError:
        raise LoiTai("Cổng không hợp lệ.")
    if cong not in (80, 443, 8080, 8443):
        raise LoiTai("Cổng %d không được phép." % cong)
    try:
        ds = {x[4][0].split("%")[0] for x in socket.getaddrinfo(u.hostname, cong, type=socket.SOCK_STREAM)}
    except OSError:
        raise LoiTai("Không tìm thấy máy chủ %s." % u.hostname)
    if not ds or any(not ipaddress.ip_address(i).is_global for i in ds):
        raise LoiTai("Tên miền trỏ về mạng nội bộ.")


def _mo(url, dau):
    for _ in range(CHUYEN_HUONG_TOI_DA + 1):
        url_an_toan(url)
        r = requests.get(url, headers=dau, stream=True, timeout=(10, 40), allow_redirects=False)
        if r.is_redirect or (300 <= r.status_code < 400 and r.headers.get("Location")):
            url = urljoin(url, r.headers["Location"])
            r.close()
            continue
        return r, url
    raise LoiTai("Chuyển hướng quá %d lần." % CHUYEN_HUONG_TOI_DA)


def tai_byte(url, dau):
    """Trả (bytes, url cuối). Ném LoiTai khi không tải trọn được tệp."""
    toi_da = MB_TOI_DA * 1048576
    ds = [url]
    m = re.match(r"https://drive\.google\.com/uc\?export=download&id=([\w-]+)", url)
    if m:                                             # tệp Drive lớn trả trang cảnh báo: xin lại ở địa chỉ tải của chính Google
        ds.append("https://drive.usercontent.google.com/download?export=download&confirm=t&id=" + m.group(1))
    loi = "Không tải được."
    for u in ds:
        r, cuoi = _mo(u, dau)
        with r:
            if r.status_code >= 400:
                raise LoiTai("HTTP %d" % r.status_code)
            if "text/html" in r.headers.get("Content-Type", "").lower():
                loi = "Link trả về trang web (HTML), không phải tệp."
                continue
            dai = r.headers.get("Content-Length", "")
            if dai.isdigit() and int(dai) > toi_da:
                raise LoiTai("Tệp %d MB, vượt giới hạn %d MB." % (int(dai) // 1048576, MB_TOI_DA))
            b, het = bytearray(), time.time() + 240
            for khoi in r.iter_content(256 * 1024):
                b += khoi
                if len(b) > toi_da:
                    raise LoiTai("Tệp vượt giới hạn %d MB." % MB_TOI_DA)
                if time.time() > het:
                    raise LoiTai("Nguồn gửi quá chậm.")
            if dai.isdigit() and not r.headers.get("Content-Encoding") and len(b) != int(dai):
                raise LoiTai("Tải chưa trọn (%d/%s byte)." % (len(b), dai))
            return bytes(b), cuoi
    raise LoiTai(loi)


# ---------------- quét nội dung (cùng luật atQuetTep_) ----------------
def quet_tep(b, loai):
    """Trả (nghi, canh_bao, duoi). Chỉ đọc byte, không mở, không chạy tệp."""
    nghi, canh_bao, duoi = [], [], {"pdf": "pdf", "rar": "rar", "7z": "7z", "jpg": "jpg", "png": "png"}.get(loai, "")
    if loai == "pdf":
        if re.search(rb"/JavaScript\b", b):
            nghi.append("PDF chứa JavaScript")
        if re.search(rb"/Launch\b", b):
            nghi.append("PDF có lệnh mở chương trình")
        if b"%%EOF" not in b[-2048:]:
            canh_bao.append("PDF có thể tải chưa trọn")
        if re.search(rb"/Encrypt\b", b):
            canh_bao.append("PDF có đặt mật khẩu hoặc giới hạn quyền")
    elif loai == "zip":
        duoi = "docx" if b"word/document.xml" in b else "xlsx" if b"xl/workbook.xml" in b else "pptx" if b"ppt/presentation.xml" in b else "zip"
        if b"vbaProject.bin" in b:
            nghi.append("Tệp Office chứa macro")
        if re.search(rb"PK\x01\x02[\s\S]{42}[^\x00-\x1f]{1,200}?\.(?:exe|scr|bat|cmd|com|vbs|vbe|js|jse|wsf|ps1|msi|hta|lnk|jar|dll)(?=PK|\x00|[^\w.\-])", b, re.I):
            nghi.append("Gói nén chứa tệp chạy được")
        if b"PK\x05\x06" not in b and b"PK\x06\x06" not in b:
            canh_bao.append("Tệp nén có thể tải chưa trọn")
    elif loai == "office-cu":
        if "_VBA_PROJECT".encode("utf-16-le") in b or b"_VBA_PROJECT" in b:
            nghi.append("Tệp Office đời cũ chứa macro")
        duoi = "xls" if "Workbook".encode("utf-16-le") in b else "ppt" if "PowerPoint".encode("utf-16-le") in b else "doc"
    return nghi, canh_bao, duoi


def ket_noi_drive():
    from google.oauth2 import service_account
    from googleapiclient.discovery import build
    cred = service_account.Credentials.from_service_account_info(
        json.loads(os.environ["GOOGLE_CREDENTIALS"]), scopes=["https://www.googleapis.com/auth/drive"])
    return build("drive", "v3", credentials=cred, cache_discovery=False)


class TaiThang:
    """Một lượt tải thẳng. T = mô-đun tai_tai_lieu (bộ lọc, chuẩn hoá URL dùng chung)."""

    def __init__(self, T, bang, tab_dt, tab_ss, con_thoi_gian, drive=None):
        self.T, self.bang, self.tab_dt, self.tab_ss, self.con = T, bang, tab_dt, tab_ss, con_thoi_gian
        self.drive, self.tab_tr, self.trong = drive, None, []
        self.dem = {"tai": 0, "trung": 0, "bo": 0, "loi": 0}
        self.theo_chu_de, self.o_gio = {}, []

    def mo(self):
        """True nếu tải thẳng được trong lượt này. Không ném lỗi: không mở được thì xưởng chạy như cũ."""
        if not cong_tac():
            print("Tải thẳng đang tắt (CONG_TAC.TAI_THANG_VAO_DRIVE).", flush=True)
            return False
        try:
            self.tab_tr = next((t for t in self.bang.worksheets() if t.title == TAB_TEP_RONG), None)
            if not self.tab_tr:
                print("Chưa có tab %s (chưa cài XuongTaiThang.gs) – để Apps Script tải như cũ." % TAB_TEP_RONG, flush=True)
                return False
            self.trong = [(i, r[0]) for i, r in enumerate(self.tab_tr.get_all_values()[1:], start=2) if len(r) > 1 and r[0] and r[1] == TRONG]
            if not self.trong:
                print("Hết tệp rỗng – để Apps Script tải như cũ.", flush=True)
                return False
            self._doc_da_tai()
            self.drive = self.drive or ket_noi_drive()
            print("⬇️ Tải thẳng vào Drive: có %d tệp rỗng." % len(self.trong), flush=True)
            return True
        except Exception as e:
            print("⚠️ Không mở được phần tải thẳng (%s) – chạy như cũ." % str(e)[:150], flush=True)
            return False

    def _doc_da_tai(self):
        dong = self.tab_dt.get_all_values()[1:]
        self.url = {self.T.chuan_hoa_url(r[3]) for r in dong if len(r) > 3 and r[3]}
        self.md5 = {r[4] for r in dong if len(r) > 4 and r[4]}

    # ---- một tài liệu: trả (trạng thái SanSangTai, ghi chú) ----
    def _mot(self, url, ten, chu_de, loai, thu_muc):
        T = self.T
        if T.chuan_hoa_url(url) in self.url:
            return "Trùng", "Link này đã được tải trước đây."
        b, cuoi = tai_byte(url, T.UA)
        ten = T.lam_sach_ten(ten) or T.lam_sach_ten(url.split("?")[0].split("#")[0].split("/")[-1]) or "downloaded_file"
        ok, kl = T.kiem_tra_noi_dung(b[:8], len(b), ten, url)
        if not ok:
            return "Bỏ", kl
        if T.la_mon_khac(ten) or T.la_ngoai_pham_vi(loai, ten):
            return "Bỏ", "Tên tệp cho thấy môn khác hoặc ngoài phạm vi: " + ten
        md5 = hashlib.md5(b).hexdigest()
        if md5 in self.md5:
            return "Trùng", "Nội dung trùng với tệp đã có."
        nghi, canh_bao, duoi = quet_tep(b, kl)
        if nghi:
            return "Bỏ", "Không lưu: " + "; ".join(nghi)
        if duoi and not re.search(r"\.[A-Za-z0-9]{2,5}$", ten):
            ten += "." + duoi
        return self._luu(b, md5, ten, duoi, url, cuoi, chu_de, thu_muc, canh_bao)

    def _o_tep_rong(self, dong, *gia_tri):
        self.tab_tr.update(range_name="B%d:E%d" % (dong, dong), values=[list(gia_tri)], value_input_option="RAW")

    def _luu(self, b, md5, ten, duoi, url, cuoi, chu_de, thu_muc, canh_bao):
        from googleapiclient.http import MediaIoBaseUpload
        dong, fid = self.trong.pop(0)
        luc = self.T.bay_gio_iso()
        self._o_tep_rong(dong, DANG_GHI, luc, thu_muc, ten)
        mime = MIME.get(duoi, "application/octet-stream")
        # Giữ tên "cho_xuong_…" và loại nhị phân tới khi DaTai đã có dòng: xưởng đọc đề quét Drive lúc này sẽ không nhặt tệp dở dang.
        nhi_phan = "application/octet-stream"
        f = self.drive.files().update(fileId=fid, body={"mimeType": nhi_phan},
                                      media_body=MediaIoBaseUpload(io.BytesIO(b), mimetype=nhi_phan, resumable=len(b) > 5 * 1048576),
                                      fields="id,size,md5Checksum").execute()
        if str(f.get("size")) != str(len(b)) or f.get("md5Checksum") not in (None, md5):
            raise LoiTai("Tệp trên Drive không khớp với tệp đã tải.")     # dòng còn "Đang ghi": Apps Script tự dọn và tạo tệp rỗng khác
        kq = self.tab_dt.append_row([self.T.bay_gio_so(), ten, "https://drive.google.com/file/d/%s/view?usp=drivesdk" % fid, url, md5, thu_muc.split("/")[-1] or chu_de, len(b),
                                     hashlib.sha256(b).hexdigest(), mime, cuoi, fid, "đạt, có lưu ý" if canh_bao else "đạt", ""],
                                    value_input_option="RAW", table_range="A1")
        self.url.add(self.T.chuan_hoa_url(url)); self.md5.add(md5)
        self.theo_chu_de[chu_de] = self.theo_chu_de.get(chu_de, 0) + 1
        self.drive.files().update(fileId=fid, body={"name": ten, "mimeType": mime, "description": "Xưởng Python tải từ " + url[:900]}, fields="id").execute()
        self._o_tep_rong(dong, CHO_XEP, luc, thu_muc, ten)
        try:
            self.o_gio.append("A" + re.search(r"!A(\d+)", kq["updates"]["updatedRange"]).group(1))
        except Exception:
            pass                                    # chỉ thiếu định dạng giờ, dữ liệu vẫn đủ
        return "Đã tải", "Xưởng tải thẳng" + (". " + "; ".join(canh_bao) if canh_bao else "")

    def chay(self, toi_da=40):
        """Tải các dòng 'Chờ', 'Lỗi' (chưa quá 3 lần), 'Xưởng đang tải' còn sót. Dòng không kịp làm trả về 'Chờ' cho Apps Script."""
        dong = self.tab_ss.get_all_values()[1:]
        lam = 0
        for i, r in enumerate(dong, start=2):
            r = (r + [""] * 10)[:10]
            lan = int(float(r[8] or 0)) if re.fullmatch(r"[\d.]+", str(r[8] or "0")) else 0
            tt = r[7].strip()
            if not (tt in ("Chờ", DANG_TAI) or (tt == "Lỗi" and lan < SO_LAN_TAI_TOI_DA)):
                continue
            if lam >= toi_da or not self.trong or not self.con(150):
                if tt == DANG_TAI:
                    self._ghi(i, r[1], tt, "Chờ", lan, "")
                continue
            if tt != DANG_TAI and not self._ghi(i, r[1], tt, DANG_TAI, lan, ""):
                continue
            lam += 1
            luc_dau = time.time()
            try:
                moi, ghi_chu = self._mot(r[1], r[2], r[3], r[4], r[5])
            except Exception as e:
                moi, ghi_chu, lan = "Lỗi", str(e)[:180], lan + 1
            self.dem[{"Đã tải": "tai", "Trùng": "trung", "Bỏ": "bo"}.get(moi, "loi")] += 1
            print("   ⬇️ %s → %s%s" % (r[2][:70] or r[1][:70], moi, (": " + ghi_chu) if ghi_chu else ""), flush=True)
            self._ghi(i, r[1], DANG_TAI, moi, lan, ghi_chu)
            time.sleep(max(0, NHIP_GIAY - (time.time() - luc_dau)))
        if self.o_gio:
            try:
                self.tab_dt.format(self.o_gio, {"numberFormat": {"type": "DATE_TIME", "pattern": "yyyy-mm-dd hh:mm:ss"}})
            except Exception as e:
                print("   (không định dạng được ô giờ: %s)" % str(e)[:80], flush=True)
        return self.dem

    def _ghi(self, dong, url, tt_cu, *gia_tri):
        """Ghi cột H:J khi dòng vẫn đúng URL và trạng thái đã đọc. Apps Script vừa làm dòng này, hoặc bảng bị xếp lại → không ghi."""
        nay = (self.tab_ss.get("B%d:H%d" % (dong, dong)) or [[]])[0]
        if len(nay) < 7 or nay[0].strip() != url.strip() or nay[6].strip() != tt_cu:
            return False
        self.tab_ss.update(range_name="H%d:J%d" % (dong, dong), values=[list(gia_tri)], value_input_option="RAW")
        return True

    def cong_chu_de(self, tab_cd):
        """Cộng 'Số file đã tải' (cột E của ChuDe), như taiTuSanSang."""
        if not self.theo_chu_de:
            return
        for i, r in enumerate(tab_cd.get_all_values(value_render_option="UNFORMATTED_VALUE")[1:], start=2):
            n = self.theo_chu_de.get(str(r[0]).strip()) if r else 0
            if n:
                cu = r[4] if len(r) > 4 and isinstance(r[4], (int, float)) else 0
                tab_cd.update(range_name="E%d" % i, values=[[cu + n]], value_input_option="RAW")
