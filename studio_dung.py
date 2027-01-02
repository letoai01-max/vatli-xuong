"""studio_dung.py - dựng MP4 chữ động + SRT từ gói storyboard đã duyệt. Độc lập với render.py. Giọng đọc và nhạc nền tuỳ chọn. [01/01/2027]"""
import json, os, re, subprocess, sys, time
from PIL import Image, ImageDraw, ImageFont, ImageOps
import studio_anh_ai as ai
import studio_bieu_do as bdo
import studio_blender as bl
import studio_mo_phong as mo
import studio_video_ai as va

CO = {"16:9": (1280, 720), "9:16": (720, 1280), "1:1": (1080, 1080)}
FPS = 24
FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"


def tim_anh(ten, kho="studio_tai_san"):
    """Ảnh trong kho của Studio; dòng đầu tệp .quyen.txt được in lên video làm nguồn."""
    if not re.fullmatch(r"[A-Za-z0-9_-]+\.(jpg|jpeg|png|webp)", str(ten)):
        raise ValueError("Tên tệp ảnh không hợp lệ (chỉ chữ không dấu, số, _ -)")
    tep = os.path.join(kho, ten)
    for can in (tep, tep + ".quyen.txt"):
        if not os.path.isfile(can):
            raise ValueError("Thiếu tệp: " + can)
    with open(tep + ".quyen.txt", encoding="utf-8-sig") as f:
        nguon = f.readline().strip()
    if not nguon:
        raise ValueError("Tệp quyền đang trống: " + tep)
    return tep, nguon[:120]


NEN = {"": (11, 20, 38), "bang": (16, 51, 40), "den": (6, 6, 9)}  # đều tối để chữ, hình vẽ luôn đọc được


def tim_clip(ten, kho="studio_tai_san"):
    if not re.fullmatch(r"[A-Za-z0-9_-]+\.(mp4|webm|mov)", str(ten)):
        raise ValueError("Tên tệp clip không hợp lệ (chỉ chữ không dấu, số, _ -)")
    tep = os.path.join(kho, ten)
    for can in (tep, tep + ".quyen.txt"):
        if not os.path.isfile(can):
            raise ValueError("Thiếu tệp: " + can)
    with open(tep + ".quyen.txt", encoding="utf-8-sig") as f:
        nguon = f.readline().strip()
    if not nguon:
        raise ValueError("Tệp quyền đang trống: " + tep)
    return tep, nguon[:120]


def khung_clip(tep, thu_muc, giay, hop):
    """Tách khung hình (tối đa 15 giây, bỏ tiếng gốc), giữ tỉ lệ trong ô hop."""
    os.makedirs(thu_muc, exist_ok=True)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", tep, "-t", str(min(giay, 15)), "-an", "-vf",
                    "fps=%d,scale=%d:%d:force_original_aspect_ratio=decrease" % (FPS, *hop), os.path.join(thu_muc, "%04d.jpg")], check=True)
    ds = []
    for x in sorted(os.listdir(thu_muc)):
        with Image.open(os.path.join(thu_muc, x)) as a:
            ds.append(a.convert("RGB"))
        os.remove(os.path.join(thu_muc, x))
    os.rmdir(thu_muc)
    return ds


def kiem(goi):
    if goi.get("tiLe") not in CO:
        raise ValueError("Tỉ lệ không hợp lệ")
    canh = goi.get("canh") or []
    if not 1 <= len(canh) <= 20:
        raise ValueError("Cần 1-20 cảnh")
    if not all(0 < float(c["giay"]) <= 480 for c in canh) or sum(float(c["giay"]) for c in canh) > 576:
        raise ValueError("Thời lượng không hợp lệ")
    for c in canh:
        if c.get("mo_phong"):
            mo.chuan(c["mo_phong"])
        if c.get("bieu_do"):
            if c.get("mo_phong"):
                raise ValueError("Một cảnh chỉ có mô phỏng hoặc biểu đồ")
            bdo.chuan(c["bieu_do"])
        if c.get("anh"):
            if c.get("mo_phong") or c.get("bieu_do"):
                raise ValueError("Cảnh có ảnh thì không kèm mô phỏng hay biểu đồ")
            tim_anh(c["anh"])
        if c.get("clip"):
            if any(c.get(k) for k in ("mo_phong", "bieu_do", "anh", "anh_ai", "mo_hinh_3d")):
                raise ValueError("Cảnh có clip thì không kèm ảnh, mô phỏng, biểu đồ hay 3D")
            tim_clip(c["clip"])
        if c.get("video_ai") and any(c.get(k) for k in ("mo_phong", "bieu_do", "anh", "anh_ai", "mo_hinh_3d", "clip")):
            raise ValueError("Cảnh video AI không kèm loại hình khác")
        if c.get("anh_ai") and (c.get("mo_phong") or c.get("bieu_do") or c.get("anh")):
            raise ValueError("Cảnh có ảnh AI thì không kèm ảnh, mô phỏng hay biểu đồ")
    return canh


