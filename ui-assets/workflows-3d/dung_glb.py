"""
dung_glb.py – DỰNG MÔ HÌNH 3D (GLB, vật liệu PBR) CHO CÁC CẢNH QUY TRÌNH                     [27/12/2026]

Đọc danh_muc.json (cùng thư mục) và xuất <ma>.glb cho từng cảnh: bệ trạm, vòng trạng thái, mô hình riêng của từng
loại trạm, băng chuyền nối các trạm, sàn. Mọi hình đều dựng từ khối hình học (không dùng ảnh, không có chữ trong mô hình).

TÊN NÚT (hợp đồng với quy-trinh-3d.js):
  tram_<i>_be     bệ trạm (kim loại tối)               tram_<i>_vong   vòng trạng thái (phát sáng, trang web đổi độ sáng)
  tram_<i>_mh     thân mô hình của trạm                tram_<i>_sang   phần phát sáng của mô hình (sáng khi trạm chạy)
  bang_<i>        băng chuyền từ trạm i sang i+1       san             sàn
Trục: Y lên trên, đơn vị mét, các trạm nằm trên trục X, cách đều KHOANG_CACH, tâm cảnh ở gốc toạ độ.

Chạy: pip install trimesh shapely numpy ; python dung_glb.py   (ghi đè các tệp .glb cạnh tệp này)
"""
import json
import math
import os
import sys

import numpy as np
import trimesh
from shapely.geometry import Polygon, box as hop_phang
from trimesh.visual.material import PBRMaterial

GOC = os.path.dirname(os.path.abspath(__file__))
KHOANG_CACH = 3.6
TG = trimesh.transformations


def hex2rgb(h):
    """Mã màu sRGB → hệ số TUYẾN TÍNH (glTF lưu baseColorFactor / emissiveFactor ở không gian tuyến tính)."""
    h = h.lstrip("#")
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return [x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c]


def vl(mau, kim_loai=0.1, nham=0.5, phat=None, ten="vl", trong=None):
    m = PBRMaterial(name=ten, baseColorFactor=[*mau, 1.0 if trong is None else trong], metallicFactor=kim_loai, roughnessFactor=nham,
                    emissiveFactor=phat or [0, 0, 0], doubleSided=False)
    if trong is not None:
        m.alphaMode = "BLEND"
    return m


VL_BE = lambda: vl(hex2rgb("#22344f"), 0.7, 0.38, ten="be")
VL_TOI = lambda: vl(hex2rgb("#0f1a2b"), 0.6, 0.45, ten="toi")
VL_SANG_KIM = lambda: vl(hex2rgb("#9db1c8"), 0.75, 0.3, ten="kim")
VL_GIAY = lambda: vl(hex2rgb("#d6e0ec"), 0.0, 0.62, ten="giay")
VL_KINH = lambda: vl(hex2rgb("#9fd8ff"), 0.0, 0.08, ten="kinh", trong=0.38)


# ---------------- khối cơ bản ----------------
def dat(m, x=0, y=0, z=0, rx=0, ry=0, rz=0):
    m = m.copy()
    if rx or ry or rz:
        m.apply_transform(TG.euler_matrix(rx, ry, rz, "sxyz"))
    m.apply_translation([x, y, z])
    return m


def hop(dx, dy, dz, **k):
    return dat(trimesh.creation.box([dx, dy, dz]), **k)


def tru(r, h, n=40, **k):
    """Hình trụ đứng (trục Y), đáy ở y."""
    m = trimesh.creation.cylinder(radius=r, height=h, sections=n)
    m.apply_transform(TG.rotation_matrix(-math.pi / 2, [1, 0, 0]))
    m.apply_translation([0, h / 2, 0])
    return dat(m, **k)


def cau(r, cap=2, **k):
    return dat(trimesh.creation.icosphere(subdivisions=cap, radius=r), **k)


def xuyen(R, r, n=48, nn=12, **k):
    """Hình xuyến nằm ngang (mặt phẳng XZ)."""
    m = trimesh.creation.torus(major_radius=R, minor_radius=r, major_sections=n, minor_sections=nn)
    m.apply_transform(TG.rotation_matrix(math.pi / 2, [1, 0, 0]))
    return dat(m, **k)


