"""
dung_tram_glb.py – DỰNG BỘ TRẠM 3D DÙNG CHUNG CHO PHÂN HỆ "QUY TRÌNH 3D" (tram.glb)          [27/12/2026, bản 5]

Thay cho 6 cảnh dựng sẵn của dung_glb.py: mỗi "kieu" trong danh_muc.json là MỘT mô hình, trang web (quy-trinh-3d.js) tự xếp trạm,
bệ và đường nối. Đổi thứ tự / số trạm / kieu trong danh_muc.json thì KHÔNG phải dựng lại; chỉ dựng lại khi thêm kieu mới.
Cùng ngôn ngữ hình với biểu tượng agent (dung_agent_glb.py): thân kính màu, chi tiết phát sáng bên trong, góc bo thật.
Tên nút: <kieu>_mh_<chi tiết>. Tên vật liệu quyết định cách tô ở trang web (màu lấy theo quy trình):
  than thân kính màu · phu kính màu sẫm · giay kính trắng · trong kính trong · kim kim loại · nhan phát sáng màu quy trình · trang phát sáng trắng
Chạy: pip install trimesh shapely mapbox_earcut numpy scipy scikit-image ; python dung_tram_glb.py
Rồi NÉN: npx @gltf-transform/cli@4 meshopt tram.glb tram.glb --level medium   (và tăng phien_ban trong danh_muc.json)
"""
import math
import os
import sys

import numpy as np
import trimesh
from shapely.geometry import LineString, Point, Polygon, box as o_vuong
from shapely.ops import unary_union

GOC = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(GOC, "..", "agents-3d"))
import dung_agent_glb as A  # noqa: E402
from dung_agent_glb import bo_hop, bo_tru, cau, cung, dat, dun_bo, gop, muot, ngoi_sao, ong, quay_vien, tru, vl, xuyen  # noqa: E402

VL = {k: vl([0.6, 0.6, 0.6], ten=k) for k in ("than", "phu", "giay", "trong", "kim", "nhan", "trang")}
NG = -0.12                                                   # độ ngả chung của các tấm đứng
DOI = {"mau": "than", "sau": "phu", "sau_vien": "phu", "trang": "giay", "kinh": "trong", "kim": "kim", "nhan": "nhan", "vang": "than", "toi_chan": "kim", "may": "than"}


def tam(w, h, y, z=0.0, d=0.07, r=0.05, x=0.0, ry=0.0):
    return bo_hop(w, h, d, r, x=x, y=y, z=z, rx=NG, ry=ry)


def tren(y0, x, y, dz):                                      # điểm trên mặt trước của tấm ngả có tâm (0, y0, 0)
    dy = y - y0
    return dict(x=x, y=y0 + dy * math.cos(NG) - dz * math.sin(NG), z=dy * math.sin(NG) + dz * math.cos(NG), rx=NG)


def vach(w, h, y0, x, y, dz=0.06, d=0.03, r=0.014):
    return bo_hop(w, h, d, min(r, h / 2.2), chia=1, **tren(y0, x, y, dz))


def hinh(poly, d, y0, x, y, dz=0.07, b=0.01):
    return dun_bo(poly, d, b=b, **tren(y0, x, y, dz))


def tich(k=1.0):
    return Polygon([(-0.24 * k, 0.0), (-0.15 * k, 0.09 * k), (-0.05 * k, -0.01 * k), (0.17 * k, 0.22 * k), (0.26 * k, 0.13 * k), (-0.05 * k, -0.19 * k)])


def mui_ten(k=1.0):                                          # mũi tên chỉ xuống, tâm ở gốc
    return Polygon([(-0.07 * k, 0.25 * k), (0.07 * k, 0.25 * k), (0.07 * k, 0.0), (0.19 * k, 0.0), (0, -0.23 * k), (-0.19 * k, 0.0), (-0.07 * k, 0.0)])


def khung(poly, day):                                        # viền rỗng của một đa giác
    return poly.difference(poly.buffer(-day))


def dun_ho(poly, cao, **k):                                  # đùn hình có lỗ
    m = trimesh.creation.extrude_polygon(poly, cao)
    m.apply_translation([0, 0, -cao / 2])
    return dat(m, **k)


