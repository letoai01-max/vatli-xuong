"""Kiểm thử phần 3D bằng khung giả (không cần Blender)."""
import os, subprocess, tempfile
from PIL import Image
import studio_dung as s, studio_blender as b

assert b.lop_electron(11) == [2, 8, 1]


def gia(z, thu_muc, rong, cao):
    os.makedirs(thu_muc)
    ds = [os.path.join(thu_muc, "%03d.png" % i) for i in range(2)]
    for x in ds:
        Image.new("RGB", (rong, cao), (0, 200, 0)).save(x)
    return ds


b.dung_khung = gia
goi = {"tiLe": "16:9", "canh": [{"giay": 1, "chu": "A", "mo_hinh_3d": {"z": 11}}]}
with tempfile.TemporaryDirectory() as d:
    os.environ.pop("STUDIO_3D", None)
    try:
        s.dung(goi, d)
        raise SystemExit("Phải chặn khi công tắc tắt")
    except ValueError:
        pass
    os.environ["STUDIO_3D"] = "co"
    v = s.dung(goi, d)
    anh = os.path.join(d, "k.png")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-ss", "0.8", "-i", v, "-frames:v", "1", anh], check=True)
    r, g, bl = Image.open(anh).convert("RGB").getpixel((640, 320))
    assert g > 150 and r < 60, "khung 3D không vào video"
    assert not os.path.exists(os.path.join(d, "khung3d_0"))
print("ĐẠT: 3D (công tắc và ghép khung)")
