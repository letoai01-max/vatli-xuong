"""
dung_kc_glb.py – THƯ VIỆN 3D "KHO CHUNG VẬT LÍ" (GLB/glTF 2.0, PBR, có animation clip)              [27/12/2026]

Theo đề xuất "Nâng cấp Kho chung Vật lí – Holographic" mục 3.1 và 14. Phong cách kính phát sáng: thân là kính màu trong suốt
(nhìn xuyên thấy lõi / linh kiện), mép tự sáng theo góc nhìn (trang web thêm viền Fresnel), điểm nhấn phát sáng, kim loại
chrome ở chân đế và khớp nối. Mọi hình dựng bằng khối hình học, không ảnh, không chữ.

MÔ HÌNH (mã · bộ phận chuyển động riêng · clip):
  loi-ai      lõi xử lý AI trong hộp kính, 3 vòng quỹ đạo      loi-ai:vong        (vòng ngoài quay chậm; lõi chỉ sáng khi có sự kiện)
  agent       đầu xử lý AI cơ khí, vòng cảm biến ở cổ          agent:cam_bien
  may-chu     cụm 3 rack máy chủ, quạt ở mặt trước             may-chu:quat
  kho-du-lieu chồng đĩa dữ liệu kính                           kho-du-lieu:tang
  dieu-phoi   3 bánh răng ăn khớp (đúng chiều, đúng tỉ số)     dieu-phoi:banh_rang
  kiem-dinh   khiên xác thực + vòng quét                       kiem-dinh:quet
  phan-tich   biểu đồ khối 3D + kính phân tích                 (không clip: cột chỉ đổi theo số liệu thật, nút phan-tich_cot_0..4)
  ket-noi     cổng kết nối trung tâm + 5 cổng phụ              ket-noi:dong_sang  (hạt sáng chạy trên ống)
QUY ƯỚC NÚT: <ma> (gốc, đứng yên) → <ma>_be (bệ) và <ma>_quay (trục quay trang trí, trang web xoay rất chậm) → các bộ phận.
Bộ phận chuyển động có nút trục riêng đặt đúng tâm cơ khí (pivot), hình học quanh gốc toạ độ của nút → quay tại chỗ, không trôi.
VẬT LIỆU (trang web đọc theo tên): kinh_* thân kính · kim chrome · nhan điểm nhấn (đổi màu theo trạng thái) · loi lõi (sáng theo
sự kiện) · toi_be bệ kính tối · trang mờ đục.
Chạy: pip install trimesh shapely mapbox_earcut numpy scipy pygltflib ; python dung_kc_glb.py
Nén: npx @gltf-transform/cli@4 meshopt kho-chung-3d.glb kho-chung-3d.glb --level medium   (giữ nguyên animation)
"""
import math
import os
import struct
import sys

import numpy as np
import pygltflib
import trimesh
from shapely.geometry import Polygon

GOC = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(GOC, "..", "workflows-3d"))
sys.path.insert(0, os.path.join(GOC, "..", "agents-3d"))
from dung_glb import hex2rgb, vl, cau, tru, quay_vien, dat  # noqa: E402
from dung_agent_glb import bo_hop, bo_tru, xuyen, ong, gop, dun_bo, muot  # noqa: E402

TG = trimesh.transformations
TV = trimesh.visual.TextureVisuals

MAU = {"loi-ai": "#5ad7ff", "agent": "#5b8cff", "may-chu": "#38bdf8", "kho-du-lieu": "#a78bfa",
       "dieu-phoi": "#2dd4bf", "kiem-dinh": "#7c8cff", "phan-tich": "#22d3ee", "ket-noi": "#9b87ff"}


def kinh(h, ten="kinh"):
    return vl(hex2rgb(h), 0.0, 0.08, ten=ten, trong=0.5)


def vang():
    return vl(hex2rgb("#e9cf9a"), 1.0, 0.1, ten="vang")


