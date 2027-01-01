"""Kiểm thử biểu đồ: tỉ lệ cột, chặn số liệu thiếu nguồn, dựng thử."""
import tempfile
import studio_bieu_do as b, studio_dung as s

assert b.chieu_cao(5, 10, 100, 9) == 50 and b.chieu_cao(10, 10, 100, 0.75) == 50
du = {"muc": [["Sắt", 7.9], ["Nhôm", 2.7]], "don_vi": "g/cm³", "nguon": "SGK"}
for sai in (dict(du, nguon=""), dict(du, muc=[["a", -1]]), dict(du, muc=[["a", "nan"]])):
    try:
        b.chuan(sai)
        raise SystemExit("Phải báo lỗi: %s" % sai)
    except ValueError:
        pass
with tempfile.TemporaryDirectory() as d:
    v = s.dung({"tiLe": "16:9", "canh": [{"giay": 3, "chu": "Khối lượng riêng", "bieu_do": du}]}, d)
    assert abs(s.do_dai(v) - 3) < 0.1
print("ĐẠT: biểu đồ")
