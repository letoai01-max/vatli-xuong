"""
dung_tram_el.py – DỰNG 8 MẪU TRẠM 3D RIÊNG CHO QUY TRÌNH E-LEARNING (tram-el.glb)                    [28/12/2026]

Tách khỏi tram.glb để không phải dựng lại 27 mẫu cũ; trang web chỉ tải tệp này khi mở cảnh có kieu bắt đầu bằng "el_".
Cùng ngôn ngữ hình, cùng tên vật liệu với dung_tram_glb.py (than, phu, giay, trong, kim, nhan, trang). Mặt bệ ở y = 0, cao khoảng 1,2.
Chạy: pip install trimesh shapely mapbox_earcut numpy scipy scikit-image ; python dung_tram_el.py
Rồi NÉN: npx @gltf-transform/cli@4 meshopt tram-el.glb tram-el.glb --level medium   (và tăng phien_ban trong danh_muc_el.json)
"""
import math
import os
import sys

import numpy as np
import trimesh
from shapely.geometry import LineString, Point, Polygon, box as o_vuong
from shapely.ops import unary_union

GOC = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, GOC)
import dung_tram_glb as B  # noqa: E402
from dung_tram_glb import NG, VL, bo_hop, bo_tru, cau, chan, dat, dun_bo, dun_ho, giay_goc, gop, hinh, khung, muot, ong, quay_vien, tam, tich, tren, tru, vach, xuyen  # noqa: E402


def phat(k=1.0):                                             # tam giác "phát", tâm ở gốc
    return Polygon([(-0.13 * k, -0.17 * k), (-0.13 * k, 0.17 * k), (0.18 * k, 0)]).buffer(0.03 * k)


def duong(diem, day):
    return LineString(diem).buffer(day / 2, 12)


def el_ap_dung():                                            # tờ giáo án đã ghi các thay đổi được duyệt: dòng mới sáng + dấu cộng / tích
    y = 0.68
    ds = B.to_giay(0.8, 1.06, y, g=0.2, dong=0)
    return ds + [(gop([vach(0.4, 0.045, y, -0.08, y + 0.33, 0.045), vach(0.56, 0.045, y, 0, y - 0.05, 0.045), vach(0.44, 0.045, y, -0.06, y - 0.37, 0.045)]), "phu"),
                 (gop([vach(0.56, 0.11, y, 0, y + 0.14, 0.055, 0.04, 0.03), vach(0.56, 0.11, y, 0, y - 0.21, 0.055, 0.04, 0.03)]), "nhan"),
                 (dat(bo_tru(0.21, 0.09, 0.025, y=-0.045), x=0.42, y=1.02, z=0.16, rx=math.pi / 2 + NG), "than"),
                 (dun_bo(tich(0.58), 0.05, b=0.006, x=0.42, y=1.02, z=0.24, rx=NG), "trang")]


def el_storyboard():                                         # ba khung cảnh nối nhau trên giá
    y, ds, o = 0.74, [], {"than": [], "giay": [], "nhan": [], "trang": [], "phu": []}
    for k, (x, z, ry) in enumerate(((-0.4, 0.06, 0.32), (0, -0.06, 0), (0.4, 0.06, -0.32))):
        def d(m):
            return dat(dat(m, rx=NG), x=x, y=y, z=z, ry=ry)
        o["than"].append(d(bo_hop(0.4, 0.62, 0.07, 0.04)))
        o["giay"].append(d(bo_hop(0.33, 0.3, 0.02, 0.008, chia=1, y=0.1, z=0.045)))
        o["phu"].append(d(gop([bo_hop(0.3 - 0.1 * i, 0.035, 0.02, 0.009, chia=1, x=-0.05 * i, y=-0.13 - 0.075 * i, z=0.045) for i in range(2)])))
        if k == 0:                                           # cảnh 1: mặt trời và núi
            o["nhan"].append(d(dun_bo(Polygon([(-0.13, 0), (-0.03, 0.13), (0.03, 0.06), (0.07, 0.1), (0.14, 0)]), 0.03, b=0.004, y=0.0, z=0.065)))
            o["trang"].append(d(dun_bo(Point(0, 0).buffer(0.032, 16), 0.03, b=0.004, x=0.09, y=0.18, z=0.065)))
        elif k == 1:                                         # cảnh 2: phát
            o["nhan"].append(d(dun_bo(phat(0.55), 0.04, b=0.005, y=0.1, z=0.07)))
        else:                                                # cảnh 3: câu hỏi chọn
            for i in range(3):
                o["nhan" if i == 1 else "phu"].append(d(bo_hop(0.17, 0.042, 0.025, 0.01, chia=1, x=0.04, y=0.19 - 0.09 * i, z=0.06)))
                o["trang" if i == 1 else "phu"].append(d(dun_bo(Point(0, 0).buffer(0.022, 14), 0.025, b=0.003, x=-0.1, y=0.19 - 0.09 * i, z=0.06)))
    ds = [(gop(v), k) for k, v in o.items()]
    return ds + [(gop([bo_hop(1.12, 0.05, 0.3, 0.024, y=0.37), tru(0.04, 0.34, n=24), bo_tru(0.24, 0.05, 0.02, n=48)]), "kim")]