def kim():
    return vl(hex2rgb("#dbe5f1"), 1.0, 0.16, ten="kim")


def nhan(h, k=1.0):
    c = hex2rgb(h)
    return vl(c, 0.1, 0.3, phat=[x * k for x in c], ten="nhan")


def loi(h):
    c = hex2rgb(h)
    return vl(c, 0.0, 0.2, phat=c, ten="loi")


def trang():
    return vl(hex2rgb("#eef4fb"), 0.0, 0.3, ten="trang")


class Dung:
    """Gom nút + hình vào một cảnh trimesh, giữ quan hệ cha – con."""
    def __init__(self):
        self.sc = trimesh.Scene()

    def nut(self, ten, cha=None, dich=(0, 0, 0), xoay=None):
        M = TG.translation_matrix(dich)
        if xoay is not None:
            M = M @ xoay
        self.sc.graph.update(frame_from=cha or self.sc.graph.base_frame, frame_to=ten, matrix=M)
        return ten

    def hinh(self, ten, mesh, vat, cha):
        if mesh is None:
            return
        mesh = muot(mesh, 32 if not vat.name.startswith("kinh") else 50)
        mesh.visual = TV(material=vat)
        self.sc.add_geometry(mesh, node_name=ten, geom_name=ten, parent_node_name=cha)


def be(d, ma, cha):
    """Bệ chung [27/12 v2 sang trọng]: đĩa obsidian bóng gương hai tầng + vành vàng champagne mảnh + vòng neon theo trạng thái."""
    c = MAU[ma]
    vang = lambda: vl(hex2rgb("#e9cf9a"), 1.0, 0.12, ten="vang")
    d.hinh(ma + "_be_dia", bo_tru(0.62, 0.07, 0.025, y=-0.1, n=96), vl(hex2rgb("#05070d"), 0.6, 0.08, ten="toi_be"), cha)
    d.hinh(ma + "_be_tang", bo_tru(0.5, 0.035, 0.012, y=-0.03, n=96), vl(hex2rgb("#0a0f1c"), 0.6, 0.06, ten="toi_be"), cha)
    d.hinh(ma + "_be_vanh", xuyen(0.625, 0.009, n=96, nn=10, y=-0.065), vang(), cha)
    d.hinh(ma + "_be_vanh2", xuyen(0.505, 0.006, n=96, nn=8, y=0.005), vang(), cha)
    d.hinh(ma + "_be_vien", xuyen(0.44, 0.006, n=96, nn=6, y=0.006), nhan(c, 1.2), cha)


