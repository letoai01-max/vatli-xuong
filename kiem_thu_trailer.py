"""Kiểm thử nhịp trailer: độ dài giữ nguyên, mở/khép cảnh tối, giữa cảnh sáng."""
from PIL import Image
import tempfile
import studio_dung as s

nen, trang = Image.new("RGB", (64, 36), (0, 0, 0)), Image.new("RGB", (64, 36), (255, 255, 255))
sang = lambda i: s.kieu_trailer(trang, nen, i, 48, True).getpixel((32, 18))[0]
assert sang(0) < 60 and sang(24) == 255 and sang(47) < 60
with tempfile.TemporaryDirectory() as d:
    v = s.dung({"tiLe": "16:9", "kieu": "trailer", "canh": [{"giay": 1, "chu": "A"}, {"giay": 1, "chu": "B", "mo_phong": {"loai": "song"}}]}, d)
    assert abs(s.do_dai(v) - 2) < 0.1
print("ĐẠT: trailer")
