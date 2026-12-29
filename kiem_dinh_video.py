"""
kiem_dinh_video.py – KIỂM ĐỊNH KĨ THUẬT VIDEO BÀI GIẢNG SAU KHI DỰNG (chạy trên GitHub Actions, bước sau render.py)

[20/12/2026] Tạo mới theo AI Video Studio V4.0 (Phần VII – Technical / Audio / Language-phụ đề / Accessibility QA).
Đây là bằng chứng đo được bằng máy, KHÔNG dùng AI. Agent video (Apps Script) đọc qa.json để quyết định:
lỗi nghiêm trọng → tự dựng lại có giới hạn → CẦN THẦY; không lỗi → chờ thầy nghiệm thu.

Luồng:
  1. ffprobe: có luồng hình và tiếng, mã hoá, độ phân giải, số hình/giây, độ dài.
  2. ffmpeg -v error: giải mã hết tệp, có lỗi giải mã là hỏng tệp.
  3. blackdetect: đoạn hình đen (render không có cảnh nào cố ý đen).
  4. silencedetect: khoảng lặng dài (mỗi cảnh chỉ nghỉ 0,5 giây).
  5. ebur128: độ lớn tích hợp (LUFS) và đỉnh thật (dBTP), so với mục tiêu của hồ sơ nếu có.
  6. Phụ đề .srt: đánh số, mốc giờ hợp lệ, không chồng nhau, không vượt độ dài video, không quá nhanh để đọc.
  7. timeline.json (render.py ghi): độ dài khớp, cảnh ảnh AI bị thay bằng màn hình chữ.
Ghi out/qa.json và thêm checksum của qa.json vào out/manifest.json (nếu có).

Chạy: python kiem_dinh_video.py <mã>     (thư mục out/ ở thư mục hiện tại; tuỳ chọn --thu-muc <dir>)
Không cần biến môi trường hay khoá nào. Không bao giờ làm workflow đỏ vì lỗi của video: lỗi nằm trong qa.json.
Hàm phân tích là hàm thuần (doc_*, phan_tich_srt, danh_gia) để kiem_thu_video_v4.py thử không cần ffmpeg.
"""
import hashlib
import json
import os
import re
import subprocess
import sys
from datetime import datetime, timedelta, timezone

PHIEN_BAN = "qa-4.2.0"   # [29/12/2026] 4.2: bỏ qua khoảng lặng trong intro/outro
TZ = timezone(timedelta(hours=7))
HO_SO_MAC_DINH = {"rong": 1280, "cao": 720, "fps": 25.0, "lech_do_dai_giay": 1.5, "den_vua": 1.0, "den_nghiem_trong": 2.0,
                  "lang_giay": 2.5, "lufs_thap": -30.0, "lufs_cao": -9.0, "lech_lufs": 2.0, "dinh_toi_da": -0.5,
                  "ki_tu_giay": 25.0, "ki_tu_dong": 64}


# ============================================================ hàm thuần: đọc đầu ra ffmpeg
def doc_blackdetect(stderr):
    """[(bắt đầu, kết thúc, độ dài)] từ log blackdetect."""
    ra = []
    for m in re.finditer(r"black_start:\s*([\d.]+)\s+black_end:\s*([\d.]+)\s+black_duration:\s*([\d.]+)", stderr or ""):
        ra.append((float(m.group(1)), float(m.group(2)), float(m.group(3))))
    return ra


def doc_silencedetect(stderr):
    """[(bắt đầu, độ dài)] các khoảng lặng đã kết thúc; khoảng lặng kéo tới cuối tệp tính tới hết."""
    ra, bat_dau = [], None
    for dong in (stderr or "").splitlines():
        m = re.search(r"silence_start:\s*(-?[\d.]+)", dong)
        if m:
            bat_dau = float(m.group(1))
            continue
        m = re.search(r"silence_end:\s*([\d.]+)\s*\|\s*silence_duration:\s*([\d.]+)", dong)
        if m:
            ra.append((max(0.0, float(m.group(1)) - float(m.group(2))), float(m.group(2))))
            bat_dau = None
    if bat_dau is not None:
        ra.append((max(0.0, bat_dau), None))
    return ra