# ------------------------------- 8 MÔ HÌNH -------------------------------
def loi_ai(d, q):
    c = MAU["loi-ai"]
    d.hinh("loi-ai_hop", bo_hop(0.62, 0.62, 0.62, 0.07, y=0.62), kinh(c, "kinh_loi"), q)
    d.hinh("loi-ai_khung", gop([bo_hop(0.66, 0.022, 0.022, 0.008, y=0.62 + sy * 0.31, z=sz * 0.31) for sy in (-1, 1) for sz in (-1, 1)] +
                               [bo_hop(0.022, 0.66, 0.022, 0.008, x=sx * 0.31, y=0.62, z=sz * 0.31) for sx in (-1, 1) for sz in (-1, 1)] +
                               [bo_hop(0.022, 0.022, 0.66, 0.008, x=sx * 0.31, y=0.62 + sy * 0.31) for sx in (-1, 1) for sy in (-1, 1)]), vang(), q)
    d.hinh("loi-ai_loi", cau(0.13, 3, y=0.62), loi("#c9f3ff"), q)
    d.hinh("loi-ai_chan", gop([tru(0.2, 0.06, n=48, y=0.0), tru(0.12, 0.26, n=48, y=0.04)]), kim(), q)
    for k, (a, b) in enumerate(((1.1, 0.0), (1.1, 2.09), (1.1, 4.19))):
        nghieng = d.nut("loi-ai_quy_%d" % k, q, (0, 0.62, 0), TG.euler_matrix(a, 0, b, "rzyx"))
        tr = d.nut("loi-ai_vong_%d" % k, nghieng)                       # nút quay (clip loi-ai:vong) quanh trục Y riêng
        d.hinh("loi-ai_vong_%d_ong" % k, xuyen(0.2, 0.008, n=64, nn=6), nhan(c, 1.0), tr)
        d.hinh("loi-ai_vong_%d_dt" % k, cau(0.025, 2, x=0.2), loi("#ffffff"), tr)
    for k, (a, b) in enumerate(((1.3, 0.6), (1.3, 2.7), (1.3, 4.8))):     # quỹ đạo lớn quanh hộp
        nghieng = d.nut("loi-ai_quyl_%d" % k, q, (0, 0.62, 0), TG.euler_matrix(a, 0, b, "rzyx"))
        tr = d.nut("loi-ai_vongl_%d" % k, nghieng)
        d.hinh("loi-ai_vongl_%d_ong" % k, xuyen(0.58, 0.01, n=96, nn=6), kinh(c, "kinh_vong"), tr)
        d.hinh("loi-ai_vongl_%d_dt" % k, cau(0.035, 2, x=0.58), nhan("#ffffff", 1.2), tr)
    # chu kì chung 60 s: vòng nhỏ 15 / -12 / 10 vòng, vòng lớn 6 / -5 / 4 vòng (quay chậm, đều)
    return [("vong", 60.0, [("loi-ai_vong_%d" % k, "y", v) for k, v in enumerate((15, -12, 10))] + [("loi-ai_vongl_%d" % k, "y", v) for k, v in enumerate((6, -5, 4))])]


def agent(d, q):
    c = MAU["agent"]
    d.hinh("agent_dau", bo_hop(0.64, 0.5, 0.52, 0.16, y=0.88), kinh(c, "kinh_dau"), q)
    d.hinh("agent_mach", gop([bo_hop(0.44, 0.02, 0.02, 0.008, y=0.74 + 0.06 * k, z=-0.05) for k in range(4)] +
                             [bo_hop(0.02, 0.24, 0.02, 0.008, x=-0.14 + 0.14 * k, y=0.86, z=-0.05) for k in range(3)]), nhan(c, 0.8), q)
    d.hinh("agent_loi", cau(0.1, 3, y=0.88, z=-0.04), loi("#d6e6ff"), q)
    d.hinh("agent_kinh_mat", bo_hop(0.5, 0.15, 0.04, 0.05, y=0.92, z=0.25), nhan("#9fd0ff", 1.4), q)
    d.hinh("agent_tai", gop([dat(bo_tru(0.09, 0.08, 0.025, n=40), x=s * 0.36, y=0.88, rz=s * math.pi / 2) for s in (-1, 1)]), kim(), q)
    d.hinh("agent_ang_ten", gop([ong((0, 1.13, 0), (0, 1.3, 0), 0.012, 12), cau(0.035, 2, y=1.32)]), kim(), q)
    d.hinh("agent_den_ang_ten", cau(0.03, 2, y=1.32), nhan("#ffffff", 1.5), q)
    d.hinh("agent_co", gop([tru(0.1, 0.36, n=40, y=0.24), tru(0.22, 0.06, n=48, y=0.0)]), kim(), q)
    tr = d.nut("agent_cam_bien", q, (0, 0.45, 0))
    d.hinh("agent_cam_bien_vong", xuyen(0.22, 0.02, n=72, nn=10), kinh(c, "kinh_vong"), tr)
    d.hinh("agent_cam_bien_den", gop([cau(0.022, 2, x=0.22 * math.cos(a), z=0.22 * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 7)[:-1]]), nhan(c, 1.4), tr)
    return [("cam_bien", 8.0, [("agent_cam_bien", "y", 1)])]


