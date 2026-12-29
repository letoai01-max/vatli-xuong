"""
render.py – XƯỞNG DỰNG VIDEO BÀI GIẢNG (chạy trên GitHub Actions, gọi từ VideoAgent.gs)

1. Lấy kịch bản đã duyệt từ web app Apps Script (?a=kichban&m=<mã>&t=<VIDEO_SECRET>).
2. Mỗi cảnh: giọng đọc tiếng Việt (edge-tts, miễn phí) → hình:
     tieu_de : màn hình chữ
     so_do   : sơ đồ vẽ bằng code từ THÔNG SỐ trong kịch bản (nam châm, ống dây, chiều dòng điện, điện kế…),
               có thể hoạt hoạ một đối tượng dịch chuyển
     do_thi  : đồ thị từ số liệu
     anh_ai  : ảnh AI cho cảnh phụ (Pollinations, miễn phí; lỗi thì thay bằng màn hình chữ)
3. Ghép các cảnh, chèn phụ đề khớp từng câu → out/<mã>.mp4 và out/<mã>.srt (720p).
4. [20/12/2026 – V4] Ghi thêm (không đổi cách dựng):
     out/timeline.json : dòng thời gian thật – mỗi cảnh vào/ra (giây), độ dài giọng đọc, loại hình yêu cầu và loại hình
                         THỰC TẾ đã dùng (ảnh AI lỗi → màn hình chữ), nguồn gốc ảnh AI (mô tả + seed).
     out/manifest.json : phiên bản công cụ (ffmpeg, edge-tts, matplotlib), checksum SHA-256 từng tệp, sổ quyền tài sản.
   Chuẩn hoá độ lớn âm thanh (loudnorm) CHỈ khi kịch bản có hoSo.amLuongLUFS (Agent video V4 gửi kèm); không có thì
   giữ nguyên âm thanh như bản cũ. Kiểm định kĩ thuật do kiem_dinh_video.py làm ở bước sau của workflow.
5. [29/12/2026 – V4.1] Thêm (cảnh cũ dựng y như trước):
     "mo_phong": vật chuyển động theo PHƯƠNG TRÌNH x(t), y(t) (có vết quỹ đạo, mũi tên vectơ theo t, đồng hồ t). Biểu thức tính bằng
                 el_bieu_thuc.py của xưởng (chỉ ĐỌC, không eval) – cùng ngữ pháp Agent video kiểm trước ở Apps Script.
     "do_thi"  : đường cho bằng "bieuThuc" (lấy mẫu mịn) và "veDan": true = đường hiện dần theo lời đọc.
     đối tượng "truc": hệ trục toạ độ. Mô phỏng hỏng (biểu thức lỗi, thiếu el_bieu_thuc) → hình tĩnh, ghi vào timeline để QA biết.
   Không dùng khoá AI nào, không chạm quỹ neuron/lượt chung của xưởng.
6. [29/12/2026 – V4.2] Thêm (kịch bản không có các trường mới thì dựng y như 4.1):
     Tài sản của thầy tải từ web app (?a=taisan, từng phần 4 MB): cảnh "anh_thay" (ảnh thật, nền mờ, phóng chậm),
     "video_thay" (clip thật, lời đọc thay tiếng gốc); intro/outro ghép đầu-cuối (phụ đề và timeline dời theo), logo góc phải,
     nhạc nền tự hạ khi có lời đọc (sidechain) – theo hoSo.introTep/outroTep/logoTep/nhacNenTep/nhacNenDb.
     hoSo.goiDangTai: anh_bia.png (bìa phối cảnh 3D), mo_ta.txt (tiêu đề, mốc chương YouTube, ghi công), <mã>.vtt.
     hoSo.banDoc: <mã>_doc.mp4 khổ dọc 9:16 (nền mờ + khung 16:9 giữa + tiêu đề).
     Màn hình chữ kiểu mới (nền lưới khoa học, quả cầu nguyên tử 3D) – hoSo.giaoDien = "co_dien" để giữ kiểu cũ.
     Cảnh mo_phong có nhãn "MÔ PHỎNG". Phần phụ lỗi → bỏ qua, ghi NHAT_KY_CANH / cảnh báo, video chính vẫn ra.
7. [29/12/2026 – V4.3] hoSo.thanhTienTrinh: thanh tiến trình mảnh ở mép dưới (vạch chia cảnh); hoSo.tocDoDoc: tốc độ giọng (%);
     hoSo.cauHoiCuoi + kb.cauHoi: cảnh "Câu hỏi củng cố" cuối video (đọc câu hỏi, KHÔNG hiện đáp án).
8. [29/12/2026 – V4.4] hoSo.chuyenCanh: chuyển cảnh mềm (mờ dần 0,2 giây đầu/cuối mỗi cảnh, không đổi độ dài).
     Lấy kịch bản thử lại 3 lần khi mạng chập chờn; gửi kèm phiên bản render (pb) để Apps Script chẩn đoán xưởng cũ.
"""
import asyncio, hashlib, json, math, os, platform, re, shutil, subprocess, sys, textwrap, urllib.parse
from datetime import datetime, timedelta, timezone

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import patches
import numpy as np
import requests
from PIL import Image, ImageDraw, ImageFont
import edge_tts

W, H, FPS = 1280, 720, 25
GIONG = {"Nữ": "vi-VN-HoaiMyNeural", "Nam": "vi-VN-NamMinhNeural"}
def _tim_font(ds):
    for f in ds:
        if os.path.exists(f):
            return f
    return ds[-1]


FONT_DAM = _tim_font(["/usr/share/fonts/truetype/noto/NotoSans-Bold.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"])
FONT_THUONG = _tim_font(["/usr/share/fonts/truetype/noto/NotoSans-Regular.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"])
MAU = {"do": "#d32f2f", "xanh": "#1565c0", "den": "#212121", "cam": "#ef6c00", "luc": "#2e7d32", "tim": "#6a1b9a"}
plt.rcParams.update({"font.family": ["Noto Sans", "DejaVu Sans"], "mathtext.fontset": "dejavusans"})
TAM = "tam"
NGHI_GIAY = 0.5  # khoảng lặng cuối mỗi cảnh
PHIEN_BAN = "render-4.4.0"   # [20/12/2026] 4.0 · [29/12/2026] 4.1: mo_phong, đồ thị theo biểu thức + vẽ dần · 4.2: tài sản của thầy, gói đăng tải, 9:16
TZ = timezone(timedelta(hours=7))
NHAT_KY_CANH = {}            # [20/12/2026] số cảnh -> {loai_thuc_te, ghi_chu, nguon_anh} cho timeline.json
TAI_SAN = {}                 # [29/12/2026] (nhom, ten) -> đường dẫn tệp đã tải
GIAO_DIEN = {"kieu": "hien_dai"}
DOC = {"toc_do": "+0%"}           # [29/12/2026] 4.3 tốc độ giọng đọc   # [29/12/2026] "co_dien" = màn hình chữ như 4.1


def chay(lenh):
    r = subprocess.run(lenh, capture_output=True, text=True)
    if r.returncode != 0:
        raise RuntimeError("Lệnh lỗi: " + " ".join(lenh[:6]) + " …\n" + r.stderr[-2000:])
    return r.stdout


