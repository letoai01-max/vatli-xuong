"""
kiem_thu_ke_hoach_3d.py – kiểm thư viện 3D Agent Kế hoạch bài dạy (ui-assets/ke-hoach-3d), không cần mạng.          [28/12/2026]
Kiểm: danh_muc.json đọc được; đủ 6 công đoạn + bộ biểu tượng bước; mọi tệp khai báo có thật và mở được; bản LOD thấp không nặng nét hơn bản đủ;
đủ 6 biểu tượng bước; ảnh dự phòng đúng định dạng; không có tệp GLB thừa; trang dựng lại không chứa khoá/token.
"""
import json
import os
import re
import sys

import pygltflib

GOC = os.path.join(os.path.dirname(os.path.abspath(__file__)), "ui-assets", "ke-hoach-3d")
CONG_DOAN = ["chon_bai", "phan_tich", "phan_bo", "thiet_ke", "kiem_dinh", "xuat_ban"]
BUOC = ["chuan_bi", "soan", "kiem_tra", "tu_sua", "truc_quan", "xuat_word"]
loi = []


def kt(dk, mo_ta):
    print(("  ✔ " if dk else "  ✘ ") + mo_ta)
    if not dk:
        loi.append(mo_ta)
    return bool(dk)


def mo(ten):
    """Trả (mô hình, số tam giác) hoặc (None, 0) nếu thiếu tệp / tệp hỏng."""
    try:
        g = pygltflib.GLTF2.load(os.path.join(GOC, ten))
        dem = 0
        for m in g.meshes:
            for p in m.primitives:
                a = p.indices if p.indices is not None else p.attributes.POSITION
                dem += g.accessors[a].count // 3
        return g, dem
    except Exception as e:
        print("    (%s: %s)" % (ten, str(e)[:120]))
        return None, 0


def main():
    try:
        with open(os.path.join(GOC, "danh_muc.json"), encoding="utf-8") as f:
            dm = {m["id"]: m for m in json.load(f)["mo_hinh"]}
    except Exception as e:
        kt(False, "đọc được danh_muc.json (%s)" % str(e)[:120])
        return
    kt([i for i in dm if i != "bieu_tuong_buoc"] == CONG_DOAN and [dm[i].get("cong_doan") for i in CONG_DOAN] == [1, 2, 3, 4, 5, 6], "danh mục đủ 6 công đoạn, đúng thứ tự")
    khai = set()
    for ma in CONG_DOAN:
        m = dm.get(ma) or {}
        khai |= {m.get("glb"), m.get("lod_thap")}
        g, n = mo(m.get("glb") or "?")
        t, k = mo(m.get("lod_thap") or "?")
        kt(g is not None and n > 0 and ma in [x.name for x in g.nodes], "%s: mở được, có nút gốc cùng tên (%d tam giác)" % (ma, n))
        kt(t is not None and 0 < k <= n, "%s: bản LOD thấp mở được, không nhiều nét hơn bản đủ (%d)" % (ma, k))
        anh = os.path.join(GOC, m.get("anh_du_phong") or "?")
        dau = open(anh, "rb").read(12) if os.path.isfile(anh) else b""
        kt(dau[:4] == b"RIFF" and dau[8:12] == b"WEBP", "%s: có ảnh dự phòng .webp" % ma)
    b = dm.get("bieu_tuong_buoc") or {}
    khai.add(b.get("glb"))
    g, n = mo(b.get("glb") or "?")
    ten = [x.name for x in g.nodes] if g else []
    kt(all("bieu_tuong_" + x in ten for x in BUOC), "bộ biểu tượng đủ 6 bước")
    thua = sorted(t for t in os.listdir(GOC) if t.endswith(".glb") and t not in khai)
    kt(not thua, "không có GLB nằm ngoài danh mục" + (": " + ", ".join(thua) if thua else ""))
    p = os.path.join(GOC, "dung_lai_glb.html")
    ma_trang = open(p, encoding="utf-8").read() if os.path.isfile(p) else ""
    kt(not re.search(r"(api[_-]?token|Bearer\s|AIza[\w-]{20}|sk-or-|ghp_|github_pat_)", ma_trang, re.I), "dung_lai_glb.html không chứa khoá / token")


if __name__ == "__main__":
    print("Kiểm thư viện 3D Kế hoạch bài dạy")
    main()
    print("TẤT CẢ ĐẠT" if not loi else "CÓ %d LỖI" % len(loi))
    sys.exit(1 if loi else 0)