def may_chu(d, q):
    c = MAU["may-chu"]
    quat = []
    for i, x in enumerate((-0.36, 0.0, 0.36)):
        h = 0.92 if i == 1 else 0.78
        d.hinh("may-chu_rack_%d" % i, bo_hop(0.3, h, 0.42, 0.03, x=x, y=h / 2), kinh(c, "kinh_rack"), q)
        d.hinh("may-chu_khay_%d" % i, gop([bo_hop(0.26, 0.05, 0.38, 0.01, x=x, y=0.08 + 0.1 * k) for k in range(int(h / 0.1) - 1)]), vl(hex2rgb("#0b1830"), 0.6, 0.15, ten="toi_be"), q)
        d.hinh("may-chu_den_%d" % i, gop([cau(0.012, 1, x=x - 0.09, y=0.08 + 0.1 * k, z=0.215) for k in range(int(h / 0.1) - 1)]), nhan("#7dffb2", 1.6), q)
        tr = d.nut("may-chu_quat_%d" % i, q, (x + 0.05, h - 0.13, 0.215))
        d.hinh("may-chu_quat_%d_canh" % i, gop([dat(bo_hop(0.09, 0.025, 0.008, 0.004, chia=1), x=0.045 * math.cos(a), y=0.045 * math.sin(a), rz=a) for a in np.linspace(0, 2 * math.pi, 6)[:-1]] +
                                               [dat(trimesh.creation.cylinder(radius=0.018, height=0.012, sections=20), rx=math.pi / 2)]), kim(), tr)
        d.hinh("may-chu_quat_%d_vong" % i, dat(xuyen(0.06, 0.006, n=40, nn=6), rx=math.pi / 2), nhan(c, 1.0), tr)
        quat.append("may-chu_quat_%d" % i)
    d.hinh("may-chu_de", bo_hop(1.12, 0.04, 0.5, 0.015, y=0.0), kim(), q)
    return [("quat", 6.0, [(n, "z", v) for n, v in zip(quat, (5, 6, 4))])]


def kho_du_lieu(d, q):
    c = MAU["kho-du-lieu"]
    tang = []
    for k in range(4):
        y = 0.12 + 0.24 * k
        tr = d.nut("kho-du-lieu_tang_%d" % k, q, (0, y, 0))
        d.hinh("kho-du-lieu_tang_%d_dia" % k, bo_tru(0.44, 0.13, 0.04, y=-0.065, n=72), kinh(c, "kinh_dia"), tr)
        d.hinh("kho-du-lieu_tang_%d_ranh" % k, gop([xuyen(r, 0.004, n=72, nn=5, y=0.068) for r in (0.18, 0.28, 0.38)]), nhan(c, 0.9), tr)
        d.hinh("kho-du-lieu_tang_%d_den" % k, gop([cau(0.016, 1, x=0.44 * math.cos(a), z=0.44 * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 9)[:-1]]), nhan("#ffffff", 1.2), tr)
        tang.append("kho-du-lieu_tang_%d" % k)
    d.hinh("kho-du-lieu_truc", gop([tru(0.07, 1.02, n=40, y=0.0)]), kim(), q)
    d.hinh("kho-du-lieu_loi", gop([tru(0.035, 1.0, n=24, y=0.01)]), loi("#e7dcff"), q)
    return [("tang", 60.0, [(n, "y", v) for n, v in zip(tang, (5, -4, 3, -2))])]