def thoi_luong(tep):
    return float(chay(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", tep]).strip())


# ------------------------------------------------------------------ giọng đọc
async def _tts(chu, giong, ra):
    await edge_tts.Communicate(chu, giong, rate=DOC["toc_do"]).save(ra)


def doc(chu, giong, ra):
    for lan in range(3):
        try:
            asyncio.run(_tts(chu, giong, ra))
            if os.path.getsize(ra) > 1000:
                return
        except Exception as e:  # mạng chập chờn: thử lại
            loi = e
    raise RuntimeError("Không tạo được giọng đọc: %s" % loi)


# ------------------------------------------------------------------ phụ đề
def tach_cau(chu, toi_da=58):
    cau = [c.strip() for c in re.split(r"(?<=[.!?…;:])\s+", chu.strip()) if c.strip()]
    ra = []
    for c in cau:
        if len(c) <= toi_da:
            ra.append(c)
        else:
            ra.extend(textwrap.wrap(c, toi_da, break_long_words=False))
    return ra or [chu]


def gio_srt(t):
    ms = int(round(t * 1000))
    return "%02d:%02d:%02d,%03d" % (ms // 3600000, ms // 60000 % 60, ms // 1000 % 60, ms % 1000)


# ------------------------------------------------------------------ màn hình chữ
def nen_toi():
    anh = Image.new("RGB", (W, H))
    px = anh.load()
    for y in range(H):
        for x in range(0, W, 4):
            t = (x / W + y / H) / 2
            c = (int(13 + 20 * t), int(27 + 40 * t), int(62 + 70 * t))
            for k in range(4):
                if x + k < W:
                    px[x + k, y] = c
    return anh


def man_hinh_chu(tieu_de, phu_de, ra):
    if GIAO_DIEN.get("kieu") != "co_dien":          # [29/12/2026] kiểu mới; lỗi vẽ → kiểu cũ
        try:
            return man_hinh_chu_3d(tieu_de, phu_de, ra)
        except (OSError, ValueError, MemoryError) as e:
            print("⚠️ Màn hình chữ kiểu mới lỗi (%s) – dùng kiểu cũ." % e, flush=True)
    anh = nen_toi()
    v = ImageDraw.Draw(anh)
    f1, f2 = ImageFont.truetype(FONT_DAM, 54), ImageFont.truetype(FONT_THUONG, 30)
    dong1 = textwrap.wrap(tieu_de or "", 30) or [""]
    dong2 = textwrap.wrap(phu_de or "", 60)
    tong = len(dong1) * 70 + len(dong2) * 44 + 30
    y = (H - tong) / 2
    for d in dong1:
        w = v.textlength(d, font=f1)
        v.text(((W - w) / 2, y), d, font=f1, fill=(255, 255, 255))
        y += 70
    y += 30
    for d in dong2:
        w = v.textlength(d, font=f2)
        v.text(((W - w) / 2, y), d, font=f2, fill=(180, 210, 255))
        y += 44
    anh.save(ra)


# ------------------------------------------------------------------ sơ đồ vẽ bằng code
def _mau(t, mac_dinh="den"):
    return MAU.get(t or mac_dinh, t if isinstance(t, str) and t.startswith("#") else MAU[mac_dinh])


def ve_doi_tuong(ax, o, dx=0.0, dy=0.0):
    k = o.get("kieu")
    if k == "truc":                                    # [29/12/2026] hệ trục toạ độ: gốc, độ dài hai trục, nhãn
        gx, gy = [float(v) for v in (o.get("goc") or [1, 1])[:2]]
        lx, ly = [float(v) for v in (o.get("dai") or [14, 7])[:2]]
        for (x2, y2) in ((gx + lx, gy), (gx, gy + ly)):
            ax.annotate("", xy=(x2, y2), xytext=(gx, gy), arrowprops=dict(arrowstyle="-|>", color="#37474f", lw=1.8, mutation_scale=16))
        ax.text(gx + lx, gy - 0.45, o.get("nhanX", "x"), ha="right", va="top", fontsize=15, color="#37474f")
        ax.text(gx - 0.25, gy + ly, o.get("nhanY", "y"), ha="right", va="top", fontsize=15, color="#37474f")
        ax.text(gx - 0.2, gy - 0.2, "O", ha="right", va="top", fontsize=14, color="#37474f")
        return
    x, y = float(o.get("x", 8)) + dx, float(o.get("y", 4.5)) + dy
    if k == "nam_cham":
        dai, rong = float(o.get("dai", 2.4)), float(o.get("rong", 0.8))
        huong = o.get("huongN", "phai")
        doc_ = huong in ("len", "xuong")
        a, b = (rong, dai) if doc_ else (dai, rong)
        x0, y0 = x - a / 2, y - b / 2
        if doc_:
            n_tren = huong == "len"
            ax.add_patch(patches.Rectangle((x0, y), a, b / 2, color=MAU["do"] if n_tren else MAU["xanh"]))
            ax.add_patch(patches.Rectangle((x0, y0), a, b / 2, color=MAU["xanh"] if n_tren else MAU["do"]))
            ax.text(x, y + b / 4, "N" if n_tren else "S", ha="center", va="center", color="white", fontsize=20, weight="bold")
            ax.text(x, y - b / 4, "S" if n_tren else "N", ha="center", va="center", color="white", fontsize=20, weight="bold")
        else:
            n_phai = huong == "phai"
            ax.add_patch(patches.Rectangle((x, y0), a / 2, b, color=MAU["do"] if n_phai else MAU["xanh"]))
            ax.add_patch(patches.Rectangle((x0, y0), a / 2, b, color=MAU["xanh"] if n_phai else MAU["do"]))
            ax.text(x + a / 4, y, "N" if n_phai else "S", ha="center", va="center", color="white", fontsize=20, weight="bold")
            ax.text(x - a / 4, y, "S" if n_phai else "N", ha="center", va="center", color="white", fontsize=20, weight="bold")
    elif k == "ong_day":
        dai, cao, n = float(o.get("dai", 4)), float(o.get("cao", 2)), int(o.get("soVong", 8))
        w = dai / max(n, 1)
        for i in range(n):
            xi = x - dai / 2 + w * (i + 0.5)
            ax.add_patch(patches.Arc((xi, y), w * 0.9, cao, theta1=90, theta2=270, color="#8d6e63", lw=2, ls="--"))   # mặt sau
            ax.add_patch(patches.Arc((xi, y), w * 0.9, cao, theta1=-90, theta2=90, color="#bf360c", lw=3))            # mặt trước
        chieu = o.get("chieuDong", "khong")
        if chieu in ("len", "xuong"):
            for i in range(0, n, max(1, n // 3)):
                xi = x - dai / 2 + w * (i + 0.5) + w * 0.45
                y1, y2 = (y - 0.25, y + 0.25) if chieu == "len" else (y + 0.25, y - 0.25)
                ax.annotate("", xy=(xi, y2), xytext=(xi, y1), arrowprops=dict(arrowstyle="-|>", color=MAU["cam"], lw=2.5, mutation_scale=20))
            ax.text(x, y + cao / 2 + 0.35, "dòng điện cảm ứng", ha="center", color=MAU["cam"], fontsize=13)
        trai, phai = (x - dai / 2, y - cao / 2), (x + dai / 2, y - cao / 2)
        dk = o.get("dienKe")
        if isinstance(dk, dict):
            gx, gy = x, y - cao / 2 - 1.6
            ax.plot([trai[0], trai[0], gx - 0.6], [trai[1], gy, gy], color="black", lw=2)
            ax.plot([phai[0], phai[0], gx + 0.6], [phai[1], gy, gy], color="black", lw=2)
            ve_doi_tuong(ax, {"kieu": "dien_ke", "x": gx, "y": gy, "kim": dk.get("kim", 0)})
    elif k == "dien_ke":
        r = float(o.get("r", 0.6))
        ax.add_patch(patches.Circle((x, y), r, fc="white", ec="black", lw=2, zorder=3))
        ax.add_patch(patches.Arc((x, y), r * 1.5, r * 1.5, theta1=40, theta2=140, color="#757575", lw=1, zorder=4))
        goc = math.radians(90 - 40 * float(o.get("kim", 0)))
        ax.plot([x, x + r * 0.8 * math.cos(goc)], [y - r * 0.1, y - r * 0.1 + r * 0.8 * math.sin(goc)], color=MAU["do"], lw=2.5, zorder=5)
        ax.text(x, y - r * 0.45, "G", ha="center", va="center", fontsize=14, weight="bold", zorder=5)
    elif k == "mui_ten":
        (x1, y1), (x2, y2) = o.get("tu", [x, y]), o.get("den", [x + 1, y])
        x1, y1, x2, y2 = x1 + dx, y1 + dy, x2 + dx, y2 + dy
        m = _mau(o.get("mau"), "do")
        ax.annotate("", xy=(x2, y2), xytext=(x1, y1), arrowprops=dict(arrowstyle="-|>", color=m, lw=float(o.get("day", 3)), mutation_scale=25))
        if o.get("nhan"):
            ax.text((x1 + x2) / 2, (y1 + y2) / 2 + 0.35, o["nhan"], ha="center", color=m, fontsize=16, weight="bold")
    elif k in ("duong_suc", "day_dan"):
        d = np.array(o.get("diem", []), dtype=float)
        if len(d) >= 2:
            d = d + [dx, dy]
            m = _mau(o.get("mau"), "xanh" if k == "duong_suc" else "den")
            ax.plot(d[:, 0], d[:, 1], color=m, lw=1.8 if k == "duong_suc" else 2.2)
            if k == "duong_suc":
                i = len(d) // 2
                ax.annotate("", xy=d[i], xytext=d[i - 1], arrowprops=dict(arrowstyle="-|>", color=m, lw=1.5, mutation_scale=18))
    elif k == "nguon":
        ax.plot([x - 0.15, x - 0.15], [y - 0.6, y + 0.6], color="black", lw=3)
        ax.plot([x + 0.15, x + 0.15], [y - 0.3, y + 0.3], color="black", lw=5)
        ax.text(x, y + 0.9, o.get("nhan", ""), ha="center", fontsize=15)
    elif k == "dien_tro":
        (x1, y1), (x2, y2) = o.get("tu", [x - 1, y]), o.get("den", [x + 1, y])
        cx, cy, goc = (x1 + x2) / 2 + dx, (y1 + y2) / 2 + dy, math.degrees(math.atan2(y2 - y1, x2 - x1))
        dai = math.hypot(x2 - x1, y2 - y1)
        ax.add_patch(patches.Rectangle((cx - dai * 0.3, cy - 0.2), dai * 0.6, 0.4, angle=goc, rotation_point="center", fc="white", ec="black", lw=2))
        ax.plot([x1 + dx, x2 + dx], [y1 + dy, y2 + dy], color="black", lw=2, zorder=0)
        ax.text(cx, cy + 0.5, o.get("nhan", ""), ha="center", fontsize=15)
    elif k == "bong_den":
        ax.add_patch(patches.Circle((x, y), 0.45, fc="#fff59d", ec="black", lw=2))
        ax.plot([x - 0.3, x + 0.3], [y - 0.3, y + 0.3], color="black", lw=1.5)
        ax.plot([x - 0.3, x + 0.3], [y + 0.3, y - 0.3], color="black", lw=1.5)
    elif k == "vat":
        s, m = float(o.get("kichThuoc", 1)), _mau(o.get("mau"), "cam")
        if o.get("hinh") == "tron":
            ax.add_patch(patches.Circle((x, y), s / 2, fc=m, ec="black", lw=1.5))
        else:
            ax.add_patch(patches.Rectangle((x - s / 2, y - s / 2), s, s, fc=m, ec="black", lw=1.5))
        ax.text(x, y, o.get("nhan", ""), ha="center", va="center", fontsize=15, color="white", weight="bold")
    elif k == "mat_phang":
        (x1, y1), (x2, y2) = o.get("tu", [1, 1]), o.get("den", [15, 1])
        ax.plot([x1, x2], [y1, y2], color="black", lw=2)
        for t in np.linspace(0, 1, 25):
            px, py = x1 + (x2 - x1) * t, y1 + (y2 - y1) * t
            ax.plot([px, px - 0.25], [py, py - 0.25], color="#616161", lw=1)
    elif k == "chu":
        ax.text(x, y, o.get("noiDung", ""), ha="center", va="center", fontsize=int(o.get("co", 18)), color=_mau(o.get("mau"), "den"))


def ve_so_do(h, ra, t=0.0):
    fig = plt.figure(figsize=(W / 100, H / 100), dpi=100)
    # chừa dải trên cho tiêu đề + công thức, dải dưới 20% cho phụ đề – hình không bao giờ bị phụ đề che
    ax = fig.add_axes([0.02, 0.2, 0.96, 0.6])
    x0, x1, y0, y1 = (h.get("khung") or [0, 16, 0, 9])[:4]
    ax.set_xlim(x0, x1); ax.set_ylim(y0, y1); ax.set_aspect("equal"); ax.axis("off")
    fig.patch.set_facecolor("white")
    hh = h.get("hoatHoa") or {}
    chi_so = int(hh.get("chiSo", -1)) if hh else -1
    for i, o in enumerate(h.get("doiTuong", [])):
        dx = float(hh.get("dx", 0)) * t if i == chi_so else 0.0
        dy = float(hh.get("dy", 0)) * t if i == chi_so else 0.0
        try:
            ve_doi_tuong(ax, o, dx, dy)
        except Exception as e:
            print("Bỏ qua đối tượng lỗi:", o, e)
    if h.get("tieuDe"):
        fig.text(0.5, 0.955, h["tieuDe"], ha="center", va="top", fontsize=24, weight="bold", color="#1a237e")
    if h.get("congThuc"):
        try:
            fig.text(0.5, 0.85, h["congThuc"], ha="center", va="center", fontsize=24,
                     bbox=dict(boxstyle="round,pad=0.35", fc="#fff8e1", ec="#ef6c00"))
        except Exception:
            pass
    fig.savefig(ra, dpi=100)
    plt.close(fig)


def diem_duong(d, so_diem=240):
    """[29/12/2026] Điểm của một đường đồ thị: từ "bieuThuc" (lấy mẫu mịn bằng el_bieu_thuc) nếu có, không thì "diem". Lỗi → "diem"."""
    if d.get("bieuThuc"):
        try:
            import el_bieu_thuc as BT
            cay, bien = BT.phan_tich(str(d["bieuThuc"])), str(d.get("bien") or "x")
            tu = float(d.get("tu") or 0)
            den = float(d["den"]) if str(d.get("den", "")).strip() != "" else tu + 1
            xs = np.linspace(tu, den, so_diem)
            ys = [BT.tinh(cay, {bien: float(x)}) for x in xs]
            return np.array([[x, y] for x, y in zip(xs, ys) if isinstance(y, float) and math.isfinite(y)]), True
        except (ImportError, ValueError, TypeError) as e:
            print("⚠️ Đồ thị theo biểu thức lỗi, dùng điểm có sẵn: %s" % e, flush=True)
    return np.array(d.get("diem", []), dtype=float), False


def _khung_do_thi(h):
    """Hình + trục của đồ thị (dùng chung cho ảnh tĩnh và đồ thị vẽ dần). Trả (fig, ax, [(điểm, nét có chấm)])."""
    fig, ax = plt.subplots(figsize=(W / 100, H / 100), dpi=100)
    ds = [diem_duong(d) for d in (h.get("duong") or [])[:4]]
    return fig, ax, ds


def ve_do_thi(h, ra):
    fig, ax, ds = _khung_do_thi(h)
    mau = ["#000000", "#1565c0", "#d32f2f", "#2e7d32"]
    for i, d in enumerate((h.get("duong") or [])[:4]):
        p, la_bt = ds[i]
        if len(p) >= 2:
            ax.plot(p[:, 0], p[:, 1], "-" if la_bt else "-o", color=mau[i], lw=2.5, ms=6, label=d.get("ten", ""))
    ax.set_xlabel(h.get("x", ""), fontsize=18); ax.set_ylabel(h.get("y", ""), fontsize=18)
    ax.set_title(h.get("tieuDe", ""), fontsize=22, weight="bold")
    ax.grid(alpha=0.35); ax.tick_params(labelsize=14)
    ax.spines[["top", "right"]].set_visible(False)
    if len(h.get("duong") or []) > 1:
        ax.legend(fontsize=15)
    fig.tight_layout(rect=[0.03, 0.2, 0.97, 0.98]); fig.savefig(ra, dpi=100); plt.close(fig)


# ------------------------------------------------------------------ [29/12/2026] cảnh động vẽ từng khung (matplotlib → ffmpeg qua ống)
def _ong_ffmpeg(ra):
    """Mở ffmpeg nhận khung RGBA 1280×720 qua stdin → MP4 không tiếng."""
    return subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgba", "-s", "%dx%d" % (W, H), "-r", str(FPS),
                             "-i", "-", "-c:v", "libx264", "-preset", "veryfast", "-crf", "26", "-pix_fmt", "yuv420p", ra], stdin=subprocess.PIPE)


def _ghi_khung(fig, p):
    fig.canvas.draw()
    p.stdin.write(bytes(fig.canvas.buffer_rgba()))


def _dong_ong(p):
    p.stdin.close()
    if p.wait(timeout=300) != 0:
        raise RuntimeError("ffmpeg mã hoá cảnh động lỗi")


def chuan_mo_phong(h):
    """Phân tích mọi biểu thức của cảnh mo_phong. Ném ValueError (biểu thức hỏng) / ImportError (thiếu el_bieu_thuc)."""
    import el_bieu_thuc as BT
    vat = []
    for v in (h.get("vat") or [])[:3]:
        try:
            v2 = dict(v, _x=BT.phan_tich(str(v.get("x", "0"))), _y=BT.phan_tich(str(v.get("y", "0"))),
                      _vt=[dict(a, _dx=BT.phan_tich(str(a.get("dx", "0"))), _dy=BT.phan_tich(str(a.get("dy", "0"))))
                           for a in (v.get("vecto") or [])[:3]])
        except ValueError as e:
            raise ValueError("biểu thức của %s lỗi: %s" % (v.get("ten", "vật"), e))
        for cay in [v2["_x"], v2["_y"]] + [c for a in v2["_vt"] for c in (a["_dx"], a["_dy"])]:
            la = BT.ds_bien(cay) - {"t"}
            if la:
                raise ValueError("biến chưa định nghĩa %s (chỉ dùng t)" % ", ".join(sorted(la)))
        vat.append(v2)
    if not vat:
        raise ValueError("không có vật chuyển động")
    return vat


def dung_mo_phong(h, D, ra):
    """Cảnh mo_phong dài D giây → MP4 không tiếng tại ra. t tính bằng giây từ đầu cảnh; sau t_den vật đứng yên."""
    import el_bieu_thuc as BT
    vat = chuan_mo_phong(h)

    def tinh(cay, t):
        try:
            v = BT.tinh(cay, {"t": float(t)})
        except (ValueError, ZeroDivisionError, OverflowError):
            return float("nan")
        return float(v) if isinstance(v, (int, float)) else float("nan")

    fig = plt.figure(figsize=(W / 100, H / 100), dpi=100)
    ax = fig.add_axes([0.02, 0.2, 0.96, 0.6])                  # cùng bố cục ve_so_do: chừa chỗ tiêu đề và phụ đề
    x0, x1, y0, y1 = [float(v) for v in (h.get("khung") or [0, 16, 0, 9])[:4]]
    ax.set_xlim(x0, x1); ax.set_ylim(y0, y1); ax.set_aspect("equal"); ax.axis("off")
    fig.patch.set_facecolor("white")
    for o in h.get("nen") or []:
        try:
            ve_doi_tuong(ax, o)
        except (ValueError, TypeError, KeyError) as e:
            print("Bỏ qua nền lỗi:", o, e)
    if h.get("tieuDe"):
        fig.text(0.5, 0.955, h["tieuDe"], ha="center", va="top", fontsize=24, weight="bold", color="#1a237e")
    if h.get("congThuc"):
        try:
            fig.text(0.5, 0.85, h["congThuc"], ha="center", va="center", fontsize=24, bbox=dict(boxstyle="round,pad=0.35", fc="#fff8e1", ec="#ef6c00"))
        except (ValueError, RuntimeError):
            pass
    fig.text(0.012, 0.985, " MÔ PHỎNG ", ha="left", va="top", fontsize=11, weight="bold", color="white",   # [29/12/2026] 4.2
             bbox=dict(boxstyle="round,pad=0.3", fc="#0f766e", ec="none"))
    if h.get("tiLe"):
        ax.text(x0 + 0.2, y1 - 0.2, str(h["tiLe"])[:40], fontsize=12, color="#607d8b", va="top")   # góc trên trái: không đè mặt đất
    n = int(math.ceil(D * FPS))
    vet = [([], []) for _ in vat]
    p = _ong_ffmpeg(ra)
    dong = []
    try:
        for k in range(n):
            t = k / FPS
            for a in dong:
                a.remove()
            dong = []
            for i, v in enumerate(vat):
                t_tu = float(v.get("t_tu") or 0)
                t_den = float(v["t_den"]) if str(v.get("t_den", "")).strip() != "" else D
                da_dung = t > t_den + 1e-9
                tv = min(max(t, t_tu), t_den)
                x, y = tinh(v["_x"], tv), tinh(v["_y"], tv)
                if not (math.isfinite(x) and math.isfinite(y)):
                    continue
                mau = _mau(v.get("mau"), "cam")
                if v.get("vet", True) and t_tu <= t <= t_den:
                    vet[i][0].append(x); vet[i][1].append(y)
                if len(vet[i][0]) > 1:
                    dong += ax.plot(vet[i][0], vet[i][1], color=mau, lw=1.8, ls="--", alpha=.7, zorder=3)
                r = float(v.get("kichThuoc", 0.5)) / 2
                hinh = patches.Circle((x, y), r, fc=mau, ec="#1f2937", lw=1.3, zorder=5) if v.get("hinh", "tron") != "vuong" else \
                    patches.Rectangle((x - r, y - r), 2 * r, 2 * r, fc=mau, ec="#1f2937", lw=1.3, zorder=5)
                ax.add_patch(hinh); dong.append(hinh)
                if v.get("nhan"):
                    dong.append(ax.text(x, y + r + 0.35, str(v["nhan"])[:20], ha="center", fontsize=15, zorder=6))
                for a in ([] if da_dung or t < t_tu else v["_vt"]):
                    vx, vy = tinh(a["_dx"], tv), tinh(a["_dy"], tv)
                    s_ = float(a.get("tiLe", 1))
                    if not (math.isfinite(vx) and math.isfinite(vy)) or math.hypot(vx, vy) * s_ < 0.05:
                        continue
                    ma = _mau(a.get("mau"), "do")
                    dong.append(ax.annotate("", xy=(x + vx * s_, y + vy * s_), xytext=(x, y), zorder=6,
                                            arrowprops=dict(arrowstyle="-|>", color=ma, lw=2.6, mutation_scale=20)))
                    if a.get("nhan"):
                        nh = re.sub(r"[$\\{}]|vec", "", str(a["nhan"]))
                        dong.append(ax.text(x + vx * s_ * 1.12 + 0.15, y + vy * s_ * 1.12 + 0.15, nh, fontsize=16, color=ma, style="italic", zorder=7))
            for c in h.get("chu") or []:
                if float(c.get("t_tu", 0)) <= t <= float(c.get("t_den", D + 1)):
                    dong.append(ax.text(float(c.get("x", 8)), float(c.get("y", 1)), str(c.get("noiDung", ""))[:80], ha="center",
                                        fontsize=float(c.get("co", 16)), color=_mau(c.get("mau"), "den"), zorder=7,
                                        bbox=dict(boxstyle="round,pad=0.3", fc="white", ec="#c7d2fe", alpha=.9)))
            if h.get("dongHo", True):
                dong.append(ax.text(x1 - 0.2, y1 - 0.2, "t = %4.1f s" % t, ha="right", va="top", fontsize=15, color="#37474f", family="monospace"))
            _ghi_khung(fig, p)
        _dong_ong(p)
    finally:
        plt.close(fig)
        if p.poll() is None:
            p.kill()
    return ra


def dung_do_thi_dan(h, D, d_am, ra):
    """Đồ thị "veDan": đường hiện dần trong khoảng lời đọc (d_am giây), có chấm chạy ở đầu đường; giữ nguyên tới hết cảnh."""
    fig, ax, ds = _khung_do_thi(h)
    mau = ["#000000", "#1565c0", "#d32f2f", "#2e7d32"]
    tat_ca = [q for q, _ in ds if len(q) >= 2]
    if not tat_ca:
        plt.close(fig)
        raise ValueError("đồ thị không có đường nào để vẽ")
    xs = np.concatenate([q[:, 0] for q in tat_ca]); ys = np.concatenate([q[:, 1] for q in tat_ca])
    lx, ly = (xs.max() - xs.min()) or 1, (ys.max() - ys.min()) or 1
    ax.set_xlim(xs.min() - 0.03 * lx, xs.max() + 0.03 * lx); ax.set_ylim(ys.min() - 0.08 * ly, ys.max() + 0.08 * ly)
    ax.set_xlabel(h.get("x", ""), fontsize=18); ax.set_ylabel(h.get("y", ""), fontsize=18)
    ax.set_title(h.get("tieuDe", ""), fontsize=22, weight="bold")
    ax.grid(alpha=0.35); ax.tick_params(labelsize=14)
    ax.spines[["top", "right"]].set_visible(False)
    net = []
    for i, d in enumerate((h.get("duong") or [])[:4]):
        if len(ds[i][0]) >= 2:
            net.append((ds[i][0], ax.plot([], [], "-", color=mau[i], lw=2.6, label=d.get("ten", ""))[0], ax.plot([], [], "o", color=mau[i], ms=9)[0]))
    if len(net) > 1:
        ax.legend(fontsize=15)
    fig.tight_layout(rect=[0.03, 0.2, 0.97, 0.98])
    p = _ong_ffmpeg(ra)
    try:
        for k in range(int(math.ceil(D * FPS))):
            f = min(1.0, (k / FPS) / max(0.5, d_am * 0.85))      # vẽ xong trước khi lời đọc kết thúc một chút
            for q, net_, cham in net:
                m = max(2, int(round(f * len(q))))
                net_.set_data(q[:m, 0], q[:m, 1])
                cham.set_data([q[m - 1, 0]], [q[m - 1, 1]])
            _ghi_khung(fig, p)
        _dong_ong(p)
    finally:
        plt.close(fig)
        if p.poll() is None:
            p.kill()
    return ra


def anh_ai(mo_ta, ra, hat):
    url = "https://image.pollinations.ai/prompt/" + urllib.parse.quote(mo_ta + ", educational illustration, clean, no text") + \
          "?width=%d&height=%d&nologo=true&seed=%d" % (W, H, hat)
    for lan in range(2):
        try:
            r = requests.get(url, timeout=150)
            if r.ok and r.headers.get("content-type", "").startswith("image"):
                with open(ra + ".tmp", "wb") as f:
                    f.write(r.content)
                Image.open(ra + ".tmp").convert("RGB").resize((W, H)).save(ra)
                return True
        except Exception as e:
            print("Ảnh AI lỗi:", e)
    return False


# ------------------------------------------------------------------ dựng từng cảnh
MA_HOA = ["-c:v", "libx264", "-preset", "veryfast", "-crf", "26", "-pix_fmt", "yuv420p", "-r", str(FPS),
          "-c:a", "aac", "-b:a", "128k", "-ar", "44100", "-ac", "2"]


def dung_canh(c, i, giong):
    thu = os.path.join(TAM, "c%02d" % i)
    os.makedirs(thu, exist_ok=True)
    am = os.path.join(thu, "giong.mp3")
    doc(c["loiThoai"], giong, am)
    d_am = thoi_luong(am)
    D = d_am + NGHI_GIAY
    h = c.get("hinh") or {}
    loai = h.get("loai", "tieu_de")
    clip = os.path.join(thu, "canh.mp4")
    am_vao = ["-i", am, "-filter_complex", "[1:a]apad=pad_dur=%.2f[a]" % NGHI_GIAY]
    if loai == "so_do" and h.get("hoatHoa"):
        n = int(math.ceil(D * FPS))
        for f in range(n):
            ve_so_do(h, os.path.join(thu, "f%05d.png" % f), t=min(1.0, f / max(1, int(d_am * FPS))))
        chay(["ffmpeg", "-y", "-framerate", str(FPS), "-i", os.path.join(thu, "f%05d.png")] + am_vao +
             ["-map", "0:v", "-map", "[a]", "-t", "%.2f" % D] + MA_HOA + [clip])
        return clip, d_am, D
    # [29/12/2026] cảnh động mới: mô phỏng theo phương trình, đồ thị vẽ dần. Hỏng → lùi về hình tĩnh, ghi vào timeline.
    if loai == "mo_phong" or (loai == "do_thi" and h.get("veDan")):
        dong_ = os.path.join(thu, "dong.mp4")
        try:
            if loai == "mo_phong":
                dung_mo_phong(h, D, dong_)
            else:
                dung_do_thi_dan(h, D, d_am, dong_)
            chay(["ffmpeg", "-y", "-i", dong_] + am_vao + ["-map", "0:v", "-map", "[a]", "-t", "%.2f" % D] + MA_HOA + [clip])
            NHAT_KY_CANH[i] = {"loai_thuc_te": loai}
            return clip, d_am, D
        except (ImportError, ValueError, RuntimeError, OSError, subprocess.SubprocessError) as e:
            print("⚠️ Cảnh %d (%s) không dựng động được: %s – dùng hình tĩnh." % (i, loai, e), flush=True)
            if loai == "mo_phong":
                NHAT_KY_CANH[i] = {"loai_thuc_te": "so_do", "ghi_chu": "Mô phỏng không dựng được (%s), đã thay bằng hình tĩnh." % str(e)[:120]}
                h = {"loai": "so_do", "tieuDe": h.get("tieuDe", ""), "khung": h.get("khung"), "doiTuong": h.get("nen") or [], "congThuc": h.get("congThuc")}
                loai = "so_do"
            else:
                NHAT_KY_CANH[i] = {"loai_thuc_te": "do_thi", "ghi_chu": "Đồ thị không vẽ dần được (%s), đã dùng ảnh tĩnh." % str(e)[:120]}
    if loai in ("anh_thay", "video_thay"):          # [29/12/2026] 4.2 ảnh/clip thật của thầy
        try:
            return dung_canh_tai_san(h, loai, thu, am, d_am, D, clip, i)
        except (ValueError, RuntimeError, OSError, subprocess.SubprocessError) as e:
            print("⚠️ Cảnh %d (%s) không dùng được tệp của thầy: %s – dùng màn hình chữ." % (i, loai, e), flush=True)
            NHAT_KY_CANH[i] = {"loai_thuc_te": "tieu_de", "ghi_chu": "Tệp %s của thầy không dùng được (%s), đã thay bằng màn hình chữ." % (h.get("tep", ""), str(e)[:100])}
            loai = "tieu_de"
    anh = os.path.join(thu, "hinh.png")
    if loai == "so_do":
        ve_so_do(h, anh)
    elif loai == "do_thi":
        ve_do_thi(h, anh)
    elif loai == "cau_hoi":                        # [29/12/2026] 4.3
        man_hinh_cau_hoi(h.get("ds") or [], anh)
        NHAT_KY_CANH[i] = {"loai_thuc_te": "cau_hoi"}
    elif loai == "anh_ai" and anh_ai(h.get("moTa", "physics classroom"), anh, 1000 + i):
        NHAT_KY_CANH[i] = {"loai_thuc_te": "anh_ai", "nguon_anh": {"nha_cung_cap": "pollinations.ai", "mo_ta": h.get("moTa", ""), "seed": 1000 + i}}
        n = int(math.ceil(D * FPS))   # ảnh AI: phóng chậm cho sinh động
        chay(["ffmpeg", "-y", "-i", anh, "-i", am, "-filter_complex",
              "[0:v]scale=2560:-1,zoompan=z='min(zoom+0.0006,1.08)':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d=%d:s=%dx%d:fps=%d[v];"
              "[1:a]apad=pad_dur=%.2f[a]" % (n, W, H, FPS, NGHI_GIAY),
              "-map", "[v]", "-map", "[a]", "-t", "%.2f" % D] + MA_HOA + [clip])
        return clip, d_am, D
    else:
        if loai == "anh_ai":   # [20/12/2026] ghi lại việc thay thế để QA và gói bàn giao biết
            NHAT_KY_CANH[i] = {"loai_thuc_te": "tieu_de", "ghi_chu": "Ảnh AI không tải được, đã thay bằng màn hình chữ."}
        man_hinh_chu(h.get("tieuDe") or c.get("loiThoai", "")[:60], h.get("phuDe", ""), anh)
    chay(["ffmpeg", "-y", "-loop", "1", "-framerate", str(FPS), "-i", anh] + am_vao +
         ["-map", "0:v", "-map", "[a]", "-t", "%.2f" % D] + MA_HOA + [clip])
    return clip, d_am, D


def main():
    ma = sys.argv[1]
    url, bi_mat = os.environ["WEBAPP_URL"].strip(), os.environ["VIDEO_SECRET"].strip()   # [20/12/2026] bỏ dấu cách/xuống dòng dán thừa
    kb = lay_kich_ban(url, bi_mat, ma)
    if not kb or kb.get("loi") or not kb.get("canh"):
        raise SystemExit("Không lấy được kịch bản: %s" % str(kb)[:300])
    giong = GIONG.get(kb.get("giong", "Nữ"), GIONG["Nữ"])
    shutil.rmtree(TAM, ignore_errors=True); os.makedirs(TAM); os.makedirs("out", exist_ok=True)
    hs = kb.get("hoSo") or {}
    if hs.get("giaoDien") == "co_dien":
        GIAO_DIEN["kieu"] = "co_dien"
    tai_tai_san(url, bi_mat, ma, hs.get("taiSan"), can_tai(kb))
    DOC["toc_do"] = toc_do_doc(hs.get("tocDoDoc"))                      # [29/12/2026] 4.3
    them_canh_cau_hoi(kb, hs)   # [29/12/2026] 4.2; không có taiSan → không làm gì

    ds, srt, t0, so = [], [], 0.0, 1
    dong_tg = []   # [20/12/2026] dòng thời gian thật cho timeline.json
    for i, c in enumerate(kb["canh"], 1):
        print("Cảnh %d/%d: %s" % (i, len(kb["canh"]), (c.get("hinh") or {}).get("loai")))
        clip, d_am, D = dung_canh(c, i, giong)
        if _bat(hs.get("chuyenCanh")):              # [29/12/2026] 4.4
            clip = chuyen_canh_mem(clip, D)
        ds.append(clip)
        loai_yc = (c.get("hinh") or {}).get("loai", "tieu_de")
        nk = NHAT_KY_CANH.get(i, {})
        dong_tg.append({"so": c.get("so", i), "vao": round(t0, 3), "ra": round(t0 + D, 3), "giayGiong": round(d_am, 3),
                        "loaiYeuCau": loai_yc, "loaiThucTe": nk.get("loai_thuc_te", loai_yc),
                        "ghiChu": nk.get("ghi_chu", ""), "nguonAnh": nk.get("nguon_anh")})
        cau = tach_cau(c["loiThoai"])
        tong = sum(len(x) for x in cau) or 1
        t = t0
        for x in cau:
            dt = d_am * len(x) / tong
            srt.append((t, t + dt - 0.05, x))      # [29/12/2026] giữ mốc số để dời theo intro, xuất .vtt
            t += dt
        t0 += D

    danh_sach = os.path.join(TAM, "ds.txt")
    with open(danh_sach, "w", encoding="utf-8") as f:
        f.write("".join("file '%s'\n" % os.path.abspath(x) for x in ds))
    noi = os.path.join(TAM, "noi.mp4")
    chay(["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", danh_sach, "-c", "copy", noi])
    tep_srt = os.path.join("out", ma + ".srt")
    with open(tep_srt, "w", encoding="utf-8") as f:
        f.write(viet_srt(srt))
    kieu = "FontName=Noto Sans,FontSize=15,PrimaryColour=&H00FFFFFF,OutlineColour=&H80000000,BorderStyle=3,Outline=2,Shadow=0,MarginV=24"
    am = ["-c:a", "copy"]
    lufs = muc_am_luong(kb)
    if lufs is not None:   # [20/12/2026] chỉ khi Agent video V4 yêu cầu
        am = ["-af", "loudnorm=I=%g:TP=-1.5:LRA=11" % lufs, "-c:a", "aac", "-b:a", "128k", "-ar", "44100"]
    ra_mp4 = os.path.join("out", ma + ".mp4")
    them = chuan_bi_them(hs)                       # [29/12/2026] 4.2: intro/outro/logo/nhạc nền (rỗng = như 4.1)
    tt = (t0, [d["vao"] for d in dong_tg[1:]]) if _bat(hs.get("thanhTienTrinh")) else None   # [29/12/2026] 4.3
    lech, cuoi = 0.0, 0.0
    if them:
        try:
            lech, cuoi = ghep_them(noi, tep_srt, kieu, lufs, them, ra_mp4, tt)
        except (RuntimeError, OSError, ValueError, subprocess.SubprocessError) as e:
            print("⚠️ Không ghép được intro/outro/logo/nhạc (%s) – dựng bản không có phần thêm." % str(e)[:300], flush=True)
            NHAT_KY_CANH["_them"] = {"ghi_chu": "Phần thêm của thầy (intro/outro/logo/nhạc) không ghép được: %s" % str(e)[:160]}
            them, lech, cuoi = {}, 0.0, 0.0
    if not them and tt:
        try:
            chay(["ffmpeg", "-y", "-i", noi, "-filter_complex", "[0:v]subtitles=%s:force_style='%s'[s0];" % (tep_srt, kieu) + loc_tien_trinh("[s0]", tt, "[v]"),
                  "-map", "[v]", "-map", "0:a"] + am +
                 ["-c:v", "libx264", "-preset", "veryfast", "-crf", "26", "-pix_fmt", "yuv420p", "-movflags", "+faststart", ra_mp4])
        except RuntimeError as e:
            print("⚠️ Thanh tiến trình lỗi (%s) – dựng không có thanh." % str(e)[:200], flush=True)
            tt = None
    if not them and not tt:
        chay(["ffmpeg", "-y", "-i", noi, "-vf", "subtitles=%s:force_style='%s'" % (tep_srt, kieu)] + am +
             ["-c:v", "libx264", "-preset", "veryfast", "-crf", "26", "-pix_fmt", "yuv420p", "-movflags", "+faststart", ra_mp4])
    if lech:                                       # phụ đề ngoài (tệp .srt giao cho thầy) dời theo intro
        srt = [(a + lech, b + lech, x) for a, b, x in srt]
        for d in dong_tg:
            d["vao"] = round(d["vao"] + lech, 3); d["ra"] = round(d["ra"] + lech, 3)
        with open(tep_srt, "w", encoding="utf-8") as f:
            f.write(viet_srt(srt))
    tong_giay = lech + t0 + cuoi
    print("Xong: %.1f giây, %d cảnh%s" % (tong_giay, len(ds), " (có intro/outro)" if lech or cuoi else ""))
    try:   # [20/12/2026] phần phụ: lỗi ở đây không làm hỏng video đã dựng
        ghi_timeline_manifest(ma, kb, giong, dong_tg, tong_giay, lufs, lech, cuoi, them)
    except (OSError, ValueError, RuntimeError, subprocess.SubprocessError) as e:
        print("⚠️ Không ghi được timeline/manifest: %s" % e, flush=True)
    for ten_viec, viec, bat in (("gói đăng tải", lambda: goi_dang_tai(ma, kb, srt, dong_tg, tong_giay, lech), hs.get("goiDangTai")),
                                ("bản dọc 9:16", lambda: ban_doc(ma, kb, ra_mp4), hs.get("banDoc"))):
        if _bat(bat):
            try:
                viec()
            except (OSError, ValueError, RuntimeError, subprocess.SubprocessError) as e:
                print("⚠️ Không tạo được %s: %s" % (ten_viec, str(e)[:300]), flush=True)
    if _bat(hs.get("goiDangTai")) or _bat(hs.get("banDoc")):
        try:   # checksum cho tệp mới
            cap_nhat_manifest(ma)
        except (OSError, ValueError) as e:
            print("⚠️ Không cập nhật manifest: %s" % e, flush=True)


# ------------------------------------------------------------------ [20/12/2026] V4: timeline, manifest, quyền
def muc_am_luong(kb):
    """LUFS đích từ kịch bản (hoSo.amLuongLUFS); None nếu không có hoặc sai dạng → giữ âm thanh như cũ."""
    v = str(((kb or {}).get("hoSo") or {}).get("amLuongLUFS", "")).strip().replace(",", ".")
    try:
        x = float(v)
    except ValueError:
        return None
    return x if -31 <= x <= -9 else None


def sha256_tep(duong):
    h = hashlib.sha256()
    with open(duong, "rb") as f:
        for khoi in iter(lambda: f.read(1 << 20), b""):
            h.update(khoi)
    return h.hexdigest()


def _phien_ban(lenh):
    try:
        return (subprocess.run(lenh, capture_output=True, text=True, timeout=20).stdout.splitlines() or [""])[0][:120]
    except (OSError, subprocess.SubprocessError):
        return ""


def _phien_ban_goi(ten):
    from importlib.metadata import PackageNotFoundError, version
    try:
        return version(ten)
    except PackageNotFoundError:   # thiếu gói chỉ làm manifest thiếu một dòng
        print("⚠️ Không đọc được phiên bản %s." % ten, flush=True)
        return ""


def so_quyen_tai_san(kb, giong, nhat_ky):
    """Sổ quyền tài sản (V4 mục 32). Chỉ ghi điều biết chắc; điều khoản chưa xác minh ghi CHUA_RO_CONG_KHAI."""
    ds = [{"loai": "hình vẽ", "nguon": "Sơ đồ, đồ thị, màn hình chữ vẽ bằng code (render.py, matplotlib, Pillow)", "trangThai": "RO",
           "ghiChu": "Tạo bằng code của xưởng, không dùng ảnh của bên khác."},
          {"loai": "phông chữ", "nguon": "Noto Sans (Google Fonts)", "trangThai": "RO", "ghiChu": "Giấy phép SIL Open Font License."},
          {"loai": "giọng đọc", "nguon": "Giọng máy %s qua thư viện edge-tts (dịch vụ đọc của Microsoft Edge)" % giong, "trangThai": "CHUA_RO_CONG_KHAI",
           "ghiChu": "Dùng trong lớp học. Trước khi đăng công khai, thầy tự kiểm điều khoản sử dụng của dịch vụ đọc này."}]
    anh = [v for v in nhat_ky.values() if v.get("loai_thuc_te") == "anh_ai"]
    if anh:
        ds.append({"loai": "ảnh AI", "nguon": "pollinations.ai (%d ảnh, mô tả và seed trong timeline.json)" % len(anh), "trangThai": "CHUA_RO_CONG_KHAI",
                   "ghiChu": "Ảnh do AI tạo. Trước khi đăng công khai, thầy tự kiểm điều khoản của nhà cung cấp."})
    thay = [v for v in nhat_ky.values() if v.get("tai_san_thay")]           # [29/12/2026] 4.2
    for v in thay:
        ds.append({"loai": v["tai_san_thay"].get("loai", "tệp"), "nguon": "Tệp của giáo viên: %s" % v["tai_san_thay"].get("ten", ""), "trangThai": "RO_THAY",
                   "ghiChu": "Giáo viên tải lên và chịu trách nhiệm về quyền sử dụng."})
    return ds


def ghi_timeline_manifest(ma, kb, giong, dong_tg, tong, lufs, lech=0.0, cuoi=0.0, them=None):
    hs = kb.get("hoSo") or {}
    tl = {"phienBan": PHIEN_BAN, "ma": ma, "phienBanKichBan": hs.get("phienBanKichBan") or (kb.get("dongDoi") or {}).get("lan"),
          "tongGiay": round(tong, 2), "khung": {"rong": W, "cao": H, "fps": FPS}, "canh": dong_tg}
    if lech or cuoi:                               # [29/12/2026] 4.2: QA bỏ qua khoảng lặng trong intro/outro
        tl["phanDau"] = round(lech, 3); tl["phanCuoi"] = round(cuoi, 3)
    if them:
        tl["phanThem"] = {k: os.path.basename(v["ten"]) if isinstance(v, dict) else v for k, v in them.items() if k != "_ds"}
    if NHAT_KY_CANH.get("_them"):
        tl["ghiChuThem"] = NHAT_KY_CANH["_them"]["ghi_chu"]
    duong_tl = os.path.join("out", "timeline.json")
    with open(duong_tl, "w", encoding="utf-8") as f:
        json.dump(tl, f, ensure_ascii=False, indent=1)
    tep = {}
    for khoa, ten in (("mp4", ma + ".mp4"), ("srt", ma + ".srt"), ("timeline", "timeline.json")):
        d = os.path.join("out", ten)
        if os.path.exists(d):
            tep[khoa] = {"ten": ten, "sha256": sha256_tep(d), "byte": os.path.getsize(d)}
    mf = {"phienBan": PHIEN_BAN, "ma": ma, "luc": datetime.now(TZ).isoformat(timespec="seconds"),
          "hoSo": hs.get("ma", ""), "phienBanKichBan": tl["phienBanKichBan"], "giong": giong, "amLuongLUFS": lufs,
          "congCu": {"ffmpeg": _phien_ban(["ffmpeg", "-version"]), "python": platform.python_version(),
                     "edge_tts": _phien_ban_goi("edge-tts"), "matplotlib": _phien_ban_goi("matplotlib"), "pillow": _phien_ban_goi("Pillow"),
                     "phong_chu": [os.path.basename(FONT_DAM), os.path.basename(FONT_THUONG)]},
          "lanChay": os.environ.get("GITHUB_RUN_ID", ""), "tep": tep, "taiSan": so_quyen_tai_san(kb, giong, NHAT_KY_CANH) + quyen_phan_them(them)}
    with open(os.path.join("out", "manifest.json"), "w", encoding="utf-8") as f:
        json.dump(mf, f, ensure_ascii=False, indent=1)
    print("Đã ghi timeline.json và manifest.json (%d tệp có checksum)." % len(tep), flush=True)


# ------------------------------------------------------------------ [29/12/2026] V4.2: đồ hoạ kiểu mới (nền khoa học, phối cảnh 3D)
def _bat(v):
    return str(v).strip().lower() in ("1", "true", "co", "có", "yes")


def nen_khoa_hoc(w=W, h=H):
    """Nền xanh đêm chuyển sắc + lưới mờ + quầng sáng (numpy, nhanh)."""
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    t = (x / w * 0.55 + y / h * 0.45)
    c0, c1 = np.array([8, 14, 32], np.float32), np.array([18, 44, 92], np.float32)
    img = c0[None, None, :] * (1 - t[..., None]) + c1[None, None, :] * t[..., None]
    for cx, cy, r, mau, k in ((w * 0.78, h * 0.42, h * 0.75, (20, 184, 166), 0.30), (w * 0.12, h * 1.05, h * 0.7, (99, 102, 241), 0.22)):
        d = np.sqrt((x - cx) ** 2 + (y - cy) ** 2) / r
        a = np.clip(1 - d, 0, 1) ** 2 * k
        img = img * (1 - a[..., None]) + np.array(mau, np.float32)[None, None, :] * a[..., None]
    o = max(24, w // 32)
    luoi = ((x % o) < 1) | ((y % o) < 1)
    img[luoi] = img[luoi] * 0.82 + np.array([90, 140, 200], np.float32) * 0.18
    v = np.clip(1.15 - ((x / w - 0.5) ** 2 + (y / h - 0.5) ** 2) * 1.1, 0.6, 1)        # tối dần ra mép
    return Image.fromarray(np.clip(img * v[..., None], 0, 255).astype(np.uint8))


def qua_cau_3d(r, mau=(20, 184, 166), quy_dao=True):
    """Quả cầu có chiếu sáng (khuếch tán + bóng loáng) và các quỹ đạo elip – minh hoạ nguyên tử 3D, nền trong suốt (RGBA)."""
    S = 2                                                    # vẽ gấp đôi rồi thu nhỏ cho mịn
    R = r * S
    n = int(R * 3.2)
    y, x = np.mgrid[0:n, 0:n].astype(np.float32)
    cx = cy = n / 2
    dx, dy = (x - cx) / R, (y - cy) / R
    d2 = dx * dx + dy * dy
    trong = d2 <= 1
    z = np.sqrt(np.clip(1 - d2, 0, 1))
    L = np.array([-0.45, -0.6, 0.66]); L = L / np.linalg.norm(L)
    kt = np.clip(dx * L[0] + dy * L[1] + z * L[2], 0, 1)
    hx, hy, hz = L[0], L[1], L[2] + 1; hn = math.sqrt(hx * hx + hy * hy + hz * hz)
    bl = np.clip((dx * hx + dy * hy + z * hz) / hn, 0, 1) ** 60
    goc = np.array(mau, np.float32)
    rgb = goc[None, None, :] * (0.22 + 0.85 * kt[..., None]) + 255 * bl[..., None] * 0.9
    vien = np.clip((d2 - 0.75) / 0.25, 0, 1) * trong                       # viền sáng (rim light)
    rgb = rgb + np.array([120, 200, 255], np.float32)[None, None, :] * (vien[..., None] * 0.35)
    a = np.where(trong, 255, 0).astype(np.float32)
    anh = Image.fromarray(np.dstack([np.clip(rgb, 0, 255), a]).astype(np.uint8), "RGBA")
    if quy_dao:
        lop = Image.new("RGBA", (n, n), (0, 0, 0, 0))
        v = ImageDraw.Draw(lop)
        for k, goc_q in enumerate((0, 60, 120)):
            el = Image.new("RGBA", (n, n), (0, 0, 0, 0))
            ImageDraw.Draw(el).ellipse([cx - R * 1.5, cy - R * 0.5, cx + R * 1.5, cy + R * 0.5], outline=(150, 220, 255, 170), width=3 * S)
            el = el.rotate(goc_q, resample=Image.BICUBIC, center=(cx, cy))
            ex = cx + R * 1.5 * math.cos(math.radians(30 + 50 * k)); ey = cy + R * 0.5 * math.sin(math.radians(30 + 50 * k))
            ex, ey = (cx + (ex - cx) * math.cos(math.radians(-goc_q)) - (ey - cy) * math.sin(math.radians(-goc_q)),
                      cy + (ex - cx) * math.sin(math.radians(-goc_q)) + (ey - cy) * math.cos(math.radians(-goc_q)))
            ImageDraw.Draw(el).ellipse([ex - 9 * S, ey - 9 * S, ex + 9 * S, ey + 9 * S], fill=(255, 196, 77, 255))
            lop = Image.alpha_composite(lop, el)
        sang = anh.copy()
        anh = Image.alpha_composite(lop, sang)
        del v
    hao = anh.split()[3].point(lambda q: q * 0.55).filter(__import__("PIL.ImageFilter", fromlist=["x"]).GaussianBlur(14 * S))
    quang = Image.new("RGBA", (n, n), mau + (0,)); quang.putalpha(hao)
    anh = Image.alpha_composite(quang, anh)
    return anh.resize((n // S, n // S), Image.LANCZOS)


def _chu_xuong_dong(v, chu, font, rong):
    dong, cur = [], ""
    for tu in (chu or "").split():
        thu = (cur + " " + tu).strip()
        if v.textlength(thu, font=font) <= rong or not cur:
            cur = thu
        else:
            dong.append(cur); cur = tu
    return dong + ([cur] if cur else [])


def man_hinh_chu_3d(tieu_de, phu_de, ra, nhan="VẬT LÍ · BÀI GIẢNG"):
    anh = nen_khoa_hoc().convert("RGBA")
    cau = qua_cau_3d(int(H * 0.17))
    anh.alpha_composite(cau, (int(W * 0.80 - cau.width / 2), int(H * 0.47 - cau.height / 2)))
    kinh = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    v = ImageDraw.Draw(kinh)
    v.rounded_rectangle([60, int(H * 0.2), int(W * 0.63), int(H * 0.8)], 28, fill=(255, 255, 255, 18), outline=(255, 255, 255, 40), width=2)
    anh = Image.alpha_composite(anh, kinh)
    v = ImageDraw.Draw(anh)
    f0, f1, f2 = ImageFont.truetype(FONT_DAM, 20), ImageFont.truetype(FONT_DAM, 52), ImageFont.truetype(FONT_THUONG, 28)
    rong = int(W * 0.63) - 60 - 90
    d1 = _chu_xuong_dong(v, tieu_de or "", f1, rong)[:4]
    d2 = _chu_xuong_dong(v, phu_de or "", f2, rong)[:3]
    tong = 34 + len(d1) * 66 + (18 + len(d2) * 40 if d2 else 0)
    y = int(H / 2 - tong / 2)
    v.rounded_rectangle([105, y, 105 + v.textlength(nhan, font=f0) + 28, y + 30], 15, fill=(20, 184, 166, 255))
    v.text((119, y + 3), nhan, font=f0, fill=(4, 32, 40))
    y += 46
    for d in d1:
        v.text((105, y), d, font=f1, fill=(255, 255, 255)); y += 66
    if d2:
        v.rectangle([105, y + 4, 185, y + 8], fill=(255, 196, 77)); y += 22
        for d in d2:
            v.text((105, y), d, font=f2, fill=(190, 215, 255)); y += 40
    anh.convert("RGB").save(ra)
    return ra


def chip_tieu_de(chu, ra, w=W, h=H, nguon=""):
    """Lớp PNG trong suốt: thẻ tiêu đề kính mờ góc trên trái + ghi nguồn nhỏ góc dưới phải (đặt chồng lên ảnh/clip của thầy)."""
    lop = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    v = ImageDraw.Draw(lop)
    if chu:
        f = ImageFont.truetype(FONT_DAM, 30)
        chu = chu[:70]
        tw = v.textlength(chu, font=f)
        v.rounded_rectangle([28, 24, 28 + tw + 48, 24 + 56], 18, fill=(8, 20, 45, 190), outline=(20, 184, 166, 255), width=2)
        v.rectangle([28 + 16, 24 + 14, 28 + 21, 24 + 42], fill=(20, 184, 166, 255))
        v.text((28 + 32, 24 + 9), chu, font=f, fill=(255, 255, 255, 255))
    if nguon:
        f2 = ImageFont.truetype(FONT_THUONG, 16)
        tw = v.textlength(nguon, font=f2)
        y0 = 92 if chu else 24                      # dưới thẻ tiêu đề, tránh chỗ logo góc phải
        v.rounded_rectangle([28, y0, 28 + tw + 20, y0 + 26], 10, fill=(0, 0, 0, 130))
        v.text((38, y0 + 3), nguon, font=f2, fill=(230, 240, 255, 230))
    lop.save(ra)
    return ra


# ------------------------------------------------------------------ [29/12/2026] V4.2: tài sản của thầy
GIOI_HAN_TAI_SAN = 25 * 1048576


def can_tai(kb):
    """Tên tệp cần tải: cảnh anh_thay/video_thay (nhóm riêng) và intro/outro/logo/nhạc (nhóm chung)."""
    hs = kb.get("hoSo") or {}
    ds = {("rieng", str((c.get("hinh") or {}).get("tep", ""))) for c in kb.get("canh") or []
          if (c.get("hinh") or {}).get("loai") in ("anh_thay", "video_thay")}
    for k in ("introTep", "outroTep", "logoTep", "nhacNenTep"):
        if str(hs.get(k) or "").strip():
            ds.add(("chung", str(hs[k]).strip()))
    return ds


def tai_tai_san(url, bi_mat, ma, ds, can):
    """Tải từng phần (base64) qua web app. Lỗi một tệp chỉ bỏ tệp đó. Không in URL (có mã bí mật)."""
    import base64
    if not ds or not can:
        return
    thu = os.path.join(TAM, "tai_san"); os.makedirs(thu, exist_ok=True)
    ten_can = {t for _, t in can}
    for k, t in enumerate(ds):
        if not isinstance(t, dict) or not t.get("id") or str(t.get("ten", "")) not in ten_can:
            continue
        ten = str(t.get("ten", ""))
        duoi = os.path.splitext(ten)[1][:6].lower() if re.match(r"^\.[A-Za-z0-9]{1,5}$", os.path.splitext(ten)[1]) else ""
        ra = os.path.join(thu, "ts%02d%s" % (k, duoi))
        try:
            buf, phan, tong = bytearray(), 0, 1
            while phan < tong:
                r = requests.get(url, params={"a": "taisan", "m": ma, "t": bi_mat, "id": t["id"], "phan": phan}, timeout=120)
                j = r.json()
                if j.get("loi"):
                    raise RuntimeError(str(j["loi"])[:120])
                tong = min(int(j.get("tong", 1)), 10)
                buf += base64.b64decode(j.get("b64", ""))
                if len(buf) > GIOI_HAN_TAI_SAN:
                    raise RuntimeError("tệp quá 25 MB")
                phan += 1
            with open(ra, "wb") as f:
                f.write(buf)
            TAI_SAN[(t.get("nhom", "rieng"), ten)] = {"duong": ra, "loai": t.get("loai", ""), "ten": ten}
            print("Đã tải tệp của thầy: %s (%d KB)" % (ten, len(buf) // 1024), flush=True)
        except (requests.RequestException, ValueError, RuntimeError, OSError) as e:
            print("⚠️ Không tải được tệp %s: %s" % (ten, (str(e).replace(bi_mat, "***") if len(bi_mat) >= 8 else str(e))[:200]), flush=True)


def tim_tai_san(ten, uu_tien=("rieng", "chung")):
    ten = str(ten or "").strip()
    for n in uu_tien:
        if (n, ten) in TAI_SAN:
            return TAI_SAN[(n, ten)]
    return None


def co_tieng(tep):
    return bool(chay(["ffprobe", "-v", "error", "-select_streams", "a", "-show_entries", "stream=index", "-of", "csv=p=0", tep]).strip())


NEN_MO = ("[0:v]split[a0][b0];[a0]scale=%d:%d:force_original_aspect_ratio=increase,crop=%d:%d,boxblur=24:2,eq=brightness=-0.12[bg];"
          "[b0]scale=%d:%d:force_original_aspect_ratio=decrease[fg];[bg][fg]overlay=(W-w)/2:(H-h)/2")


def dung_canh_tai_san(h, loai, thu, am, d_am, D, clip, i):
    ts = tim_tai_san(h.get("tep"))
    if not ts:
        raise ValueError("không có tệp \"%s\" trong tài sản đã tải" % h.get("tep", ""))
    chip = chip_tieu_de(h.get("tieuDe") or "", os.path.join(thu, "chip.png"), nguon="Tư liệu: giáo viên")
    n = int(math.ceil(D * FPS))
    if loai == "anh_thay":
        if ts.get("loai") not in ("anh", ""):
            raise ValueError("tệp không phải ảnh")
        anh = os.path.join(thu, "thay.png")
        Image.open(ts["duong"]).convert("RGB").save(anh)            # kiểm ảnh mở được (PNG/JPG/WebP…)
        loc = (NEN_MO % (W, H, W, H, int(W * 0.9), int(H * 0.86)) +
               ",scale=%d:-1,zoompan=z='min(zoom+0.0005,1.06)':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d=%d:s=%dx%d:fps=%d[v0];" % (W * 2, n, W, H, FPS) +
               "[v0][2:v]overlay=0:0,format=yuv420p[v];[1:a]apad=pad_dur=%.2f[a]" % NGHI_GIAY)
        chay(["ffmpeg", "-y", "-i", anh, "-i", am, "-i", chip, "-filter_complex", loc, "-map", "[v]", "-map", "[a]", "-t", "%.2f" % D] + MA_HOA + [clip])
    else:
        if ts.get("loai") not in ("video", ""):
            raise ValueError("tệp không phải video")
        thoi_luong(ts["duong"])                                     # ffprobe đọc được
        loc = ("[0:v]fps=%d,setsar=1[s0];" % FPS + NEN_MO.replace("[0:v]", "[s0]") % (W, H, W, H, W, H) +
               ",setsar=1[v0];[v0][2:v]overlay=0:0,format=yuv420p[v];[1:a]apad=pad_dur=%.2f[a]" % NGHI_GIAY)
        chay(["ffmpeg", "-y", "-stream_loop", "-1", "-i", ts["duong"], "-i", am, "-i", chip, "-filter_complex", loc,
              "-map", "[v]", "-map", "[a]", "-t", "%.2f" % D] + MA_HOA + [clip])   # lời đọc thay tiếng gốc; clip ngắn thì lặp
    NHAT_KY_CANH[i] = {"loai_thuc_te": loai, "tai_san_thay": {"ten": ts["ten"], "loai": "ảnh của giáo viên" if loai == "anh_thay" else "clip của giáo viên"}}
    return clip, d_am, D


# ------------------------------------------------------------------ [29/12/2026] V4.2: phụ đề, intro/outro, logo, nhạc nền
def viet_srt(ds):
    return "\n".join("%d\n%s --> %s\n%s\n" % (k, gio_srt(a), gio_srt(b), x) for k, (a, b, x) in enumerate(ds, 1))


def viet_vtt(ds):
    return "WEBVTT\n\n" + "\n".join("%s --> %s\n%s\n" % (gio_srt(a).replace(",", "."), gio_srt(b).replace(",", "."), x) for a, b, x in ds)


def chuan_bi_them(hs):
    them = {}
    for k, khoa in (("intro", "introTep"), ("outro", "outroTep"), ("logo", "logoTep"), ("nhac", "nhacNenTep")):
        ten = str(hs.get(khoa) or "").strip()
        if not ten:
            continue
        ts = tim_tai_san(ten, ("chung", "rieng"))
        if not ts:
            print("⚠️ Chưa có tệp %s (%s) – bỏ qua." % (ten, k), flush=True)
            NHAT_KY_CANH["_them"] = {"ghi_chu": "Không tải được tệp %s (%s), đã bỏ qua." % (ten, k)}
            continue
        them[k] = ts
    if them.get("nhac"):
        try:
            db = float(str(hs.get("nhacNenDb", -24)).replace(",", "."))
        except ValueError:
            db = -24.0
        them["nhacDb"] = min(-10.0, max(-40.0, db))
    return them


def chuan_hoa_doan(ts, ra, toi_da=20.0):
    """Intro/outro → 1280x720, 25 hình/s, H.264 + AAC stereo (thêm tiếng câm nếu không có); ảnh → thẻ 3 giây."""
    vao = ts["duong"]
    anh = ts.get("loai") == "anh"
    dau = (["-loop", "1", "-t", "3", "-i", vao] if anh else ["-i", vao]) + ["-f", "lavfi", "-i", "anullsrc=r=44100:cl=stereo"]
    tieng = "0:a" if (not anh and co_tieng(vao)) else "1:a"
    chay(["ffmpeg", "-y"] + dau + ["-filter_complex",
          "[0:v]scale=%d:%d:force_original_aspect_ratio=decrease,pad=%d:%d:(ow-iw)/2:(oh-ih)/2:color=black,fps=%d,setsar=1,format=yuv420p[v]" % (W, H, W, H, FPS),
          "-map", "[v]", "-map", tieng, "-t", "%.2f" % (3 if anh else min(toi_da, thoi_luong(vao))), "-shortest"] + MA_HOA + [ra])
    return thoi_luong(ra)


def ghep_them(noi, tep_srt, kieu, lufs, them, ra, tt=None):
    """Một lượt ffmpeg: phụ đề + logo + nhạc nền (tự hạ khi có lời) cho phần chính, rồi nối intro – chính – outro, chuẩn độ lớn.
    Trả (giây intro, giây outro)."""
    vao = ["-i", noi]; k = 1
    loc = ["[0:v]subtitles=%s:force_style='%s',fps=%d,setsar=1,format=yuv420p[vs]" % (tep_srt, kieu, FPS)]
    v_ = "[vs]"
    if tt:                                         # [29/12/2026] 4.3 thanh tiến trình chỉ trên phần chính
        loc.append(loc_tien_trinh(v_, tt, "[vt]")); v_ = "[vt]"
    if them.get("logo"):
        vao += ["-i", them["logo"]["duong"]]
        loc.append("[%d:v]scale=-1:60,format=rgba,colorchannelmixer=aa=0.88[lg];%s[lg]overlay=W-w-26:22:eof_action=repeat,format=yuv420p[vl]" % (k, v_))
        v_ = "[vl]"; k += 1
    a_ = "[0:a]"
    loc.append("[0:a]aresample=44100,aformat=channel_layouts=stereo[a0]"); a_ = "[a0]"
    if them.get("nhac"):
        vao += ["-stream_loop", "-1", "-i", them["nhac"]["duong"]]
        loc.append("[%d:a]aresample=44100,aformat=channel_layouts=stereo,volume=%.1fdB[bgm];%sasplit[vo][sc];"
                   "[bgm][sc]sidechaincompress=threshold=0.02:ratio=6:attack=30:release=500[duck];"
                   "[vo][duck]amix=inputs=2:duration=first:dropout_transition=0:normalize=0[am]" % (k, them["nhacDb"], a_))
        a_ = "[am]"; k += 1
    dau = cuoi = 0.0
    doan = []
    for ten in ("intro", "outro"):
        if them.get(ten):
            d = os.path.join(TAM, ten + ".mp4")
            g = chuan_hoa_doan(them[ten], d)
            vao += ["-i", d]
            doan.append((ten, k)); k += 1
            if ten == "intro":
                dau = g
            else:
                cuoi = g
    if doan:
        phan = []
        if any(t == "intro" for t, _ in doan):
            ki = [x for t, x in doan if t == "intro"][0]
            loc.append("[%d:a]aresample=44100,aformat=channel_layouts=stereo[ai]" % ki); phan.append("[%d:v][ai]" % ki)
        phan.append(v_ + a_)
        if any(t == "outro" for t, _ in doan):
            ko = [x for t, x in doan if t == "outro"][0]
            loc.append("[%d:a]aresample=44100,aformat=channel_layouts=stereo[ao]" % ko); phan.append("[%d:v][ao]" % ko)
        loc.append("".join(phan) + "concat=n=%d:v=1:a=1[vc][ac]" % len(phan))
        v_, a_ = "[vc]", "[ac]"
    tam = os.path.join(TAM, "ghep.mp4") if lufs is not None else ra
    chay(["ffmpeg", "-y"] + vao + ["-filter_complex", ";".join(loc), "-map", v_, "-map", a_,
          "-c:v", "libx264", "-preset", "veryfast", "-crf", "26", "-pix_fmt", "yuv420p", "-r", str(FPS),
          "-c:a", "aac", "-b:a", "128k", "-ar", "44100", "-ac", "2", "-movflags", "+faststart", tam])
    if lufs is not None:
        chuan_do_lon_2_luot(tam, lufs, ra)
    return dau, cuoi


def chuan_do_lon_2_luot(vao, lufs, ra):
    """loudnorm hai lượt (đo rồi chỉnh tuyến tính): chính xác hơn một lượt khi có intro/outro, nhạc nền. Hình giữ nguyên (copy)."""
    r = subprocess.run(["ffmpeg", "-hide_banner", "-i", vao, "-af", "loudnorm=I=%g:TP=-1.5:LRA=11:print_format=json" % lufs, "-f", "null", "-"],
                       capture_output=True, text=True)
    m = re.search(r"\{[^{}]*\"input_i\"[^{}]*\}", r.stderr)
    loc = "loudnorm=I=%g:TP=-1.5:LRA=11" % lufs
    if m:
        d = json.loads(m.group(0))
        loc += ":measured_I=%s:measured_TP=%s:measured_LRA=%s:measured_thresh=%s:offset=%s:linear=true" % (
            d["input_i"], d["input_tp"], d["input_lra"], d["input_thresh"], d["target_offset"])
    chay(["ffmpeg", "-y", "-i", vao, "-af", loc, "-c:v", "copy", "-c:a", "aac", "-b:a", "128k", "-ar", "44100", "-ac", "2",
          "-movflags", "+faststart", ra])


def quyen_phan_them(them):
    ra = []
    for k, ten in (("intro", "intro"), ("outro", "outro"), ("logo", "logo"), ("nhac", "nhạc nền")):
        if (them or {}).get(k):
            ra.append({"loai": ten, "nguon": "Tệp của giáo viên: %s" % them[k]["ten"], "trangThai": "RO_THAY",
                       "ghiChu": "Giáo viên tải lên và chịu trách nhiệm về quyền sử dụng" + (" (nhạc cần giấy phép phát công khai nếu đăng mạng)." if k == "nhac" else ".")})
    return ra


# ------------------------------------------------------------------ [29/12/2026] V4.2: gói đăng tải, bản dọc
def _gio_chuong(t):
    t = int(t)
    return "%d:%02d:%02d" % (t // 3600, t // 60 % 60, t % 60) if t >= 3600 else "%d:%02d" % (t // 60, t % 60)


def moc_chuong(kb, dong_tg, lech):
    """Mốc chương YouTube: bắt đầu 0:00, mỗi chương ≥ 10 giây, tối thiểu 3 chương (không đủ thì trả rỗng)."""
    ten_canh = {}
    for i, c in enumerate(kb.get("canh") or [], 1):
        h = c.get("hinh") or {}
        ten = str(h.get("tieuDe") or "").strip() or " ".join(str(c.get("loiThoai", "")).split()[:8])
        ten_canh[c.get("so", i)] = re.sub(r"[$\\{}^_]", "", ten)[:70]
    ds = [(0.0, "Mở đầu")] if lech >= 10 else []          # intro ngắn: gộp vào chương đầu
    for d in dong_tg:
        if not ds or d["vao"] - ds[-1][0] >= 10:
            ds.append((d["vao"] if ds else 0.0, ten_canh.get(d["so"], "Cảnh %s" % d["so"])))
    return ds if len(ds) >= 3 else []


def goi_dang_tai(ma, kb, srt, dong_tg, tong, lech):
    with open(os.path.join("out", ma + ".vtt"), "w", encoding="utf-8") as f:
        f.write(viet_vtt(srt))
    tieu_de = str(kb.get("tieuDe") or ma)
    ch = moc_chuong(kb, dong_tg, lech)
    tt = str(kb.get("tomTat") or kb.get("mucTieu") or "").strip()
    dong = [tieu_de, ""] + ([tt, ""] if tt else [])
    if ch:
        dong += ["Mục lục:"] + ["%s %s" % (_gio_chuong(t), n) for t, n in ch] + [""]
    dong += ["Thời lượng: %s" % _gio_chuong(tong),
             "Video bài giảng Vật lí dựng tự động (Agent video), giáo viên đã duyệt nội dung.",
             "Giọng đọc: giọng máy tiếng Việt (edge-tts). Hình vẽ, sơ đồ, mô phỏng: tạo bằng code.",
             "Trước khi đăng công khai: xem mục quyền tài sản trong manifest.json (giọng máy, ảnh AI, nhạc nền)."]
    with open(os.path.join("out", "mo_ta.txt"), "w", encoding="utf-8") as f:
        f.write("\n".join(dong).strip() + "\n")
    anh_bia_3d(ma, kb, dong_tg, os.path.join("out", "anh_bia.png"), lech)
    print("Đã tạo gói đăng tải: anh_bia.png, mo_ta.txt, %s.vtt (%d chương)." % (ma, len(ch)), flush=True)


def _phoi_canh(anh, nghieng=0.16):
    """Nghiêng ảnh như tấm thẻ xoay trong không gian (cạnh trái xa hơn) – biến đổi phối cảnh của Pillow."""
    w, h = anh.size
    d = int(h * nghieng)
    dich = [(0, d), (w, 0), (w, h), (0, h - d)]                      # 4 góc đích: trái thu nhỏ
    nguon = [(0, 0), (w, 0), (w, h), (0, h)]
    A, B = [], []
    for (x, y), (u, v) in zip(dich, nguon):
        A.append([x, y, 1, 0, 0, 0, -u * x, -u * y]); B.append(u)
        A.append([0, 0, 0, x, y, 1, -v * x, -v * y]); B.append(v)
    hs = np.linalg.solve(np.array(A, float), np.array(B, float))
    return anh.convert("RGBA").transform((w, h), Image.PERSPECTIVE, tuple(hs), Image.BICUBIC)


def anh_bia_3d(ma, kb, dong_tg, ra, lech=0.0):
    from PIL import ImageFilter
    nen = nen_khoa_hoc().convert("RGBA")
    mp4 = os.path.join(TAM, "noi.mp4")                       # bản chưa phụ đề/logo: khung hình sạch
    if not os.path.exists(mp4):
        mp4, lech = os.path.join("out", ma + ".mp4"), 0.0
    thu_tu = ["mo_phong", "so_do", "do_thi", "anh_thay", "video_thay", "anh_ai"]
    uu = sorted([d for d in dong_tg if d.get("loaiThucTe") in thu_tu], key=lambda d: thu_tu.index(d["loaiThucTe"])) or dong_tg
    khung = os.path.join(TAM, "bia_khung.png")
    try:
        d = uu[0]
        tg = d["vao"] - lech + (d["ra"] - d["vao"]) * (0.8 if d.get("loaiThucTe") == "mo_phong" else 0.5)
        chay(["ffmpeg", "-y", "-ss", "%.2f" % max(0, tg), "-i", mp4, "-frames:v", "1", khung])
        the = Image.open(khung).convert("RGB")
    except (RuntimeError, OSError, IndexError, KeyError):
        the = nen_khoa_hoc().convert("RGB")
    tw = int(W * 0.5); th = int(tw * H / W)
    the = the.resize((tw, th), Image.LANCZOS)
    vien = Image.new("RGB", (tw + 12, th + 12), (230, 245, 255)); vien.paste(the, (6, 6))
    nghieng = _phoi_canh(vien)
    bong = Image.new("RGBA", nghieng.size, (0, 0, 0, 0)); bong.putalpha(nghieng.split()[3].point(lambda q: q * 0.6))
    bong = Image.composite(Image.new("RGBA", nghieng.size, (0, 0, 0, 255)), Image.new("RGBA", nghieng.size, (0, 0, 0, 0)), bong).filter(ImageFilter.GaussianBlur(18))
    x0, y0 = int(W * 0.46), int(H * 0.5 - nghieng.height / 2)
    nen.alpha_composite(bong, (x0 + 10, y0 + 18))
    nen.alpha_composite(nghieng, (x0, y0))
    cau = qua_cau_3d(46)
    nen.alpha_composite(cau, (x0 - cau.width // 2 + 10, y0 + nghieng.height - cau.height // 2 - 10))
    v = ImageDraw.Draw(nen)
    f0, f1 = ImageFont.truetype(FONT_DAM, 22), ImageFont.truetype(FONT_DAM, 58)
    v.rounded_rectangle([60, 120, 60 + v.textlength("VẬT LÍ", font=f0) + 30, 154], 17, fill=(20, 184, 166, 255))
    v.text((75, 124), "VẬT LÍ", font=f0, fill=(4, 32, 40))
    y = 178
    for d_ in _chu_xuong_dong(v, str(kb.get("tieuDe") or ma), f1, int(W * 0.4))[:4]:
        v.text((60 + 3, y + 3), d_, font=f1, fill=(0, 0, 0, 120))
        v.text((60, y), d_, font=f1, fill=(255, 255, 255)); y += 70
    v.rectangle([60, y + 12, 160, y + 18], fill=(255, 196, 77))
    nen.convert("RGB").save(ra)
    return ra


def ban_doc(ma, kb, mp4):
    """Bản 9:16 (720x1280) cho điện thoại: nền là chính video phóng to làm mờ, video 16:9 ở giữa, tiêu đề phía trên."""
    lop = os.path.join(TAM, "doc_chu.png")
    anh = Image.new("RGBA", (720, 1280), (0, 0, 0, 0))
    v = ImageDraw.Draw(anh)
    f0, f1 = ImageFont.truetype(FONT_DAM, 26), ImageFont.truetype(FONT_DAM, 46)
    v.rounded_rectangle([48, 230, 48 + v.textlength("VẬT LÍ", font=f0) + 32, 272], 21, fill=(20, 184, 166, 255))
    v.text((64, 236), "VẬT LÍ", font=f0, fill=(4, 32, 40))
    y = 290
    for d in _chu_xuong_dong(v, str(kb.get("tieuDe") or ma), f1, 624)[:3]:
        v.text((48, y), d, font=f1, fill=(255, 255, 255, 255)); y += 58
    anh.save(lop)
    chay(["ffmpeg", "-y", "-i", mp4, "-i", lop, "-filter_complex",
          "[0:v]split[a0][b0];[a0]scale=720:1280:force_original_aspect_ratio=increase,crop=720:1280,boxblur=30:2,eq=brightness=-0.25[bg];"
          "[b0]scale=720:-2[fg];[bg][fg]overlay=0:(H-h)/2+60[m];[m][1:v]overlay=0:0,format=yuv420p[v]",
          "-map", "[v]", "-map", "0:a", "-c:v", "libx264", "-preset", "veryfast", "-crf", "27", "-r", str(FPS),
          "-c:a", "copy", "-movflags", "+faststart", os.path.join("out", ma + "_doc.mp4")])
    print("Đã tạo bản dọc 9:16.", flush=True)


def cap_nhat_manifest(ma):
    d = os.path.join("out", "manifest.json")
    if not os.path.exists(d):
        return
    m = json.load(open(d, encoding="utf-8"))
    for khoa, ten in (("vtt", ma + ".vtt"), ("moTa", "mo_ta.txt"), ("anhBia", "anh_bia.png"), ("banDoc", ma + "_doc.mp4")):
        p = os.path.join("out", ten)
        if os.path.exists(p):
            m.setdefault("tep", {})[khoa] = {"ten": ten, "sha256": sha256_tep(p), "byte": os.path.getsize(p)}
    with open(d, "w", encoding="utf-8") as f:
        json.dump(m, f, ensure_ascii=False, indent=1)


# ------------------------------------------------------------------ [29/12/2026] V4.3: tốc độ đọc, thanh tiến trình, câu hỏi củng cố
def toc_do_doc(v):
    try:
        n = int(round(float(str(v).replace(",", "."))))
    except (TypeError, ValueError):
        return "+0%"
    n = max(-30, min(30, n))
    return ("+%d%%" % n) if n >= 0 else ("%d%%" % n)


def loc_tien_trinh(vao, tt, ra):
    """Đoạn filter_complex: nền mờ mảnh ở mép dưới + vạch đầu mỗi cảnh + thanh màu chạy theo thời gian (overlay tính mỗi khung)."""
    D, moc = tt
    D = max(0.5, float(D))
    vach = "".join(",drawbox=x=%d:y=ih-9:w=2:h=9:color=white@0.8:t=fill" % int(W * m / D) for m in moc if 0 < m < D)
    return ("%sdrawbox=x=0:y=ih-6:w=iw:h=6:color=black@0.35:t=fill%s[pb0];color=c=0x14b8a6:s=%dx6:r=%d[pbc];"
            "[pb0][pbc]overlay=x='W*(t/%.3f-1)':y=H-6:shortest=1,format=yuv420p%s" % (vao, vach, W, FPS, D, ra))


def them_canh_cau_hoi(kb, hs):
    """Thêm cảnh cuối "Câu hỏi củng cố": đọc câu hỏi, không đọc/hiện đáp án."""
    ds = [c for c in (kb.get("cauHoi") or []) if isinstance(c, dict) and str(c.get("cau", "")).strip()][:3]
    if not _bat(hs.get("cauHoiCuoi")) or not ds:
        return
    loi = "Củng cố bài học. " + " ".join("Câu %d: %s" % (k, str(c["cau"]).strip().rstrip("?") + "?") for k, c in enumerate(ds, 1)) + \
          " Các em tạm dừng video để suy nghĩ, rồi làm bài kiểm tra nhanh thầy cô gửi kèm."
    kb["canh"].append({"so": len(kb["canh"]) + 1, "loiThoai": loi, "hinh": {"loai": "cau_hoi", "tieuDe": "Câu hỏi củng cố", "ds": ds}})


def man_hinh_cau_hoi(ds, ra):
    anh = nen_khoa_hoc().convert("RGBA")
    v = ImageDraw.Draw(anh)
    f0, f1, f2, f3 = ImageFont.truetype(FONT_DAM, 20), ImageFont.truetype(FONT_DAM, 40), ImageFont.truetype(FONT_DAM, 25), ImageFont.truetype(FONT_THUONG, 21)
    v.rounded_rectangle([60, 46, 60 + v.textlength("CỦNG CỐ", font=f0) + 28, 78], 16, fill=(20, 184, 166, 255))
    v.text((74, 49), "CỦNG CỐ", font=f0, fill=(4, 32, 40))
    v.text((60, 88), "Câu hỏi củng cố", font=f1, fill=(255, 255, 255))
    cau = qua_cau_3d(40)
    anh.alpha_composite(cau, (W - cau.width - 120, 30))      # chừa góc phải cho logo
    n = max(1, len(ds))
    y, cao = 160, (H - 160 - 70) // n
    for k, c in enumerate(ds, 1):
        kinh = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        ImageDraw.Draw(kinh).rounded_rectangle([60, y, W - 60, y + cao - 14], 18, fill=(255, 255, 255, 20), outline=(255, 255, 255, 46), width=2)
        anh = Image.alpha_composite(anh, kinh); v = ImageDraw.Draw(anh)
        v.ellipse([80, y + 14, 116, y + 50], fill=(255, 196, 77, 255))
        v.text((98 - v.textlength(str(k), font=f2) / 2, y + 17), str(k), font=f2, fill=(30, 30, 30))
        dong = _chu_xuong_dong(v, str(c.get("cau", "")), f2, W - 60 - 140)[:2]
        yy = y + 16
        for d in dong:
            v.text((132, yy), d, font=f2, fill=(255, 255, 255)); yy += 32
        pa = [str(x) for x in (c.get("phuongAn") or [])][:4]
        if pa and yy + 28 < y + cao - 14:
            cot = (W - 60 - 132) // 2
            for j, x in enumerate(pa):
                cx, cy = 132 + (j % 2) * cot, yy + 4 + (j // 2) * 28
                if cy + 26 > y + cao - 14:
                    break
                chu = "ABCD"[j] + ". " + x
                while v.textlength(chu, font=f3) > cot - 20 and len(chu) > 8:
                    chu = chu[:-2]
                v.text((cx, cy), chu if chu.endswith(x) else chu.rstrip() + "…", font=f3, fill=(190, 215, 255))
        y += cao
    anh.convert("RGB").save(ra)
    return ra


# ------------------------------------------------------------------ [29/12/2026] V4.4: lấy kịch bản bền, chuyển cảnh mềm
def lay_kich_ban(url, bi_mat, ma, lan_thu=3):
    """Thử lại khi lỗi mạng/5xx (Apps Script đôi khi chậm khởi động). Không in URL (có mã bí mật)."""
    import time
    loi = None
    for k in range(lan_thu):
        try:
            r = requests.get(url, params={"a": "kichban", "m": ma, "t": bi_mat, "pb": PHIEN_BAN}, timeout=90)
            if r.status_code >= 500:
                raise RuntimeError("web app trả %d" % r.status_code)
            return r.json()
        except (requests.RequestException, ValueError, RuntimeError) as e:
            loi = e
            print("⚠️ Lấy kịch bản lần %d lỗi: %s" % (k + 1, type(e).__name__), flush=True)
            time.sleep(5 * (k + 1))
    raise SystemExit("Không lấy được kịch bản sau %d lần: %s" % (lan_thu, type(loi).__name__))


def chuyen_canh_mem(clip, D, giay=0.2):
    """Mờ dần đầu và cuối cảnh (hình), giữ nguyên tiếng và độ dài. Lỗi → dùng cảnh gốc."""
    ra = clip[:-4] + "_m.mp4"
    try:
        chay(["ffmpeg", "-y", "-i", clip, "-vf", "fade=t=in:st=0:d=%.2f,fade=t=out:st=%.3f:d=%.2f" % (giay, max(0.0, D - giay), giay),
              "-c:a", "copy"] + MA_HOA[:MA_HOA.index("-c:a")] + [ra])
        return ra
    except RuntimeError as e:
        print("⚠️ Chuyển cảnh mềm lỗi (%s) – giữ cảnh gốc." % str(e)[:120], flush=True)
        return clip


if __name__ == "__main__":
    main()
