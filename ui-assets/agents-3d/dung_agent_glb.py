"""
dung_agent_glb.py – DỰNG MÔ HÌNH 3D (GLB, PBR) CHO 10 BIỂU TƯỢNG AGENT + NGUYÊN TỬ TRUNG TÂM          [27/12/2026]

Xuất agents.glb (cùng thư mục): mỗi biểu tượng là một nhóm nút có tiền tố riêng, đặt chồng tại gốc toạ độ
(trang web chỉ hiện một nhóm mỗi lần vẽ):
  <ma>_be    bệ (đứng yên)          <ma>_vong  vòng sáng màu agent (đứng yên)
  <ma>_mh*   thân mô hình (quay tại chỗ quanh trục Y)
  nguyen-tu_dt  ba electron (quay theo quỹ đạo)
Mã agent trùng tên ảnh trong ui-assets/icons-3d (kho-chung, khao-thi, …) để trang web ghép đúng.
Chạy: pip install trimesh shapely mapbox_earcut numpy ; python dung_agent_glb.py
"""
import math
import os
import sys

import numpy as np
import trimesh
from shapely.geometry import Polygon, Point
from shapely.ops import unary_union

GOC = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(GOC, "..", "workflows-3d"))
from dung_glb import (hex2rgb, vl, dat, hop, tru, cau, xuyen, non, dun, quay_vien, gop)  # noqa: E402

TV = trimesh.visual.TextureVisuals
AGENT = {"kho-chung": "#A78BFA", "khao-thi": "#38BDF8", "giao-an": "#34D399", "hsg": "#FBBF24", "thu-thap": "#22D3EE",
         "stem": "#2DD4BF", "bao-ve": "#818CF8", "meta": "#FB923C", "nghien-cuu": "#F472B6", "video": "#F87171"}


def tron(*ds):
    return gop(list(ds))


def mau_vl(h, kl=0.15, nh=0.38, phat=0.0, trong=None, ten="m"):
    c = hex2rgb(h)
    return vl(c, kl, nh, phat=[x * phat for x in c] if phat else None, ten=ten, trong=trong)


KIM = lambda: vl(hex2rgb("#a9b8cc"), 0.8, 0.28, ten="kim")
TOI = lambda: vl(hex2rgb("#16223a"), 0.45, 0.42, ten="toi")
GIAY = lambda: vl(hex2rgb("#eef3f9"), 0.0, 0.55, ten="giay")


def ngoi_sao(R, r, n=5):
    return Polygon([((R if k % 2 == 0 else r) * math.sin(math.pi * k / n), (R if k % 2 == 0 else r) * math.cos(math.pi * k / n)) for k in range(2 * n)])


# --------- mỗi hàm trả [(mesh, vật liệu, hậu tố tên)] – thân đặt trên mặt bệ (y = 0) ---------
def kho_chung(m):
    ds = []
    for i in range(3):
        y = 0.05 + 0.42 * i
        ds.append((tru(0.5, 0.34, n=64, y=y), TOI(), "mh_tru%d" % i))
        ds.append((xuyen(0.505, 0.035, n=64, y=y + 0.17), mau_vl(m, phat=1.6), "mh_vach%d" % i))
        ds.append((gop([cau(0.035, 1, x=0.5 * math.cos(a), y=y + 0.17, z=0.5 * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 9)[:-1]]), mau_vl("#ffffff", 0, 0.3, phat=1.0), "mh_den%d" % i))
    ds.append((tru(0.44, 0.04, n=64, y=1.31), mau_vl(m, phat=0.8), "mh_nap"))
    return ds


def khao_thi(m):
    bang = dun(Polygon([(-0.42, -0.58), (0.42, -0.58), (0.42, 0.58), (-0.42, 0.58)]).buffer(0.06, join_style=1), 0.06, y=0.78, rx=-0.12)
    giay = dun(Polygon([(-0.36, -0.52), (0.36, -0.52), (0.36, 0.48), (-0.36, 0.48)]), 0.02, y=0.76, z=0.045, rx=-0.12)
    kep = hop(0.34, 0.12, 0.1, y=1.38, z=-0.05, rx=-0.12)
    dong = gop([hop(0.48 if k % 2 else 0.36, 0.035, 0.02, x=-0.02, y=1.1 - 0.15 * k, z=0.08 - 0.018 * k, rx=-0.12) for k in range(4)])
    vong = xuyen(0.22, 0.05, x=0.22, y=0.5, z=0.3, rx=math.pi / 2 - 0.25)
    kinh = dat(trimesh.creation.cylinder(radius=0.2, height=0.02, sections=48), x=0.22, y=0.5, z=0.3, rx=-0.25)
    can = dat(trimesh.creation.cylinder(radius=0.045, height=0.42, sections=24), x=0.43, y=0.24, z=0.38, rz=0.75, rx=-0.2)
    return [(bang, mau_vl(m, 0.2, 0.4), "mh_bang"), (giay, GIAY(), "mh_giay"), (kep, KIM(), "mh_kep"), (dong, mau_vl(m, 0.2, 0.4, phat=0.6), "mh_dong"),
            (vong, KIM(), "mh_vong_kinh"), (kinh, mau_vl("#bfe8ff", 0, 0.05, trong=0.45), "mh_kinh"), (can, TOI(), "mh_can")]