def banh_rang(R, rang, day, lo=0.05):
    from shapely.geometry import Point
    from shapely.ops import unary_union
    than = Point(0, 0).buffer(R, 96)
    rangs = [Polygon([(R - 0.01, -0.035), (R + 0.07, -0.022), (R + 0.07, 0.022), (R - 0.01, 0.035)]) for _ in range(rang)]
    import shapely.affinity as af
    p = unary_union([than] + [af.rotate(r, 360 * k / rang, origin=(0, 0)) for k, r in enumerate(rangs)]).difference(Point(0, 0).buffer(lo, 32))
    nan = [af.scale(Point(0, 0).buffer(R * 0.55, 64).difference(Point(0, 0).buffer(R * 0.3, 48)), 1, 1)]
    p = p.difference(unary_union([af.rotate(Polygon([(R * 0.32, -0.04), (R * 0.75, -0.06), (R * 0.75, 0.06), (R * 0.32, 0.04)]), 90 * k, origin=(0, 0)) for k in range(4)]) if R > 0.2 else Point(9, 9).buffer(0.001))
    m = trimesh.creation.extrude_polygon(p.buffer(0.004, join_style=1), day)
    m.apply_translation([0, 0, -day / 2])
    return m


def dieu_phoi(d, q):
    c = MAU["dieu-phoi"]
    # 3 bánh răng ăn khớp: A (16 răng) – B (10 răng) – C (12 răng). Cùng bước răng → tỉ số quay = số răng.
    goi = [("A", 16, 0.36, (-0.16, 0.66, 0.0)), ("B", 10, 0.225, None), ("C", 12, 0.27, None)]
    vt = {}
    ra = []
    xA, yA = -0.17, 0.62
    vt["A"] = (xA, yA)
    kAB = 0.36 + 0.225 + 0.045
    vt["B"] = (xA + kAB * math.cos(0.55), yA + kAB * math.sin(0.55))
    kBC = 0.225 + 0.27 + 0.045
    vt["C"] = (vt["B"][0] + kBC * math.cos(-0.9), vt["B"][1] + kBC * math.sin(-0.9))
    for ten, rang, R, _ in goi:
        x, y = vt[ten]
        tr = d.nut("dieu-phoi_rang_%s" % ten, q, (x, y, 0))
        d.hinh("dieu-phoi_rang_%s_than" % ten, banh_rang(R, rang, 0.08), kinh(c, "kinh_rang"), tr)
        d.hinh("dieu-phoi_rang_%s_truc" % ten, dat(trimesh.creation.cylinder(radius=0.045, height=0.14, sections=32)), kim(), tr)
        d.hinh("dieu-phoi_rang_%s_vien" % ten, xuyen(R * 0.52, 0.006, n=64, nn=6, rx=math.pi / 2), nhan(c, 1.1), tr)
        ra.append(("dieu-phoi_rang_%s" % ten, rang))
    d.hinh("dieu-phoi_gia", gop([bo_hop(0.06, 0.62, 0.05, 0.02, x=vt["A"][0], y=0.31, z=-0.08), bo_hop(0.06, vt["B"][1], 0.05, 0.02, x=vt["B"][0], y=vt["B"][1] / 2, z=-0.08),
                                 bo_hop(0.06, vt["C"][1], 0.05, 0.02, x=vt["C"][0], y=vt["C"][1] / 2, z=-0.08), bo_hop(1.0, 0.04, 0.16, 0.015, x=0.12, y=0.0, z=-0.06)]), kim(), q)
    # ăn khớp: số vòng tỉ lệ nghịch số răng, bánh kề nhau quay ngược chiều. 120 s: A 15 vòng, B −24 vòng, C 20 vòng.
    return [("banh_rang", 120.0, [(ra[0][0], "z", 15), (ra[1][0], "z", -24), (ra[2][0], "z", 20)])]