def non(r, h, n=40, **k):
    m = trimesh.creation.cone(radius=r, height=h, sections=n)
    m.apply_transform(TG.rotation_matrix(-math.pi / 2, [1, 0, 0]))
    return dat(m, **k)


def dun(poly, cao, **k):
    """Đùn đa giác (mặt XY) theo trục Z, rồi đặt."""
    m = trimesh.creation.extrude_polygon(poly, cao)
    m.apply_translation([0, 0, -cao / 2])
    return dat(m, **k)


def quay_vien(diem, n=48, **k):
    """Tiện tròn biên dạng [(bán kính, độ cao)] quanh trục Y."""
    m = trimesh.creation.revolve(np.array(diem), sections=n)
    m.apply_transform(TG.rotation_matrix(-math.pi / 2, [1, 0, 0]))
    return dat(m, **k)


def gop(ds):
    ds = [d for d in ds if d is not None]
    return trimesh.util.concatenate(ds) if ds else None


# ---------------- mô hình từng loại trạm ----------------
# Mỗi hàm trả (thân, phần phát sáng) – hai danh sách khối, đặt trên bệ (y = 0 là mặt bệ).
def m_tai_lieu():
    than = [hop(1.0, 0.08, 0.75, y=0.04), hop(1.04, 0.16, 0.06, y=0.12, z=0.37), hop(1.04, 0.16, 0.06, y=0.12, z=-0.37)]
    giay = [hop(0.8, 0.025, 0.58, y=0.12 + 0.03 * i, ry=0.06 * (i - 2)) for i in range(5)]
    giay.append(hop(0.8, 0.02, 0.58, x=0.15, y=0.75, z=-0.1, rx=-0.5, ry=0.2))
    return than + giay, [hop(0.5, 0.01, 0.05, x=0.0, y=0.29, z=0.1 * k) for k in (-1, 0, 1)]


def m_doc_de():
    than = [hop(1.3, 0.22, 0.95, y=0.11), hop(1.36, 0.06, 1.0, y=0.25, rx=-0.0)]
    giay = [hop(0.9, 0.02, 0.62, y=0.3)]
    return than + giay, [hop(0.08, 0.05, 0.92, x=-0.15, y=0.34)]


def m_duyet():
    than = [hop(0.9, 1.2, 0.08, y=0.6, rx=-0.18)]
    sang = []
    for i in range(4):
        y = 1.0 - 0.24 * i
        than.append(hop(0.46, 0.06, 0.03, x=0.12, y=y, z=0.05 - 0.04 * (1 - y), rx=-0.18))
        sang.append(gop([hop(0.1, 0.035, 0.03, x=-0.26, y=y - 0.02, z=0.06, rz=0.8, rx=-0.18),
                         hop(0.18, 0.035, 0.03, x=-0.19, y=y + 0.01, z=0.06, rz=-0.9, rx=-0.18)]))
    return than, sang