def chan(h=0.3):
    return gop([tru(0.045, h, n=24), bo_tru(0.2, 0.05, 0.02, n=48)])


def giay_goc(w, h, g):                                       # tờ giấy cắt góc trên phải
    return Polygon([(-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2 - g), (w / 2 - g, h / 2), (-w / 2, h / 2)]).buffer(-0.03).buffer(0.03)


def to_giay(w, h, y, g=0.2, dong=4, x=0.0, z=0.0, ry=0.0, sang="phu"):
    ds = [(dun_bo(giay_goc(w, h, g), 0.05, b=0.012, x=x, y=y, z=z, rx=NG, ry=ry), "giay"),
          (dun_bo(Polygon([(w / 2 - g, h / 2 - 0.01), (w / 2 - g, h / 2 - g), (w / 2 - 0.01, h / 2 - g)]), 0.07, b=0.008, x=x, y=y, z=z, rx=NG, ry=ry), "than")]
    if dong:
        ds.append((gop([vach(w * (0.42 if k == 0 else 0.7 - 0.16 * (k % 2)), 0.045, y, x - (w * 0.35 - w * (0.42 if k == 0 else 0.7 - 0.16 * (k % 2)) / 2), y + h / 2 - 0.2 - 0.15 * k, 0.04 + z)
                        for k in range(dong)]), sang))
    return ds


def tu_agent(ham):                                           # dùng lại mô hình biểu tượng agent, đổi tên vật liệu
    return [(m, "trang" if mat.name == "nhan" and min(mat.emissiveFactor) > 0.55 else DOI.get(mat.name, "than")) for m, mat, _ in ham("#8080ff")]


# ---------------- 27 loại trạm: trả [(khối, vật liệu)], mặt bệ ở y = 0, cao khoảng 1,2 ----------------
def doc_de():
    ds = to_giay(0.74, 0.98, 0.66, dong=5)
    goc = []
    for sx in (-1, 1):
        for sy in (-1, 1):
            goc += [vach(0.2, 0.05, 0.66, sx * 0.44, 0.66 + sy * 0.56, 0.03, 0.05), vach(0.05, 0.2, 0.66, sx * 0.515, 0.66 + sy * 0.485, 0.03, 0.05)]
    return ds + [(gop(goc), "kim"), (vach(1.12, 0.05, 0.66, 0, 0.6, 0.12, 0.05, 0.02), "nhan"), (vach(1.0, 0.018, 0.66, 0, 0.6, 0.15, 0.03), "trang")]


def duyet():
    y = 0.68
    return [(tam(0.86, 1.1, y), "than"), (tam(0.72, 0.92, y - 0.03, 0.045, 0.02, 0.008), "giay"), (bo_hop(0.34, 0.11, 0.12, 0.03, **tren(y, 0, y + 0.55, 0.0)), "kim"),
            (gop([vach(0.34, 0.05, y, 0.11, y + 0.28 - 0.21 * k, 0.07) for k in range(4)]), "phu"),
            (gop([hinh(tich(0.42), 0.03, y, -0.2, y + 0.28 - 0.21 * k, 0.08, 0.004) for k in range(3)]), "nhan"),
            (dat(bo_tru(0.23, 0.08, 0.025, y=-0.04), x=0.36, y=0.3, z=0.3, rx=math.pi / 2 + NG), "than"), (dun_bo(tich(0.62), 0.04, b=0.006, x=0.36, y=0.3, z=0.37, rx=NG), "trang")]