def kiem_dinh(d, q):
    c = MAU["kiem-dinh"]
    pts = [(-0.4, 0.5), (0, 0.6), (0.4, 0.5), (0.39, 0.06)] + [(0.39 * math.cos(t), -0.12 + 0.46 * math.sin(t)) for t in np.linspace(-0.25, -math.pi / 2, 10)][1:]
    pts += [(-x, y) for x, y in reversed(pts[3:-1])]
    p = Polygon(pts).buffer(0.03, join_style=1)
    d.hinh("kiem-dinh_khien", dun_bo(p, 0.16, b=0.03, y=0.72), kinh(c, "kinh_khien"), q)
    d.hinh("kiem-dinh_vanh", dun_bo(p.buffer(0.04, join_style=1).difference(p.buffer(0.005)), 0.18, b=0.015, y=0.72), vang(), q)
    d.hinh("kiem-dinh_dau", dun_bo(Polygon([(-0.22, 0.0), (-0.13, 0.09), (-0.05, 0.01), (0.15, 0.22), (0.24, 0.13), (-0.05, -0.16)]).buffer(0.006), 0.05, b=0.01, y=0.74, z=0.0), loi("#e6ecff"), q)
    d.hinh("kiem-dinh_chan", gop([tru(0.05, 0.22, n=32, y=0.0)]), kim(), q)
    tr = d.nut("kiem-dinh_quet", q, (0, 0.72, 0))                           # vòng quét: lên xuống quanh khiên (clip kiem-dinh:quet)
    d.hinh("kiem-dinh_quet_vong", xuyen(0.52, 0.012, n=96, nn=8), nhan(c, 1.4), tr)
    d.hinh("kiem-dinh_quet_mat", dat(trimesh.creation.annulus(r_min=0.3, r_max=0.51, height=0.004, sections=96), rx=math.pi / 2), kinh(c, "kinh_quet"), tr)
    return [("quet", 3.2, [("kiem-dinh_quet", "len_xuong", 0.36, 1)])]


def phan_tich(d, q):
    c = MAU["phan-tich"]
    d.hinh("phan-tich_nen", bo_hop(0.9, 0.04, 0.5, 0.015, y=0.02), kinh(c, "kinh_nen"), q)
    d.hinh("phan-tich_luoi", gop([bo_hop(0.86, 0.004, 0.006, 0.002, chia=1, y=0.045, z=-0.2 + 0.1 * k) for k in range(5)]), nhan(c, 0.6), q)
    cao = [0.35, 0.55, 0.42, 0.7, 0.58]
    for k in range(5):
        tr = d.nut("phan-tich_cot_%d" % k, q, (-0.34 + 0.17 * k, 0.045, 0.0))   # gốc nút ở chân cột: trang web đặt scale.y theo số liệu thật
        d.hinh("phan-tich_cot_%d_than" % k, bo_hop(0.11, 1.0, 0.11, 0.02, y=0.5), kinh("#7de7ff" if k % 2 else c, "kinh_cot"), tr)
        d.hinh("phan-tich_cot_%d_dinh" % k, bo_hop(0.115, 0.015, 0.115, 0.005, y=1.0), nhan(c, 1.4), tr)
    lens = d.nut("phan-tich_kinh", q, (0.26, 0.86, 0.18), TG.euler_matrix(0.0, -0.5, 0.35, "rzyx"))
    d.hinh("phan-tich_kinh_vanh", dat(xuyen(0.16, 0.022, n=64, nn=10), rx=math.pi / 2), kim(), lens)
    d.hinh("phan-tich_kinh_mat", dat(trimesh.creation.cylinder(radius=0.15, height=0.012, sections=48), rx=math.pi / 2), kinh("#bff3ff", "kinh_mat"), lens)
    d.hinh("phan-tich_kinh_can", ong((0.11, -0.11, 0), (0.26, -0.26, 0), 0.025, 16), kim(), lens)
    return [], {"cot": ["phan-tich_cot_%d" % k for k in range(5)], "cao_mac_dinh": cao}


