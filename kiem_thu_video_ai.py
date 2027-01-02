"""Kiểm thử video AI bằng clip giả: không gọi mạng, không tốn tiền."""
import os, subprocess, tempfile
from PIL import Image
import studio_dung as s, studio_video_ai as va

assert va.tim_video({"steps": [{"content": [{"mime_type": "video/mp4", "data": "eA=="}]}]})["data"] == "eA=="
assert va.tim_video({"steps": []}) is None
da_goi = []


def gia(mo_ta, tep, ti_le, giay):
    da_goi.append(mo_ta)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i", "color=c=0x00ff00:s=320x180:d=1", "-pix_fmt", "yuv420p", tep], check=True)
    return "clip giả"


goi = {"tiLe": "16:9", "canh": [{"giay": 2, "chu": "A", "video_ai": "sóng biển"}]}
du = {"STUDIO_VIDEO_AI_BAT": "1", "STUDIO_VIDEO_AI_XAC_NHAN": "co", "STUDIO_GEMINI_KEY": "k"}
with tempfile.TemporaryDirectory() as d:
    for thieu in du:
        for k in du:
            os.environ.pop(k, None)
        os.environ.update({k: v for k, v in du.items() if k != thieu})
        try:
            s.dung(goi, d, ve_video=gia)
            raise SystemExit("Phải chặn khi thiếu " + thieu)
        except ValueError:
            assert not da_goi
    os.environ.update(du)
    s.dung(dict(goi, chatLuong="xem_truoc"), d, ve_video=gia)
    assert not da_goi, "xem trước không được gọi AI"
    v = s.dung(goi, d, ve_video=gia)
    k = os.path.join(d, "k.png")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-ss", "1.5", "-i", v, "-frames:v", "1", k], check=True)
    r, g, b = Image.open(k).convert("RGB").getpixel((640, 338))
    assert g > 200 and r < 60 and len(da_goi) == 1
print("ĐẠT: video AI (khoá, xem trước, ghép clip)")
