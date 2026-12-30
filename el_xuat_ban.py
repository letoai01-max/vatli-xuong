"""el_xuat_ban.py – ĐÓNG GÓI BÀI GIẢNG HTML5 / SCORM 1.2 (xưởng)

Luồng:
  1. Cổng xuất bản (kiem_cong_xuat_ban): báo cáo kiểm định phải khớp ĐÚNG storyboard này
     (maBam), đạt kiểm định (đủ điểm, không lỗi nghiêm trọng) và có xác nhận giáo viên.
  2. ban_hoc_sinh(): bỏ trường nội bộ (nguồn truy vết, ghi chú, cờ xác minh, model...).
  3. Tải học liệu 'drive:<id>' về assets/ (kiểm loại tệp theo byte đầu, ≤ 50 MB/tệp).
  4. Dựng gói: index.html + player.js/css + lesson.js (+ KaTeX) (+ imsmanifest.xml SCORM 1.2).
  5. kiem_goi_zip(): mọi tệp được tham chiếu đều có; manifest hợp lệ; KHÔNG chứa khoá API.
Bản phát hành bất biến: mã phát hành do Apps Script cấp; sửa sau đó phải tạo phiên bản mới.
[18/12/2026] Tạo mới.
"""
import io
import json
import os
import re
import zipfile
from xml.etree import ElementTree as ET

from el_chung import an_toan, bam_ngan, bay_gio_iso

THU_MUC_RUNTIME = os.path.join(os.path.dirname(os.path.abspath(__file__)), "elearning_runtime")
TOI_DA_TEP = 50 * 1024 * 1024
MAU_BI_MAT = re.compile(r"AIza[0-9A-Za-z_\-]{20,}|gh[pousr]_[0-9A-Za-z]{20,}|gsk_[0-9A-Za-z]{20,}|"
                        r"-----BEGIN (?:RSA )?PRIVATE KEY-----|\"private_key\"\s*:")
DAU_TEP = [(b"\x89PNG", "png", "anh"), (b"\xff\xd8\xff", "jpg", "anh"), (b"GIF8", "gif", "anh"),
           (b"RIFF", "webp", "anh"), (b"<svg", "svg", "anh"), (b"<?xml", "svg", "anh"),
           (b"\x00\x00\x00", "mp4", "video"), (b"\x1aE\xdf\xa3", "webm", "video"),
           (b"ID3", "mp3", "am_thanh"), (b"\xff\xfb", "mp3", "am_thanh"), (b"OggS", "ogg", "am_thanh"),
           (b"%PDF", "pdf", "tep"), (b"PK", "zip", "tep"), (b"WEBVTT", "vtt", "phu_de")]
TRUONG_NOI_BO_MH = ("nguon", "ghiChu", "canXacMinh")
TRUONG_NOI_BO_BAI = ("model", "loiConLai", "canhBao", "nguonGiaoAn", "_bam", "phienBanSchema")


def bam_storyboard(sb):
    return bam_ngan({k: v for k, v in sb.items() if k not in ("_bam", "phienBan", "luc", "nguoiSua")})


def kiem_cong_xuat_ban(sb, kd, xac_nhan):
    loi = []
    if not kd:
        return ["Chưa có báo cáo kiểm định."]
    if kd.get("maBam") != bam_storyboard(sb):
        loi.append("Storyboard đã thay đổi sau lần kiểm định – hãy kiểm định lại.")
    if not kd.get("datKiemDinh"):
        loi.append(f"Chưa đạt kiểm định (điểm {kd.get('diem', {}).get('tong')}, lỗi chặn {kd.get('soChan')}).")
    if not (xac_nhan or {}).get("email"):
        loi.append("Chưa có xác nhận của giáo viên/người có quyền.")
    return loi


RE_MA_KHOI = re.compile(r"^\s*[dp]\d+(\s*[,;/ -]\s*[dp]\d+)*\s*$", re.I)
CACH_VE = ("ve_code",)


def nguon_hoc_sinh(h):
    """[29/12/2026] Ghi nguồn cho học sinh: bỏ mã khối nội bộ của giáo án ("d25"); hình xưởng tự vẽ không được ghi là của SGK."""
    h = dict(h)
    if RE_MA_KHOI.match(str(h.get("nguon") or "")):
        h["nguon"] = ""
    if h.get("aiTao") and h.get("cachTao") in CACH_VE:
        h["nguon"] = h.get("nguon") or "Hình do xưởng vẽ bằng code (AI hỗ trợ, đã tự kiểm tra)"
        h["banQuyen"] = "Tự tạo – dùng tự do trong nhà trường"
    return h


