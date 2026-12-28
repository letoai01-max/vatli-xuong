"""
dung_agent_glb.py – DỰNG MÔ HÌNH 3D (GLB, PBR) CHO 10 BIỂU TƯỢNG AGENT + NGUYÊN TỬ TRUNG TÂM          [27/12/2026, bản 4]

Bản 4: thân là kính màu trong suốt (vật liệu ở ui-assets/ui/kinh-holo.js) nên mỗi khối có thêm CHI TIẾT PHÁT SÁNG BÊN TRONG.
Ngôn ngữ thiết kế chung (bản 2 – gọn, hiện đại, khoa học):
  • Bệ: đĩa kính tối mỏng, viền sáng mảnh màu agent, vòng chia độ mờ bên trong.
  • Thân: vật liệu sẫm bóng (trang web phủ lớp clearcoat), góc bo tròn thật (bao lồi của các khối cầu), cạnh sắc nét
    (tách pháp tuyến theo góc – smooth_shaded), điểm nhấn phát sáng theo màu agent, kính mờ cho bình / bóng đèn.
  • Hình biểu trưng tối giản: không ghép cụm bóng lổn nhổn.
Tên nút (hợp đồng với bieu-tuong-3d.js): <ma>_be*, <ma>_vong* (đứng yên) · <ma>_mh* (quay tại chỗ).
Mã agent trùng tên ảnh trong ui-assets/icons-3d. Chạy: pip install trimesh shapely mapbox_earcut numpy scipy scikit-image ; python dung_agent_glb.py
Sau khi dựng, NÉN (bắt buộc, trang web nạp kèm bộ giải mã meshopt): npx @gltf-transform/cli@4 meshopt agents.glb agents.glb --level medium
  (2,2 MB → khoảng 0,9 MB; nhớ tăng ?v= trong bieu-tuong-3d.js để trình duyệt tải bản mới).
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
from dung_glb import hex2rgb, vl, dat, tru, cau, quay_vien  # noqa: E402

TV = trimesh.visual.TextureVisuals
TG = trimesh.transformations
AGENT = {"e-learning": "#A3E635", "kho-chung": "#A78BFA", "khao-thi": "#38BDF8", "giao-an": "#34D399", "hsg": "#FBBF24", "thu-thap": "#22D3EE",
         "stem": "#2DD4BF", "bao-ve": "#818CF8", "meta": "#FB923C", "nghien-cuu": "#F472B6", "video": "#F87171"}


# ---------------- vật liệu ----------------
def toi(ten="toi"):          # thân sẫm bóng (clearcoat thêm ở trang web theo tên "toi"/"kim")
    return vl(hex2rgb("#141d31"), 0.35, 0.32, ten=ten)


def kim():
    return vl(hex2rgb("#b8c6d8"), 0.9, 0.22, ten="kim")


def trang():
    return vl(hex2rgb("#e9eff7"), 0.0, 0.42, ten="trang")


def nhan(h, sang=1.0):        # điểm nhấn phát sáng màu agent
    c = hex2rgb(h)
    return vl(c, 0.1, 0.3, phat=[x * sang for x in c], ten="nhan")


def mau(h, kl=0.12, nh=0.36):  # bề mặt màu agent không phát sáng
    return vl(hex2rgb(h), kl, nh, ten="mau")


def sau(h, k=0.42):           # màu agent sẫm (thân phụ) – vẫn đọc được trên nền tối
    return vl([x * k for x in hex2rgb(h)], 0.3, 0.3, ten="sau")


def kinh(h="#cfeaff", trong=0.32):
    return vl(hex2rgb(h), 0.0, 0.06, ten="kinh", trong=trong)


# ---------------- khối cơ bản ----------------
def muot(m, goc=32):
    """Tách pháp tuyến ở cạnh gấp > goc độ: mặt cong mượt, cạnh sắc nét."""
    try:
        return m.smooth_shaded if goc is None else trimesh.graph.smooth_shade(m, angle=np.radians(goc))
    except Exception:
        return m


def bo_hop(dx, dy, dz, r, x=0, y=0, z=0, rx=0, ry=0, rz=0, chia=2):
    """Hộp bo tròn góc thật: bao lồi của 8 khối cầu bán kính r."""
    r = min(r, dx / 2 - 1e-3, dy / 2 - 1e-3, dz / 2 - 1e-3)
    ds = [cau(r, chia, x=sx * (dx / 2 - r), y=sy * (dy / 2 - r), z=sz * (dz / 2 - r)) for sx in (-1, 1) for sy in (-1, 1) for sz in (-1, 1)]
    m = trimesh.util.concatenate(ds).convex_hull
    return dat(m, x=x, y=y, z=z, rx=rx, ry=ry, rz=rz)


def bo_tru(r, h, b, y=0, n=64):
    """Trụ đứng có mép bo (bán kính bo b), đáy ở y."""
    pts = [(0.001, 0)] + [(r - b + b * math.cos(t), b - b * math.sin(t)) for t in np.linspace(math.pi / 2, 0, 6)][::-1][::-1]
    pts = [(0.001, 0)] + [(r - b + b * math.sin(t), b - b * math.cos(t)) for t in np.linspace(0, math.pi / 2, 4)] + \
          [(r - b + b * math.cos(t), h - b + b * math.sin(t)) for t in np.linspace(0, math.pi / 2, 4)] + [(0.001, h)]
    return quay_vien(pts, n=n, y=y)


def dun_bo(poly, cao, b=0.025, **k):
    """Đùn đa giác (mặt XY) theo Z với mép vát bo nhẹ: lớp giữa đầy đủ, hai mặt thu vào b. Đa giác lồi → bao lồi gọn."""
    lop = []
    for z, d in ((-cao / 2, -b), (-cao / 2 + b, 0), (cao / 2 - b, 0), (cao / 2, -b)):
        p = poly.buffer(d, join_style=1) if d else poly
        if p.is_empty:
            continue
        xs, ys = p.exterior.coords.xy
        lop += [(x_, y_, z) for x_, y_ in zip(xs, ys)]
    if poly.convex_hull.area - poly.area < 1e-6:
        m = trimesh.Trimesh(vertices=np.array(lop)).convex_hull
    else:                                                    # đa giác lõm: đùn thẳng, rồi làm mượt pháp tuyến
        m = trimesh.creation.extrude_polygon(poly.buffer(0.01, join_style=1), cao)
        m.apply_translation([0, 0, -cao / 2])
    return dat(m, **k)


def ong(a, b, r, n=24):
    """Ống trụ nối hai điểm."""
    a, b = np.array(a, float), np.array(b, float)
    v = b - a
    L = np.linalg.norm(v)
    m = trimesh.creation.cylinder(radius=r, height=L, sections=n)
    m.apply_transform(trimesh.geometry.align_vectors([0, 0, 1], v / L))
    m.apply_translation((a + b) / 2)
    return m


def xuyen(R, r, n=72, nn=12, x=0, y=0, z=0, rx=0, ry=0, rz=0):
    m = trimesh.creation.torus(major_radius=R, minor_radius=r, major_sections=n, minor_sections=nn)
    m.apply_transform(TG.rotation_matrix(math.pi / 2, [1, 0, 0]))
    return dat(m, x=x, y=y, z=z, rx=rx, ry=ry, rz=rz)


def cung(R, r, a0, a1, n=48, nn=14):
    """Cung tròn ống (mặt XY), từ góc a0 tới a1."""
    pts = [(R * math.cos(t), R * math.sin(t), 0) for t in np.linspace(a0, a1, n)]
    ds = [ong(pts[i], pts[i + 1], r, nn) for i in range(len(pts) - 1)] + [cau(r, 2, x=p[0], y=p[1], z=p[2]) for p in (pts[0], pts[-1])]
    return trimesh.util.concatenate(ds)


def ngoi_sao(R, r, n=5):
    return Polygon([((R if k % 2 == 0 else r) * math.sin(math.pi * k / n), (R if k % 2 == 0 else r) * math.cos(math.pi * k / n)) for k in range(2 * n)])


def may_tron(cac, buoc=0.028):
    """Một khối trơn liền từ nhiều khối cầu (x, y, z, r): mặt đẳng trị nên bên trong rỗng, nhìn xuyên không thấy vách chồng nhau."""
    from skimage.measure import marching_cubes
    c = np.array(cac, float)
    lo, hi = (c[:, :3] - c[:, 3:]).min(0) - 0.12, (c[:, :3] + c[:, 3:]).max(0) + 0.12
    luoi = np.stack(np.meshgrid(*[np.arange(l, h, buoc) for l, h in zip(lo, hi)], indexing="ij"), -1)
    d = np.linalg.norm(luoi[..., None, :] - c[:, :3], axis=-1) - c[:, 3]
    k = 26.0
    v, f, _, _ = marching_cubes(-np.log(np.exp(-k * d).sum(-1)) / k, 0.0, spacing=(buoc,) * 3)
    m = trimesh.Trimesh(v + lo, f)
    trimesh.repair.fix_normals(m)
    return m


def gop(ds):
    ds = [d for d in ds if d is not None]
    return trimesh.util.concatenate(ds) if ds else None


# --------- mô hình: trả [(mesh, vật liệu, hậu tố)] – đặt trên mặt bệ (y = 0) ---------
def kho_chung(m):
    ds = []
    for i in range(3):
        y = 0.04 + 0.36 * i
        ds.append((bo_tru(0.46, 0.3, 0.06, y=y, n=72), sau(m, 0.55), "mh_tang%d" % i))
        ds.append((xuyen(0.462, 0.012, y=y + 0.15), nhan(m, 1.4), "mh_vach%d" % i))
        ds.append((gop([cau(0.022, 1, x=0.39 * math.cos(a), y=y + 0.301, z=0.39 * math.sin(a)) for a in np.linspace(0.3, 1.5, 4)]), nhan("#ffffff", 1.0), "mh_den%d" % i))
        ds.append((gop([bo_hop(0.09, 0.15, 0.09, 0.012, chia=1, x=0.27 * math.cos(a), y=y + 0.15, z=0.27 * math.sin(a), ry=-a)
                        for a in np.linspace(0, 2 * math.pi, 9)[:-1] + 0.2 * i]), nhan(m, 1.0), "mh_o%d" % i))          # các ô dữ liệu thấy qua kính
    ds.append((tru(0.05, 1.04, n=32, y=0.06), nhan("#ffffff", 0.9), "mh_truc"))
    ds.append((xuyen(0.3, 0.014, y=1.128), nhan(m, 0.9), "mh_nap"))
    return ds


def khao_thi(m):
    the_ = bo_hop(0.78, 1.02, 0.07, 0.05, y=0.66, rx=-0.1)
    giay = bo_hop(0.66, 0.86, 0.02, 0.008, y=0.64, z=0.04, rx=-0.1)
    kep = bo_hop(0.32, 0.1, 0.11, 0.03, y=1.17, z=-0.02, rx=-0.1)
    dong = gop([bo_hop(0.34 if k % 2 else 0.44, 0.028, 0.012, 0.006, chia=1, x=0.04 - (0.05 if k % 2 else 0), y=1.0 - 0.13 * k, z=0.06 - 0.013 * k, rx=-0.1) for k in range(5)])
    tich = gop([bo_hop(0.04, 0.04, 0.012, 0.006, chia=1, x=-0.23, y=1.0 - 0.13 * k, z=0.06 - 0.013 * k, rx=-0.1) for k in range(5)])
    vong = xuyen(0.17, 0.028, x=0.2, y=0.42, z=0.24, rx=math.pi / 2 - 0.35, ry=-0.4)
    mat = dat(trimesh.creation.cylinder(radius=0.15, height=0.012, sections=48), x=0.2, y=0.42, z=0.24, rx=-0.35, ry=-0.4)
    can = ong((0.31, 0.3, 0.32), (0.48, 0.12, 0.42), 0.032)
    return [(the_, mau(m, 0.3, 0.4), "mh_the"), (giay, trang(), "mh_giay"), (kep, kim(), "mh_kep"), (dong, sau(m, 0.5), "mh_dong"),
            (tich, nhan(m, 1.2), "mh_tich"), (vong, kim(), "mh_vong_kinh"), (mat, kinh(), "mh_kinh"), (can, sau(m, 0.4), "mh_can")]


def giao_an(m):
    def trang_sach(dau):
        pts = [(0, 0)] + [(dau * x, 0.04 + 0.09 * math.sin(math.pi * min(1, x / 0.6)) ** 0.6 - 0.02 * x) for x in np.linspace(0.01, 0.6, 28)] + [(dau * 0.6, 0)]
        p = Polygon(pts if dau > 0 else pts[::-1])
        mm = trimesh.creation.extrude_polygon(p, 0.78)
        mm.apply_translation([0, 0, -0.39])
        return dat(mm, y=0.1, rx=0)
    tr = gop([trang_sach(1), trang_sach(-1)])
    tr.apply_transform(TG.rotation_matrix(0, [1, 0, 0]))
    bia = bo_hop(1.34, 0.05, 0.86, 0.02, y=0.085)
    gay = bo_hop(0.06, 0.06, 0.86, 0.025, y=0.12)
    dau_sach = dat(trimesh.creation.extrude_polygon(Polygon([(-0.045, 0), (0.045, 0), (0.045, -0.36), (0, -0.3), (-0.045, -0.36)]), 0.012), x=0.18, y=0.16, z=0.43, rx=math.pi / 2 - 0.3)
    dong = gop([bo_hop(0.38, 0.008, 0.02, 0.003, chia=1, x=s * 0.32, y=0.2 - 0.01 * abs(k - 2), z=-0.24 + 0.12 * k) for k in range(5) for s in (-1, 1)])
    ds = [(bia, mau(m, 0.3, 0.38), "mh_bia"), (gay, sau(m), "mh_gay"), (tr, trang(), "mh_trang"), (dong, nhan(m, 1.0), "mh_dong"), (dau_sach, nhan("#fbbf24", 1.1), "mh_dau")]
    for k, _, _ in ds:                                       # dựng nghiêng về phía người xem, nâng khỏi bệ
        k.apply_transform(TG.rotation_matrix(math.radians(38), [1, 0, 0]))
        k.apply_translation([0, 0.42, 0])
    nhan_ = cau(0.075, 2, y=1.12)
    quy = gop([xuyen(0.24, 0.011, n=56, nn=8, y=1.12, rx=1.25, rz=z) for z in (0.6, -0.6)])
    cot = gop([tru(0.035, 0.5, n=24, y=0.0), tru(0.16, 0.03, n=48, y=0.0)])
    return ds + [(nhan_, nhan(m, 1.6), "mh_hat"), (quy, kim(), "mh_quy"), (cot, kim(), "mh_cot")]


def hsg(m):
    coc = quay_vien([(0.001, 0.5), (0.08, 0.52), (0.2, 0.6), (0.32, 0.78), (0.39, 1.02), (0.41, 1.26), (0.43, 1.28), (0.395, 1.29), (0.37, 1.04), (0.3, 0.82),
                     (0.18, 0.66), (0.001, 0.6)], n=72)
    than = gop([tru(0.045, 0.24, n=32, y=0.28), quay_vien([(0.001, 0.0), (0.26, 0.0), (0.27, 0.05), (0.2, 0.1), (0.12, 0.13), (0.06, 0.3), (0.001, 0.3)], n=72)])
    quai = gop([dat(cung(0.17, 0.03, -math.pi / 2 - 0.15, math.pi / 2 + 0.15, n=26, nn=10), x=s * 0.38, y=1.02, rz=0 if s > 0 else math.pi) for s in (-1, 1)])
    sao = dun_bo(ngoi_sao(0.17, 0.075), 0.05, b=0.012, y=0.98, z=0.385, rx=-0.15)
    vang = vl(hex2rgb("#f2c14e"), 1.0, 0.16, ten="vang")
    return [(coc, vang, "mh_coc"), (quai, vang, "mh_quai"), (than, vl(hex2rgb("#3a4766"), 0.5, 0.28, ten="toi_chan"), "mh_chan"), (sao, nhan("#fff6d8", 1.2), "mh_sao"),
            (cau(0.17, 3, y=1.26), nhan("#ffd34d", 1.4), "mh_ngoc"), (xuyen(0.29, 0.012, y=1.26, rx=0.35), nhan("#ffe9a8", 1.0), "mh_vanh")]


def thu_thap(m):
    khoi = may_tron([(-0.33, 0.9, 0, 0.2), (-0.1, 1.06, 0, 0.27), (0.2, 1.02, 0, 0.23), (0.38, 0.88, 0, 0.17), (0.02, 0.87, 0.04, 0.22), (-0.18, 0.86, -0.03, 0.2), (0.22, 0.86, -0.02, 0.19)])
    bit = gop([bo_hop(0.075, 0.075, 0.075, 0.01, chia=1, x=x, y=y, z=z, ry=x * 9, rx=y * 5) for x, y, z in
               [(-0.32, 0.9, 0.02), (-0.17, 1.06, 0.03), (-0.02, 1.16, -0.02), (0.1, 0.98, 0.06), (0.24, 1.08, -0.03), (0.36, 0.89, 0.02), (-0.07, 0.92, -0.05), (0.2, 0.87, 0.03)]])
    mui = dun_bo(Polygon([(-0.06, 0.2), (0.06, 0.2), (0.06, 0.02), (0.15, 0.02), (0, -0.14), (-0.15, 0.02), (-0.06, 0.02)]), 0.09, b=0.012, y=0.5, z=0.02)
    khay = gop([bo_hop(0.62, 0.05, 0.3, 0.02, y=0.2), bo_hop(0.05, 0.12, 0.3, 0.02, x=-0.31, y=0.25), bo_hop(0.05, 0.12, 0.3, 0.02, x=0.31, y=0.25)])
    return [(khoi, vl(hex2rgb("#bfe9ff"), 0.0, 0.25, phat=[0.03, 0.12, 0.2], ten="may"), "mh_may"), (bit, nhan(m, 1.2), "mh_bit"), (mui, nhan("#ffffff", 1.3), "mh_mui"), (khay, sau(m, 0.5), "mh_khay")]


def stem(m):
    binh = quay_vien([(0.001, 0.0), (0.4, 0.0), (0.43, 0.04), (0.42, 0.1), (0.3, 0.38), (0.13, 0.78), (0.12, 1.02), (0.155, 1.05), (0.155, 1.09), (0.1, 1.09), (0.1, 1.05),
                      (0.001, 1.05)], n=72)
    long_ = quay_vien([(0.001, 0.03), (0.38, 0.03), (0.39, 0.08), (0.3, 0.32), (0.25, 0.44), (0.001, 0.44)], n=72)
    bot = gop([cau(r, 2, x=x, y=y, z=z) for x, y, z, r in [(0.08, 0.5, 0.05, 0.03), (-0.05, 0.62, -0.02, 0.022), (0.02, 0.74, 0.03, 0.018)]])
    quy = xuyen(0.62, 0.012, y=0.58, rx=1.2, rz=0.4)
    dt = cau(0.05, 2, x=0.56, y=0.78, z=0.18)
    return [(binh, kinh("#d9fff8", 0.28), "mh_binh"), (long_, nhan(m, 0.7), "mh_long"), (bot, nhan("#ffffff", 0.6), "mh_bot"), (quy, kim(), "mh_quy"), (dt, nhan(m, 1.6), "mh_dt")]


def vien_trong(poly, r, y):
    """Đường ống sáng mảnh chạy theo biên đa giác (mặt XY)."""
    pts = np.array(poly.exterior.coords)[:-1]
    n = len(pts)
    return dat(gop([ong((*pts[i], 0), (*pts[(i + 1) % n], 0), r, 8) for i in range(n) if np.linalg.norm(pts[i] - pts[(i + 1) % n]) > 1e-4]), y=y)


def bao_ve(m):
    pts = [(-0.44, 0.52), (0, 0.62), (0.44, 0.52), (0.43, 0.08)] + [(0.43 * math.cos(t) * 1.0, -0.12 + 0.48 * math.sin(t)) for t in np.linspace(-0.25, -math.pi / 2, 10)][1:]
    pts += [(-x, y) for x, y in reversed(pts[3:-1])]
    p = Polygon(pts).buffer(0.03, join_style=1)
    khien = dun_bo(p, 0.16, b=0.03, y=0.78)
    vien = dun_bo(p.buffer(0.04, join_style=1), 0.12, b=0.02, y=0.78, z=-0.035)
    dau = dun_bo(Polygon([(-0.24, 0.0), (-0.14, 0.1), (-0.05, 0.01), (0.17, 0.25), (0.27, 0.15), (-0.05, -0.18)]).buffer(0.008), 0.06, b=0.012, y=0.8, z=0.1)
    return [(khien, mau(m, 0.35, 0.3), "mh_khien"), (vien, vl([x * 0.5 for x in hex2rgb(m)], 0.4, 0.3, phat=[x * 0.35 for x in hex2rgb(m)], ten="sau_vien"), "mh_vien"), (dau, nhan("#ffffff", 0.9), "mh_dau"),
            (vien_trong(p.buffer(-0.12, join_style=1), 0.012, 0.78), nhan(m, 1.3), "mh_vien_trong")]


def meta(m):
    """Lõi AI: khối đa diện kính bọc lõi sáng, bốn nút vệ tinh nối dây."""
    vo = trimesh.creation.icosphere(subdivisions=1, radius=0.4)
    vo = dat(vo, y=0.82)
    khung = gop([ong(vo.vertices[a], vo.vertices[b], 0.012, 6) for a, b in vo.edges_unique])
    loi = cau(0.2, 3, y=0.82)
    nut, day = [], []
    for k in range(4):
        a = k * math.pi / 2 + 0.4
        p = (0.62 * math.cos(a), 0.82 + (0.22 if k % 2 else -0.18), 0.62 * math.sin(a))
        nut.append(cau(0.055, 2, x=p[0], y=p[1], z=p[2]))
        day.append(ong((0, 0.82, 0), p, 0.01, 8))
    chan = gop([tru(0.04, 0.42, n=24, y=0.0)])
    return [(vo, kinh("#ffd2b0", 0.18), "mh_vo"), (khung, mau(m, 0.6, 0.25), "mh_khung"), (loi, nhan(m, 1.6), "mh_loi"),
            (gop(nut), nhan("#ffffff", 1.0), "mh_nut"), (gop(day), kim(), "mh_day"), (chan, kim(), "mh_chan")]


def nghien_cuu(m):
    from scipy.interpolate import CubicSpline
    t = np.linspace(0, 1, 7)
    bien = CubicSpline(t, [(0.12, 0.6), (0.15, 0.72), (0.28, 0.9), (0.35, 1.1), (0.3, 1.3), (0.16, 1.41), (0.001, 1.44)])(np.linspace(0, 1, 40))
    bong = quay_vien([(0.001, 0.6)] + [(max(0.001, float(x)), float(y)) for x, y in bien], n=72)
    soi = gop([cung(0.07, 0.01, 0.2, math.pi - 0.2, n=24, nn=8).apply_translation([0, 1.06, 0]) or None])
    soi = cung(0.07, 0.012, 0.15, math.pi - 0.15, n=24, nn=8)
    soi.apply_translation([0, 1.04, 0])
    chan_soi = gop([ong((-0.07, 1.04, 0), (-0.05, 0.72, 0), 0.008, 8), ong((0.07, 1.04, 0), (0.05, 0.72, 0), 0.008, 8)])
    duoi = gop([bo_tru(0.13, 0.055, 0.02, y=0.38 + 0.06 * k, n=48) for k in range(4)] + [bo_tru(0.075, 0.1, 0.03, y=0.28, n=40)])
    tia = gop([ong((0.5 * math.cos(a), 1.08 + 0.5 * math.sin(a), 0), (0.6 * math.cos(a), 1.08 + 0.6 * math.sin(a), 0), 0.016, 12) for a in np.linspace(0.45, math.pi - 0.45, 5)])
    return [(bong, kinh("#ffe0f1", 0.3), "mh_bong"), (gop([soi, chan_soi]), nhan(m, 2.0), "mh_soi"), (duoi, kim(), "mh_duoi"), (tia, nhan(m, 1.3), "mh_tia")]


def video(m):
    than = bo_hop(0.78, 0.48, 0.42, 0.08, y=0.62)
    ong_kinh = gop([tru(0.17, 0.12, n=64, y=0), tru(0.2, 0.05, n=64, y=0.1), tru(0.15, 0.06, n=64, y=0.15)])
    ong_kinh.apply_transform(TG.rotation_matrix(-math.pi / 2, [0, 0, 1]))
    ong_kinh.apply_translation([0.38, 0.62, 0])
    mat = dat(trimesh.creation.cylinder(radius=0.12, height=0.01, sections=48), x=0.6, y=0.62, rz=math.pi / 2)
    cuon = []
    for x, r in ((-0.19, 0.17), (0.17, 0.2)):
        d = trimesh.creation.cylinder(radius=r, height=0.07, sections=64)
        cuon.append(dat(d, x=x, y=0.86 + r + 0.02))
    lo = gop([dat(trimesh.creation.cylinder(radius=0.035, height=0.074, sections=16), x=x + r * 0.55 * math.cos(a), y=0.88 + r + r * 0.55 * math.sin(a))
              for x, r in ((-0.19, 0.17), (0.17, 0.2)) for a in np.linspace(0, 2 * math.pi, 6)[:-1]])
    tam = gop([dat(trimesh.creation.cylinder(radius=0.04, height=0.08, sections=24), x=x, y=0.88 + r) for x, r in ((-0.19, 0.17), (0.17, 0.2))])
    den = cau(0.03, 2, x=-0.3, y=0.78, z=0.215)
    chan = gop([tru(0.04, 0.38, n=24, y=0.0)])
    return [(than, mau(m, 0.3, 0.34), "mh_than"), (gop(cuon), sau(m, 0.45), "mh_cuon"), (lo, nhan(m, 0.9), "mh_lo"), (tam, kim(), "mh_tam"), (ong_kinh, kim(), "mh_ong"),
            (mat, kinh("#ffd0d0", 0.5), "mh_mat"), (den, nhan("#ffffff", 1.5), "mh_den"), (chan, kim(), "mh_chan"),
            (gop([dat(xuyen(0.13, 0.014, n=40, nn=8), x=x, y=0.62, z=0, rz=math.pi / 2) for x in (-0.2, 0.0, 0.2)] + [bo_hop(0.5, 0.03, 0.03, 0.01, chia=1, y=0.62)]), nhan(m, 1.4), "mh_loi")]


def e_learning(m):
    """[28/12/2026] E-learning: máy tính xách tay đang phát bài giảng, mũ tốt nghiệp đội trên màn hình."""
    ng, y0, z0 = -0.2, 0.17, -0.25                           # màn ngả ra sau; bản lề ở (y0, z0)
    def man(x, y, d):                                        # điểm trên màn: x ngang, y tính từ bản lề, d nhô ra trước
        return dict(x=x, y=y0 + y * math.cos(ng) - d * math.sin(ng), z=z0 + y * math.sin(ng) + d * math.cos(ng), rx=ng)
    than_ = bo_hop(1.22, 0.07, 0.74, 0.03, y=0.1, z=0.12)
    phim = gop([bo_hop(0.078, 0.02, 0.07, 0.008, chia=1, x=-0.44 + 0.0978 * c, y=0.145, z=-0.06 + 0.095 * h) for h in range(3) for c in range(10)])
    cham = bo_hop(0.32, 0.014, 0.14, 0.006, chia=1, y=0.142, z=0.34)
    vo = bo_hop(1.2, 0.8, 0.06, 0.028, **man(0, 0.42, 0))
    kinh_ = bo_hop(1.08, 0.68, 0.02, 0.008, **man(0, 0.42, 0.035))
    ban_le = gop([ong((s * 0.22, y0 - 0.01, z0), (s * 0.44, y0 - 0.01, z0), 0.03, 20) for s in (-1, 1)])
    phat = dun_bo(Polygon([(-0.1, -0.145), (0.16, 0), (-0.1, 0.145)]).buffer(0.018), 0.05, b=0.01, **man(0, 0.47, 0.07))
    vong = dat(trimesh.creation.torus(0.235, 0.016, major_sections=72, minor_sections=10), **man(0, 0.47, 0.06))
    ranh = bo_hop(0.9, 0.028, 0.016, 0.006, chia=1, **man(0, 0.155, 0.052))
    chay = bo_hop(0.5, 0.034, 0.024, 0.01, chia=1, **man(-0.2, 0.155, 0.058))
    nut_ = cau(0.04, 2, **{k: v for k, v in man(0.05, 0.155, 0.065).items() if k != "rx"})
    # mũ tốt nghiệp
    def mu(k, **v):                                          # nghiêng mũ về phía người xem rồi đặt lên mép màn
        k.apply_transform(TG.rotation_matrix(0.34, [1, 0, 0]))
        k.apply_translation([0, 1.12, -0.34])
        return k
    v = trimesh.creation.extrude_polygon(Polygon([(-0.33, -0.33), (0.33, -0.33), (0.33, 0.33), (-0.33, 0.33)]).buffer(0.02), 0.05)
    v.apply_transform(TG.rotation_matrix(math.pi / 4, [0, 0, 1]))
    v.apply_transform(TG.rotation_matrix(-math.pi / 2, [1, 0, 0]))
    v.apply_transform(TG.scale_matrix(0.86, direction=[0, 0, 1]))
    v.apply_translation([0, 0.17, 0])
    chom = tru(0.25, 0.2, n=56, y=-0.02)
    vien_mu = xuyen(0.252, 0.014, n=64, nn=8, y=-0.02)
    cuc = cau(0.042, 2, y=0.235)
    day = [(0, 0.232, 0), (0.2, 0.235, 0.1), (0.385, 0.225, 0.13), (0.4, 0.13, 0.14), (0.4, 0.0, 0.14)]
    tua = gop([ong(day[i], day[i + 1], 0.013, 10) for i in range(4)] + [cau(0.013, 1, x=p[0], y=p[1], z=p[2]) for p in day] + [cau(0.036, 2, x=0.4, y=-0.01, z=0.14)])
    chum = dat(trimesh.creation.cone(radius=0.05, height=0.15, sections=24), x=0.4, y=-0.15, z=0.14, rx=-math.pi / 2)
    return [(than_, sau(m), "mh_than"), (phim, trang(), "mh_phim"), (cham, mau(m), "mh_cham"), (vo, mau(m), "mh_vo"), (kinh_, vl(hex2rgb("#0c2216"), 0.2, 0.2, ten="man"), "mh_man"), (ban_le, kim(), "mh_ban_le"),
            (phat, nhan("#ffffff"), "mh_phat"), (vong, nhan(m), "mh_vong"), (ranh, trang(), "mh_ranh"), (gop([chay]), nhan(m), "mh_chay"), (nut_, nhan("#ffffff"), "mh_nut"),
            (mu(v), mau(m), "mh_mu"), (mu(chom), sau(m), "mh_chom"), (mu(vien_mu), nhan(m), "mh_vien_mu"), (mu(gop([cuc, tua, chum])), nhan("#fbbf24"), "mh_tua")]


def nguyen_tu(m):
    rng = np.random.RandomState(3)
    pro, neu = [], []
    vt = [(0, 0, 0)] + [tuple(v * 0.19) for v in trimesh.creation.icosphere(0).vertices[:8]]
    for i, (x, y, z) in enumerate(vt):
        (pro if i % 2 == 0 else neu).append(cau(0.155, 3, x=x, y=0.95 + y, z=z))
    quy = gop([xuyen(0.78, 0.012, n=96, nn=7, y=0.95, rx=a, rz=b) for a, b in ((0.35, 0), (0.35, 1.047), (0.35, -1.047))])
    return [(gop(pro), vl(hex2rgb("#ff8a7a"), 0.3, 0.25, phat=[0.08, 0.02, 0.01], ten="proton"), "mh_proton"),
            (gop(neu), vl(hex2rgb("#8fd3ff"), 0.4, 0.25, phat=[0.01, 0.04, 0.08], ten="notron"), "mh_notron"),
            (quy, nhan(m, 1.0), "mh_quy")]


HAM = {"kho-chung": kho_chung, "khao-thi": khao_thi, "giao-an": giao_an, "hsg": hsg, "thu-thap": thu_thap, "stem": stem,
       "bao-ve": bao_ve, "meta": meta, "nghien-cuu": nghien_cuu, "video": video, "e-learning": e_learning, "nguyen-tu": nguyen_tu}


def be(m):
    """Bệ mỏng: đĩa kính tối bo mép + viền sáng mảnh + vòng chia độ mờ."""
    c = hex2rgb(m)
    dia = bo_tru(0.6, 0.09, 0.035, y=-0.09, n=72)
    vien = xuyen(0.585, 0.01, n=96, nn=6, y=-0.02)
    chia = gop([xuyen(0.44, 0.004, n=96, nn=6, y=0.002)] + [ong((0.47 * math.cos(a), 0.002, 0.47 * math.sin(a)), (0.52 * math.cos(a), 0.002, 0.52 * math.sin(a)), 0.004, 6)
                                                              for a in np.linspace(0, 2 * math.pi, 25)[:-1]])
    return [(dia, vl(hex2rgb("#0f1729"), 0.5, 0.2, ten="toi_be"), "be"), (vien, vl(c, 0.1, 0.3, phat=c, ten="vien_be"), "vong"),
            (chia, vl(c, 0.0, 0.5, phat=[x * 0.45 for x in c], ten="chia_be"), "vong_chia")]


def main():
    sc = trimesh.Scene()
    for ma, ham in HAM.items():
        m = AGENT.get(ma, "#35B9E9")
        phan = (be(m) if ma != "nguyen-tu" else []) + ham(m)
        for mesh, mat, hau in phan:
            if mesh is None:
                continue
            mesh = muot(mesh, 32 if mat.name not in ("kinh",) else 60)
            mesh.visual = TV(material=mat)
            ten = "%s_%s" % (ma, hau)
            sc.add_geometry(mesh, node_name=ten, geom_name=ten)
    p = os.path.join(GOC, "agents.glb")
    with open(p, "wb") as f:                                 # xuất KÈM pháp tuyến (đã tách theo góc), thiếu là kim loại hiện màu đen
        f.write(trimesh.exchange.gltf.export_glb(sc, include_normals=True))
    print("✔ agents.glb · %d biểu tượng · %d tam giác · %d KB" % (len(HAM), sum(len(g.faces) for g in sc.geometry.values()), os.path.getsize(p) // 1024))


if __name__ == "__main__":
    main()
