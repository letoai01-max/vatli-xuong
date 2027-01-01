"""studio_bieu_do.py - biểu đồ cột mọc dần từ số liệu người dùng nhập, bắt buộc ghi đơn vị và nguồn. [01/01/2027]"""
import math
from PIL import ImageFont


def chuan(bd):
    muc = bd.get("muc") or []
    if not 1 <= len(muc) <= 8:
        raise ValueError("Biểu đồ cần 1-8 cột")
    kq = [(str(m[0])[:30], float(m[1])) for m in muc]
    if not all(math.isfinite(v) and v >= 0 for _, v in kq):
        raise ValueError("Giá trị cột phải là số không âm")
    don_vi, nguon = str(bd.get("don_vi") or "").strip(), str(bd.get("nguon") or "").strip()
    if not don_vi or not nguon:
        raise ValueError("Biểu đồ phải có don_vi và nguon")
    return {"muc": kq, "don_vi": don_vi[:30], "nguon": nguon[:120]}


def chieu_cao(v, lon_nhat, cao, t):
    """Cột tỉ lệ đúng với giá trị (gốc 0), mọc hết trong 1,5 giây."""
    return 0 if lon_nhat <= 0 else cao * v / lon_nhat * min(1.0, t / 1.5)


def ve(d, bd, t, hop, font):
    x0, y0, x1, y1 = hop
    day, cao = y1 - 70, y1 - 70 - y0 - 30
    rong = (x1 - x0) / len(bd["muc"])
    lon = max(v for _, v in bd["muc"])

    def chu(s, x, y, rong_toi_da, co=22, mau=(235, 240, 250)):
        f = ImageFont.truetype(font, co)
        while d.textlength(s, font=f) > rong_toi_da and f.size > 10:
            f = ImageFont.truetype(font, f.size - 1)
        d.text((x, y), s, font=f, fill=mau, anchor="ma")

    d.line([(x0, day), (x1, day)], fill=(143, 184, 255), width=2)
    for i, (ten, v) in enumerate(bd["muc"]):
        cx = x0 + rong * (i + 0.5)
        h = chieu_cao(v, lon, cao, t)
        d.rectangle([cx - rong * 0.3, day - h, cx + rong * 0.3, day], fill=(255, 205, 80))
        chu("%g" % v, cx, day - h - 28, rong * 0.95)
        chu(ten, cx, day + 8, rong * 0.95)
    chu("Đơn vị: %s · Nguồn: %s" % (bd["don_vi"], bd["nguon"]), (x0 + x1) / 2, day + 40, x1 - x0, 20, (143, 184, 255))