def el_hoc_lieu():                                           # bảng vẽ sơ đồ: hệ trục, parabol ném ngang, vectơ + bút vẽ
    y = 0.72
    truc = unary_union([duong([(-0.36, -0.3), (-0.36, 0.34)], 0.028), duong([(-0.36, -0.3), (0.38, -0.3)], 0.028),
                        Polygon([(-0.41, 0.32), (-0.31, 0.32), (-0.36, 0.41)]), Polygon([(0.36, -0.35), (0.36, -0.25), (0.45, -0.3)])])
    par = duong([(-0.36 + 0.62 * t, 0.24 - 0.54 * t * t) for t in np.linspace(0, 1, 24)], 0.04)
    vec = unary_union([duong([(-0.05, 0.1), (0.2, 0.1)], 0.028), Polygon([(0.18, 0.05), (0.18, 0.15), (0.28, 0.1)])])
    but_a, but_b = (0.3, 0.56, 0.12), (0.62, 1.12, 0.34)
    return [(tam(1.06, 0.94, y, d=0.08, r=0.05), "than"), (tam(0.96, 0.84, y, 0.045, 0.02, 0.008), "giay"), (hinh(truc, 0.025, y, 0, y, 0.065, 0.004), "phu"), (hinh(par, 0.045, y, 0, y, 0.07, 0.006), "nhan"),
            (hinh(vec, 0.03, y, 0, y, 0.075, 0.004), "than"), (dat(cau(0.055, 3), **tren(y, -0.05, y + 0.1, 0.1)), "trang"),
            (ong(tuple(a + 0.12 * (b - a) for a, b in zip(but_a, but_b)), but_b, 0.045, 24), "than"), (ong(but_a, tuple(a + 0.13 * (b - a) for a, b in zip(but_a, but_b)), 0.022, 16), "trang"),
            (gop([bo_hop(0.9, 0.05, 0.26, 0.024, y=0.2), tru(0.045, 0.2, n=24), bo_tru(0.24, 0.05, 0.02, n=48)]), "kim")]


def el_video():                                              # màn hình phát + thanh thời gian có điểm dừng câu hỏi
    y = 0.76
    return [(tam(1.14, 0.8, y, d=0.09, r=0.06), "than"), (tam(1.02, 0.6, y + 0.055, 0.045, 0.02, 0.008), "phu"), (dun_ho(khung(Point(0, 0).buffer(0.225, 40), 0.03), 0.05, **tren(y, 0, y + 0.06, 0.09)), "kim"),
            (hinh(phat(0.82), 0.07, y, 0.0, y + 0.06, 0.1, 0.01), "nhan"), (vach(0.96, 0.035, y, 0, y - 0.315, 0.06, 0.03), "giay"), (vach(0.5, 0.04, y, -0.23, y - 0.315, 0.075, 0.03), "nhan"),
            (gop([hinh(Point(0, 0).buffer(0.042, 20), 0.045, y, x, y - 0.315, 0.09, 0.005) for x in (-0.14, 0.02, 0.27)]), "trang"),
            (gop([bo_hop(0.14, 0.32, 0.07, 0.03, y=0.22, z=-0.03), bo_tru(0.28, 0.05, 0.02, n=48)]), "kim")]


