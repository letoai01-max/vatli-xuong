"""el_video.py – VIDEO MÔ PHỎNG CÓ ĐIỂM DỪNG HỎI cho bài giảng E-learning (việc el_video, xưởng GitHub Actions)

  1. CHỌN CHỖ: học liệu video còn thiếu tệp (giáo viên/AI đã ghi "cần video …") + tối đa N màn AI thấy nên có video
     (hiện tượng, chuyển động, thí nghiệm) – Gemini chọn từ danh sách màn.
  2. KỊCH BẢN CHUYỂN ĐỘNG: Gemini viết toạ độ vật theo HÀM CỦA THỜI GIAN t (giây video) – x(t), y(t), vectơ theo t –
     cùng nền tĩnh (bộ đối tượng của el_hoc_lieu: trục, mặt đất, nhãn…). Biểu thức tính bằng el_bieu_thuc (không eval)
     nên quỹ đạo đúng vật lí (parabol, rơi tự do…). Kèm 1–3 ĐIỂM DỪNG: câu hỏi trắc nghiệm hiện ở giây t.
  3. DỰNG: matplotlib vẽ nền một lần, mỗi khung chỉ vẽ phần chuyển động -> ffmpeg (H.264, 1280×720, 24 hình/giây).
  4. KIỂM: Gemini xem 3 khung (đầu – giữa – cuối) đối chiếu mô tả + đúng vật lí; chưa khớp -> dựng lại 1 lần theo góp ý;
     vẫn chưa khớp -> không dùng. Câu hỏi điểm dừng do kiểm định đối chiếu độc lập (Groq) như mọi câu hỏi khác.
Video máy dựng KHÔNG thay video thí nghiệm thật: ghi rõ "Video mô phỏng" trong nguồn. Lỗi một video không làm hỏng video khác.
[18/12/2026] Tạo mới.
"""
import io
import json
import math
import os
import shutil
import subprocess
import tempfile

from el_chung import HetHanMuc

FPS, RONG, CAO = 24, 1280, 720
THOI_LUONG = (3.0, 20.0)
SO_LAN_DUNG = 2
TOI_DA_DIEM_DUNG = 3


# ============================================================ dựng
def _bt(chuoi):
    import el_bieu_thuc as BT
    return BT.phan_tich(str(chuoi))


def _tinh(cay, t):
    import el_bieu_thuc as BT
    try:
        v = BT.tinh(cay, {"t": float(t)})
    except (ValueError, ZeroDivisionError, OverflowError):
        return float("nan")
    return float(v) if isinstance(v, (int, float)) else float("nan")


def chuan_kich_ban(kb):
    """Kiểm + chuẩn hoá kịch bản; ném ValueError nếu biểu thức hỏng (báo cho AI sửa)."""
    tl = min(THOI_LUONG[1], max(THOI_LUONG[0], float(kb.get("thoiLuong") or 8)))
    vat = []
    for v in (kb.get("chuyenDong") or [])[:4]:
        try:
            v2 = dict(v, _x=_bt(v.get("x", "0")), _y=_bt(v.get("y", "0")),
                      _vt=[dict(a, _dx=_bt(a.get("dx", "0")), _dy=_bt(a.get("dy", "0"))) for a in (v.get("vecto") or [])[:3]])
        except ValueError as e:
            raise ValueError(f"biểu thức chuyển động lỗi ({v.get('ten', '')}): {e}")
        vat.append(v2)
    if not vat:
        raise ValueError("kịch bản không có vật chuyển động")
    dd = []
    for d in (kb.get("diemDung") or [])[:TOI_DA_DIEM_DUNG]:
        pa = [p for p in (d.get("phuongAn") or []) if str(p.get("noiDung") or "").strip()][:4]
        if len(pa) >= 2 and sum(1 for p in pa if p.get("dung")) == 1 and str(d.get("cauHoi") or "").strip():
            dd.append({"t": round(min(tl - 0.3, max(0.5, float(d.get("t") or tl / 2))), 1), "cauHoi": str(d["cauHoi"]),
                       "phuongAn": [{"noiDung": str(p["noiDung"]), "dung": bool(p.get("dung")), "phanHoi": str(p.get("phanHoi") or "")} for p in pa],
                       "giaiThich": str(d.get("giaiThich") or "")})
    dd.sort(key=lambda x: x["t"])
    try:
        that = float(kb.get("giayThat") or 0)
    except (TypeError, ValueError):
        that = 0
    return dict(kb, thoiLuong=tl, chuyenDong=vat, diemDung=dd, giayThat=that if math.isfinite(that) and that > 0 else None)