def m_tu_giai():
    than = [hop(0.8, 0.12, 1.0, y=0.06), hop(0.66, 0.02, 0.3, y=0.13, z=-0.3)]
    nut = [hop(0.13, 0.05, 0.11, x=-0.24 + 0.16 * (i % 4), y=0.14, z=0.02 + 0.15 * (i // 4)) for i in range(12)]
    return than + nut, [hop(0.62, 0.025, 0.26, y=0.145, z=-0.3)]


def m_trung_lap():
    than = [hop(0.7, 0.9, 0.04, x=-0.18, y=0.55, z=-0.1, ry=0.25), hop(0.7, 0.9, 0.04, x=0.22, y=0.5, z=0.12, ry=-0.2)]
    dong = [hop(0.46, 0.03, 0.05, x=0.22 + 0.02, y=0.75 - 0.14 * i, z=0.15, ry=-0.2) for i in range(4)]
    return than + dong, [hop(0.34, 0.06, 0.06, x=0.02, y=0.62, z=0.25), hop(0.34, 0.06, 0.06, x=0.02, y=0.46, z=0.25)]   # dấu "=": hai bản giống nhau


def m_du_lieu():
    than, sang = [], []
    for i in range(3):
        than.append(tru(0.5, 0.32, y=0.04 + 0.4 * i))
        sang.append(xuyen(0.505, 0.03, y=0.2 + 0.4 * i))
    than.append(tru(0.42, 0.02, y=1.24))
    return than, sang


def m_ma_tran():
    than = [hop(1.2, 0.06, 0.9, y=0.03)]
    sang = []
    cao = [[0.3, 0.6, 0.4], [0.8, 0.5, 0.2], [0.45, 0.9, 0.65]]
    for i in range(3):
        for j in range(3):
            (sang if cao[i][j] > 0.7 else than).append(hop(0.26, cao[i][j], 0.2, x=-0.36 + 0.36 * j, y=0.06 + cao[i][j] / 2, z=-0.28 + 0.28 * i))
    return than, sang


def m_sinh():
    than = [tru(0.18, 0.35, y=0.0), tru(0.32, 0.06, y=0.0)]
    sang = [cau(0.38, 2, y=0.85)]
    than += [xuyen(0.62, 0.025, y=0.85, rx=0.5), xuyen(0.62, 0.025, y=0.85, rx=-0.5, ry=1.0), xuyen(0.55, 0.02, y=0.85, rz=0.9)]
    return than, sang


def m_kiem_dinh():
    w, h = 0.55, 0.75
    pts = [(-w, h), (w, h), (w, 0.15)] + [(w * math.cos(t), -h * 0.2 + (0.15 + h * 0.2) * math.sin(t) - 0.6 * (1 - math.cos(t)) * 0) for t in []] + \
          [(w * 0.75, -0.35), (0.0, -h), (-w * 0.75, -0.35), (-w, 0.15)]
    khien = dun(Polygon(pts), 0.16, y=0.85, rx=-0.15)
    vien = dun(Polygon(pts).buffer(0.06).difference(Polygon(pts)), 0.2, y=0.85, rx=-0.15)
    dau = gop([hop(0.12, 0.34, 0.06, x=-0.16, y=0.8, z=0.11, rz=0.75, rx=-0.15), hop(0.12, 0.62, 0.06, x=0.12, y=0.9, z=0.11, rz=-0.6, rx=-0.15)])
    return [khien, tru(0.08, 0.2, y=0.0)], [vien, dau]


def m_xuat():
    than = [hop(1.1, 0.5, 0.8, y=0.25), hop(0.9, 0.12, 0.4, y=0.56, z=-0.15), hop(0.8, 0.04, 0.06, y=0.4, z=0.42)]
    giay = [hop(0.7, 0.02, 0.55, y=0.35, z=0.66, rx=0.25)]
    return than + giay, [hop(0.3, 0.05, 0.02, x=0.3, y=0.4, z=0.41)]


def m_nhan_dang():
    than = [tru(0.05, 0.62, x=0.28, y=0.0, z=0.28, rz=0, rx=0)]
    than = [dat(trimesh.creation.cylinder(radius=0.06, height=0.7, sections=24), x=0.32, y=0.45, z=0, rz=math.pi / 4)]
    vong = xuyen(0.36, 0.06, y=0.95, x=-0.12, rx=math.pi / 2 - 0.2)
    kinh = dat(trimesh.creation.cylinder(radius=0.33, height=0.03, sections=40), x=-0.12, y=0.95, rx=-0.2)
    return than + [vong, tru(0.3, 0.05, y=0.0)], [kinh]


def m_muc_tieu():
    sang, than = [], [tru(0.06, 0.55, y=0.0), tru(0.3, 0.05, y=0.0)]
    for i, r in enumerate([0.6, 0.45, 0.3, 0.15]):
        m = dat(trimesh.creation.cylinder(radius=r, height=0.05 + 0.03 * i, sections=48), y=1.05, rx=math.pi / 2 - 0.25)
        (sang if i % 2 else than).append(m)
    mui = gop([dat(trimesh.creation.cylinder(radius=0.025, height=0.9, sections=12), x=0.25, y=1.2, z=0.35, rx=0.9, rz=0.5)])
    return than + [mui], sang


def banh_rang(R, rang=10, day=0.12):
    ds = [dat(trimesh.creation.cylinder(radius=R, height=day, sections=48))]
    for k in range(rang):
        a = 2 * math.pi * k / rang
        ds.append(hop(0.16, 0.14, day, x=(R + 0.04) * math.cos(a), y=(R + 0.04) * math.sin(a), rz=a))
    return gop(ds)


def m_hoat_dong():
    g1 = dat(banh_rang(0.42, 12), x=-0.25, y=0.75, rx=math.pi / 2 - 0.3)
    g2 = dat(banh_rang(0.26, 8), x=0.42, y=0.5, z=0.15, rx=math.pi / 2 - 0.3, ry=0.3)
    return [g1, tru(0.06, 0.4, x=-0.25), tru(0.3, 0.05)], [g2]


def m_danh_gia():
    than = [hop(0.85, 1.1, 0.06, y=0.6, rx=-0.15), hop(0.36, 0.1, 0.08, y=1.15, z=-0.02, rx=-0.15)]
    sang = [hop(0.12, h, 0.04, x=-0.24 + 0.16 * i, y=0.22 + h / 2, z=0.08, rx=-0.15) for i, h in enumerate([0.25, 0.45, 0.35, 0.6])]
    return than, sang


def m_dinh_dang():
    than, sang = [], []
    for i in range(4):
        (sang if i == 3 else than).append(hop(0.95 - 0.08 * i, 0.08, 0.7 - 0.06 * i, x=0.04 * i, y=0.1 + 0.2 * i, z=-0.03 * i))
        than.append(tru(0.03, 0.2, x=-0.35 + 0.04 * i, y=0.04 + 0.2 * i, z=-0.25))
    return than, sang


def m_phan_loai():
    than, sang = [], []
    for i, (h, x) in enumerate([(0.55, -0.42), (0.8, 0), (0.4, 0.42)]):
        hop_ngoai = hop(0.36, h, 0.5, x=x, y=h / 2)
        than.append(hop_ngoai)
        sang.append(hop(0.3, 0.03, 0.44, x=x, y=h + 0.015))
    return than, sang


def m_phuong_phap():
    bong = quay_vien([(0.001, 0.55), (0.12, 0.55), (0.14, 0.68), (0.32, 0.95), (0.36, 1.12), (0.3, 1.3), (0.15, 1.4), (0.001, 1.42)])
    de = [tru(0.13, 0.08, y=0.42 + 0.045 * i) for i in range(3)]
    return de + [tru(0.06, 0.42), tru(0.3, 0.05)], [bong]


def m_bao_cao():
    than = [hop(0.9, 1.15, 0.05, y=0.62, rx=-0.12), tru(0.04, 0.3, y=0.0, z=0.12)]
    dong = [hop(0.6, 0.03, 0.02, y=1.02 - 0.09 * i, z=0.04, rx=-0.12) for i in range(3)]
    sang = [hop(0.13, h, 0.04, x=-0.24 + 0.17 * i, y=0.2 + h / 2, z=0.07, rx=-0.12) for i, h in enumerate([0.22, 0.38, 0.3, 0.48])]
    return than + dong, sang


def m_thiet_bi():
    binh = quay_vien([(0.001, 0.02), (0.42, 0.02), (0.44, 0.08), (0.36, 0.3), (0.13, 0.78), (0.12, 1.05), (0.15, 1.08), (0.001, 1.08)])
    long_ = quay_vien([(0.001, 0.05), (0.39, 0.05), (0.33, 0.28), (0.24, 0.45), (0.001, 0.45)])
    return [binh], [long_]


def m_tham_so():
    than = [hop(1.1, 0.1, 0.8, y=0.05)]
    sang = []
    for i, t in enumerate([0.3, 0.7, 0.45]):
        z = -0.25 + 0.25 * i
        than.append(hop(0.85, 0.03, 0.06, y=0.115, z=z))
        sang.append(tru(0.07, 0.12, x=-0.42 + 0.85 * t, y=0.1, z=z))
    return than, sang


def m_mo_phong():
    than = [tru(0.04, 1.3, x=-0.55), tru(0.04, 1.3, x=0.55), dat(trimesh.creation.cylinder(radius=0.04, height=1.14, sections=16), y=1.3, rz=math.pi / 2),
            hop(1.3, 0.06, 0.5, y=0.03), dat(trimesh.creation.cylinder(radius=0.012, height=0.8, sections=8), x=0.2, y=0.92, rz=0.5)]
    return than, [cau(0.13, 2, x=0.4, y=0.57)]


def m_quan_sat():
    man = hop(1.2, 0.75, 0.06, y=0.85, rx=-0.1)
    than = [man, hop(0.1, 0.45, 0.08, y=0.3, z=0.02), hop(0.5, 0.04, 0.35, y=0.02)]
    song = []
    for i in range(14):
        x = -0.5 + i * 0.077
        song.append(hop(0.07, 0.025, 0.02, x=x, y=0.85 + 0.2 * math.sin(i * 0.7), z=0.05, rx=-0.1, rz=0.2 * math.cos(i * 0.7)))
    return than, [gop(song)]


def m_yeu_cau():
    than = [hop(1.0, 0.08, 0.7, y=0.04), hop(1.0, 0.3, 0.05, y=0.19, z=0.33), hop(1.0, 0.3, 0.05, y=0.19, z=-0.33),
            hop(0.05, 0.3, 0.7, x=0.48, y=0.19), hop(0.05, 0.3, 0.7, x=-0.48, y=0.19)]
    thu = hop(0.7, 0.03, 0.45, y=0.62, rx=-0.4, ry=0.15)
    return than + [thu], [dun(Polygon([(-0.35, 0), (0.35, 0), (0, -0.2)]), 0.035, y=0.72, z=-0.05, rx=-0.4 + math.pi / 2, ry=0.15)]


def m_ke_hoach():
    than = [hop(1.2, 0.85, 0.05, y=0.6, rx=-0.12), tru(0.04, 0.2, x=-0.4, y=0.0, z=0.05), tru(0.04, 0.2, x=0.4, y=0.0, z=0.05)]
    sang = [hop(w, 0.1, 0.04, x=x, y=0.88 - 0.17 * i, z=0.07 - 0.02 * (0.88 - 0.17 * i), rx=-0.12) for i, (w, x) in enumerate([(0.5, -0.2), (0.6, 0.05), (0.35, 0.25), (0.7, -0.05)])]
    return than, sang


def m_phan_cong():
    than, sang = [tru(0.3, 0.05)], [cau(0.22, 2, y=0.85)]
    for k in range(3):
        a = 2 * math.pi * k / 3 + 0.3
        x, z = 0.6 * math.cos(a), 0.6 * math.sin(a)
        than.append(cau(0.12, 1, x=x, y=0.55, z=z))
        v = np.array([x, -0.3, z])
        L = np.linalg.norm(v)
        thanh = trimesh.creation.cylinder(radius=0.02, height=L, sections=10)
        thanh.apply_transform(trimesh.geometry.align_vectors([0, 0, 1], v / L))
        thanh.apply_translation([x / 2, 0.85 - 0.15, z / 2])
        than.append(thanh)
    than.append(tru(0.05, 0.62))
    return than, sang


def m_phu_thuoc():
    than, sang = [tru(0.3, 0.05), tru(0.05, 0.3)], []
    for i in range(3):
        m = dat(trimesh.creation.torus(major_radius=0.2, minor_radius=0.05, major_sections=32, minor_sections=10), x=-0.28 + 0.28 * i, y=0.75,
                rx=0 if i % 2 else math.pi / 2, ry=0.3)
        (sang if i == 1 else than).append(m)
    return than, sang


def m_hop_nhat():
    pheu = quay_vien([(0.08, 0.35), (0.12, 0.55), (0.55, 1.0), (0.6, 1.05), (0.5, 1.05), (0.11, 0.6), (0.06, 0.4)])
    return [pheu, tru(0.3, 0.05), tru(0.06, 0.38)], [cau(0.08, 1, x=-0.25, y=1.2), cau(0.08, 1, x=0.2, y=1.25, z=0.1), cau(0.08, 1, y=1.35, z=-0.15)]


MO_HINH = {"tai_lieu": m_tai_lieu, "doc_de": m_doc_de, "duyet": m_duyet, "tu_giai": m_tu_giai, "trung_lap": m_trung_lap, "du_lieu": m_du_lieu,
           "ma_tran": m_ma_tran, "sinh": m_sinh, "kiem_dinh": m_kiem_dinh, "xuat": m_xuat, "nhan_dang": m_nhan_dang, "muc_tieu": m_muc_tieu,
           "hoat_dong": m_hoat_dong, "danh_gia": m_danh_gia, "dinh_dang": m_dinh_dang, "phan_loai": m_phan_loai, "phuong_phap": m_phuong_phap,
           "bao_cao": m_bao_cao, "thiet_bi": m_thiet_bi, "tham_so": m_tham_so, "mo_phong": m_mo_phong, "quan_sat": m_quan_sat,
           "yeu_cau": m_yeu_cau, "ke_hoach": m_ke_hoach, "phan_cong": m_phan_cong, "phu_thuoc": m_phu_thuoc, "hop_nhat": m_hop_nhat}
# Vật liệu thân theo loại: giấy cho tài liệu, kim loại sáng cho máy móc, kính cho bình.
THAN_GIAY = {"tai_lieu", "duyet", "trung_lap", "danh_gia", "bao_cao", "ke_hoach", "yeu_cau"}
THAN_KINH = {"thiet_bi", "phuong_phap", "hop_nhat"}


def dung_canh(c):
    sc = trimesh.Scene()
    mau = hex2rgb(c["mau"])
    n = len(c["tram"])
    rong = (n - 1) * KHOANG_CACH
    san = dun(hop_phang(-rong / 2 - 1.9, -1.9, rong / 2 + 1.9, 1.9).buffer(0.0).buffer(0.6, join_style=1), 0.3, y=-0.15, rx=math.pi / 2)
    sc.add_geometry(san, node_name="san", geom_name="san")
    san.visual = trimesh.visual.TextureVisuals(material=vl(hex2rgb("#0a1422"), 0.25, 0.7, ten="san"))
    # lưới mảnh phát sáng nhẹ trên sàn (kiểu bản vẽ kĩ thuật)
    x0, x1, z0, z1 = -rong / 2 - 2.2, rong / 2 + 2.2, -2.2, 2.2
    luoi = [hop(x1 - x0, 0.012, 0.025, y=0.006, z=z) for z in np.arange(-2.0, 2.01, 1.0)]
    luoi += [hop(0.025, 0.012, z1 - z0, x=x, y=0.006) for x in np.arange(math.ceil(x0), x1, 1.0)]
    luoi = gop(luoi)
    luoi.visual = trimesh.visual.TextureVisuals(material=vl(hex2rgb("#17324f"), 0.0, 0.6, phat=[0.004, 0.02, 0.045], ten="luoi"))
    sc.add_geometry(luoi, node_name="luoi", geom_name="luoi")
    vien_san = dun(hop_phang(-rong / 2 - 1.9, -1.9, rong / 2 + 1.9, 1.9).buffer(0.62, join_style=1).difference(
        hop_phang(-rong / 2 - 1.9, -1.9, rong / 2 + 1.9, 1.9).buffer(0.56, join_style=1)), 0.04, y=0.02, rx=math.pi / 2)
    vien_san.visual = trimesh.visual.TextureVisuals(material=vl(mau, 0.2, 0.4, phat=[x * 0.35 for x in mau], ten="vien_san"))
    sc.add_geometry(vien_san, node_name="vien_san", geom_name="vien_san")
    for i, t in enumerate(c["tram"]):
        x0 = -rong / 2 + i * KHOANG_CACH
        be = gop([tru(1.05, 0.28, n=6, y=0.0), tru(0.9, 0.08, n=6, y=0.28)])
        be.apply_translation([x0, 0, 0])
        be.visual = trimesh.visual.TextureVisuals(material=VL_BE())
        sc.add_geometry(be, node_name="tram_%d_be" % i, geom_name="tram_%d_be" % i)
        dia = tru(0.72, 0.02, n=48, y=0.36)                 # đĩa nhấn dưới mô hình
        dia.apply_translation([x0, 0, 0])
        dia.visual = trimesh.visual.TextureVisuals(material=vl([x * 0.35 for x in mau], 0.3, 0.4, phat=[x * 0.12 for x in mau], ten="dia"))
        sc.add_geometry(dia, node_name="tram_%d_dia" % i, geom_name="tram_%d_dia" % i)
        vong = xuyen(0.98, 0.05, n=6 * 8, y=0.3)
        vong.apply_translation([x0, 0, 0])
        vong.visual = trimesh.visual.TextureVisuals(material=vl(mau, 0.1, 0.3, phat=mau, ten="tram_%d_vong" % i))
        sc.add_geometry(vong, node_name="tram_%d_vong" % i, geom_name="tram_%d_vong" % i)
        than, sang = MO_HINH[t["kieu"]]()
        than, sang = gop(than), gop(sang)
        for m in (than, sang):
            if m is not None:
                m.apply_translation([x0, 0.36, 0])
        if than is not None:
            vt = VL_GIAY() if t["kieu"] in THAN_GIAY else VL_KINH() if t["kieu"] in THAN_KINH else VL_SANG_KIM()
            than.visual = trimesh.visual.TextureVisuals(material=vt)
            sc.add_geometry(than, node_name="tram_%d_mh" % i, geom_name="tram_%d_mh" % i)
        if sang is not None:
            sang.visual = trimesh.visual.TextureVisuals(material=vl(mau, 0.15, 0.35, phat=[x * 0.25 for x in mau], ten="tram_%d_sang" % i))
            sc.add_geometry(sang, node_name="tram_%d_sang" % i, geom_name="tram_%d_sang" % i)
        if i < n - 1:
            dai = KHOANG_CACH - 2.2
            bang = [hop(dai, 0.08, 0.62, y=0.2), hop(dai, 0.12, 0.05, y=0.22, z=0.33), hop(dai, 0.12, 0.05, y=0.22, z=-0.33)]
            for k in range(int(dai / 0.22)):
                bang.append(dat(trimesh.creation.cylinder(radius=0.045, height=0.6, sections=12), x=-dai / 2 + 0.11 + 0.22 * k, y=0.25, rx=math.pi / 2))
            bang += [hop(0.08, 0.2, 0.5, x=-dai / 2 + 0.1, y=0.1), hop(0.08, 0.2, 0.5, x=dai / 2 - 0.1, y=0.1)]
            bang = gop(bang)
            bang.apply_translation([x0 + KHOANG_CACH / 2, 0, 0])
            bang.visual = trimesh.visual.TextureVisuals(material=VL_TOI())
            sc.add_geometry(bang, node_name="bang_%d" % i, geom_name="bang_%d" % i)
    return sc


def main():
    with open(os.path.join(GOC, "danh_muc.json"), encoding="utf-8") as f:
        dm = json.load(f)
    for c in dm["canh"]:
        for t in c["tram"]:
            if t["kieu"] not in MO_HINH:
                sys.exit("Thiếu mẫu mô hình cho kieu=%s (cảnh %s)" % (t["kieu"], c["ma"]))
        sc = dung_canh(c)
        p = os.path.join(GOC, c["tep"])
        sc.export(p)
        tg = sum(len(g.faces) for g in sc.geometry.values())
        print("✔ %-16s %2d trạm · %6d tam giác · %4d KB" % (c["tep"], len(c["tram"]), tg, os.path.getsize(p) // 1024))


if __name__ == "__main__":
    main()