def el_giong_doc():                                          # micro phòng thu + sóng âm hai bên
    dau = quay_vien([(0.001, 0.58), (0.09, 0.59), (0.17, 0.64), (0.2, 0.72), (0.2, 1.02), (0.17, 1.12), (0.09, 1.19), (0.001, 1.2)], n=56)
    vong = gop([xuyen(0.203, 0.012, n=56, nn=8, y=yy) for yy in (0.82, 0.9, 0.98, 1.06)])
    # giá chữ U ôm hai bên thân micro, đáy chữ U ngồi trên đầu cột; hai chốt ngang giữ thân  [29/12/2026]
    cung = [(0.28 * math.cos(a), 0.80 + 0.32 * math.sin(a)) for a in np.linspace(0, -math.pi, 41)]
    khoi = LineString([(0.28, 0.88)] + cung + [(-0.28, 0.88)]).buffer(0.024, 12)
    tay = gop([dun_bo(khoi, 0.06, b=0.01), bo_hop(0.12, 0.05, 0.05, 0.02, x=0.235, y=0.86), bo_hop(0.12, 0.05, 0.05, 0.02, x=-0.235, y=0.86)])
    song = [bo_hop(0.055, h, 0.055, 0.026, x=s * x, y=0.86) for x, h in ((0.42, 0.24), (0.52, 0.46), (0.62, 0.16)) for s in (-1, 1)]
    return [(dau, "than"), (vong, "kim"), (cau(0.12, 3, y=0.98), "nhan"), (bo_tru(0.205, 0.05, 0.02, y=0.71, n=56), "trang"), (tay, "kim"), (gop(song), "nhan"),
            (gop([tru(0.03, 0.46, n=24, y=0.03), bo_tru(0.27, 0.06, 0.025, n=56)]), "kim")]


def el_lab():                                                # phòng thí nghiệm ảo: vật ném ngang từ giá, quỹ đạo sáng, đồng hồ đo
    diem = [(-0.36 + 0.78 * t, 1.02 - 0.82 * t * t) for t in np.linspace(0.06, 1, 9)]
    vong = Point(0, 0).buffer(0.235, 48)
    vach_ = [duong([(0.155 * math.cos(a), 0.155 * math.sin(a)), (0.2 * math.cos(a), 0.2 * math.sin(a))], 0.018) for a in np.linspace(-0.5, math.pi + 0.5, 9)]
    return [(bo_hop(1.12, 0.08, 0.62, 0.035, y=0.05), "than"), (gop([bo_hop(0.22, 0.05, 0.3, 0.02, x=-0.45, y=0.93), bo_hop(0.09, 0.84, 0.09, 0.03, x=-0.49, y=0.5)]), "kim"),
            (cau(0.082, 3, x=-0.36, y=1.03, z=0.02), "trang"), (gop([cau(0.036 + 0.004 * i, 2, x=x, y=yy, z=0.02) for i, (x, yy) in enumerate(diem[1:])]), "nhan"),
            (gop([bo_hop(0.016, 0.06 if i % 4 else 0.1, 0.016, 0.006, chia=1, x=-0.42 + 0.1 * i, y=0.12, z=0.27) for i in range(9)]), "trang"),
            (dat(trimesh.creation.extrude_polygon(vong, 0.07), x=0.3, y=0.86, z=-0.2, rx=NG), "phu"), (dun_ho(khung(vong.buffer(0.02), 0.045), 0.1, x=0.3, y=0.86, z=-0.17, rx=NG), "kim"),
            (gop([dun_ho(v, 0.02, x=0.3, y=0.86, z=-0.115, rx=NG) for v in vach_]), "giay"), (dun_ho(duong([(0, -0.02), (0.1, 0.11)], 0.028), 0.03, x=0.3, y=0.86, z=-0.105, rx=NG), "nhan"),
            (tru(0.03, 0.56, n=20, y=0.09).apply_translation([0.3, 0, -0.2]), "kim")]


