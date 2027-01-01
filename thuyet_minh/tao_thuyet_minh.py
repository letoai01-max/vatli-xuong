"""tao_thuyet_minh.py – THÊM LỜI THUYẾT MINH cho phim giới thiệu hệ sinh thái (workflow thuyet_minh.yml)

Đọc thuyet_minh/loi_thoai.json -> tạo giọng từng đoạn (edge-tts) -> đặt đúng mốc cảnh -> hạ nhạc nền khi có lời.
Phim từng agent: lời ở thuyet_minh/loi_thoai_agent.json -> <mã>-thuyet-minh.mp4/.vtt, giọng ở thuyet_minh/giong/.
Video gốc KHÔNG bị ghi đè; hình được sao chép nguyên (-c:v copy). Sản phẩm:
  ui-assets/videos/he-sinh-thai-thuyet-minh.mp4  (hình gốc + nhạc nền đã hạ + giọng đọc)
  ui-assets/videos/he-sinh-thai-thuyet-minh.vtt  (phụ đề)
  thuyet_minh/giong_thuyet_minh.wav              (riêng giọng đọc, để lưu/chỉnh)
[31/12/2026] Tạo mới.
"""
import asyncio
import json
import subprocess
import tempfile
from pathlib import Path

GOC = Path(__file__).resolve().parent.parent
LOI = GOC / "thuyet_minh" / "loi_thoai.json"
VIDEO = GOC / "ui-assets" / "videos" / "he-sinh-thai.mp4"
RA_MP4 = VIDEO.with_name("he-sinh-thai-thuyet-minh.mp4")
RA_VTT = VIDEO.with_name("he-sinh-thai-thuyet-minh.vtt")
RA_WAV = GOC / "thuyet_minh" / "giong_thuyet_minh.wav"
LOI_AGENT = GOC / "thuyet_minh" / "loi_thoai_agent.json"

NHAC_KHI_CO_LOI = 0.2      # khoảng -14 dB (phương án: thấp hơn giọng đọc 12–18 dB)
CHUYEN = 0.25              # giây hạ/nâng nhạc
TANG_TOC_TOI_DA = 1.3      # đọc dài hơn cảnh thì tăng tốc, tối đa mức này


def chay(*lenh):
    r = subprocess.run([str(x) for x in lenh], capture_output=True, text=True)
    if r.returncode:
        raise RuntimeError(f"{lenh[0]} lỗi: {r.stderr[-800:]}")
    return r.stdout


def thoi_luong(tep):
    return float(chay("ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", tep))


def doc_edge(chu, giong, toc_do, ra):
    """Giọng đọc -> tệp MP3, thử lại 3 lần."""
    import edge_tts
    loi = None
    for _ in range(3):
        try:
            asyncio.run(edge_tts.Communicate(chu, giong, rate=toc_do).save(str(ra)))
            if Path(ra).stat().st_size > 1000:
                return
            loi = "tệp âm thanh rỗng"
        except Exception as e:  # noqa: BLE001 – mạng chập chờn: thử lại
            loi = e
    raise RuntimeError(f"Không tạo được giọng đọc cho “{chu}”: {loi}")


def doan_co_loi(moc):
    """Gộp các đoạn lời sát nhau để nhạc không phập phồng giữa hai câu."""
    gop = []
    for a, b in moc:
        if gop and a - gop[-1][1] < 1.0:
            gop[-1][1] = b
        else:
            gop.append([a, b])
    return gop


def thoi_gian_vtt(t):
    ms = round(t * 1000)
    return f"00:{ms // 60000:02d}:{ms // 1000 % 60:02d}.{ms % 1000:03d}"


def co_tieng(video):
    return bool(chay("ffprobe", "-v", "error", "-select_streams", "a", "-show_entries", "stream=index",
                     "-of", "csv=p=0", video).strip())


