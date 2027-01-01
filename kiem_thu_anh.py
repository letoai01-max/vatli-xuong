"""Kiểm thử cảnh có ảnh: chặn đường dẫn lạ, thiếu nguồn; ảnh vào đúng giữa khung."""
import os, tempfile
from PIL import Image
import studio_dung as s

goc = os.getcwd()
with tempfile.TemporaryDirectory() as d:
    os.chdir(d)
    os.mkdir("studio_tai_san")
    Image.new("RGB", (400, 300), (200, 0, 0)).save("studio_tai_san/a.png")
    for sai in ("../a.png", "a.png"):
        try:
            s.tim_anh(sai)
            raise SystemExit("Phải báo lỗi: " + sai)
        except ValueError:
            pass
    open("studio_tai_san/a.png.quyen.txt", "w", encoding="utf-8").write("Ảnh thử tự tạo\n")
    c = {"giay": 1, "chu": "A", "anh": "a.png"}
    assert s.khung(c, "16:9", None).getpixel((640, 338)) == (200, 0, 0)
    assert os.path.isfile(s.dung({"tiLe": "9:16", "canh": [c]}, "ra"))
    os.chdir(goc)
print("ĐẠT: ảnh")