def gio(s):
    ms = round(s * 1000)
    return "%02d:%02d:%02d,%03d" % (ms // 3600000, ms // 60000 % 60, ms // 1000 % 60, ms % 1000)


def khoi_chu(ve, chu, y, rong, cao, co, mau):
    """Viết chữ căn giữa, thu nhỏ cỡ chữ đến khi vừa chiều cao cho phép."""
    while True:
        f = ImageFont.truetype(FONT, co)
        dong = [""]
        for tu in str(chu).split():
            thu = (dong[-1] + " " + tu).strip()
            if ve.textlength(thu, font=f) <= rong * 0.88 or not dong[-1]:
                dong[-1] = thu
            else:
                dong.append(tu)
        if len(dong) * co * 1.3 <= cao or co <= 14:
            break
        co -= 2
    for i, d in enumerate(dong):
        ve.text((rong / 2, y + i * co * 1.3), d, font=f, fill=mau, anchor="ma")


MAU = "studio-v1"  # đổi số khi đổi bố cục mẫu


def them_thuong_hieu(canh, goi):
    ten = goi.get("thuong_hieu")
    if not ten:
        return canh
    ten = ten if isinstance(ten, str) else "Vật Lí Xưởng AI"
    return ([{"giay": 2.5, "thuong_hieu": ten}] + canh +
            [{"giay": 3, "thuong_hieu": ten, "keu_goi": str(goi.get("loi_keu_goi") or "")}])


def ghi_nhat_ky(goi, ra):
    tai_san = [{"tep": c["anh"], "nguon": tim_anh(c["anh"])[1]} for c in goi["canh"] if c.get("anh")]
    tai_san += [{"tep": c["clip"], "nguon": tim_clip(c["clip"])[1]} for c in goi["canh"] if c.get("clip")]
    if goi.get("nhac"):
        with open(tim_nhac(goi["nhac"]) + ".quyen.txt", encoding="utf-8-sig") as f:
            tai_san.append({"tep": goi["nhac"], "nguon": f.readline().strip()})
    with open(os.path.join(ra, "nhat_ky.json"), "w", encoding="utf-8") as f:
        json.dump({"mau": MAU, "luc_utc": time.strftime("%Y-%m-%d %H:%M:%S", time.gmtime()),
                   "ban_ma": os.environ.get("GITHUB_SHA", ""), "tai_san": tai_san, "goi": goi}, f, ensure_ascii=False, indent=1)


def khung(c, ti_le, logo, mau_nen=NEN[""]):
    rong, cao = CO[ti_le]
    anh = Image.new("RGB", (rong, cao), mau_nen)
    ve = ImageDraw.Draw(anh)
    if c.get("thuong_hieu"):
        if logo and os.path.exists(logo):
            l = ImageOps.contain(Image.open(logo).convert("RGBA"), (rong // 3, cao // 3))
            anh.paste(l, ((rong - l.width) // 2, int(cao * 0.18)), l)
        khoi_chu(ve, c["thuong_hieu"], cao * 0.58, rong, cao * 0.14, 60, (255, 255, 255))
        khoi_chu(ve, c.get("keu_goi", ""), cao * 0.76, rong, cao * 0.14, 34, (255, 205, 80))
        return anh
    co_hinh = c.get("mo_phong") or c.get("bieu_do") or c.get("anh") or c.get("_ai") or c.get("mo_hinh_3d") or c.get("clip") or c.get("_video")
    if c.get("anh") or c.get("_ai"):
        tep, nguon = c["_ai"] if c.get("_ai") else tim_anh(c["anh"])
        hinh = ImageOps.exif_transpose(Image.open(tep)).convert("RGB")
        hinh = ImageOps.contain(hinh, (int(rong * 0.84), int(cao * 0.42)))  # giữ tỉ lệ, không cắt
        anh.paste(hinh, ((rong - hinh.width) // 2, int(cao * 0.26 + (cao * 0.42 - hinh.height) / 2)))
        khoi_chu(ve, "Ảnh: " + nguon, cao * 0.685, rong, cao * 0.03, 18, (143, 184, 255))
    khoi_chu(ve, ("Mô hình minh hoạ" if c["mo_phong"].get("loai") == "nguyen_tu" else "Mô phỏng lí tưởng tính từ công thức") if c.get("mo_phong") else c.get("loai", ""), cao * 0.04, rong, cao * 0.06, 24, (143, 184, 255))
    khoi_chu(ve, c.get("chu") or c.get("hinh", ""), cao * (0.12 if co_hinh else 0.3), rong, cao * (0.12 if co_hinh else 0.36), 60, (255, 255, 255))
    khoi_chu(ve, c.get("loi", ""), cao * 0.72, rong, cao * 0.25, 34, (220, 228, 240))
    if logo and os.path.exists(logo):
        l = Image.open(logo).convert("RGBA")
        l.thumbnail((rong // 8, cao // 8))
        anh.paste(l, (rong - l.width - 24, cao - l.height - 16), l)
    return anh


GIONG = {"nu": "vi-VN-HoaiMyNeural", "nam": "vi-VN-NamMinhNeural"}


def doc_edge(chu, giong, tep):
    import edge_tts
    edge_tts.Communicate(chu, giong).save_sync(tep)


def do_dai(tep):
    return float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", tep]))


def am_canh(mp3, giay, tep):
    """Đoạn âm thanh dài đúng bằng cảnh: lời đọc rồi lặng, hoặc lặng hoàn toàn."""
    vao = ["-i", mp3] if mp3 else ["-f", "lavfi", "-i", "anullsrc=r=48000:cl=stereo"]
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", *vao, "-af", "apad", "-t", f"{giay:.6f}", "-ar", "48000", "-ac", "2", tep], check=True)


def tim_nhac(ten, kho="studio_tai_san"):
    """Chỉ nhận nhạc trong kho của Studio và phải có tệp ghi nguồn/quyền đi kèm."""
    if not re.fullmatch(r"[A-Za-z0-9_-]+\.(mp3|wav)", str(ten)):
        raise ValueError("Tên tệp nhạc không hợp lệ (chỉ chữ không dấu, số, _ -)")
    tep = os.path.join(kho, ten)
    for can in (tep, tep + ".quyen.txt"):
        if not os.path.isfile(can) or not os.path.getsize(can):
            raise ValueError("Thiếu tệp: " + can)
    return tep


def tron_nhac(mp4, nhac):
    """Trộn nhạc nhỏ dưới lời (lặp cho đủ dài, tắt dần 2 giây cuối)."""
    dai = do_dai(mp4)
    co_loi = b"audio" in subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "stream=codec_type", "-of", "csv=p=0", mp4])
    loc = f"[1:a]volume={-20 if co_loi else -10}dB,afade=t=out:st={max(0, dai - 2):.3f}:d=2[n]"
    if co_loi:
        loc += ";[0:a][n]amix=inputs=2:duration=first:normalize=0[n2]"
    tam = mp4 + ".tam.mp4"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", mp4, "-stream_loop", "-1", "-i", nhac, "-filter_complex", loc,
                    "-map", "0:v", "-map", "[n2]" if co_loi else "[n]", "-c:v", "copy", "-c:a", "aac", "-ar", "48000",
                    "-t", f"{dai:.3f}", "-movflags", "+faststart", tam], check=True)
    os.replace(tam, mp4)


def kieu_trailer(hinh, nen, i, so, phong):
    """Phóng chậm tối đa 3% (cảnh tĩnh), mở và khép cảnh qua nền tối trong 1/4 giây."""
    if phong:
        r, c = hinh.size
        k = 0.03 * i / max(1, so - 1) / 2
        hinh = hinh.resize((r, c), Image.BICUBIC, box=(r * k, c * k, r * (1 - k), c * (1 - k)))
    do_ro = min(1.0, (i + 1) / (FPS / 4), (so - i) / (FPS / 4))
    return Image.blend(nen, hinh, do_ro) if do_ro < 1 else hinh


def doi_co(mp4, ti_le, muc):
    """xem_truoc: thu nhỏ một nửa, đóng chữ. 1080: phóng to từ 720p (không nét hơn bản gốc). Trả cỡ sau cùng."""
    r, c = CO[ti_le]
    if muc == "xem_truoc":
        r, c = r // 2, c // 2
        loc = f"scale={r}:{c},drawtext=fontfile={FONT}:text='BẢN XEM TRƯỚC':x=10:y=h-th-10:fontsize=18:fontcolor=yellow"
    elif muc == "1080":
        r, c = r * 3 // 2, c * 3 // 2
        if ti_le == "1:1":
            r, c = 1080, 1080
        loc = f"scale={r}:{c}:flags=lanczos"
    else:
        return r, c
    tam = mp4 + ".co.mp4"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", mp4, "-vf", loc, "-c:v", "libx264", "-pix_fmt", "yuv420p",
                    "-c:a", "copy", "-movflags", "+faststart", tam], check=True)
    os.replace(tam, mp4)
    return r, c


def kiem_dinh(mp4, ti_le, giay, can_tieng, ra, co=None):
    """Kiểm kĩ thuật sau khi dựng; ghi kiem_dinh.json. Lỗi nặng thì dừng lượt chạy. Không kiểm nội dung khoa học."""
    tt = json.loads(subprocess.check_output(["ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", mp4]))
    hinh = [x for x in tt["streams"] if x["codec_type"] == "video"]
    tieng = [x for x in tt["streams"] if x["codec_type"] == "audio"]
    dai = float(tt["format"]["duration"])
    loi, canh_bao = [], []
    if not hinh or hinh[0]["codec_name"] != "h264" or (hinh[0]["width"], hinh[0]["height"]) != (co or CO[ti_le]):
        loi.append("Sai codec hoặc độ phân giải")
    if abs(dai - giay) > 0.5:
        loi.append("Thời lượng %.1f s, dự kiến %.1f s" % (dai, giay))
    if can_tieng and not tieng:
        loi.append("Thiếu âm thanh")
    log = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", mp4, "-vf", "blackdetect=d=1:pix_th=0.03",
                          *(["-af", "volumedetect"] if tieng else []), "-f", "null", "-"], capture_output=True, text=True, check=True).stderr
    if "black_start" in log:
        canh_bao.append("Có đoạn đen hoàn toàn từ 1 giây trở lên")
    m = re.search(r"mean_volume: (-?[\d.]+) dB", log)
    am = float(m.group(1)) if m else None
    if am is not None and am < -35:
        canh_bao.append("Âm thanh quá nhỏ (%.0f dB)" % am)
    kq = {"dat": not loi, "loi": loi, "canh_bao": canh_bao, "giay": round(dai, 2), "am_luong_tb_db": am,
          "khoa_hoc": "CHƯA KIỂM - người duyệt phải tự đối chiếu"}
    with open(os.path.join(ra, "kiem_dinh.json"), "w", encoding="utf-8") as f:
        json.dump(kq, f, ensure_ascii=False, indent=1)
    for x in canh_bao:
        print("::warning title=Kiểm định::" + x)
    if loi:
        raise ValueError("Kiểm định không đạt: " + "; ".join(loi))
    return kq


def dung(goi, ra="studio_ra", logo=None, giong=None, doc=doc_edge, ve_ai=ai.tao, ve_video=va.tao):
    canh = kiem(goi)
    if goi.get("chatLuong") == "xem_truoc":  # không gọi AI, không chạy Blender
        canh = [dict({k: v for k, v in c.items() if k not in ("anh_ai", "mo_hinh_3d", "video_ai")},
                     **({"chu": str(c.get("chu", "")) + " [chỗ đặt ảnh AI / 3D]"} if c.get("anh_ai") or c.get("mo_hinh_3d") or c.get("video_ai") else {}))
                for c in canh]
    nhac = tim_nhac(goi["nhac"]) if goi.get("nhac") else None  # kiểm trước khi tốn công dựng
    os.makedirs(ra, exist_ok=True)
    loi_doc = {}
    if giong:
        # đọc trước mọi cảnh: lỗi TTS thì dừng hẳn, không xuất video câm
        canh = [dict(c) for c in canh]
        for i, c in enumerate(canh):
            if str(c.get("loi") or "").strip():
                tep = os.path.join(ra, f"loi_{i}.mp3")
                doc(str(c["loi"]), GIONG[giong], tep)
                loi_doc[i] = tep
                c["giay"] = max(float(c["giay"]), do_dai(tep) + 0.4)
    rong, cao = CO[goi["tiLe"]]
    mp4 = os.path.join(ra, "video.mp4")
    canh = [{k: v for k, v in c.items() if k not in ("_ai", "_3d", "_video")} for c in canh]  # không nhận đường dẫn từ gói
    can_ai = [(i, c) for i, c in enumerate(canh) if c.get("anh_ai")]
    if can_ai:
        ai.kiem_phep(len(can_ai))
        print("::warning title=Tốn tiền::Sinh %d ảnh bằng AI" % len(can_ai))
        for i, c in can_ai:
            tep = os.path.join(ra, "anh_ai_%d.png" % i)
            c["_ai"] = (tep, ve_ai(str(c["anh_ai"]), tep, goi["tiLe"]))
    can_video = [(i, c) for i, c in enumerate(canh) if c.get("video_ai")]
    if can_video:
        va.kiem_phep(len(can_video))
        print("::warning title=Tốn tiền::Sinh 1 video bằng AI")
        for i, c in can_video:
            tep = os.path.join(ra, "video_ai_%d.mp4" % i)  # giữ trong artifact để dùng lại, khỏi trả tiền lần nữa
            c["_video"] = (tep, ve_video(str(c["video_ai"]), tep, goi["tiLe"], float(c["giay"])))
    co_3d = [(i, c) for i, c in enumerate(canh) if c.get("mo_hinh_3d")]
    if co_3d:
        if os.environ.get("STUDIO_3D") != "co":
            raise ValueError("Gói có cảnh 3D Blender (tốn phút): khi Run workflow phải chọn blender3d = co.")
        if len(co_3d) > 2:
            raise ValueError("Tối đa 2 cảnh 3D Blender mỗi lần dựng.")
        canh = [dict(c) for c in canh]
        co_3d = [(i, c) for i, c in enumerate(canh) if c.get("mo_hinh_3d")]  # trỏ vào bản sao
        rc, cc = (640, 360) if rong > cao else (360, 360)
        for i, c in co_3d:
            if c.get("mo_phong") or c.get("bieu_do") or c.get("anh") or c.get("anh_ai"):
                raise ValueError("Cảnh 3D Blender không kèm ảnh, mô phỏng hay biểu đồ")
            c["_3d"] = bl.dung_khung(c["mo_hinh_3d"].get("z", 11), os.path.join(ra, "khung3d_%d" % i), rc, cc)
    p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{rong}x{cao}",
                          "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-movflags", "+faststart", mp4],
                         stdin=subprocess.PIPE)
    canh = them_thuong_hieu(canh, goi)
    nen = Image.new("RGB", (rong, cao), (11, 20, 38))
    t, xong, srt = 0.0, 0, []
    doan = []
    for thu_tu, c in enumerate(canh):
        a, t = t, t + float(c["giay"])
        # cảnh Blender giữ nền xanh đậm vì khung 3D được dựng sẵn trên màu đó
        mau = NEN[""] if c.get("_3d") else NEN.get(goi.get("phongCach") or "", NEN[""])
        nen = Image.new("RGB", (rong, cao), mau)
        anh = khung(c, goi["tiLe"], logo, mau)
        tinh = anh.tobytes()
        so = round(t * FPS) - xong
        sim = mo.chuan(c["mo_phong"]) if c.get("mo_phong") else None
        so_lieu = bdo.chuan(c["bieu_do"]) if c.get("bieu_do") else None
        phim = [ImageOps.contain(Image.open(x).convert("RGB"), (int(rong * 0.84), int(cao * 0.44))) for x in c.get("_3d") or []]
        nhip = bl.FPS_3D
        if c.get("clip") or c.get("_video"):
            tep, nguon = c["_video"] if c.get("_video") else tim_clip(c["clip"])
            phim, nhip = khung_clip(tep, os.path.join(ra, "clip_%d" % thu_tu), float(c["giay"]), (int(rong * 0.84), int(cao * 0.42))), FPS
            khoi_chu(ImageDraw.Draw(anh), "Clip: " + nguon, cao * 0.685, rong, cao * 0.03, 18, (143, 184, 255))
            tinh = anh.tobytes()
        for i in range(so):
            hinh = anh
            if sim:
                hinh = anh.copy()
                mo.ve(ImageDraw.Draw(hinh), sim, i / FPS, (rong * 0.08, cao * 0.26, rong * 0.92, cao * 0.7), FONT)
            if so_lieu:
                hinh = anh.copy()
                bdo.ve(ImageDraw.Draw(hinh), so_lieu, i / FPS, (rong * 0.08, cao * 0.26, rong * 0.92, cao * 0.7), FONT)
            if phim:
                hinh = anh.copy()
                f = phim[int(i * nhip / FPS) % len(phim)]
                hinh.paste(f, ((rong - f.width) // 2, int(cao * 0.25)))
                if c.get("_3d"):
                    ImageDraw.Draw(hinh).text((rong / 2, cao * 0.695), "Mô hình Bo giản lược; không đúng tỉ lệ thực", font=ImageFont.truetype(FONT, 18), fill=(143, 184, 255), anchor="ma")
            if goi.get("kieu") == "trailer":
                p.stdin.write(kieu_trailer(hinh, nen, i, so, not sim and not so_lieu and not phim).tobytes())
            else:
                p.stdin.write(Image.blend(nen, hinh, i / 12).tobytes() if i < 12 else (hinh.tobytes() if sim or so_lieu or phim else tinh))
        xong += so
        if giong:
            doan.append(f"am_{thu_tu}.wav")
            am_canh(loi_doc.get(thu_tu), so / FPS, os.path.join(ra, doan[-1]))
        if c.get("loi"):
            srt.append(f"{len(srt) + 1}\n{gio(a)} --> {gio(t)}\n{' '.join(str(c['loi']).split())}\n")
    p.stdin.close()
    if p.wait():
        raise RuntimeError("ffmpeg lỗi")
    with open(os.path.join(ra, "phu_de.srt"), "w", encoding="utf-8") as f:
        f.write("\n".join(srt))
    if giong:
        ds = os.path.join(ra, "ds.txt")
        with open(ds, "w") as f:
            f.write("".join(f"file '{x}'\n" for x in doan))
        co_tieng = os.path.join(ra, "co_tieng.mp4")
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", mp4, "-f", "concat", "-safe", "0", "-i", ds,
                        "-c:v", "copy", "-c:a", "aac", "-b:a", "160k", "-movflags", "+faststart", co_tieng], check=True)
        os.replace(co_tieng, mp4)
        for x in doan + ["ds.txt"] + [os.path.basename(v) for v in loi_doc.values()]:
            os.remove(os.path.join(ra, x))
    if nhac:
        tron_nhac(mp4, nhac)
    for i, c in co_3d:
        for x in c["_3d"]:
            os.remove(x)
        os.rmdir(os.path.dirname(c["_3d"][0]))
    ghi_nhat_ky(goi, ra)
    co = doi_co(mp4, goi["tiLe"], goi.get("chatLuong"))
    kiem_dinh(mp4, goi["tiLe"], xong / FPS, bool(giong or nhac), ra, co)
    return mp4


if __name__ == "__main__":
    try:
        if "--thu" in sys.argv or os.environ.get("GOI_STUDIO", "").strip() in ("", "thu"):
            goi = {"tiLe": "9:16", "canh": [{"giay": 2, "chu": "Con lắc đơn: T = 2π√(l/g)", "loi": "Chu kì phụ thuộc chiều dài dây.", "loai": "Mô phỏng (chưa xác minh)"}]}
        else:
            goi = json.loads(os.environ["GOI_STUDIO"])
        print("Đã dựng:", dung(goi, logo="ui-assets/icons-3d/logo.webp", giong=os.environ.get("GIONG_STUDIO") if os.environ.get("GIONG_STUDIO") in GIONG else None))
    except (ValueError, KeyError, TypeError) as e:
        print("::error title=Gói dựng chưa đúng::%s" % " ".join(str(e).split()))
        sys.exit(1)