def tu_giai():
    y = 0.66
    phim = [vach(0.13, 0.12, y, -0.255 + 0.17 * (k % 4), y + 0.08 - 0.165 * (k // 4), 0.09, 0.06, 0.025) for k in range(16) if k not in (11, 15)]
    return [(tam(0.86, 1.1, y, d=0.13, r=0.07), "than"), (vach(0.7, 0.26, y, 0, y + 0.34, 0.075, 0.03, 0.03), "phu"), (gop(phim), "giay"),
            (vach(0.13, 0.285, y, 0.255, y - 0.3325, 0.09, 0.06, 0.025), "nhan"),
            (gop([vach(0.2, 0.035, y, -0.17, y + 0.37, 0.1, 0.02), vach(0.2, 0.035, y, -0.17, y + 0.30, 0.1, 0.02), vach(0.1, 0.035, y, 0.17, y + 0.335, 0.1, 0.02), vach(0.035, 0.1, y, 0.17, y + 0.335, 0.1, 0.02)]), "trang")]


def trung_lap():
    a = [(dun_bo(giay_goc(0.66, 0.86, 0.18), 0.05, b=0.012, x=-0.2, y=0.78, z=-0.16, rx=NG), "than")]
    b = to_giay(0.66, 0.86, 0.58, g=0.18, dong=0, x=0.16, z=0.12)
    return a + b + [(gop([bo_hop(0.36, 0.08, 0.05, 0.025, chia=1, x=0.16, y=0.58 + s * 0.085, z=0.18, rx=NG) for s in (-1, 1)]), "trang"),
                    (gop([bo_hop(0.3, 0.04, 0.03, 0.012, chia=1, x=-0.28, y=1.04 - 0.1 * k, z=-0.17, rx=NG) for k in range(2)]), "trang")]


def tai_lieu():
    khay = gop([bo_hop(1.0, 0.07, 0.62, 0.03, y=0.06), bo_hop(0.07, 0.24, 0.62, 0.03, x=-0.47, y=0.15), bo_hop(0.07, 0.24, 0.62, 0.03, x=0.47, y=0.15), bo_hop(1.0, 0.2, 0.06, 0.028, y=0.13, z=0.3)])
    return to_giay(0.66, 0.74, 0.58, g=0.18, dong=0, z=-0.08) + [(khay, "than"), (dun_bo(mui_ten(0.95), 0.07, b=0.012, y=0.62, z=0.02, rx=NG), "nhan"),
                                                                    (bo_hop(0.36, 0.05, 0.02, 0.009, chia=1, y=0.14, z=0.34), "trang")]


def ma_tran():
    y, o = 0.68, {"phu": [], "than": [], "nhan": []}
    for i in range(3):
        for j in range(3):
            o["nhan" if i == j else "than" if (i + j) % 2 else "phu"].append(bo_hop(0.29, 0.29, 0.16 if i == j else 0.1, 0.045, **tren(y, -0.34 + 0.34 * j, y + 0.34 - 0.34 * i, 0.03 if i == j else 0)))
    return [(gop(v), k) for k, v in o.items()] + [(dun_ho(khung(o_vuong(-0.56, -0.56, 0.56, 0.56).buffer(0.03), 0.035), 0.05, y=y, rx=NG), "kim")]


def sao4(R, r=0.3, n=14):
    p = []
    for q in range(4):
        for k in range(n):
            t = k / n
            a = math.pi / 2 * (q + t)
            s = R * (abs(math.cos(math.pi / 2 * t)) ** 0.62 + abs(math.sin(math.pi / 2 * t)) ** 0.62) ** (-1 / 0.62)
            p.append((s * math.cos(a), s * math.sin(a)))
    return Polygon(p)


def sinh():
    return [(cau(0.46, 3, y=0.72), "trong"), (dun_ho(sao4(0.42), 0.09, y=0.72), "nhan"), (dun_ho(sao4(0.2), 0.12, y=0.72), "trang"),
            (dun_ho(sao4(0.2), 0.07, x=0.52, y=1.16, z=0.05), "nhan"), (dun_ho(sao4(0.14), 0.06, x=-0.5, y=1.08, z=0.1), "trang"),
            (gop([xuyen(0.6, 0.014, y=0.72, rx=1.25, rz=0.5)]), "kim"), (quay_vien([(0.001, 0), (0.3, 0), (0.31, 0.04), (0.2, 0.12), (0.14, 0.3), (0.001, 0.3)]), "than")]


def xuat():
    hop_ = gop([bo_hop(0.96, 0.07, 0.6, 0.03, y=0.06), bo_hop(0.07, 0.42, 0.6, 0.03, x=-0.45, y=0.23), bo_hop(0.07, 0.42, 0.6, 0.03, x=0.45, y=0.23), bo_hop(0.96, 0.36, 0.06, 0.028, y=0.2, z=0.29)])
    len_ = trimesh.creation.extrude_polygon(mui_ten(1.25).buffer(0.01), 0.1)
    return [(hop_, "than"), (dat(len_, y=0.88, z=0.0, rz=math.pi), "nhan")] + to_giay(0.6, 0.6, 0.48, g=0.16, dong=0, z=-0.14) + \
           [(gop([bo_hop(0.5 - 0.16 * k, 0.045, 0.02, 0.009, chia=1, x=-0.08 * k, y=0.26 - 0.11 * k, z=0.33) for k in range(2)]), "trang")]


def nhan_dang():
    k = to_giay(0.74, 0.98, 0.66, dong=4, x=-0.1, z=-0.08)
    t = dict(x=0.2, y=0.6, z=0.24)
    mat = dat(trimesh.creation.cylinder(radius=0.27, height=0.03, sections=56), rx=-0.2, **t)
    return k + [(xuyen(0.29, 0.045, n=64, rx=math.pi / 2 - 0.2, **t), "kim"), (mat, "trong"), (dat(trimesh.creation.cylinder(radius=0.09, height=0.04, sections=40), rx=-0.2, **t), "nhan"),
                (ong((0.41, 0.37, 0.29), (0.62, 0.13, 0.36), 0.05), "than")]


def muc_tieu():
    y, ds = 0.7, []
    for k, (R, r, v) in enumerate([(0.54, 0.42, "than"), (0.36, 0.25, "giay"), (0.19, 0.0, "nhan")]):
        p = Point(0, 0).buffer(R, 48)
        ds.append((dun_ho(p.difference(Point(0, 0).buffer(r, 48)) if r else p, 0.12, y=y, rx=NG), v))
    a, b = (0.02, 0.72, 0.08), (0.56, 1.2, 0.42)
    ds += [(ong(a, b, 0.022, 14), "kim"), (cau(0.05, 2, x=a[0], y=a[1], z=a[2]), "trang"), (gop([ong(b, (b[0] + 0.02, b[1] + 0.13, b[2] + 0.06), 0.03, 10), ong(b, (b[0] + 0.14, b[1] + 0.01, b[2] + 0.06), 0.03, 10)]), "nhan"), (chan(0.2), "kim")]
    return ds


def rang(R, n, r=0.14):
    p = [Point(0, 0).buffer(R, 48)]
    for k in range(n):
        a = 2 * math.pi * k / n
        w = math.pi * R / n * 0.52
        t = Polygon([(R - 0.03, -w * 1.25), (R + 0.1, -w * 0.8), (R + 0.1, w * 0.8), (R - 0.03, w * 1.25)])
        c, s = math.cos(a), math.sin(a)
        p.append(Polygon([(x * c - y * s, x * s + y * c) for x, y in t.exterior.coords]))
    return unary_union(p).buffer(-0.012).buffer(0.012).difference(Point(0, 0).buffer(r, 32))


def hoat_dong():
    a, b = dict(x=-0.16, y=0.82, rx=NG), dict(x=0.33, y=0.38, z=0.14, rx=NG)
    return [(dun_ho(rang(0.34, 10, 0.15), 0.13, **a), "than"), (dun_ho(rang(0.22, 8, 0.09), 0.13, **b), "nhan"), (dun_ho(Point(0, 0).buffer(0.17, 40).difference(Point(0, 0).buffer(0.12, 40)), 0.17, **a), "kim"),
            (dat(cau(0.075, 3), x=-0.16, y=0.82), "trang"), (dun_ho(Point(0, 0).buffer(0.07, 32), 0.15, **b), "trang"), (gop([ong((-0.16, 0.82, -0.05), (-0.16, 0.03, -0.05), 0.035, 16), bo_tru(0.24, 0.05, 0.02, n=48)]), "kim")]


def danh_gia():
    y = 0.68
    return [(tam(0.86, 1.1, y), "than"), (tam(0.72, 0.94, y, 0.045, 0.02, 0.008), "giay"), (hinh(ngoi_sao(0.24, 0.105), 0.07, y, 0, y + 0.19, 0.09), "nhan"),
            (gop([hinh(ngoi_sao(0.095, 0.042), 0.04, y, -0.22 + 0.22 * k, y - 0.15, 0.08, 0.005) for k in range(3)]), "trang"), (gop([vach(0.5 - 0.14 * k, 0.05, y, -0.07 * k, y - 0.31 - 0.09 * k, 0.07) for k in range(2)]), "phu")]


def dinh_dang():
    ds = []
    for k, v in enumerate(("phu", "than", "giay")):
        t = trimesh.creation.extrude_polygon(o_vuong(-0.36, -0.36, 0.36, 0.36).buffer(0.08), 0.07)
        ds.append((dat(dat(t, rx=0, rz=math.pi / 4), y=0.24 + 0.3 * k, rx=-math.pi / 2 + 0.28), v))
    chu = unary_union([o_vuong(-0.2, 0.12, 0.2, 0.2), o_vuong(-0.045, -0.2, 0.045, 0.2), o_vuong(-0.1, -0.2, 0.1, -0.13)])
    return ds + [(dun_ho(chu, 0.05, y=0.95, z=0.0, rx=-math.pi / 2 + 0.28), "nhan"), (cau(0.05, 2, y=0.42), "trang"), (cau(0.05, 2, y=0.72), "trang")]


def phan_loai():
    ds = []
    for x, y, z, k in ((-0.36, 0.3, 0.1, 0), (0.36, 0.3, 0.1, 1), (0, 0.84, -0.04, 2)):
        ds += [(bo_hop(0.54, 0.5, 0.5, 0.07, x=x, y=y, z=z), "than")]
        vat = cau(0.13, 3, x=x, y=y, z=z) if k == 0 else bo_hop(0.21, 0.21, 0.21, 0.03, x=x, y=y, z=z, ry=0.6) if k == 1 else dat(trimesh.creation.icosahedron(), 0, 0, 0).apply_scale(0.17).apply_translation([x, y, z])
        ds.append((vat, "trang" if k == 1 else "nhan"))
    return ds


def bao_cao():
    y = 0.68
    quat = Polygon([(0, 0)] + [(0.17 * math.cos(t), 0.17 * math.sin(t)) for t in np.linspace(0.1, math.pi / 2 - 0.1, 14)])
    tron = Point(0, 0).buffer(0.17, 40).difference(Polygon([(0, 0), (0.4, 0), (0.4, 0.4), (0, 0.4)]))
    return to_giay(0.86, 1.12, y, g=0.22, dong=0) + [(gop([bo_hop(0.12, h, 0.07, 0.02, **tren(y, -0.25 + 0.165 * k, y - 0.42 + h / 2, 0.07)) for k, h in enumerate((0.2, 0.33, 0.27, 0.46))]), "nhan"),
                                                        (hinh(tron, 0.05, y, -0.18, y + 0.29, 0.06, 0.004), "than"), (hinh(quat, 0.07, y, -0.155, y + 0.315, 0.07, 0.004), "trang")]


def tham_so():
    y = 0.68
    ds, num = [vach(0.68, 0.05, y, 0, y + 0.3 - 0.3 * k, 0.06) for k in range(3)], (0.5, -0.2, 0.25)
    return [(tam(0.96, 1.06, y, d=0.1, r=0.07), "than"), (gop(ds), "giay"),
            (gop([dun_bo(Point(0, 0).buffer(0.1, 24), 0.09, b=0.02, **tren(y, 0.34 * num[k] * 1.6, y + 0.3 - 0.3 * k, 0.1)) for k in range(3)]), "nhan"),
            (gop([dun_bo(Point(0, 0).buffer(0.04, 20), 0.03, b=0.004, **tren(y, 0.34 * num[k] * 1.6, y + 0.3 - 0.3 * k, 0.155)) for k in range(3)]), "trang")]


def mo_phong():
    r, ds, day = 0.105, [], []
    g = 0.62
    for k in range(4):
        x0 = -0.315 + 0.21 * k
        t = -g if k == 0 else 0
        p = (x0 + 0.62 * math.sin(t), 1.1 - 0.62 * math.cos(t), 0)
        ds.append((cau(r, 3, x=p[0], y=p[1], z=p[2]), "nhan" if k == 0 else "giay"))
        day += [ong((x0, 1.1, s * 0.2), p, 0.007, 6) for s in (-1, 1)]
    kh = [ong((sx * 0.56, 0.06, s * 0.2), (sx * 0.56, 1.1, s * 0.2), 0.026, 14) for sx in (-1, 1) for s in (-1, 1)] + [ong((-0.56, 1.1, s * 0.2), (0.56, 1.1, s * 0.2), 0.026, 14) for s in (-1, 1)] + \
         [cau(0.026, 2, x=sx * 0.56, y=1.1, z=s * 0.2) for sx in (-1, 1) for s in (-1, 1)]
    return ds + [(gop(day), "trang"), (gop(kh), "kim"), (bo_hop(1.24, 0.09, 0.6, 0.04, y=0.045), "than")]


def quan_sat():
    y = 0.76
    xs = np.linspace(-0.46, 0.46, 34)
    pt = [(x, y + 0.02 + 0.2 * math.sin(x * 9) * math.exp(-1.1 * (x + 0.46)), 0) for x in xs]
    def m(p, dz):
        q = tren(y, p[0], p[1], dz)
        return (q["x"], q["y"], q["z"])
    song = gop([ong(m(pt[i], 0.075), m(pt[i + 1], 0.075), 0.02, 8) for i in range(len(pt) - 1)] + [cau(0.02, 1, x=m(p, 0.075)[0], y=m(p, 0.075)[1], z=m(p, 0.075)[2]) for p in pt])
    return [(tam(1.2, 0.8, y, d=0.09, r=0.06), "than"), (gop([vach(1.02, 0.008, y, 0, y + 0.24 - 0.16 * k, 0.05, 0.008) for k in range(4)] + [vach(0.008, 0.6, y, -0.4 + 0.2 * k, y, 0.05, 0.008) for k in range(5)]), "phu"),
            (song, "nhan"), (cau(0.05, 2, x=m(pt[-1], 0.08)[0], y=m(pt[-1], 0.08)[1], z=m(pt[-1], 0.08)[2]), "trang"), (gop([ong((0, 0.36, 0), (0, 0.04, -0.02), 0.05, 20), bo_hop(0.5, 0.05, 0.34, 0.024, y=0.025)]), "kim")]


def yeu_cau():
    y = 0.5
    nap = [((-0.5, 0.27), (0, -0.07)), ((0.5, 0.27), (0, -0.07))]
    def m(p, dz):
        q = tren(y, p[0], y + p[1], dz)
        return (q["x"], q["y"], q["z"])
    return [(tam(1.06, 0.7, y, d=0.12, r=0.05), "than"), (gop([ong(m(a, 0.08), m(b, 0.08), 0.022, 12) for a, b in nap] + [cau(0.022, 2, x=m((0, -0.07), 0.08)[0], y=m((0, -0.07), 0.08)[1], z=m((0, -0.07), 0.08)[2])]), "nhan"),
            (dun_bo(o_vuong(-0.38, -0.36, 0.38, 0.36), 0.04, b=0.01, y=0.86, z=-0.1, rx=NG), "giay"), (gop([bo_hop(0.5 - 0.18 * k, 0.045, 0.02, 0.009, chia=1, x=-0.09 * k, y=1.1 - 0.11 * k, z=-0.1, rx=NG) for k in range(2)]), "phu"),
            (dat(bo_tru(0.12, 0.05, 0.015, y=-0.025), rx=math.pi / 2 + NG, **{k: v for k, v in tren(y, 0.4, y + 0.28, 0.1).items() if k != "rx"}), "trang")]


def ke_hoach():
    y = 0.64
    o = {"phu": [], "nhan": [], "trang": []}
    for i in range(3):
        for j in range(4):
            o["nhan" if (i, j) in ((0, 1), (1, 2), (2, 0)) else "trang" if (i, j) == (1, 0) else "phu"].append(vach(0.14, 0.13, y, -0.285 + 0.19 * j, y + 0.13 - 0.2 * i, 0.07, 0.04, 0.02))
    return [(tam(0.96, 1.0, y, d=0.09, r=0.06), "giay"), (vach(0.98, 0.22, y, 0, y + 0.4, 0.0, 0.13, 0.05), "than"), (gop([ong((x, y + 0.44, -0.05), (x, y + 0.63, -0.07), 0.035, 16) for x in (-0.26, 0.26)]), "kim")] + [(gop(v), k) for k, v in o.items()]


def phan_cong():                                            # biểu tượng Meta-Agent: khung màu phát sáng, lõi trắng, bốn nút
    vo, khung_, loi, nut, day, ch = [m for m, _, _ in A.meta("#8080ff")]
    return [(vo, "trong"), (khung_, "nhan"), (cau(0.17, 3, y=0.82), "nhan"), (nut, "trang"), (day, "kim"), (ch, "kim")]


def phu_thuoc():
    def mat_xich(x, rx):
        l = LineString([(-0.15, 0), (0.15, 0)])
        p = l.buffer(0.21, 24).difference(l.buffer(0.115, 24))
        return dat(trimesh.creation.extrude_polygon(p, 0.11).apply_translation([0, 0, -0.055]), x=x, y=0.74, rx=rx)
    return [(mat_xich(-0.41, 0.45), "than"), (mat_xich(0.41, 0.45), "than"), (mat_xich(0, -0.75), "nhan"), (chan(0.55), "kim"),
            (gop([cau(0.05, 2, x=x, y=0.74) for x in (-0.41, 0.41)]), "trang")]


def hop_nhat():
    ph = quay_vien([(0.085, 0.42), (0.1, 0.6), (0.5, 1.02), (0.53, 1.08), (0.48, 1.09), (0.45, 1.04), (0.06, 0.62), (0.05, 0.42)], n=64)
    return [(ph, "than"), (xuyen(0.505, 0.022, y=1.085), "kim"), (gop([cau(0.11, 3, x=-0.2, y=1.05, z=0.08), cau(0.11, 3, x=0.16, y=1.0, z=-0.1)]), "trang"), (cau(0.13, 3, x=0.06, y=1.24, z=0.06), "nhan"),
            (cau(0.17, 3, y=0.2), "nhan"), (xuyen(0.27, 0.014, y=0.2, rx=0.4), "kim")]


HAM = {"doc_de": doc_de, "duyet": duyet, "tu_giai": tu_giai, "trung_lap": trung_lap, "du_lieu": lambda: tu_agent(A.kho_chung), "tai_lieu": tai_lieu, "ma_tran": ma_tran, "sinh": sinh,
       "kiem_dinh": lambda: tu_agent(A.bao_ve), "xuat": xuat, "nhan_dang": nhan_dang, "muc_tieu": muc_tieu, "hoat_dong": hoat_dong, "danh_gia": danh_gia, "dinh_dang": dinh_dang, "phan_loai": phan_loai,
       "phuong_phap": lambda: tu_agent(A.nghien_cuu), "bao_cao": bao_cao, "thiet_bi": lambda: tu_agent(A.stem), "tham_so": tham_so, "mo_phong": mo_phong, "quan_sat": quan_sat, "yeu_cau": yeu_cau,
       "ke_hoach": ke_hoach, "phan_cong": phan_cong, "phu_thuoc": phu_thuoc, "hop_nhat": hop_nhat}


def main():
    sc, tong = trimesh.Scene(), 0
    for kieu, ham in HAM.items():
        cum = {}
        for m, v in ham():
            if m is not None:
                cum.setdefault(v, []).append(m)
        for v, ds in cum.items():                            # mỗi vật liệu một khối: ít lượt vẽ
            m = muot(gop(ds), 60 if v == "trong" else 32)
            m.visual = trimesh.visual.TextureVisuals(material=VL[v])
            ten = "%s_mh_%s" % (kieu, v)
            sc.add_geometry(m, node_name=ten, geom_name=ten)
            tong += len(m.faces)
    p = os.path.join(GOC, "tram.glb")
    with open(p, "wb") as f:
        f.write(trimesh.exchange.gltf.export_glb(sc, include_normals=True))
    print("✔ tram.glb · %d loại trạm · %d tam giác · %d KB" % (len(HAM), tong, os.path.getsize(p) // 1024))


if __name__ == "__main__":
    main()
