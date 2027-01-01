"""Kiểm thử ảnh AI bằng ảnh giả, không gọi mạng, không tốn tiền."""
import os, tempfile
from PIL import Image
import studio_dung as s

goi = {"tiLe": "16:9", "canh": [{"giay": 1, "chu": "A", "anh_ai": "con lắc"}]}
da_goi = []


def gia(mo_ta, tep, ti_le):
    da_goi.append(mo_ta)
    Image.new("RGB", (64, 36), (0, 200, 0)).save(tep)
    return "ảnh giả"


day_du = {"STUDIO_ANH_AI_BAT": "1", "STUDIO_ANH_AI_XAC_NHAN": "co", "STUDIO_GEMINI_KEY": "k"}
with tempfile.TemporaryDirectory() as d:
    for thieu in day_du:  # thiếu bất kì khoá nào cũng không được gọi AI
        for k in day_du:
            os.environ.pop(k, None)
        os.environ.update({k: v for k, v in day_du.items() if k != thieu})
        try:
            s.dung(goi, d, ve_ai=gia)
            raise SystemExit("Phải chặn khi thiếu " + thieu)
        except ValueError:
            assert not da_goi
    os.environ.update(day_du)
    assert os.path.isfile(s.dung(goi, d, ve_ai=gia)) and len(da_goi) == 1
    try:
        s.dung(dict(goi, canh=goi["canh"] * 4), d, ve_ai=gia)
        raise SystemExit("Phải chặn quá 3 ảnh")
    except ValueError:
        assert len(da_goi) == 1
print("ĐẠT: ảnh AI (khoá và giới hạn)")