def giao_an(m):
    def trang(dau):
        pts = [(0, 0)] + [(dau * x, 0.06 + 0.1 * math.sin(math.pi * x / 0.62) ** 0.7) for x in np.linspace(0.02, 0.62, 18)] + [(dau * 0.62, 0)]
        return dun(Polygon(pts if dau > 0 else pts[::-1]), 0.82, y=0.12, rx=math.pi / 2)
    bia = dun(Polygon([(-0.68, -0.44), (0.68, -0.44), (0.68, 0.44), (-0.68, 0.44)]).buffer(0.03), 0.05, y=0.1, rx=math.pi / 2)
    dong = gop([hop(0.36, 0.012, 0.025, x=s * 0.33, y=0.27, z=-0.25 + 0.12 * k) for k in range(5) for s in (-1, 1)])
    ghim = gop([dat(trimesh.creation.cylinder(radius=0.025, height=0.5, sections=16), y=0.62), cau(0.11, 2, y=0.95)])
    vong = xuyen(0.13, 0.025, y=0.95, rx=math.pi / 2)
    return [(bia, mau_vl(m, 0.2, 0.4), "mh_bia"), (gop([trang(1), trang(-1)]), GIAY(), "mh_trang"), (dong, mau_vl(m, 0, 0.5, phat=0.5), "mh_dong"),
            (ghim, KIM(), "mh_ghim"), (vong, mau_vl(m, phat=1.4), "mh_vong")]


def hsg(m):
    coc = quay_vien([(0.001, 0.55), (0.12, 0.58), (0.3, 0.75), (0.42, 1.0), (0.46, 1.35), (0.44, 1.36), (0.38, 1.02), (0.26, 0.8), (0.001, 0.68)], n=64)
    chan = gop([tru(0.07, 0.4, n=32, y=0.18), tru(0.3, 0.08, n=64, y=0.0), tru(0.22, 0.1, n=64, y=0.08)])
    quai = gop([dat(trimesh.creation.torus(major_radius=0.16, minor_radius=0.035, major_sections=40, minor_sections=12), x=s * 0.45, y=1.08, ry=0, rx=0) for s in (-1, 1)])
    sao = dun(ngoi_sao(0.17, 0.075), 0.06, y=1.07, z=0.43)
    vang = vl(hex2rgb("#f5c542"), 1.0, 0.18, ten="vang")
    return [(coc, vang, "mh_coc"), (chan, TOI(), "mh_chan"), (quai, vang, "mh_quai"), (sao, mau_vl("#ffffff", 0.2, 0.3, phat=0.9), "mh_sao")]


def thu_thap(m):
    may = gop([cau(r, 2, x=x, y=y, z=z) for x, y, z, r in [(-0.32, 1.05, 0, 0.26), (0.0, 1.18, 0, 0.34), (0.32, 1.06, 0, 0.27), (-0.12, 0.95, 0.12, 0.24), (0.16, 0.96, 0.1, 0.25)]])
    mui = dun(Polygon([(-0.07, 0.25), (0.07, 0.25), (0.07, 0.05), (0.16, 0.05), (0, -0.14), (-0.16, 0.05), (-0.07, 0.05)]), 0.09, y=0.55, z=0.05)
    khay = gop([hop(0.7, 0.05, 0.32, y=0.2), hop(0.05, 0.14, 0.32, x=-0.35, y=0.26), hop(0.05, 0.14, 0.32, x=0.35, y=0.26)])
    return [(may, mau_vl("#7fd8ff", 0.05, 0.35, phat=0.25), "mh_may"), (mui, mau_vl("#ffffff", 0.2, 0.3, phat=0.4), "mh_mui"), (khay, TOI(), "mh_khay")]


