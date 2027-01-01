"""studio_bieu_do.py - biểu đồ cột và đồ thị đường vẽ dần từ số liệu người dùng nhập, bắt buộc ghi đơn vị và nguồn. [01/01/2027]"""
import math
from PIL import ImageFont


def _nhan(bd):
    don_vi, nguon = str(bd.get("don_vi") or "").strip(), str(bd.get("nguon") or "").strip()
    if not don_vi or not nguon:
        raise ValueError("Biểu đồ phải có don_vi và nguon")
    return {"don_vi": don_vi[:30], "nguon": nguon[:120]}


def chuan(bd):
    if bd.get("kieu") == "duong":
        diem = [(float(x), float(y)) for x, y in bd.get("diem") or []]
        if not 2 <= len(diem) <= 50 or not all(math.isfinite(v) and v >= 0 for d in diem for v in d):
            raise ValueError("Đồ thị cần 2-50 điểm, số không âm")
        if any(a[0] >= b[0] for a, b in zip(diem, diem[1:])):
            raise ValueError("Giá trị trục ngang phải tăng dần")
        return dict(_nhan(bd), diem=diem, truc_x=str(bd.get("truc_x") or "")[:30])
    muc = bd.get("muc") or []
    if not 1 <= len(muc) <= 8:
        raise ValueError("Biểu đồ cần 1-8 cột")
    kq = [(str(m[0])[:30], float(m[1])) for m in muc]
    if not all(math.isfinite(v) and v >= 0 for _, v in kq):
        raise ValueError("Giá trị cột phải là số không âm")
    return dict(_nhan(bd), muc=kq)


def chieu_cao(v, lon_nhat, cao, t):
    """Cột tỉ lệ đúng với giá trị (gốc 0), mọc hết trong 1,5 giây."""
    return 0 if lon_nhat <= 0 else cao * v / lon_nhat * min(1.0, t / 1.5)


def ve(d, bd, t, hop, font):
    x0, y0, x1, y1 = hop
    day, cao = y1 - 70, y1 - 70 - y0 - 30

    def chu(s, x, y, rong_toi_da, co=22, mau=(235, 240, 250)):
        f = ImageFont.truetype(font, co)
        while d.textlength(s, font=f) > rong_toi_da and f.size > 10:
            f = ImageFont.truetype(font, f.size - 1)
        d.text((x, y), s, font=f, fill=mau, anchor="ma")

    if "diem" in bd:
        pts = bd["diem"]
        a, b = pts[0][0], pts[-1][0]
        tren = max(y for _, y in pts) or 1
        trai, phai = x0 + 60, x1 - 20
        xy = [(trai + (phai - trai) * (x - a) / (b - a), day - cao * y / tren) for x, y in pts]
        d.line([(trai, day - cao), (trai, day), (phai, day)], fill=(143, 184, 255), width=2)
        het = trai + (phai - trai) * min(1.0, t / 2)  # vẽ dần trong 2 giây
        for (px, py), (qx, qy) in zip(xy, xy[1:]):
            if px < het:
                k = min(1.0, (het - px) / (qx - px))
                d.line([(px, py), (px + (qx - px) * k, py + (qy - py) * k)], fill=(255, 205, 80), width=4)
        for (px, py) in xy:
            if px <= het:
                d.ellipse([px - 5, py - 5, px + 5, py + 5], fill=(235, 240, 250))
        chu("%g" % tren, trai - 30, day - cao - 12, 56)
        chu("0", trai - 20, day - 12, 30)
        chu("%g" % a, trai, day + 8, 80)
        chu("%g" % b, phai - 20, day + 8, 80)
        chu(bd["truc_x"], (x0 + x1) / 2, day + 8, (x1 - x0) * 0.5)
        chu("Đơn vị: %s · Nguồn: %s" % (bd["don_vi"], bd["nguon"]), (x0 + x1) / 2, day + 40, x1 - x0, 20, (143, 184, 255))
        return
    rong = (x1 - x0) / len(bd["muc"])
    lon = max(v for _, v in bd["muc"])
    d.line([(x0, day), (x1, day)], fill=(143, 184, 255), width=2)
    for i, (ten, v) in enumerate(bd["muc"]):
        cx = x0 + rong * (i + 0.5)
        h = chieu_cao(v, lon, cao, t)
        d.rectangle([cx - rong * 0.3, day - h, cx + rong * 0.3, day], fill=(255, 205, 80))
        chu("%g" % v, cx, day - h - 28, rong * 0.95)
        chu(ten, cx, day + 8, rong * 0.95)
    chu("Đơn vị: %s · Nguồn: %s" % (bd["don_vi"], bd["nguon"]), (x0 + x1) / 2, day + 40, x1 - x0, 20, (143, 184, 255))