def el_cau_hoi():                                            # chồng thẻ câu hỏi, thẻ trước có dấu hỏi
    y = 0.68
    g = np.linspace(math.pi * 0.95, -math.pi * 0.38, 26)
    hoi = duong([(0.13 * math.cos(t), 0.16 + 0.13 * math.sin(t)) for t in g] + [(0.0, -0.02), (0.0, -0.09)], 0.075)
    cham = Point(0, 0).buffer(0.052, 20)
    return [(gop([dat(bo_hop(0.62, 0.86, 0.05, 0.045), x=x, y=y, z=z, rx=NG, rz=r) for x, z, r in ((-0.17, -0.2, 0.2), (0.17, -0.12, -0.17))]), "than"),
            (dat(bo_hop(0.66, 0.92, 0.06, 0.05), x=0, y=y, rx=NG), "giay"), (gop([hinh(hoi, 0.07, y, 0, y + 0.1, 0.07, 0.01), hinh(cham, 0.07, y, 0, y - 0.11, 0.07, 0.01)]), "nhan"),
            (gop([vach(0.4, 0.045, y, 0, y - 0.24, 0.05), vach(0.26, 0.045, y, -0.07, y - 0.33, 0.05)]), "phu"), (hinh(Point(0, 0).buffer(0.04, 20), 0.04, y, 0.22, y + 0.35, 0.05, 0.005), "trang")]


def el_xuat_ban():                                           # tên lửa rời hộp gói SCORM / HTML5
    than = quay_vien([(0.001, 0.4), (0.1, 0.4), (0.16, 0.48), (0.185, 0.64), (0.175, 0.82), (0.13, 0.99), (0.06, 1.12), (0.001, 1.18)], n=56)
    mui = quay_vien([(0.134, 0.985), (0.142, 0.99), (0.066, 1.13), (0.001, 1.2), (0.001, 1.17), (0.055, 1.11)], n=56)
    canh = Polygon([(0.15, 0.62), (0.3, 0.46), (0.31, 0.32), (0.13, 0.43)]).buffer(-0.012).buffer(0.012)
    lua = quay_vien([(0.001, 0.12), (0.045, 0.2), (0.085, 0.3), (0.075, 0.385), (0.001, 0.39)], n=40)
    hop_ = gop([bo_hop(0.92, 0.06, 0.66, 0.028, y=0.04)] + [bo_hop(0.06, 0.25, 0.66, 0.026, x=s * 0.43, y=0.145) for s in (-1, 1)] + [bo_hop(0.92, 0.25, 0.06, 0.026, y=0.145, z=s * 0.3) for s in (-1, 1)])
    nap = gop([dat(bo_hop(0.06, 0.24, 0.6, 0.026, y=0.1), x=s * 0.45, y=0.27, rz=-s * 0.95) for s in (-1, 1)])
    return [(than, "giay"), (mui, "nhan"), (gop([dat(trimesh.creation.extrude_polygon(canh, 0.035).apply_translation([0, 0, -0.0175]), ry=k * 2 * math.pi / 3 + math.pi / 6) for k in range(3)]), "than"),
            (dat(trimesh.creation.cylinder(radius=0.075, height=0.05, sections=40), y=0.78, z=0.165, rx=-0.06), "nhan"), (dat(xuyen(0.08, 0.018, n=40, nn=10), y=0.78, z=0.185, rx=math.pi / 2 - 0.06), "kim"),
            (lua, "trang"), (hop_, "than"), (nap, "phu"), (gop([bo_hop(0.4, 0.04, 0.02, 0.009, chia=1, x=-0.12, y=0.18, z=0.335), bo_hop(0.24, 0.04, 0.02, 0.009, chia=1, x=-0.2, y=0.11, z=0.335)]), "trang")]


HAM = {f.__name__: f for f in (el_ap_dung, el_storyboard, el_hoc_lieu, el_video, el_giong_doc, el_lab, el_cau_hoi, el_xuat_ban)}


def main():                                                  # như dung_tram_glb.main nhưng ghi tệp riêng, không đụng tram.glb
    sc, tong = trimesh.Scene(), 0
    for kieu, ham in HAM.items():
        cum = {}
        for m, v in ham():
            cum.setdefault(v, []).append(m)
        for v, ds in cum.items():
            m = muot(gop(ds), 60 if v == "trong" else 32)
            m.visual = trimesh.visual.TextureVisuals(material=VL[v])
            ten = "%s_mh_%s" % (kieu, v)
            sc.add_geometry(m, node_name=ten, geom_name=ten)
            tong += len(m.faces)
    with open(os.path.join(GOC, "tram-el.glb"), "wb") as f:
        f.write(trimesh.exchange.gltf.export_glb(sc, include_normals=True))
    print("✔ tram-el.glb · %d loại trạm · %d tam giác" % (len(HAM), tong))


if __name__ == "__main__":
    main()
