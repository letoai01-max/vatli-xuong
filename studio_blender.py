"""studio_blender.py - mô hình nguyên tử Bo dựng bằng Blender (Cycles, CPU). Tốn phút Actions. [01/01/2027]
Chạy trong Blender: blender -b -noaudio --python studio_blender.py -- <z> <thư mục> <rộng> <cao>"""
import math, os, subprocess, sys

SO_KHUNG, FPS_3D = 24, 12  # một vòng lặp 2 giây
LOP = (2, 8, 8, 2)


def lop_electron(z):
    kq = []
    for toi_da in LOP:
        if z > 0:
            kq.append(min(z, toi_da))
            z -= toi_da
    return kq


def dung_khung(z, thu_muc, rong, cao):
    """Gọi Blender, trả danh sách tệp PNG."""
    if not 1 <= int(z) <= 20 or int(z) != z:
        raise ValueError("z phải là số nguyên 1-20")
    os.makedirs(thu_muc, exist_ok=True)
    subprocess.run(["blender", "-b", "-noaudio", "--python-exit-code", "1", "--python", os.path.abspath(__file__), "--",
                    str(int(z)), os.path.abspath(thu_muc), str(rong), str(cao)], check=True, stdout=subprocess.DEVNULL, timeout=600)
    return [os.path.join(thu_muc, "%03d.png" % i) for i in range(SO_KHUNG)]


def _canh(z, thu_muc, rong, cao):
    import bpy
    from mathutils import Vector
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene

    def vat_lieu(mau, sang):
        m = bpy.data.materials.new("m")
        m.use_nodes = True
        b = m.node_tree.nodes["Principled BSDF"]
        b.inputs["Base Color"].default_value = (*mau, 1)
        b.inputs["Emission Color"].default_value = (*mau, 1)
        b.inputs["Emission Strength"].default_value = sang
        return m

    def cau(r, m, vi_tri=(0, 0, 0)):
        bpy.ops.mesh.primitive_uv_sphere_add(radius=r, location=vi_tri, segments=24, ring_count=12)
        o = bpy.context.object
        o.data.materials.append(m)
        bpy.ops.object.shade_smooth()
        return o

    cau(0.55, vat_lieu((0.9, 0.12, 0.08), 0.15))
    xanh, vong = vat_lieu((0.1, 0.6, 1.0), 1.2), vat_lieu((0.2, 0.3, 0.55), 0.8)
    electron = []
    for i, so in enumerate(lop_electron(z)):
        r, nghieng = 1.2 + i * 0.75, (0.25, -0.35, 0.45, -0.5)[i]
        bpy.ops.mesh.primitive_torus_add(major_radius=r, minor_radius=0.012, major_segments=96)
        t = bpy.context.object
        t.rotation_euler = (0, nghieng, 0)
        t.data.materials.append(vong)
        electron += [(cau(0.14, xanh), r, nghieng, 2 * math.pi * e / so, 1 + i % 2) for e in range(so)]
    xa = 4.5 * (1.2 + (len(lop_electron(z)) - 1) * 0.75) + 2  # đủ xa để không cắt quỹ đạo ngoài
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    sc.collection.objects.link(cam)
    sc.camera = cam
    cam.location = Vector((0, -0.8, 0.6)) * xa
    cam.rotation_euler = (-cam.location).to_track_quat("-Z", "Y").to_euler()
    den = bpy.data.objects.new("den", bpy.data.lights.new("den", "SUN"))
    den.data.energy = 3
    den.rotation_euler = (0.7, 0.4, 0)
    sc.collection.objects.link(den)
    sc.world = bpy.data.worlds.new("w")
    sc.world.use_nodes = True
    sc.world.node_tree.nodes["Background"].inputs["Color"].default_value = (0.0033, 0.0070, 0.0194, 1)  # đúng màu nền video
    sc.view_settings.view_transform = "Standard"
    sc.render.engine = "CYCLES"
    sc.cycles.samples = 12
    sc.cycles.use_denoising = False  # Blender cài qua apt không có bộ khử nhiễu
    sc.render.resolution_x, sc.render.resolution_y = rong, cao
    for k in range(SO_KHUNG):
        for o, r, nghieng, goc, vong_quay in electron:
            g = goc + 2 * math.pi * vong_quay * k / SO_KHUNG
            o.location = (r * math.cos(g) * math.cos(nghieng), r * math.sin(g), -r * math.cos(g) * math.sin(nghieng))
        sc.render.filepath = os.path.join(thu_muc, "%03d.png" % k)
        bpy.ops.render.render(write_still=True)


if __name__ == "__main__" and "--" in sys.argv:
    a = sys.argv[sys.argv.index("--") + 1:]
    _canh(int(a[0]), a[1], int(a[2]), int(a[3]))
