"""
kiem_thu_kc3d.py – kiểm thư viện 3D Kho chung (ui-assets/kho-chung-3d), không cần mạng.          [27/12/2026]
Kiểm: đủ 8 mô hình gốc + bệ + trục quay; mọi clip trỏ tới nút có TRS và thuộc đúng mô hình; bánh răng ăn khớp
(số vòng × số răng bằng nhau, bánh kề quay ngược chiều); có 5 cột số liệu; kc3d.js không chứa khoá/token.
"""
import os
import re
import sys

import numpy as np
import pygltflib

GOC = os.path.join(os.path.dirname(os.path.abspath(__file__)), "ui-assets", "kho-chung-3d")
MA = ["loi-ai", "agent", "may-chu", "kho-du-lieu", "dieu-phoi", "kiem-dinh", "phan-tich", "ket-noi"]
loi = []


def kt(dk, mo_ta):
    print(("  ✔ " if dk else "  ✘ ") + mo_ta)
    if not dk:
        loi.append(mo_ta)


def doc_mang(g, ai):
    a = g.accessors[ai]
    bv = g.bufferViews[a.bufferView]
    so = {"SCALAR": 1, "VEC3": 3, "VEC4": 4}[a.type]
    blob = g.binary_blob()
    return np.frombuffer(blob, np.float32, a.count * so, (bv.byteOffset or 0) + (a.byteOffset or 0)).reshape(a.count, so)


def main():
    p = os.path.join(GOC, "kho-chung-3d.glb")
    kt(os.path.isfile(p), "có kho-chung-3d.glb")
    if loi:
        return
    g = pygltflib.GLTF2.load(p)
    nen = "EXT_meshopt_compression" in (g.extensionsUsed or [])
    ten = {n.name: k for k, n in enumerate(g.nodes)}
    for ma in MA:
        kt(ma in ten and ma + "_quay" in ten and ma + "_be_dia" in ten, "mô hình %s có gốc, trục quay, bệ" % ma)
    cha = {}
    for k, n in enumerate(g.nodes):
        for c in n.children or []:
            cha[c] = k

    def thuoc(ni):
        while ni in cha:
            ni = cha[ni]
        return g.nodes[ni].name
    ds_clip = {a.name: a for a in g.animations}
    kt(sorted(ds_clip) == sorted(["loi-ai:vong", "agent:cam_bien", "may-chu:quat", "kho-du-lieu:tang", "dieu-phoi:banh_rang", "kiem-dinh:quet", "ket-noi:dong_sang"]), "đủ 7 clip chức năng (phan-tich không có clip)")
    for a in g.animations:
        ok = all(g.nodes[c.target.node].matrix is None and thuoc(c.target.node) == a.name.split(":")[0] for c in a.channels)
        kt(ok, "clip %s: nút đích dạng TRS, đúng mô hình" % a.name)
    for k in range(5):
        kt("phan-tich_cot_%d" % k in ten, "có cột số liệu %d" % k)
    if not nen:                                                        # bản chưa nén: đọc được keyframe để kiểm tỉ số bánh răng
        a = ds_clip["dieu-phoi:banh_rang"]
        vong = []
        for c in a.channels:
            s = a.samplers[c.sampler]
            q = doc_mang(g, s.output)
            goc = sum(2 * np.arccos(min(1, abs(float(np.dot(q[i], q[i + 1]))))) * np.sign(q[i + 1][2] * q[i][3] - q[i][2] * q[i + 1][3] + 1e-12) for i in range(len(q) - 1))
            vong.append(goc / (2 * np.pi))
        rang = [16, 10, 12]
        kt(all(abs(abs(v) * r - abs(vong[0]) * 16) < 0.5 for v, r in zip(vong, rang)), "bánh răng: số vòng × số răng bằng nhau (%s)" % ", ".join("%.1f" % v for v in vong))
        kt(vong[0] * vong[1] < 0 and vong[1] * vong[2] < 0, "bánh răng kề nhau quay ngược chiều")
    js = open(os.path.join(GOC, "kc3d.js"), encoding="utf-8").read()
    kt(not re.search(r"(api[_-]?token|Bearer\s|CLOUDFLARE_API|ghp_|github_pat_)", js, re.I), "kc3d.js không chứa khoá / token")
    kt("CHAY_CLIP" in js and "prefers-reduced-motion" in js, "clip chỉ chạy theo trạng thái thật; có chế độ giảm chuyển động")


if __name__ == "__main__":
    print("Kiểm thư viện 3D Kho chung")
    main()
    print("TẤT CẢ ĐẠT" if not loi else "CÓ %d LỖI" % len(loi))
    sys.exit(1 if loi else 0)