def ban_hoc_sinh(sb, ma_phat_hanh):
    from el_storyboard import sua_khoa
    bai = {k: v for k, v in sb.items() if k not in TRUONG_NOI_BO_BAI}
    bai["maPhatHanh"] = ma_phat_hanh
    bai["manHinh"] = []
    for mh in sb.get("manHinh", []):
        m = {k: v for k, v in mh.items() if k not in TRUONG_NOI_BO_MH}
        if m.get("tuongTac"):
            goc = {k: v for k, v in m["tuongTac"].items() if k != "xacMinhGV"}
            m["tuongTac"] = an_toan("sua_khoa", lambda g=goc: sua_khoa(g), goc)
        if m.get("hocLieu"):
            m["hocLieu"] = [nguon_hoc_sinh(h) for h in m["hocLieu"]]
        bai["manHinh"].append(m)
    bai["mucTieu"] = [{"id": x["id"], "noiDung": x["noiDung"]} for x in sb.get("mucTieu", [])]
    return bai


def la_khung_mp3(du_lieu):
    """[19/12/2026] MP3 không có thẻ ID3 bắt đầu thẳng bằng khung MPEG audio: 11 bit đồng bộ + Layer III.
    edge-tts (lời giảng) xuất 24 kHz = MPEG-2 Layer III → 0xFF 0xF3 (bản cũ chỉ nhận 0xFF 0xFB nên từ chối lời giảng thật).
    Loại trừ AAC/ADTS (layer = 00) để không nhận nhầm."""
    if len(du_lieu) < 4 or du_lieu[0] != 0xFF or (du_lieu[1] & 0xE0) != 0xE0:
        return False
    phien_ban, lop = (du_lieu[1] >> 3) & 0x3, (du_lieu[1] >> 1) & 0x3
    toc_do = (du_lieu[2] >> 4) & 0xF
    return phien_ban != 1 and lop == 1 and toc_do not in (0, 15)


def nhan_dang_tep(du_lieu):
    if la_khung_mp3(du_lieu):
        return "mp3", "am_thanh"
    dau = du_lieu[:16].lstrip()
    for ky, duoi, loai in DAU_TEP:
        if dau.startswith(ky):
            if ky == b"RIFF" and du_lieu[8:12] != b"WEBP":
                continue
            if ky == b"\x00\x00\x00" and du_lieu[4:8] != b"ftyp":
                continue
            return duoi, loai
    return None, None


def thu_hoc_lieu(sb, doc_tep):
    """Trả (ánh_xạ url->đường_dẫn_trong_gói, tệp{tên: bytes}, lỗi[])."""
    anh_xa, tep, loi = {}, {}, []
    for mh in sb.get("manHinh", []):
        ds_hl = list(mh.get("hocLieu", []))
        if isinstance(mh.get("giongDoc"), dict):            # [18/12/2026] lời giảng MP3 của màn
            ds_hl.append(mh["giongDoc"])
        for h in ds_hl:
            for khoa in ("url", "phuDe"):
                url = h.get(khoa) or ""
                if not url.startswith("drive:") or url in anh_xa:
                    continue
                ma = url[6:]
                try:
                    dl = doc_tep(ma)
                except Exception as e:  # noqa: BLE001 – báo lỗi rõ cho giáo viên
                    loi.append(f"Không tải được học liệu {url} ({mh['id']}): {e}")
                    continue
                if len(dl) > TOI_DA_TEP:
                    loi.append(f"Học liệu {url} vượt 50 MB.")
                    continue
                duoi, _ = nhan_dang_tep(dl)
                if not duoi:
                    loi.append(f"Học liệu {url} ({mh['id']}) không thuộc loại cho phép (ảnh, video, âm thanh, pdf, vtt)"
                               f" – {len(dl)} byte, đầu tệp {dl[:8].hex() or '(rỗng)'}.")
                    continue
                ten = f"assets/{re.sub(r'[^A-Za-z0-9_-]', '_', ma)[:60]}.{duoi}"
                anh_xa[url] = ten
                tep[ten] = dl
    return anh_xa, tep, loi


def _thay_url(bai, anh_xa):
    for mh in bai["manHinh"]:
        for h in mh.get("hocLieu", []) + ([mh["giongDoc"]] if isinstance(mh.get("giongDoc"), dict) else []):
            for khoa in ("url", "phuDe"):
                if h.get(khoa) in anh_xa:
                    h[khoa] = anh_xa[h[khoa]]


