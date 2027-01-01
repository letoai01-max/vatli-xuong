"""studio_dung.py - dựng MP4 chữ động + SRT từ gói storyboard đã duyệt. Độc lập với render.py. Giọng đọc tuỳ chọn, chưa có nhạc. [01/01/2027]"""
import json, os, subprocess, sys
from PIL import Image, ImageDraw, ImageFont
import studio_mo_phong as mo

CO = {"16:9": (1280, 720), "9:16": (720, 1280), "1:1": (1080, 1080)}
FPS = 24
FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"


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


def khung(c, ti_le, logo):
    rong, cao = CO[ti_le]
    anh = Image.new("RGB", (rong, cao), (11, 20, 38))
    ve = ImageDraw.Draw(anh)
    khoi_chu(ve, "Mô phỏng lí tưởng tính từ công thức" if c.get("mo_phong") else c.get("loai", ""), cao * 0.04, rong, cao * 0.06, 24, (143, 184, 255))
    khoi_chu(ve, c.get("chu") or c.get("hinh", ""), cao * (0.12 if c.get("mo_phong") else 0.3), rong, cao * (0.12 if c.get("mo_phong") else 0.36), 60, (255, 255, 255))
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


def dung(goi, ra="studio_ra", logo=None, giong=None, doc=doc_edge):
    canh = kiem(goi)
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
    p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{rong}x{cao}",
                          "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-movflags", "+faststart", mp4],
                         stdin=subprocess.PIPE)
    nen = Image.new("RGB", (rong, cao), (11, 20, 38))
    t, xong, srt = 0.0, 0, []
    doan = []
    for thu_tu, c in enumerate(canh):
        a, t = t, t + float(c["giay"])
        anh = khung(c, goi["tiLe"], logo)
        tinh = anh.tobytes()
        so = round(t * FPS) - xong
        sim = mo.chuan(c["mo_phong"]) if c.get("mo_phong") else None
        for i in range(so):
            hinh = anh
            if sim:
                hinh = anh.copy()
                mo.ve(ImageDraw.Draw(hinh), sim, i / FPS, (rong * 0.08, cao * 0.26, rong * 0.92, cao * 0.7), FONT)
            p.stdin.write(Image.blend(nen, hinh, i / 12).tobytes() if i < 12 else (hinh.tobytes() if sim else tinh))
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
    return mp4


if __name__ == "__main__":
    if "--thu" in sys.argv:
        goi = {"tiLe": "9:16", "canh": [{"giay": 2, "chu": "Con lắc đơn: T = 2π√(l/g)", "loi": "Chu kì phụ thuộc chiều dài dây.", "loai": "Mô phỏng (chưa xác minh)"}]}
    else:
        goi = json.loads(os.environ["GOI_STUDIO"])
    print("Đã dựng:", dung(goi, logo="ui-assets/icons-3d/logo.webp", giong=os.environ.get("GIONG_STUDIO") if os.environ.get("GIONG_STUDIO") in GIONG else None))