def ket_noi(d, q):
    c = MAU["ket-noi"]
    tam = (0, 0.62, 0)
    d.hinh("ket-noi_tam", bo_hop(0.3, 0.3, 0.3, 0.08, y=0.62, rx=0.6, ry=0.7), kinh(c, "kinh_tam"), q)
    d.hinh("ket-noi_loi", cau(0.08, 3, y=0.62), loi("#efe9ff"), q)
    cong, hat = [], []
    for k in range(5):
        a = k * 2 * math.pi / 5 + 0.3
        p = (0.5 * math.cos(a), 0.62 + (0.18 if k % 2 else -0.14), 0.5 * math.sin(a))
        d.hinh("ket-noi_ong_%d" % k, ong(tam, p, 0.018, 16), kinh(c, "kinh_ong"), q)
        cong.append(cau(0.075, 2, x=p[0], y=p[1], z=p[2]))
        tr = d.nut("ket-noi_hat_%d" % k, q, tam)                       # hạt sáng chạy từ tâm ra cổng (clip ket-noi:dong_sang)
        d.hinh("ket-noi_hat_%d_cau" % k, cau(0.03, 2), loi("#ffffff"), tr)
        hat.append(("ket-noi_hat_%d" % k, tam, p))
    d.hinh("ket-noi_cong", gop(cong), kim(), q)
    d.hinh("ket-noi_vien_cong", gop([xuyen(0.08, 0.008, n=40, nn=6, x=h[2][0], y=h[2][1], z=h[2][2]) for h in hat]), nhan(c, 1.2), q)
    d.hinh("ket-noi_chan", gop([tru(0.04, 0.5, n=24, y=0.0)]), kim(), q)
    return [("dong_sang", 2.0, [(n, "duong", a, b, k / 5) for k, (n, a, b) in enumerate(hat)])]


MO_HINH = {"loi-ai": loi_ai, "agent": agent, "may-chu": may_chu, "kho-du-lieu": kho_du_lieu, "dieu-phoi": dieu_phoi,
           "kiem-dinh": kiem_dinh, "phan-tich": phan_tich, "ket-noi": ket_noi}


# ------------------------------- ANIMATION CLIP (pygltflib) -------------------------------
def quat(truc, goc):
    s = math.sin(goc / 2)
    return [truc[0] * s, truc[1] * s, truc[2] * s, math.cos(goc / 2)]


def them_clip(g, blob, ten, kenh):
    """kenh: [(chỉ số nút, 'rotation'|'translation', [thời điểm], [giá trị])] → một animation tên ten."""
    ani = pygltflib.Animation(name=ten, channels=[], samplers=[])
    for ni, duong, t, v in kenh:
        for arr, kieu, mm in ((np.array(t, np.float32), "SCALAR", True), (np.array(v, np.float32), "VEC4" if duong == "rotation" else "VEC3", False)):
            while len(blob) % 4:
                blob += b"\0"
            off = len(blob)
            blob += arr.tobytes()
            g.bufferViews.append(pygltflib.BufferView(buffer=0, byteOffset=off, byteLength=arr.nbytes))
            acc = pygltflib.Accessor(bufferView=len(g.bufferViews) - 1, componentType=pygltflib.FLOAT, count=len(t), type=kieu)
            if mm:
                acc.min, acc.max = [float(arr.min())], [float(arr.max())]
            g.accessors.append(acc)
        ani.samplers.append(pygltflib.AnimationSampler(input=len(g.accessors) - 2, output=len(g.accessors) - 1, interpolation="LINEAR"))
        ani.channels.append(pygltflib.AnimationChannel(sampler=len(ani.samplers) - 1, target=pygltflib.AnimationChannelTarget(node=ni, path=duong)))
    g.animations.append(ani)
    return blob


def chuan_trs(n):
    """Nút có matrix → TRS (glTF chỉ cho animation trên nút TRS)."""
    if n.matrix:
        M = np.array(n.matrix, float).reshape(4, 4).T
        sc, sh, ang, tr, pr = TG.decompose_matrix(M)
        q = TG.quaternion_from_euler(*ang, axes="sxyz")              # w, x, y, z
        n.translation = [float(x) for x in tr]
        n.rotation = [float(q[1]), float(q[2]), float(q[3]), float(q[0])]
        n.scale = [float(x) for x in sc]
        n.matrix = None