def doc_ebur128(stderr):
    """{'lufs': I, 'dinh': true peak dBTP} từ phần Summary của bộ lọc ebur128 (thiếu thì None)."""
    s = stderr or ""
    tom = s[s.rfind("Summary:"):] if "Summary:" in s else s
    m = re.search(r"I:\s*(-?[\d.]+|-inf)\s*LUFS", tom)
    p = re.search(r"True peak:\s*\n\s*Peak:\s*(-?[\d.]+|-inf)\s*dBFS", tom)
    lufs = None if not m or m.group(1) == "-inf" else float(m.group(1))
    dinh = None if not p or p.group(1) == "-inf" else float(p.group(1))
    return {"lufs": lufs, "dinh": dinh}


def doc_ffprobe(js):
    """Rút thông số cần thiết từ JSON của ffprobe -show_streams -show_format."""
    hinh = next((s for s in js.get("streams", []) if s.get("codec_type") == "video"), None)
    tieng = next((s for s in js.get("streams", []) if s.get("codec_type") == "audio"), None)
    fps = None
    if hinh and hinh.get("avg_frame_rate") and hinh["avg_frame_rate"] != "0/0":
        a, _, b = hinh["avg_frame_rate"].partition("/")
        fps = float(a) / float(b or 1) if float(b or 1) else None
    return {"doDai": float((js.get("format") or {}).get("duration") or 0),
            "hinh": None if not hinh else {"codec": hinh.get("codec_name"), "rong": hinh.get("width"), "cao": hinh.get("height"),
                                           "fps": round(fps, 3) if fps else None, "pix": hinh.get("pix_fmt")},
            "tieng": None if not tieng else {"codec": tieng.get("codec_name"), "tanSo": tieng.get("sample_rate"), "kenh": tieng.get("channels")}}


# ============================================================ hàm thuần: phụ đề
def _giay(t):
    h, m, s = t.replace(",", ".").split(":")
    return int(h) * 3600 + int(m) * 60 + float(s)


def phan_tich_srt(van_ban):
    """Trả (danh sách câu {so, vao, ra, chu}, danh sách lỗi cấu trúc dạng chuỗi)."""
    cau, loi = [], []
    khoi = [k for k in re.split(r"\r?\n\s*\r?\n", (van_ban or "").strip()) if k.strip()]
    for i, k in enumerate(khoi, 1):
        dong = k.strip().splitlines()
        if len(dong) < 2:
            loi.append("Khối %d thiếu mốc giờ." % i)
            continue
        m = re.match(r"\s*(\d{2}:\d{2}:\d{2}[,.]\d{3})\s*-->\s*(\d{2}:\d{2}:\d{2}[,.]\d{3})", dong[1])
        if not dong[0].strip().isdigit() or not m:
            loi.append("Khối %d sai định dạng (số thứ tự / mốc giờ)." % i)
            continue
        cau.append({"so": int(dong[0]), "vao": _giay(m.group(1)), "ra": _giay(m.group(2)), "chu": " ".join(x.strip() for x in dong[2:])})
    return cau, loi


# ============================================================ hàm thuần: đánh giá
def _loi(lop, loai, muc, vi_tri, mo_ta, bang_chung="", cach_sua=""):
    return {"lop": lop, "loai": loai, "muc": muc, "viTri": vi_tri, "moTa": mo_ta, "bangChung": bang_chung, "cachSua": cach_sua}


