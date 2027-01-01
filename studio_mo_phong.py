"""studio_mo_phong.py - mô phỏng lí tưởng tính từ công thức, vẽ vào một vùng của khung hình. [01/01/2027]"""
import math
from PIL import ImageFont

# loại: {tham số: (mặc định, nhỏ nhất, lớn nhất)}
THAM_SO = {
    "con_lac": {"l": (1.0, 0.1, 10), "g": (9.8, 1, 30), "goc": (10, 1, 90)},
    "nem_xien": {"v0": (10, 1, 100), "goc": (45, 5, 85), "g": (9.8, 1, 30)},
    "lo_xo": {"k": (50, 5, 500), "m": (0.2, 0.05, 5), "A": (3, 0.5, 20)},  # N/m, kg, cm
    "nguyen_tu": {"z": (11, 1, 20)},
    "song": {"A": (1.0, 0.1, 5), "T": (2.0, 0.2, 10), "lamda": (2.0, 0.2, 20)},
}


def chuan(mp):
    loai = mp.get("loai")
    if loai not in THAM_SO:
        raise ValueError("Mô phỏng không hỗ trợ: %s" % loai)
    kq = {"loai": loai}
    for ten, (md, lo, hi) in THAM_SO[loai].items():
        v = float(mp.get(ten, md))
        if not lo <= v <= hi:
            raise ValueError("%s phải trong [%s, %s]" % (ten, lo, hi))
        kq[ten] = v
    if loai == "nguyen_tu" and kq["z"] != int(kq["z"]):
        raise ValueError("z phải là số nguyên")
    return kq


KI_HIEU = "H He Li Be B C N O F Ne Na Mg Al Si P S Cl Ar K Ca".split()


def lop_electron(z):
    """Số electron mỗi lớp, đúng cho Z từ 1 đến 20."""
    lop = []
    for toi_da in (2, 8, 8, 2):
        if z > 0:
            lop.append(min(z, toi_da))
            z -= toi_da
    return lop


def chieu_3d(x, y, z, quay, nghieng=0.45):
    """Xoay quanh trục đứng, nghiêng máy quay, chiếu phối cảnh. Trả (x, y, độ sâu, hệ số)."""
    x, z = x * math.cos(quay) + z * math.sin(quay), -x * math.sin(quay) + z * math.cos(quay)
    y, z = y * math.cos(nghieng) - z * math.sin(nghieng), y * math.sin(nghieng) + z * math.cos(nghieng)
    k = 4 / (4 - z)
    return x * k, y * k, z, k


def ve_nguyen_tu(d, z, t, cx, cy, R, font):
    lop = lop_electron(z)
    vat = [(0, cx, cy, 24, (255, 110, 90))]  # hạt nhân
    for i, so in enumerate(lop):
        r, a = (i + 1) / len(lop), (0.25, -0.35, 0.45, -0.5)[i]  # mỗi lớp nghiêng một kiểu cho dễ nhìn
        diem = lambda g: chieu_3d(r * math.cos(g) * math.cos(a), r * math.cos(g) * math.sin(a), r * math.sin(g),
                                  0.4 * math.sin(t * 0.5), 0.7)
        vong = [diem(2 * math.pi * j / 90) for j in range(91)]
        d.line([(cx + p[0] * R, cy + p[1] * R) for p in vong], fill=(90, 110, 150), width=2)
        for e in range(so):
            x, y, sau, k = diem(2 * math.pi * e / so + t * (1.8 - 0.35 * i))
            vat.append((sau, cx + x * R, cy + y * R, 8 * k, (120, 220, 255)))
    for _, x, y, b, mau in sorted(vat):  # xa vẽ trước, gần vẽ sau
        d.ellipse([x - b, y - b, x + b, y + b], fill=mau)
    d.text((cx, cy), KI_HIEU[z - 1], font=ImageFont.truetype(font, 20), fill=(20, 20, 30), anchor="mm")
    return lop