def stem(m):
    binh = quay_vien([(0.001, 0.02), (0.44, 0.02), (0.46, 0.08), (0.36, 0.34), (0.14, 0.86), (0.13, 1.12), (0.17, 1.16), (0.001, 1.16)], n=64)
    long_ = quay_vien([(0.001, 0.05), (0.41, 0.05), (0.34, 0.3), (0.25, 0.48), (0.001, 0.48)], n=64)
    quy = xuyen(0.7, 0.025, y=0.6, rx=0.55, rz=0.35)
    dt = cau(0.07, 2, x=0.62, y=0.86, z=0.2)
    return [(binh, mau_vl("#c8fff5", 0, 0.05, trong=0.35), "mh_binh"), (long_, mau_vl(m, 0.05, 0.25, phat=0.6), "mh_long"), (quy, KIM(), "mh_quy"), (dt, mau_vl(m, phat=1.6), "mh_dt")]


def bao_ve(m):
    pts = [(-0.5, 0.62), (0, 0.72), (0.5, 0.62), (0.48, 0.05), (0.3, -0.38), (0, -0.62), (-0.3, -0.38), (-0.48, 0.05)]
    p = Polygon(pts).buffer(0.04, join_style=1)
    khien = dun(p, 0.18, y=0.82)
    vien = dun(p.buffer(0.07, join_style=1).difference(p), 0.24, y=0.82)
    dau = dun(Polygon([(-0.28, 0.02), (-0.17, 0.13), (-0.06, 0.02), (0.2, 0.3), (0.31, 0.19), (-0.06, -0.2)]), 0.1, y=0.82, z=0.12)
    return [(khien, mau_vl("#1f2f55", 0.6, 0.3), "mh_khien"), (vien, mau_vl(m, 0.5, 0.25, phat=0.7), "mh_vien"), (dau, mau_vl("#ffffff", 0.2, 0.25, phat=0.6), "mh_dau")]


def meta(m):
    rng = np.random.RandomState(7)
    ds = []
    for s in (-1, 1):
        for k in range(17):
            th, ph = rng.uniform(0.25, math.pi - 0.2), rng.uniform(-math.pi / 2, math.pi / 2)
            x = s * (0.04 + 0.3 * math.sin(th) * math.cos(ph) + 0.06)
            y = 0.95 + 0.32 * math.cos(th)
            z = 0.36 * math.sin(th) * math.sin(ph)
            ds.append(cau(rng.uniform(0.12, 0.17), 2, x=x, y=y, z=z))
    nao = gop(ds)
    de = gop([tru(0.06, 0.55, n=24, y=0.05), xuyen(0.32, 0.03, y=0.55), xuyen(0.24, 0.025, y=0.5)])
    return [(nao, mau_vl(m, 0.1, 0.45, phat=0.25), "mh_nao"), (de, KIM(), "mh_de")]


def nghien_cuu(m):
    bong = quay_vien([(0.001, 0.62), (0.13, 0.62), (0.15, 0.74), (0.34, 1.0), (0.38, 1.18), (0.32, 1.38), (0.16, 1.48), (0.001, 1.5)], n=64)
    soi = gop([xuyen(0.08, 0.012, y=1.12, rx=math.pi / 2), dat(trimesh.creation.cylinder(radius=0.01, height=0.35, sections=8), x=-0.08, y=0.92), dat(trimesh.creation.cylinder(radius=0.01, height=0.35, sections=8), x=0.08, y=0.92)])
    duoi = gop([tru(0.135, 0.06, n=48, y=0.36 + 0.07 * k) for k in range(4)] + [tru(0.08, 0.1, n=32, y=0.26)])
    tia = gop([dat(hop(0.035, 0.16, 0.035), x=0.6 * math.cos(a), y=1.15 + 0.6 * math.sin(a), rz=a - math.pi / 2) for a in np.linspace(0.35, math.pi - 0.35, 5)])
    return [(bong, mau_vl("#ffd1ec", 0, 0.05, trong=0.5), "mh_bong"), (soi, mau_vl(m, 0, 0.3, phat=2.2), "mh_soi"), (duoi, KIM(), "mh_duoi"), (tia, mau_vl(m, 0, 0.3, phat=1.4), "mh_tia")]