def danh_gia(sl, ho_so=None):
    """
    sl: số liệu đo được {probe, giaiMaLoi, den, lang, amLuong, srt (văn bản hoặc None), timeline (dict hoặc None), lufsDich}
        mỗi khoá có thể thiếu nếu bước đo đó hỏng → lớp tương ứng không vào daDo.
    Trả (loi, daDo).
    """
    hs = dict(HO_SO_MAC_DINH, **(ho_so or {}))
    loi, da_do = [], set()
    pr = sl.get("probe")
    do_dai = (pr or {}).get("doDai") or 0
    if pr is not None:
        da_do.add("ki_thuat")
        if not pr.get("hinh"):
            loi.append(_loi("ki_thuat", "thieu_hinh", "nghiem_trong", "tệp MP4", "Tệp không có luồng hình."))
        else:
            h = pr["hinh"]
            if (h.get("rong"), h.get("cao")) != (hs["rong"], hs["cao"]):
                loi.append(_loi("ki_thuat", "do_phan_giai", "vua", "tệp MP4", "Độ phân giải %sx%s khác hồ sơ %dx%d." % (h.get("rong"), h.get("cao"), hs["rong"], hs["cao"])))
            if h.get("fps") and abs(h["fps"] - hs["fps"]) > 0.5:
                loi.append(_loi("ki_thuat", "so_hinh", "vua", "tệp MP4", "Số hình/giây %s khác hồ sơ %s." % (h["fps"], hs["fps"])))
            if h.get("codec") != "h264" or h.get("pix") not in ("yuv420p", None):
                loi.append(_loi("ki_thuat", "ma_hoa", "vua", "tệp MP4", "Mã hoá %s/%s – nhiều máy chiếu, điện thoại chỉ mở chắc chắn H.264 yuv420p." % (h.get("codec"), h.get("pix"))))
        if not pr.get("tieng"):
            loi.append(_loi("am_thanh", "thieu_tieng", "nghiem_trong", "tệp MP4", "Tệp không có luồng tiếng (mất giọng đọc)."))
        if do_dai < 3:
            loi.append(_loi("ki_thuat", "qua_ngan", "nghiem_trong", "tệp MP4", "Video chỉ dài %.1f giây." % do_dai))
    if sl.get("giaiMaLoi") is not None:
        if sl["giaiMaLoi"].strip():
            loi.append(_loi("ki_thuat", "giai_ma", "nghiem_trong", "tệp MP4", "Giải mã tệp báo lỗi (tệp có thể hỏng).", sl["giaiMaLoi"].strip()[:240], "Dựng lại."))
    if sl.get("den") is not None:
        for (a, b, d) in sl["den"]:
            muc = "nghiem_trong" if d >= hs["den_nghiem_trong"] else "vua" if d >= hs["den_vua"] else None
            if muc:
                loi.append(_loi("ki_thuat", "khung_den", muc, "giây %.1f–%.1f" % (a, b), "Đoạn hình đen %.1f giây." % d, "blackdetect", "Kiểm cảnh tại mốc này, dựng lại."))
    if sl.get("lang") is not None:
        da_do.add("am_thanh")
        tl_ = sl.get("timeline") or {}                     # [29/12/2026] 4.2: intro/outro của thầy có thể không tiếng – không tính
        p_dau, p_cuoi = float(tl_.get("phanDau") or 0), float(tl_.get("phanCuoi") or 0)
        for (a, d) in sl["lang"]:
            dd = d if d is not None else max(0.0, do_dai - a)
            if (p_dau and a + dd <= p_dau + 0.3) or (p_cuoi and a >= do_dai - p_cuoi - 0.3):
                continue
            if dd >= hs["lang_giay"] and a < do_dai - 0.3:
                loi.append(_loi("am_thanh", "lang_dai", "vua", "giây %.1f" % a, "Khoảng lặng %.1f giây (giọng đọc có thể bị thiếu)." % dd, "silencedetect -50 dB"))
    al = sl.get("amLuong")
    if al is not None and al.get("lufs") is not None:
        da_do.add("am_thanh")
        dich = sl.get("lufsDich")
        if dich is not None and abs(al["lufs"] - dich) > hs["lech_lufs"]:
            loi.append(_loi("am_thanh", "do_lon", "vua", "toàn video", "Độ lớn %.1f LUFS lệch mục tiêu %.1f LUFS." % (al["lufs"], dich), "ebur128"))
        elif dich is None and not (hs["lufs_thap"] <= al["lufs"] <= hs["lufs_cao"]):
            loi.append(_loi("am_thanh", "do_lon", "vua", "toàn video", "Độ lớn %.1f LUFS quá %s." % (al["lufs"], "nhỏ" if al["lufs"] < hs["lufs_thap"] else "lớn"), "ebur128"))
        if al.get("dinh") is not None and al["dinh"] > hs["dinh_toi_da"]:
            loi.append(_loi("am_thanh", "dinh", "vua", "toàn video", "Đỉnh thật %.1f dBTP, dễ rè tiếng trên loa." % al["dinh"], "ebur128 true peak"))
    if "srt" in sl:
        da_do.add("phu_de")
        if sl["srt"] is None:
            loi.append(_loi("phu_de", "thieu_phu_de", "nghiem_trong", "tệp .srt", "Không có phụ đề (bắt buộc theo hồ sơ: học sinh khiếm thính, phòng học ồn)."))
        else:
            cau, ltt = phan_tich_srt(sl["srt"])
            for x in ltt:
                loi.append(_loi("phu_de", "dinh_dang", "vua", "tệp .srt", x))
            if not cau:
                loi.append(_loi("phu_de", "rong", "nghiem_trong", "tệp .srt", "Tệp phụ đề không có câu nào."))
            truoc = None
            nhanh = 0
            for c in cau:
                if c["ra"] <= c["vao"]:
                    loi.append(_loi("phu_de", "moc_gio", "vua", "câu %d" % c["so"], "Câu kết thúc trước khi bắt đầu."))
                if truoc and c["vao"] < truoc["ra"] - 0.01:
                    loi.append(_loi("phu_de", "chong_nhau", "vua", "câu %d" % c["so"], "Câu %d chồng lên câu %d." % (c["so"], truoc["so"])))
                if truoc and c["so"] != truoc["so"] + 1:
                    loi.append(_loi("phu_de", "danh_so", "nhe", "câu %d" % c["so"], "Đánh số không liên tục."))
                if not c["chu"].strip():
                    loi.append(_loi("phu_de", "cau_rong", "vua", "câu %d" % c["so"], "Câu phụ đề rỗng."))
                dt = c["ra"] - c["vao"]
                if dt > 0 and len(c["chu"]) / dt > hs["ki_tu_giay"]:
                    nhanh += 1
                truoc = c
            if nhanh:
                loi.append(_loi("phu_de", "qua_nhanh", "nhe", "%d câu" % nhanh, "%d câu hiện quá nhanh để đọc (> %g kí tự/giây)." % (nhanh, hs["ki_tu_giay"])))
            if cau and do_dai and cau[-1]["ra"] > do_dai + 0.5:
                loi.append(_loi("phu_de", "vuot_do_dai", "vua", "câu %d" % cau[-1]["so"], "Phụ đề kéo dài tới %.1f giây, quá độ dài video %.1f giây." % (cau[-1]["ra"], do_dai)))
    tl = sl.get("timeline")
    if tl:
        da_do.add("hinh")
        if do_dai and tl.get("tongGiay") and abs(do_dai - float(tl["tongGiay"])) > hs["lech_do_dai_giay"]:
            loi.append(_loi("ki_thuat", "lech_do_dai", "vua", "toàn video", "Độ dài thật %.1f giây khác dòng thời gian %.1f giây (phụ đề có thể lệch tiếng)." % (do_dai, float(tl["tongGiay"]))))
        for c in tl.get("canh") or []:
            if c.get("loaiYeuCau") != c.get("loaiThucTe"):
                loi.append(_loi("hinh", "thay_the", "nhe", "Cảnh %s" % c.get("so"), c.get("ghiChu") or "Cảnh dùng loại hình khác kịch bản.", "timeline.json"))
    return loi, sorted(da_do)


