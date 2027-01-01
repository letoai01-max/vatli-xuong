"""Đối chiếu mô phỏng với công thức giải tích, rồi dựng thử."""
import math, tempfile
import studio_mo_phong as mo, studio_dung as s

assert abs(mo.chu_ki_con_lac(1, 9.8, 1) - 2 * math.pi * math.sqrt(1 / 9.8)) < 1e-3
assert abs(mo.chu_ki_con_lac(1, 9.8, 90) / mo.chu_ki_con_lac(1, 9.8, 1) - 1.1803) < 1e-3
T = mo.chu_ki_con_lac(1, 9.8, 60)
assert abs(mo.goc_con_lac(1, 9.8, 60, T / 4)) < 0.01 and abs(mo.goc_con_lac(1, 9.8, 60, T / 2) + math.radians(60)) < 0.01
bay = 2 * 10 * math.sin(math.pi / 4) / 9.8
assert abs(mo.nem_xien(10, 45, 9.8, bay)[0] - 100 / 9.8) < 1e-6
for sai in ({"loai": "la"}, {"loai": "con_lac", "l": -1}):
    try:
        mo.chuan(sai)
        raise SystemExit("Phải báo lỗi: %s" % sai)
    except ValueError:
        pass
with tempfile.TemporaryDirectory() as d:
    for loai in mo.THAM_SO:
        s.dung({"tiLe": "9:16", "canh": [{"giay": 1, "chu": "Thử", "mo_phong": {"loai": loai}}]}, d)
print("ĐẠT: mô phỏng khớp công thức và dựng được cả 3 loại")