def video(m):
    than = dun(Polygon([(-0.42, -0.24), (0.42, -0.24), (0.42, 0.24), (-0.42, 0.24)]).buffer(0.06, join_style=1), 0.4, y=0.62)
    cuon = []
    for x, r in ((-0.22, 0.2), (0.2, 0.24)):
        cuon += [dat(trimesh.creation.cylinder(radius=r, height=0.08, sections=48), x=x, y=1.12 + r * 0.6, rx=0, ry=0, rz=0)]
    cuon = gop([dat(c, rx=0) for c in cuon])
    lo = gop([dat(trimesh.creation.cylinder(radius=0.04, height=0.1, sections=16), x=x + r * 0.5 * math.cos(a), y=1.12 + r * 0.6 + r * 0.5 * math.sin(a)) for x, r in ((-0.22, 0.2), (0.2, 0.24)) for a in np.linspace(0, 2 * math.pi, 6)[:-1]])
    ong = dat(trimesh.creation.cone(radius=0.24, height=0.36, sections=48), x=0.62, y=0.62, ry=-math.pi / 2)
    nut = dun(Polygon([(-0.06, -0.09), (-0.06, 0.09), (0.1, 0)]), 0.04, x=-0.05, y=0.62, z=0.22)
    chan = gop([tru(0.05, 0.4, n=16, y=0.0), tru(0.25, 0.04, n=48, y=0.0)])
    return [(than, mau_vl("#232b3d", 0.6, 0.3), "mh_than"), (cuon, mau_vl("#2c3448", 0.6, 0.3), "mh_cuon"), (lo, mau_vl(m, phat=0.6), "mh_lo"),
            (ong, mau_vl(m, 0.4, 0.3, phat=0.25), "mh_ong"), (nut, mau_vl("#ffffff", 0, 0.3, phat=0.8), "mh_nut"), (chan, KIM(), "mh_chan")]


def nguyen_tu(m):
    nhan = gop([cau(0.17, 2, x=x, y=0.95 + y, z=z) for x, y, z in [(0, 0, 0), (0.17, 0.06, 0.05), (-0.15, 0.08, -0.06), (0.04, -0.15, 0.1), (-0.05, 0.16, 0.12), (0.06, 0.02, -0.17)]])
    quy = gop([xuyen(0.78, 0.022, n=72, y=0.95, rx=a, rz=b) for a, b in ((1.15, 0), (1.15, 2.09), (1.15, 4.19))])
    dt = gop([cau(0.07, 2, x=0.78 * math.cos(t), y=0.95, z=0.78 * math.sin(t)) for t in (0.3,)])
    return [(nhan, mau_vl("#9fdcff", 0.75, 0.2, phat=0.15), "mh_nhan"), (quy, mau_vl(m, 0.3, 0.2, phat=0.9), "mh_quy"), (dt, mau_vl("#ffffff", 0, 0.2, phat=2.0), "dt")]


HAM = {"kho-chung": kho_chung, "khao-thi": khao_thi, "giao-an": giao_an, "hsg": hsg, "thu-thap": thu_thap, "stem": stem,
       "bao-ve": bao_ve, "meta": meta, "nghien-cuu": nghien_cuu, "video": video, "nguyen-tu": nguyen_tu}


def main():
    sc = trimesh.Scene()
    for ma, ham in HAM.items():
        m = AGENT.get(ma, "#35B9E9")
        if ma != "nguyen-tu":
            be = gop([tru(0.62, 0.12, n=64, y=-0.24), tru(0.52, 0.12, n=64, y=-0.12)])
            be.visual = TV(material=TOI())
            sc.add_geometry(be, node_name=ma + "_be", geom_name=ma + "_be")
            vong = xuyen(0.6, 0.035, n=64, y=-0.12)
            vong.visual = TV(material=mau_vl(m, 0.2, 0.3, phat=1.5))
            sc.add_geometry(vong, node_name=ma + "_vong", geom_name=ma + "_vong")
            dia = tru(0.5, 0.012, n=64, y=0.0)
            dia.visual = TV(material=vl([x * 0.3 for x in hex2rgb(m)], 0.3, 0.45, phat=[x * 0.25 for x in hex2rgb(m)], ten="dia"))
            sc.add_geometry(dia, node_name=ma + "_vong_dia", geom_name=ma + "_vong_dia")
        for mesh, mat, hau in ham(m):
            if mesh is None:
                continue
            mesh.visual = TV(material=mat)
            ten = "%s_%s" % (ma, hau)
            sc.add_geometry(mesh, node_name=ten, geom_name=ten)
    p = os.path.join(GOC, "agents.glb")
    sc.export(p)
    print("✔ agents.glb · %d biểu tượng · %d tam giác · %d KB" % (len(HAM), sum(len(g.faces) for g in sc.geometry.values()), os.path.getsize(p) // 1024))


if __name__ == "__main__":
    main()