def html_index(bai, che_do):
    tieu_de = re.sub(r"[<>&\"]", "", bai.get("tieuDe") or "Bài giảng")
    return f"""<!DOCTYPE html>
<html lang="vi">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="generator" content="Agent E-learning {bai.get('maPhatHanh', '')}">
<title>{tieu_de}</title>
<link rel="stylesheet" href="vendor/katex/katex.min.css">
<link rel="stylesheet" href="player.css">
</head>
<body>
<noscript>Bài giảng cần bật JavaScript.</noscript>
<div id="bai"></div>
<script src="vendor/katex/katex.min.js"></script>
<script src="player.js"></script>
<script src="lesson.js"></script>
<script>ELPlayer.khoiDong('#bai', window.EL_BAI, {{cheDo: '{che_do}'}});</script>
</body>
</html>
"""


def manifest_scorm12(bai, ds_tep):
    ma = re.sub(r"[^A-Za-z0-9_.-]", "_", bai.get("maPhatHanh") or "bai")
    tieu_de = (bai.get("tieuDe") or "Bài giảng").replace("&", "&amp;").replace("<", "&lt;")
    tep = "\n".join(f'      <file href="{t}"/>' for t in sorted(ds_tep) if t != "imsmanifest.xml")
    diem = bai.get("cauHinh", {}).get("diemDat", 70)
    return f"""<?xml version="1.0" encoding="UTF-8"?>
<manifest identifier="MAN_{ma}" version="1.0"
  xmlns="http://www.imsproject.org/xsd/imscp_rootv1p1p2"
  xmlns:adlcp="http://www.adlnet.org/xsd/adlcp_rootv1p2"
  xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance"
  xsi:schemaLocation="http://www.imsproject.org/xsd/imscp_rootv1p1p2 imscp_rootv1p1p2.xsd http://www.imsglobal.org/xsd/imsmd_rootv1p2p1 imsmd_rootv1p2p1.xsd http://www.adlnet.org/xsd/adlcp_rootv1p2 adlcp_rootv1p2.xsd">
  <metadata><schema>ADL SCORM</schema><schemaversion>1.2</schemaversion></metadata>
  <organizations default="ORG_{ma}">
    <organization identifier="ORG_{ma}">
      <title>{tieu_de}</title>
      <item identifier="ITEM_{ma}" identifierref="RES_{ma}" isvisible="true">
        <title>{tieu_de}</title>
        <adlcp:masteryscore>{int(diem)}</adlcp:masteryscore>
      </item>
    </organization>
  </organizations>
  <resources>
    <resource identifier="RES_{ma}" type="webcontent" adlcp:scormtype="sco" href="index.html">
{tep}
    </resource>
  </resources>
</manifest>
"""


def _tep_runtime():
    tep = {}
    for goc in ("player.js", "player.css"):
        with open(os.path.join(THU_MUC_RUNTIME, goc), "rb") as f:
            tep[goc] = f.read()
    kt = os.path.join(THU_MUC_RUNTIME, "vendor", "katex")
    for thu_muc, _, ds in os.walk(kt):
        for ten in ds:
            p = os.path.join(thu_muc, ten)
            with open(p, "rb") as f:
                tep["vendor/katex/" + os.path.relpath(p, kt).replace(os.sep, "/")] = f.read()
    return tep


def dung_goi(bai, tep_hoc_lieu, che_do):
    tep = _tep_runtime()
    tep.update(tep_hoc_lieu)
    tep["lesson.js"] = ("window.EL_BAI = " + json.dumps(bai, ensure_ascii=False) + ";\n").encode("utf-8")
    tep["index.html"] = html_index(bai, che_do).encode("utf-8")
    if che_do == "scorm12":
        tep["imsmanifest.xml"] = manifest_scorm12(bai, list(tep) + ["imsmanifest.xml"]).encode("utf-8")
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        for ten in sorted(tep):
            z.writestr(zipfile.ZipInfo(ten, date_time=(2026, 1, 1, 0, 0, 0)), tep[ten],
                       compress_type=zipfile.ZIP_DEFLATED)
    return buf.getvalue()