def tao(cau_hinh, video, ra_mp4, ra_vtt, ra_wav, doc=doc_edge):
    dai = thoi_luong(video)
    with tempfile.TemporaryDirectory() as tam:
        tam = Path(tam)
        vao, loc, moc, phu_de = [], [], [], []
        for i, d in enumerate(cau_hinh["doan"]):
            tho, gon = tam / f"{i}.mp3", tam / f"{i}.wav"
            doc(d.get("doc") or d["chu"], cau_hinh["giong"], cau_hinh["tocDo"], tho)
            # cắt khoảng lặng đầu và cuối của tệp giọng đọc
            cat = "silenceremove=start_periods=1:start_threshold=-45dB"
            chay("ffmpeg", "-y", "-v", "error", "-i", tho, "-af", f"{cat},areverse,{cat},areverse",
                 "-ar", "44100", "-ac", "2", gon)
            n, o = thoi_luong(gon), d["den"] - d["tu"]
            he_so = max(1.0, n / o)
            if he_so > TANG_TOC_TOI_DA:
                raise RuntimeError(f"Câu “{d['chu']}” dài {n:.1f}s, cảnh chỉ {o:.1f}s: rút ngắn trong loi_thoai.json")
            n /= he_so
            vao += ["-i", gon]
            loc.append(f"[{i}:a]atempo={he_so:.4f},afade=t=in:d=0.03,afade=t=out:st={max(0, n - 0.08):.3f}:d=0.08,"
                       f"adelay={round(d['tu'] * 1000)}:all=1[g{i}]")
            moc.append((d["tu"], d["tu"] + n))
            phu_de.append(f"{thoi_gian_vtt(d['tu'])} --> {thoi_gian_vtt(d['tu'] + n)}\n{d['chu']}\n")
        k = len(moc)
        loc.append("".join(f"[g{i}]" for i in range(k)) +
                   f"amix=inputs={k}:normalize=0,loudnorm=I=-16:TP=-2:LRA=11,aresample=44100,apad,atrim=0:{dai}[giong]")
        chay("ffmpeg", "-y", "-v", "error", *vao, "-filter_complex", ";".join(loc), "-map", "[giong]", ra_wav)

    # đường bao âm lượng nhạc: 1 khi không có lời, NHAC_KHI_CO_LOI khi có lời, chuyển dần trong CHUYEN giây
    phan = [f"clip(min((t-{a - CHUYEN:.3f})/{CHUYEN},({b + CHUYEN:.3f}-t)/{CHUYEN}),0,1)" for a, b in doan_co_loi(moc)]
    bao = f"1-{1 - NHAC_KHI_CO_LOI:.2f}*min(1,{'+'.join(phan)})"
    if co_tieng(video):
        tron = (f"[0:a]volume='{bao}':eval=frame[nhac];[nhac][1:a]amix=inputs=2:normalize=0:duration=first,"
                f"alimiter=limit=0.89:level=false[a]")
    else:   # phim không có nhạc (E-learning): chỉ có giọng đọc
        tron = "[1:a]alimiter=limit=0.89:level=false[a]"
    chay("ffmpeg", "-y", "-v", "error", "-i", video, "-i", ra_wav, "-filter_complex", tron,
         "-map", "0:v", "-map", "[a]", "-c:v", "copy", "-c:a", "aac", "-b:a", "160k",
         "-movflags", "+faststart", ra_mp4)
    Path(ra_vtt).write_text("WEBVTT\n\n" + "\n".join(phu_de), encoding="utf-8")
    if abs(thoi_luong(ra_mp4) - dai) > 0.2:
        raise RuntimeError("Thời lượng video mới lệch so với bản gốc")
    print(f"Xong: {Path(ra_mp4).name} ({thoi_luong(ra_mp4):.1f}s, {k} câu)")


def tao_tat_ca(doc=doc_edge, thu_muc_video=VIDEO.parent, thu_muc_giong=RA_WAV.parent):
    """Phim hệ sinh thái + phim từng agent. Một phim lỗi không làm mất các phim đã xong."""
    chung = json.loads(LOI.read_text(encoding="utf-8"))
    viec = [("he-sinh-thai", chung["doan"], thu_muc_giong / RA_WAV.name)]
    viec += [(ma, doan, thu_muc_giong / "giong" / f"{ma}.wav")
             for ma, doan in json.loads(LOI_AGENT.read_text(encoding="utf-8")).items() if not ma.startswith("_")]
    rieng = json.loads(LOI_AGENT.read_text(encoding="utf-8")).get("_giong", chung["giong"])   # giọng riêng cho phim agent
    loi = []
    for ma, doan, wav in viec:
        wav.parent.mkdir(parents=True, exist_ok=True)
        ra = thu_muc_video / f"{ma}-thuyet-minh.mp4"
        try:
            tao({**chung, "giong": chung["giong"] if ma == "he-sinh-thai" else rieng, "doan": doan}, VIDEO.with_name(f"{ma}.mp4"), ra, ra.with_suffix(".vtt"), wav, doc)
        except Exception as e:  # noqa: BLE001 – ghi nhận rồi làm phim tiếp theo
            loi.append(f"{ma}: {e}")
            print(f"::warning::{ma}: {e}")
    return loi


if __name__ == "__main__":
    if tao_tat_ca():
        raise SystemExit(1)