def dong_ho_hinh(kb, t):
    """[29/12/2026] Chữ đồng hồ: có giayThat thì ghi thời gian THẬT của hiện tượng và số lần chiếu chậm / nhanh, không thì ghi giây video."""
    that = kb.get("giayThat")
    if not that:
        return f"t = {t:4.1f} s"
    het = max([float(v.get("t_den", kb["thoiLuong"])) for v in kb["chuyenDong"]] or [kb["thoiLuong"]])
    k = het / that
    ghi = "" if 0.95 < k < 1.05 else f"\nchiếu chậm {k:.1f} lần" if k > 1 else f"\nchiếu nhanh {1 / k:.1f} lần"
    return f"t = {min(t, het) / k:4.2f} s" + ghi.replace(".", ",")


def dung_video(kb, thu_muc):
    """kịch bản đã chuẩn -> (đường dẫn MP4, [3 khung PNG bytes])."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib import patches
    import el_hoc_lieu as HL
    from el_bieu_thuc import LoiBieuThuc  # noqa: F401 – bảo đảm module có mặt
    fig = plt.figure(figsize=(RONG / 100, CAO / 100), dpi=100)
    ax = fig.add_axes([0, 0, 1, 1])
    x0, x1, y0, y1 = [float(v) for v in (kb.get("khung") or [0, 16, 0, 9])[:4]]
    ax.set_xlim(x0, x1); ax.set_ylim(y0, y1); ax.set_aspect("equal"); ax.axis("off")
    fig.patch.set_facecolor("white")
    for o in kb.get("nen") or []:
        try:
            HL.ve_doi_tuong(ax, o, True)          # nhãn nền không dùng LaTeX (tránh lỗi dựng giữa chừng)
        except Exception as e:  # noqa: BLE001
            print("  Bỏ qua nền lỗi:", json.dumps(o, ensure_ascii=False)[:100], e, flush=True)
    if kb.get("tieuDe"):
        ax.text(x0 + 0.3, y1 - 0.4, str(kb["tieuDe"])[:70], fontsize=17, weight="bold", color="#1f2937", va="top")
    ax.text(x1 - 0.3, y0 + 0.3, "Mô phỏng", fontsize=11, color="#6b7280", ha="right")
    tl = kb["thoiLuong"]
    n = int(round(tl * FPS)) + FPS            # giữ khung cuối 1 giây
    ra = os.path.join(thu_muc, "video.mp4")
    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        try:
            import imageio_ffmpeg
            ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
        except ImportError:
            raise RuntimeError("Không có ffmpeg trên máy chạy (workflow cần bước cài ffmpeg).")
    lenh = [ffmpeg, "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgba", "-s", f"{RONG}x{CAO}", "-r", str(FPS), "-i", "-",
            "-c:v", "libx264", "-preset", "veryfast", "-crf", "26", "-pix_fmt", "yuv420p", "-movflags", "+faststart", ra]
    p = subprocess.Popen(lenh, stdin=subprocess.PIPE)
    vet = {i: ([], []) for i in range(len(kb["chuyenDong"]))}
    khung_chon = {0, n // 2, n - 1}
    anh = []
    dong = []
    try:
        for k in range(n):
            t = min(k / FPS, tl)
            for a in dong:
                a.remove()
            dong = []
            for i, v in enumerate(kb["chuyenDong"]):
                da_dung = t > float(v.get("t_den", tl)) + 1e-9        # vật đã dừng (chạm đất…): không vẽ vectơ
                if t < float(v.get("t_tu", 0)) or da_dung:
                    tv = min(max(t, float(v.get("t_tu", 0))), float(v.get("t_den", tl)))
                else:
                    tv = t
                x, y = _tinh(v["_x"], tv), _tinh(v["_y"], tv)
                if not (math.isfinite(x) and math.isfinite(y)):
                    continue
                mau = HL._mau(v, "cam")
                if v.get("vet", True) and k <= tl * FPS:
                    vet[i][0].append(x); vet[i][1].append(y)
                if len(vet[i][0]) > 1:
                    dong += ax.plot(vet[i][0], vet[i][1], color=mau, lw=1.8, ls="--", alpha=.7, zorder=3)
                r = float(v.get("kichThuoc", 0.45)) / 2
                c = patches.Circle((x, y), r, fc=mau, ec="#1f2937", lw=1.3, zorder=5) if v.get("hinh", "tron") == "tron" else \
                    patches.Rectangle((x - r, y - r), 2 * r, 2 * r, fc=mau, ec="#1f2937", lw=1.3, zorder=5)
                ax.add_patch(c); dong.append(c)
                if v.get("nhan"):
                    dong.append(ax.text(x, y + r + 0.35, str(v["nhan"])[:20], ha="center", fontsize=13, zorder=6))
                for a in ([] if da_dung else v["_vt"]):
                    dx, dy = _tinh(a["_dx"], tv), _tinh(a["_dy"], tv)
                    s = float(a.get("tiLe", 1))
                    if not (math.isfinite(dx) and math.isfinite(dy)) or math.hypot(dx, dy) * s < 0.05:
                        continue
                    ma = HL._mau(a, "do")
                    dong.append(ax.annotate("", xy=(x + dx * s, y + dy * s), xytext=(x, y), zorder=6,
                                            arrowprops=dict(arrowstyle="-|>", color=ma, lw=2.4, mutation_scale=20)))
                    if a.get("nhan"):
                        nh = str(a["nhan"]).replace("$", "").replace("\\vec", "").replace("{", "").replace("}", "")
                        dong.append(ax.text(x + dx * s * 1.12 + 0.15, y + dy * s * 1.12 + 0.15, nh, fontsize=14, color=ma, zorder=7))
            for c in kb.get("chu") or []:
                if float(c.get("t_tu", 0)) <= t <= float(c.get("t_den", tl + 1)):
                    dong.append(ax.text(float(c.get("x", 8)), float(c.get("y", 1)), str(c.get("noiDung", ""))[:80], ha="center",
                                        fontsize=float(c.get("co", 15)), color=HL._mau(c, "den"), zorder=7,
                                        bbox=dict(boxstyle="round,pad=0.3", fc="white", ec="#c7d2fe", alpha=.9)))
            dong.append(ax.text(x1 - 0.3, y1 - 0.4, dong_ho_hinh(kb, t), ha="right", va="top", fontsize=13, color="#374151", family="monospace"))
            fig.canvas.draw()
            buf = fig.canvas.buffer_rgba()
            p.stdin.write(bytes(buf))
            if k in khung_chon:
                b = io.BytesIO(); fig.savefig(b, format="png", dpi=50); anh.append(b.getvalue())
        p.stdin.close()
        if p.wait(timeout=120) != 0:
            raise RuntimeError("ffmpeg mã hoá video lỗi")
    finally:
        plt.close(fig)
        if p.poll() is None:
            p.kill()
    return ra, anh


def ghep_khung(ds_png):
    """3 khung -> 1 ảnh ngang (để AI xem một lần)."""
    from PIL import Image
    im = [Image.open(io.BytesIO(b)).convert("RGB") for b in ds_png]
    w, h = sum(x.width for x in im), max(x.height for x in im)
    tong = Image.new("RGB", (w + 10 * (len(im) - 1), h), "white")
    xx = 0
    for x in im:
        tong.paste(x, (xx, 0)); xx += x.width + 10
    b = io.BytesIO(); tong.save(b, "PNG")
    return b.getvalue()


# ============================================================ AI
TU_DIEN_VIDEO = """KHUNG [x0, x1, y0, y1] (mặc định [0, 16, 0, 9], trục y hướng LÊN). Thời gian t tính bằng GIÂY VIDEO (0 → thoiLuong).
- "nen": các đối tượng tĩnh (cùng bộ vẽ hình SGK): truc, mat_phang, hinh_chu_nhat, duong, net_dut, diem, chu, goc, duong_cong (y theo x).
- "chuyenDong": vật chuyển động: {"ten", "x": "biểu thức theo t", "y": "biểu thức theo t", "t_tu": 0, "t_den": giây dừng,
   "hinh": "tron"|"vuong", "kichThuoc": 0.45, "mau", "nhan", "vet": true (vẽ vệt quỹ đạo),
   "vecto": [{"dx": "biểu thức theo t", "dy": "…", "tiLe": 0.3, "nhan": "v", "mau": "do"}]} (vectơ đặt tại vật, dài = (dx, dy)·tiLe).
