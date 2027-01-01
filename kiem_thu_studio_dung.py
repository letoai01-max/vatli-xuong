"""Kiểm thử studio_dung.py bằng giọng giả (âm bíp), không gọi mạng. Cần ffmpeg, pillow."""
import subprocess, tempfile
import studio_dung as s


def gia(chu, giong, tep):
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i", "sine=frequency=440:duration=3", tep], check=True)


def luong(tep):
    return subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "stream=codec_type", "-of", "csv=p=0", tep], text=True).split()


goi = {"tiLe": "16:9", "canh": [{"giay": 1, "chu": "A", "loi": "Lời đọc"}, {"giay": 2, "chu": "B"}]}
with tempfile.TemporaryDirectory() as d:
    v = s.dung(goi, d)
    assert luong(v) == ["video"] and abs(s.do_dai(v) - 3) < 0.1
    v = s.dung(goi, d, giong="nu", doc=gia)
    assert sorted(luong(v)) == ["audio", "video"] and 5.3 < s.do_dai(v) < 5.7, s.do_dai(v)
    assert goi["canh"][0]["giay"] == 1
    assert "00:00:03," in open(d + "/phu_de.srt", encoding="utf-8").read()
print("ĐẠT: dựng câm như cũ và dựng có tiếng")