# ============================================================ đo bằng ffmpeg (có thể hỏng từng bước)
def _chay(lenh, gioi_han=600):
    r = subprocess.run(lenh, capture_output=True, text=True, timeout=gioi_han)
    return r.returncode, r.stdout, r.stderr


def do_lieu(tep_mp4, tep_srt=None, tep_tl=None):
    """Đo mọi thứ có thể đo. Bước nào hỏng thì bỏ khoá đó (lớp không vào daDo) và ghi cảnh báo."""
    sl, canh_bao = {}, []

    def buoc(ten, f):
        try:
            f()
        except (OSError, ValueError, KeyError, subprocess.SubprocessError, json.JSONDecodeError) as e:
            canh_bao.append("Bước %s không đo được: %s" % (ten, str(e)[:160]))
            print("⚠️ [QA] %s: %s" % (ten, e), flush=True)

    def probe():
        ma, out, err = _chay(["ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", tep_mp4], 120)
        if ma != 0:
            raise ValueError(err[-300:])
        sl["probe"] = doc_ffprobe(json.loads(out))

    def giai_ma():
        _, _, err = _chay(["ffmpeg", "-v", "error", "-i", tep_mp4, "-f", "null", "-"])
        sl["giaiMaLoi"] = err

    def den():
        _, _, err = _chay(["ffmpeg", "-hide_banner", "-i", tep_mp4, "-vf", "blackdetect=d=0.5:pix_th=0.05", "-an", "-f", "null", "-"])
        sl["den"] = doc_blackdetect(err)

    def lang_va_am_luong():
        _, _, err = _chay(["ffmpeg", "-hide_banner", "-nostats", "-i", tep_mp4, "-vn", "-af", "silencedetect=noise=-50dB:d=1.5,ebur128=peak=true", "-f", "null", "-"])
        sl["lang"] = doc_silencedetect(err)
        sl["amLuong"] = doc_ebur128(err)

    for ten, f in (("ffprobe", probe), ("giải mã", giai_ma), ("hình đen", den), ("âm thanh", lang_va_am_luong)):
        buoc(ten, f)
    if tep_srt is not None:
        sl["srt"] = open(tep_srt, encoding="utf-8").read() if os.path.exists(tep_srt) else None
    if tep_tl and os.path.exists(tep_tl):
        buoc("timeline", lambda: sl.__setitem__("timeline", json.load(open(tep_tl, encoding="utf-8"))))
    return sl, canh_bao