- "chu": chữ hiện theo thời gian {"t_tu", "t_den", "x", "y", "noiDung", "co"}.
Biểu thức chỉ dùng số, t, + - * / ^ ( ), sqrt sin cos tan exp ln, pi. Mọi thứ phải nằm trong khung suốt video."""


def _ngu_canh(m):
    return ("MÀN: " + str(m.get("tieuDe") or "") + "\nNỘI DUNG: " + str(m.get("noiDung") or "")[:900] +
            ("\nVIDEO CẦN CÓ: " + str(m["moTa"]) if m.get("moTa") else ""))


def ai_chon_man(ds_man, so_cho, ten_bai):
    import el_ai
    loi_nhac = ("Bài giảng E-learning Vật lí \"" + str(ten_bai) + "\". Chọn TỐI ĐA " + str(so_cho) + " màn mà một VIDEO MÔ PHỎNG CHUYỂN ĐỘNG "
                "ngắn (vẽ 2D bằng code: vật chuyển động theo công thức, vectơ, vệt quỹ đạo) giúp học sinh hiểu rõ hơn: hiện tượng, "
                "chuyển động, so sánh hai chuyển động. KHÔNG chọn màn chỉ có chữ/mục tiêu, màn câu hỏi thuần, hay thứ không mô phỏng "
                "được bằng chuyển động 2D (điện, hoá…).\nCÁC MÀN: " +
                json.dumps([{"id": m["manHinh"], "tieuDe": m.get("tieuDe", ""), "noiDung": str(m.get("noiDung") or "")[:300]} for m in ds_man], ensure_ascii=False) +
                "\nTrả về JSON: {\"chon\": [{\"id\": \"…\", \"moTa\": \"video cần cho thấy gì (1 câu)\"}]} (có thể rỗng).")
    kq, _ = el_ai.goi_ai_json(loi_nhac, nhiet_do=0.2, max_tokens=2048)
    hop_le = {m["manHinh"] for m in ds_man}
    return [c for c in (kq.get("chon") or []) if c.get("id") in hop_le][:so_cho]


def ai_kich_ban(muc, gop_y=""):
    import el_ai
    loi_nhac = ("Bạn dựng VIDEO MÔ PHỎNG ngắn (3–15 giây) cho bài giảng Vật lí THPT, vẽ 2D bằng code theo từ điển:\n" + TU_DIEN_VIDEO +
                "\n\n" + _ngu_canh(muc) + (("\n\nLẦN TRƯỚC CHƯA ĐẠT, cần sửa: " + gop_y) if gop_y else "") +
                (("\nKỊCH BẢN TRƯỚC (giữ phần đúng, chỉ sửa chỗ sai):\n" + muc["_banTruoc"]) if gop_y and muc.get("_banTruoc") else "") +
                "\n\nYÊU CẦU: chuyển động ĐÚNG VẬT LÍ (ném ngang: x = x0 + a·t, y = y0 − b·t^2; rơi tự do: y = y0 − b·t^2…), chọn hệ số "
                "để vật đi hết quãng đường trong khung và đủ chậm để quan sát; nếu bài có số liệu thật thì ghi \"giayThat\" = thời gian thật (giây) của "
                "toàn bộ chuyển động (vd rơi 20 m với g = 10: giayThat = 2) để đồng hồ trên hình chạy đúng thời gian thật; vectơ đúng phương chiều "
                "(g hướng xuống, vận tốc tiếp tuyến); có thể đặt 2 vật để so sánh (vd vật rơi tự do cạnh vật ném ngang).\n"
                "Thêm 1–2 ĐIỂM DỪNG: câu hỏi trắc nghiệm 4 phương án (đúng 1) hiện ở giây t TRƯỚC khi video cho thấy kết quả, "
                "mỗi phương án có phản hồi ngắn, kèm giải thích.\n"
                "Trả về JSON: {\"tieuDe\": \"…\", \"thoiLuong\": 8, \"giayThat\": null, \"khung\": [0,16,0,9], \"nen\": [...], \"chuyenDong\": [...], "
                "\"chu\": [...], \"diemDung\": [{\"t\": 2.0, \"cauHoi\": \"…\", \"phuongAn\": [{\"noiDung\": \"…\", \"dung\": true, \"phanHoi\": \"…\"}], "
                "\"giaiThich\": \"…\"}], \"moTa\": \"mô tả diễn biến video 2–3 câu (bản chữ cho học sinh khiếm thính)\"}.")
    return el_ai.goi_ai_json(loi_nhac, nhiet_do=0.2, max_tokens=8192)[0]


def ai_kiem_khung(muc, png):
    import base64
    import el_ai
    loi_nhac = ("Đây là 3 khung (đầu – giữa – cuối) của video mô phỏng vật lí vừa dựng. Kiểm tra: đúng nội dung cần mô phỏng, "
                "chuyển động đúng vật lí (dạng quỹ đạo, chiều vectơ), vật không ra khỏi khung, chữ đọc được.\n" + _ngu_canh(muc) +
                "\nTrả về JSON: {\"khop\": true|false, \"loi\": \"chỗ sai, rỗng nếu khớp\"}.")
    kq, _ = el_ai.goi_ai_parts_json([{"inline_data": {"mime_type": "image/png", "data": base64.b64encode(png).decode()}},
                                     {"text": loi_nhac}], nhiet_do=0, max_tokens=2048)
    return bool(kq.get("khop")), str(kq.get("loi") or "")[:400]


CONG_CU = {"chon": ai_chon_man, "kich_ban": ai_kich_ban, "kiem": ai_kiem_khung}


def _mot_video(muc, cc, phien, thu):
    gop_y = ""
    for lan in range(SO_LAN_DUNG):
        try:
            tho = cc["kich_ban"](muc, gop_y)
            muc = dict(muc, _banTruoc=json.dumps(tho, ensure_ascii=False, default=str)[:6000])
            kb = chuan_kich_ban(tho)
            duong, khung = dung_video(kb, thu)
        except ValueError as e:
            gop_y = str(e)
            phien.nhat_ky("video " + muc["manHinh"], f"lần {lan + 1}: kịch bản lỗi – {gop_y}")
            continue
        khop, gop_y = cc["kiem"](muc, ghep_khung(khung))
        phien.nhat_ky("video " + muc["manHinh"], f"lần {lan + 1}: {kb['thoiLuong']:.0f} s, {len(kb['diemDung'])} điểm dừng"
                      + (" → KHỚP" if khop else " → chưa khớp: " + gop_y))
        try:
            import el_ai
            el_ai.ghi_luong(giayVideo=round(kb["thoiLuong"] + 1))
        except ImportError:
            pass
        if khop:
            with open(duong, "rb") as f:
                return {"du_lieu": f.read(), "thoiLuong": round(kb["thoiLuong"] + 1), "diemDung": kb["diemDung"],
                        "phuDe": str(kb.get("moTa") or "")[:600], "tieuDe": str(kb.get("tieuDe") or "")[:120]}
    raise ValueError(f"dựng {SO_LAN_DUNG} lần chưa đạt: {gop_y}")


def tao_video(ds, ts, phien, dong_ho=None, cong_cu=None):
    """ds: [{khoa, manHinh, hlId?, moTa?, tieuDe, noiDung}] – có hlId: lấp video còn thiếu; không có: chỗ trống cho video mới
    (AI chọn màn). -> [{khoa, manHinh, hlId, moi, ok, du_lieu, thoiLuong, diemDung, phuDe, moTa, loi}]."""
    cc = dict(CONG_CU, **(cong_cu or {}))
    lap = [m for m in ds if m.get("hlId")]
    trong = [m for m in ds if not m.get("hlId")]
    viec = [dict(m, moi=False) for m in lap]
    if trong and ts.get("dsMan"):
        try:
            chon = cc["chon"](ts["dsMan"], len(trong), ts.get("tenBai", ""))
        except HetHanMuc:
            raise
        except Exception as e:  # noqa: BLE001
            phien.canh_bao(f"AI chọn màn cần video lỗi: {str(e)[:100]}")
            chon = []
        theo = {m["manHinh"]: m for m in ts["dsMan"]}
        chon = [c for c in chon if c.get("id") in theo]
        for cho, c in zip(trong, chon):
            viec.append(dict(theo[c["id"]], khoa=cho["khoa"], manHinh=c["id"], moTa=c.get("moTa", ""), moi=True))
    ra, het = [], ""
    thu = tempfile.mkdtemp()
    for i, m in enumerate(viec):
        r = {"khoa": m["khoa"], "manHinh": m["manHinh"], "hlId": m.get("hlId", ""), "moi": m["moi"], "moTa": m.get("moTa", ""), "ok": False, "loi": ""}
        ra.append(r)
        if het:
            r["loi"] = het
            continue
        if dong_ho is not None and not dong_ho.con_gio(180):
            r["loi"] = "hết thời gian lượt chạy – bấm tạo lại để làm tiếp"
            continue
        phien.buoc(f"Video {i + 1}/{len(viec)} ({m['manHinh']}): {str(m.get('moTa') or '')[:50]}", 5 + 90 * i // max(1, len(viec)))
        try:
            r.update(_mot_video(m, cc, phien, thu), ok=True)
        except HetHanMuc as e:
            het = "Gemini hết hạn mức – " + str(e)[:120]
            r["loi"] = het
            phien.canh_bao(het)
        except Exception as e:  # noqa: BLE001 – một video lỗi không làm hỏng video khác
            r["loi"] = str(e)[:300]
            phien.canh_bao(f"[{m['manHinh']}] video: {r['loi']}")
    shutil.rmtree(thu, ignore_errors=True)
    if het and not any(r["ok"] for r in ra):
        raise HetHanMuc(het)
    return ra