def chu_ki_con_lac(l, g, goc):
    """Chu kì đúng cho biên độ bất kì, dùng trung bình cộng - nhân (AGM)."""
    a, b = 1.0, math.cos(math.radians(goc) / 2)
    for _ in range(8):
        a, b = (a + b) / 2, math.sqrt(a * b)
    return 2 * math.pi * math.sqrt(l / g) / a


def goc_con_lac(l, g, goc, t, buoc=1 / 480):
    """Giải theta'' = -(g/l) sin(theta), Verlet; trả góc (rad) tại t."""
    th, w = math.radians(goc), 0.0
    t %= chu_ki_con_lac(l, g, goc)
    n = max(1, int(t / buoc))
    h = t / n
    for _ in range(n):
        w -= g / l * math.sin(th) * h / 2
        th += w * h
        w -= g / l * math.sin(th) * h / 2
    return th


def lo_xo(k, m, A, t, g=9.8):
    """Con lắc lò xo treo đứng, thả từ vị trí thấp nhất. Trả (độ dãn cm, lực đàn hồi N, độ dãn ở VTCB cm, chu kì s).
    Độ dãn âm nghĩa là lò xo đang nén."""
    dl0 = m * g / k * 100
    w = math.sqrt(k / m)
    dl = dl0 + A * math.cos(w * t)
    return dl, k * abs(dl) / 100, dl0, 2 * math.pi / w


def ve_lo_xo(d, mp, t, x0, y0, w, h, font):
    dl, F, dl0, T = lo_xo(mp["k"], mp["m"], mp["A"], t)
    cx, cao = x0 + w / 2, h - 70
    thap, cao_nhat = max(0, dl0 + mp["A"]), min(0, dl0 - mp["A"])
    ti_le = cao * 0.45 / (thap - cao_nhat)  # px trên mỗi cm
    tu_nhien = cao * 0.28 - cao_nhat * ti_le * 0.5
    y = y0 + tu_nhien + dl * ti_le
    d.line([(cx - 60, y0), (cx + 60, y0)], fill=(143, 184, 255), width=5)
    diem = [(cx, y0)] + [(cx + (18 if i % 2 else -18), y0 + (y - y0) * (i + 0.5) / 14) for i in range(14)] + [(cx, y)]
    d.line(diem, fill=(235, 240, 250), width=3)
    d.rectangle([cx - 22, y, cx + 22, y + 34], fill=(255, 205, 80))
    f = ImageFont.truetype(font, 18)
    d.line([(cx - 110, y0 + tu_nhien), (cx - 40, y0 + tu_nhien)], fill=(100, 120, 160), width=2)
    d.text((cx - 118, y0 + tu_nhien), "chiều dài tự nhiên", font=f, fill=(143, 184, 255), anchor="rm")
    huong = -1 if dl > 0 else 1  # dãn: lực kéo lên; nén: đẩy xuống
    if F > 0.01:
        goc_y, ngon = y + 17, y + 17 + huong * min(70, 12 + F * 15)
        d.line([(cx + 60, goc_y), (cx + 60, ngon)], fill=(255, 110, 90), width=5)
        d.polygon([(cx + 52, ngon), (cx + 68, ngon), (cx + 60, ngon + huong * 12)], fill=(255, 110, 90))
    d.text((cx + 80, y + 17), "%s %.1f cm · Fđh = %.2f N" % ("dãn" if dl >= 0 else "nén", abs(dl), F), font=f, fill=(235, 240, 250), anchor="lm")
    return dl0, T


def nem_xien(v0, goc, g, t):
    a = math.radians(goc)
    return v0 * math.cos(a) * t, max(0.0, v0 * math.sin(a) * t - g * t * t / 2)