def kiem_goi_zip(du_lieu, che_do):
    """Trả danh sách lỗi của gói (rỗng = hợp lệ)."""
    loi = []
    try:
        z = zipfile.ZipFile(io.BytesIO(du_lieu))
    except zipfile.BadZipFile:
        return ["Gói không phải ZIP hợp lệ."]
    ten = set(z.namelist())
    for can in ("index.html", "player.js", "player.css", "lesson.js"):
        if can not in ten:
            loi.append(f"Thiếu {can}.")
    if "index.html" in ten:
        html = z.read("index.html").decode("utf-8")
        for ref in re.findall(r'(?:src|href)="([^"]+)"', html):
            if not re.match(r"^(https?:)?//", ref) and ref not in ten:
                loi.append(f"index.html tham chiếu tệp không có: {ref}")
    if "lesson.js" in ten:
        js = z.read("lesson.js").decode("utf-8")
        try:
            bai = json.loads(js[js.index("=") + 1:].strip().rstrip(";"))
            for mh in bai.get("manHinh", []):
                for h in mh.get("hocLieu", []) + ([mh["giongDoc"]] if isinstance(mh.get("giongDoc"), dict) else []):
                    for khoa in ("url", "phuDe"):
                        u = h.get(khoa) or ""
                        if u.startswith("drive:"):
                            loi.append(f"Học liệu chưa được đóng gói: {u}")
                        elif u.startswith("assets/") and u not in ten:
                            loi.append(f"Thiếu tệp học liệu {u}")
        except ValueError as e:
            loi.append(f"lesson.js hỏng: {e}")
    for n in ten:
        if n.endswith((".js", ".html", ".css", ".xml", ".json")) and not n.startswith("vendor/"):
            if MAU_BI_MAT.search(z.read(n).decode("utf-8", "ignore")):
                loi.append(f"Phát hiện chuỗi giống khoá bí mật trong {n} – không được phát hành.")
    if che_do == "scorm12":
        if "imsmanifest.xml" not in ten:
            loi.append("Thiếu imsmanifest.xml.")
        else:
            try:
                goc = ET.fromstring(z.read("imsmanifest.xml"))
                ns = {"c": "http://www.imsproject.org/xsd/imscp_rootv1p1p2"}
                res = goc.findall(".//c:resource", ns)
                if not res or res[0].get("href") != "index.html":
                    loi.append("Manifest: resource phải trỏ index.html.")
                for f in goc.findall(".//c:file", ns):
                    if f.get("href") not in ten:
                        loi.append(f"Manifest liệt kê tệp không có: {f.get('href')}")
                if goc.find(".//c:schemaversion", ns) is None or goc.find(".//c:schemaversion", ns).text != "1.2":
                    loi.append("Manifest: schemaversion phải là 1.2.")
            except ET.ParseError as e:
                loi.append(f"imsmanifest.xml lỗi XML: {e}")
    return loi


def xuat_ban(sb, kd, tham_so, doc_tep):
    """Trả (dict{dinh_dang: bytes}, thông_tin, lỗi[])."""
    loi = kiem_cong_xuat_ban(sb, kd, tham_so.get("xacNhanGV"))
    if loi:
        return {}, {}, loi
    ma_ph = tham_so.get("maPhatHanh") or f"{sb.get('maDuAn', 'bai')}-{bam_storyboard(sb)[:8]}"
    bai = ban_hoc_sinh(sb, ma_ph)
    anh_xa, tep_hl, loi_hl = thu_hoc_lieu(sb, doc_tep)
    if loi_hl:
        return {}, {}, loi_hl
    _thay_url(bai, anh_xa)
    bai["phatHanh"] = {"ma": ma_ph, "luc": bay_gio_iso(), "diemKiemDinh": kd.get("diem", {}).get("tong")}
    ht = tham_so.get("hocTap") or {}                 # [18/12/2026] v2.0: cổng học tập (AI Tutor + thu sự kiện)
    if ht.get("url") and re.match(r"^https://script\.google(usercontent)?\.com/", str(ht["url"])) and len(str(ht.get("khoa") or "")) >= 16:
        bai["hocTap"] = {"url": ht["url"], "khoa": str(ht["khoa"]), "tutor": bool(ht.get("tutor")), "thuThap": bool(ht.get("thuThap")),
                         "hoiTen": bool(ht.get("hoiTen"))}
    goi, loi_goi = {}, []
    for d in tham_so.get("dinhDang", []):
        che_do = "scorm12" if d == "scorm12" else "local"
        z = dung_goi(bai, tep_hl, che_do)
        loi_goi += [f"[{d}] {x}" for x in kiem_goi_zip(z, che_do)]
        goi[d] = z
    tt = {"maPhatHanh": ma_ph, "soManHinh": len(bai["manHinh"]), "soHocLieu": len(tep_hl),
          "kichThuoc": {d: len(z) for d, z in goi.items()}, "maBam": bam_storyboard(sb)}
    return (goi if not loi_goi else {}), tt, loi_goi
