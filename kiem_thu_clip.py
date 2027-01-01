"""Kiểm thử clip của người dùng và phong cách nền."""
import os, subprocess, tempfile
from PIL import Image
import studio_dung as s

goc = os.getcwd()
with tempfile.TemporaryDirectory() as d:
    os.chdir(d)
    os.mkdir("studio_tai_san")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i", "color=c=0x00ff00:s=320x180:d=1", "-pix_fmt", "yuv420p", "studio_tai_san/c.mp4"], check=True)
    goi = {"tiLe": "16:9", "phongCach": "bang", "canh": [{"giay": 2, "chu": "A", "clip": "c.mp4"}]}
    try:
        s.kiem(goi)
        raise SystemExit("Phải đòi ghi chú quyền")
    except ValueError:
        pass
    open("studio_tai_san/c.mp4.quyen.txt", "w", encoding="utf-8").write("Clip thử tự tạo")
    v = s.dung(goi, "ra")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-ss", "1.5", "-i", v, "-frames:v", "1", "k.png"], check=True)
    a = Image.open("k.png").convert("RGB")
    r, g, b = a.getpixel((640, 338))
    assert g > 200 and r < 60, "clip không vào video"
    r, g, b = a.getpixel((5, 5))
    assert g > b, "nền bảng xanh chưa áp dụng"
    os.chdir(goc)
print("ĐẠT: clip và phong cách")