def ve(d, mp, t, hop, font):
    x0, y0, x1, y1 = hop
    w, h = x1 - x0, y1 - y0
    f = ImageFont.truetype(font, 22)
    trang, xanh, vang = (235, 240, 250), (143, 184, 255), (255, 205, 80)
    if mp["loai"] == "lo_xo":
        dl0, T = ve_lo_xo(d, mp, t, x0, y0, w, h, font)
        chu = "k = %g N/m · m = %g kg · A = %g cm · Δl₀ = %.1f cm · T = %.2f s" % (mp["k"], mp["m"], mp["A"], dl0, T)
        gia_thiet = "Fđh = k·|Δl| · g = 9,8 m/s² · trong giới hạn đàn hồi · bỏ qua ma sát, khối lượng lò xo"
    elif mp["loai"] == "nguyen_tu":
        z = int(mp["z"])
        lop = ve_nguyen_tu(d, z, t, x0 + w / 2, y0 + (h - 70) / 2, min(w * 0.36, (h - 70) * 0.52), font)
        chu = "%s · Z = %d · electron theo lớp: %s" % (KI_HIEU[z - 1], z, ", ".join(map(str, lop)))
        gia_thiet = "Mô hình Bo giản lược; quỹ đạo và kích thước không đúng thực tế"
    elif mp["loai"] == "con_lac":
        th = goc_con_lac(mp["l"], mp["g"], mp["goc"], t)
        dai, cx = min(w * 0.45, h * 0.75), x0 + w / 2
        x, y = cx + dai * math.sin(th), y0 + 10 + dai * math.cos(th)
        d.line([(cx, y0 + 10), (x, y)], fill=trang, width=3)
        d.ellipse([x - 16, y - 16, x + 16, y + 16], fill=vang)
        chu = "l = %g m · g = %g m/s² · biên độ %g° · T = %.2f s" % (mp["l"], mp["g"], mp["goc"], chu_ki_con_lac(mp["l"], mp["g"], mp["goc"]))
        gia_thiet = "Bỏ qua ma sát và sức cản"
    elif mp["loai"] == "nem_xien":
        v0, goc, g = mp["v0"], mp["goc"], mp["g"]
        bay = 2 * v0 * math.sin(math.radians(goc)) / g
        xa = nem_xien(v0, goc, g, bay)[0]
        cao = (v0 * math.sin(math.radians(goc))) ** 2 / (2 * g)
        k = min(w * 0.9 / xa, h * 0.7 / cao)  # cùng một tỉ lệ cho hai trục
        diem = lambda s: (x0 + w * 0.05 + nem_xien(v0, goc, g, s)[0] * k, y0 + h * 0.75 - nem_xien(v0, goc, g, s)[1] * k)
        d.line([(x0, y0 + h * 0.75), (x1, y0 + h * 0.75)], fill=xanh, width=2)
        d.line([diem(bay * i / 60) for i in range(61)], fill=(100, 120, 160), width=2)
        x, y = diem(t % bay)
        d.ellipse([x - 10, y - 10, x + 10, y + 10], fill=vang)
        chu = "v₀ = %g m/s · α = %g° · g = %g m/s² · L = %.1f m · H = %.1f m" % (v0, goc, g, xa, cao)
        gia_thiet = "Bỏ qua sức cản không khí; ném từ mặt đất"
    else:
        A, T, lam = mp["A"], mp["T"], mp["lamda"]
        giua, k = y0 + h * 0.4, h * 0.3 / 5
        diem = [(x0 + i * w / 200, giua - A * k * math.sin(2 * math.pi * (t / T - 3 * i / 200))) for i in range(201)]
        d.line([(x0, giua), (x1, giua)], fill=(100, 120, 160), width=1)
        d.line(diem, fill=vang, width=4)
        chu = "A = %g cm · T = %g s · λ = %g m · v = %.2f m/s" % (A, T, lam, lam / T)
        gia_thiet = "Sóng hình sin truyền sang phải; khung hiện 3 bước sóng, biên độ vẽ phóng đại"
    for i, dong in enumerate([chu, gia_thiet]):
        co = f
        while d.textlength(dong, font=co) > w and co.size > 12:
            co = ImageFont.truetype(font, co.size - 2)
        d.text((x0 + w / 2, y1 - 62 + i * 32), dong, font=co, fill=trang if i == 0 else xanh, anchor="ma")