def sha256_tep(duong):
    h = hashlib.sha256()
    with open(duong, "rb") as f:
        for khoi in iter(lambda: f.read(1 << 20), b""):
            h.update(khoi)
    return h.hexdigest()


def main(argv):
    if not argv or not re.match(r"^[A-Za-z0-9._-]{1,64}$", argv[0]):
        print("Cách dùng: python kiem_dinh_video.py <mã> [--thu-muc out]", flush=True)
        return 0
    ma = argv[0]
    thu_muc = argv[argv.index("--thu-muc") + 1] if "--thu-muc" in argv else "out"
    mp4, srt, tl, mf = (os.path.join(thu_muc, x) for x in (ma + ".mp4", ma + ".srt", "timeline.json", "manifest.json"))
    if not os.path.exists(mp4):
        print("ℹ️ [QA] Không có %s – bỏ qua (xưởng không dựng lượt này)." % mp4, flush=True)
        return 0
    sl, canh_bao = do_lieu(mp4, srt, tl)
    lufs = None
    try:
        lufs = json.load(open(mf, encoding="utf-8")).get("amLuongLUFS") if os.path.exists(mf) else None
    except (OSError, ValueError) as e:
        canh_bao.append("Không đọc được manifest.json: %s" % e)
    sl["lufsDich"] = lufs
    loi, da_do = danh_gia(sl)
    pr = sl.get("probe") or {}
    kq = {"phienBan": PHIEN_BAN, "ma": ma, "luc": datetime.now(TZ).isoformat(timespec="seconds"), "doDai": round(pr.get("doDai") or 0, 2),
          "khung": pr.get("hinh") and {"rong": pr["hinh"]["rong"], "cao": pr["hinh"]["cao"], "fps": pr["hinh"]["fps"], "codec": pr["hinh"]["codec"]},
          "amThanh": dict(sl.get("amLuong") or {}, co=bool(pr.get("tieng"))), "daDo": da_do, "loi": loi, "canhBao": canh_bao}
    duong = os.path.join(thu_muc, "qa.json")
    with open(duong, "w", encoding="utf-8") as f:
        json.dump(kq, f, ensure_ascii=False, indent=1)
    if os.path.exists(mf):
        try:
            m = json.load(open(mf, encoding="utf-8"))
            m.setdefault("tep", {})["qa"] = {"ten": "qa.json", "sha256": sha256_tep(duong), "byte": os.path.getsize(duong)}
            json.dump(m, open(mf, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        except (OSError, ValueError) as e:
            print("⚠️ [QA] Không cập nhật được manifest: %s" % e, flush=True)
    nt = sum(1 for x in loi if x["muc"] == "nghiem_trong")
    print("✅ [QA] %s: %d lỗi (%d nghiêm trọng), đã đo %s." % (ma, len(loi), nt, ", ".join(da_do) or "không lớp nào"), flush=True)
    for x in loi:
        print("   - [%s/%s] %s %s" % (x["lop"], x["muc"], x["viTri"], x["moTa"]), flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