def main():
    d = Dung()
    clip, them = {}, {}
    for i, (ma, ham) in enumerate(MO_HINH.items()):
        goc = d.nut(ma)
        be(d, ma, goc)
        q = d.nut(ma + "_quay", goc)
        kq = ham(d, q)
        if isinstance(kq, tuple):
            kq, them[ma] = kq
        clip[ma] = kq
    glb = trimesh.exchange.gltf.export_glb(d.sc, include_normals=True)
    g = pygltflib.GLTF2.load_from_bytes(glb)
    blob = bytearray(g.binary_blob())
    ten_nut = {n.name: k for k, n in enumerate(g.nodes)}
    for n in g.nodes:
        chuan_trs(n)
    for ma, ds in clip.items():
        for ten, T, ray in ds:
            kenh = []
            for r in ray:
                ni = ten_nut[r[0]]
                base = g.nodes[ni]
                kieu = r[1]
                if kieu == "duong":                                     # hạt chạy từ a tới b, lặp; lệch pha để các hạt không đi cùng lúc
                    a, b, pha = np.array(r[2]), np.array(r[3]), r[4]
                    t, v = [], []
                    for x in np.linspace(0, T, 21):
                        u = (x / T + pha) % 1.0
                        t.append(float(x)); v.append(list(a + (b - a) * min(1.0, u / 0.9)))
                    cat = (1.0 - pha) * T                               # điểm quay về tâm: thêm 2 khoá sát nhau để nhảy gọn
                    if 0 < cat < T:
                        t += [cat - 1e-3, cat]; v += [list(b), list(a)]
                        o = np.argsort(t); t = [t[k] for k in o]; v = [v[k] for k in o]
                    kenh.append((ni, "translation", t, [x for p in v for x in p]))
                elif kieu == "len_xuong":
                    bien, ck = r[2], r[3]
                    t = list(np.linspace(0, T, 33))
                    y0 = base.translation[1]
                    v = [[base.translation[0], y0 + bien * math.sin(2 * math.pi * ck * x / T), base.translation[2]] for x in t]
                    kenh.append((ni, "translation", t, [x for p in v for x in p]))
                else:                                                   # quay quanh trục riêng của nút, số vòng nguyên trong chu kì T
                    so_vong = r[2]
                    truc = (0, 0, 1) if kieu == "z" else (0, 1, 0)
                    so = int(abs(so_vong) * 4) + 1                      # mỗi khoá ≤ 90° để nội suy không đi đường tắt
                    t = list(np.linspace(0, T, so))
                    b0 = base.rotation or [0, 0, 0, 1]
                    q0 = TG.quaternion_matrix([b0[3], b0[0], b0[1], b0[2]])
                    v = []
                    for x in t:
                        qq = quat(truc, 2 * math.pi * so_vong * x / T)
                        w = TG.quaternion_from_matrix(q0 @ TG.quaternion_matrix([qq[3], qq[0], qq[1], qq[2]]))
                        if v and np.dot(w, [v[-1][3], v[-1][0], v[-1][1], v[-1][2]]) < 0:
                            w = -w                                       # giữ cùng bán cầu → nội suy mượt
                        v.append([w[1], w[2], w[3], w[0]])
                    kenh.append((ni, "rotation", t, [x for p in v for x in p]))
            blob = them_clip(g, blob, "%s:%s" % (ma, ten), kenh)
    g.buffers[0].byteLength = len(blob)
    g.set_binary_blob(bytes(blob))
    g.extras = {"phien_ban": 1, "cot": them.get("phan-tich", {}), "mau": MAU}
    p = os.path.join(GOC, "kho-chung-3d.glb")
    g.save_binary(p)
    print("✔ kho-chung-3d.glb · %d mô hình · %d clip · %d nút · %d KB" % (len(MO_HINH), len(g.animations), len(g.nodes), os.path.getsize(p) // 1024))
    for a in g.animations:
        print("   clip", a.name, len(a.channels), "kênh")


if __name__ == "__main__":
    main()
