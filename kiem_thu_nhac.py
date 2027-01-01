"""Kiểm thử nhạc nền bằng âm bíp, không gọi mạng."""
import os, subprocess, tempfile
import studio_dung as s
import kiem_thu_studio_dung as kt  # chạy luôn kiểm thử dựng câm/có tiếng

goc = os.getcwd()
with tempfile.TemporaryDirectory() as d:
    os.chdir(d)
    os.mkdir("studio_tai_san")
    kt.gia("", "", "studio_tai_san/n.wav")
    goi = {"tiLe": "1:1", "nhac": "n.wav", "canh": [{"giay": 5, "chu": "A", "loi": "B"}]}
    for sai in ("../n.wav", "n.wav"):  # đường dẫn lạ; thiếu ghi chú quyền
        try:
            s.tim_nhac(sai)
            raise SystemExit("Phải báo lỗi: " + sai)
        except ValueError:
            pass
    open("studio_tai_san/n.wav.quyen.txt", "w").write("âm thử tự tạo")
    for giong in (None, "nu"):
        v = s.dung(goi, "ra", giong=giong, doc=kt.gia)
        assert sorted(kt.luong(v)) == ["audio", "video"] and abs(s.do_dai(v) - 5) < 0.2, s.do_dai(v)
    os.chdir(goc)
print("ĐẠT: nhạc nền")
