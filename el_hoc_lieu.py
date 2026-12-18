"""el_hoc_lieu.py – MÁY TẠO HỌC LIỆU CÒN THIẾU cho bài giảng E-learning (việc el_hoc_lieu, xưởng GitHub Actions)

Với mỗi học liệu ảnh / sơ đồ mà storyboard mới chỉ có MÔ TẢ (chưa có tệp):
  A. Sơ đồ, hình vẽ vật lí (loai "so_do", hoặc mô tả có "sơ đồ / quỹ đạo / vectơ / đồ thị…"):
     1. Gemini chuyển mô tả thành danh sách ĐỐI TƯỢNG VẼ (trục toạ độ, quỹ đạo theo HÀM SỐ, vectơ, vật, nhãn…).
        Quỹ đạo vẽ từ biểu thức (el_bieu_thuc – không eval) nên đúng hình dạng vật lí (parabol ném ngang…).
     2. Vẽ bằng matplotlib (giống ve_hinh.py của agent Tạo đề; đối tượng điện học mượn ve_hinh/render nếu có).
     3. Gemini XEM LẠI ảnh vừa vẽ, đối chiếu mô tả + tính đúng vật lí. Chưa khớp -> vẽ lại 1 lần theo góp ý;
        vẫn chưa khớp -> KHÔNG dùng, để giáo viên tự đưa hình (không bao giờ đưa hình sai vào bài).
  B. Ảnh minh hoạ thực tế (loai "anh"): ảnh có giấy phép tự do (Wikimedia Commons / Openverse, qua tao_de.py)
     -> nếu không có: model tạo ảnh (MODEL_TAO_ANH). Ảnh nào cũng được Gemini xem lại có khớp mô tả không.
  Video / âm thanh / tệp: không tạo – giữ nguyên cho giáo viên.
Mọi học liệu máy tạo đều ghi nguồn rõ ("Hình do xưởng vẽ…", "Ảnh do AI tạo…", giấy phép web) và aiTao = true để
kiểm định nhắc giáo viên xem lại. Lỗi một học liệu không làm hỏng các học liệu khác.
Hết hạn mức Gemini giữa chừng: học liệu đã làm vẫn giữ, phần còn lại để giáo viên; chưa làm được cái nào -> HOAN.
[18/12/2026] Tạo mới.
"""
import io
import json
import math
import os
import re
import tempfile

from el_chung import HetHanMuc

SO_LAN_VE = 2
TOI_DA_HOC_LIEU = 10
CANH_TOI_DA = 1600          # px – ảnh lớn hơn thu nhỏ (gói SCORM gọn)
RE_SO_DO = re.compile(r"sơ\s*đồ|hình\s*vẽ|đồ\s*thị|biểu\s*đồ|giản\s*đồ|quỹ\s*đạo|vectơ|véc[\s-]*tơ|phân\s*tích|biểu\s*diễn|"
                      r"mô\s*tả\s*chuyển\s*động|hệ\s*trục|toạ\s*độ|tọa\s*độ", re.I)
MAU = {"den": "#1f2937", "do": "#dc2626", "xanh": "#2563eb", "luc": "#16a34a", "cam": "#ea580c", "tim": "#7c3aed",
       "xam": "#6b7280"}

TU_DIEN = """Khung toạ độ "khung": [x0, x1, y0, y1] (mặc định [0, 16, 0, 9]), trục y hướng LÊN. Màu ("mau"): den, do, xanh, luc, cam, tim, xam.
Các đối tượng (trường "kieu"):
- "truc": hệ trục toạ độ gốc tại (x, y), "dai_x", "dai_y", "huong_y": "len"|"xuong", "nhan_x" (vd "x"), "nhan_y" (vd "y"), "nhan_goc" (vd "O").
- "duong_cong": đường cong y = f(x) trong toạ độ KHUNG: "ham" (biểu thức theo x, chỉ + - * / ^ ( ) sqrt sin cos…, vd "7 - 0.15*(x-2)^2"),
  "tu_x", "den_x", "dung_tai_y" (dừng khi đường cong xuống tới mức y này, vd mặt đất), "mau", "net_dut": true|false, "day", "nhan",
  "vi_tri_nhan": [x, y], "chieu": true (mũi tên chỉ chiều chuyển động).
- "duong": đường gấp khúc "diem": [[x,y], …], "mau", "net_dut".
- "diem": chấm tròn tại (x, y), "nhan", "vi_tri": "tren"|"duoi"|"trai"|"phai", "mau".
- "mui_ten": vectơ từ "tu" [x,y] (điểm đặt) đến "den" [x,y], "nhan" (vd "$\\\\vec{v}_0$"), "mau", "day".
- "vat": vật tại (x, y), "kichThuoc", "hinh": "vuong"|"tron", "nhan", "mau", "xoay" (độ).
- "mat_phang": mặt đất / mặt bàn / mặt phẳng nghiêng từ "tu" đến "den" (gạch chéo bên dưới).
- "hinh_chu_nhat": (x, y) là góc dưới-trái, "rong", "cao", "mau", "nhan" (vd toà nhà, mặt bàn, vách đá).
- "goc": cung góc tâm (x, y), "r", "tu_do", "den_do" (độ, ngược chiều kim đồng hồ từ trục x), "nhan".
- "net_dut": đường nét đứt "diem": [[x,y], …] (vd hình chiếu của vật lên các trục).
- "chu": chữ tại (x, y), "noiDung", "co" (cỡ, mặc định 16), "mau".
Nhãn có thể dùng LaTeX trong $…$ (vd "$\\\\vec{g}$", "$v_0$", "$h$")."""


def _mo(o, k, mac):
    v = o.get(k, mac)
    return float(v[0]), float(v[1])


def _mau(o, mac="den"):
    m = str(o.get("mau") or mac)
    return MAU.get(m, m if m.startswith("#") else MAU[mac])


def _nhan(ax, x, y, chu, bo_latex, **kw):
    if not chu:
        return
    chu = str(chu)
    if bo_latex:
        chu = re.sub(r"\\vec\{([^}]*)\}", r"\1", chu)
        chu = re.sub(r"[\\${}]", "", chu)
    kw.setdefault("fontsize", 16)
    ax.text(x, y, chu, ha=kw.pop("ha", "center"), va=kw.pop("va", "center"), zorder=6, **kw)


def ve_doi_tuong(ax, o, bo_latex=False):
    """Vẽ một đối tượng. Trả True nếu đã vẽ (đối tượng lạ -> thử ve_hinh/render của xưởng)."""
    from matplotlib import patches
    import numpy as np
    k = o.get("kieu")
    x, y = float(o.get("x", 8)), float(o.get("y", 4.5))
    mau = _mau(o)
    if k == "truc":
        dx, dy = float(o.get("dai_x", 12)), float(o.get("dai_y", 7))
        huong = -1 if o.get("huong_y") == "xuong" else 1
        for (x2, y2), nh, lech in (((x + dx, y), o.get("nhan_x", "x"), (0.1, -0.45)),
                                   ((x, y + huong * dy), o.get("nhan_y", "y"), (-0.45, 0.1 * huong))):
            ax.annotate("", xy=(x2, y2), xytext=(x, y), arrowprops=dict(arrowstyle="-|>", color=MAU["den"], lw=1.6, mutation_scale=18), zorder=2)
            _nhan(ax, x2 + lech[0], y2 + lech[1], nh, bo_latex, fontsize=16)
        _nhan(ax, x - 0.35, y - 0.35 * huong, o.get("nhan_goc", "O"), bo_latex, fontsize=15)
    elif k == "duong_cong":
        import el_bieu_thuc as BT
        cay = BT.phan_tich(str(o.get("ham") or "0"))
        x0, x1 = float(o.get("tu_x", 0)), float(o.get("den_x", 10))
        xs, ys = [], []
        dung = float(o["dung_tai_y"]) if o.get("dung_tai_y") is not None else None
        for t in np.linspace(x0, x1, 400):
            try:
                v = BT.tinh(cay, {"x": float(t)})
            except (ValueError, ZeroDivisionError, OverflowError):
                continue
            if isinstance(v, (int, float)) and math.isfinite(v):
                if ys and dung is not None and v < dung <= ys[-1]:      # chạm đất: nội suy rồi dừng
                    t = xs[-1] + (t - xs[-1]) * (ys[-1] - dung) / ((ys[-1] - v) or 1)
                    xs.append(t); ys.append(dung)
                    break
                xs.append(t); ys.append(v)
        if len(xs) < 2:
            raise ValueError("hàm không cho điểm nào hợp lệ: " + str(o.get("ham")))
        ax.plot(xs, ys, color=mau, lw=float(o.get("day", 2.6)), ls="--" if o.get("net_dut") else "-", zorder=3)
        if o.get("chieu"):
            i = len(xs) // 2
            ax.annotate("", xy=(xs[i + 1], ys[i + 1]), xytext=(xs[i - 1], ys[i - 1]),
                        arrowprops=dict(arrowstyle="-|>", color=mau, lw=2, mutation_scale=20), zorder=4)
        if o.get("nhan"):
            px, py = _mo(o, "vi_tri_nhan", [xs[len(xs) // 3] + 0.6, ys[len(xs) // 3] + 0.4])
            _nhan(ax, px, py, o["nhan"], bo_latex, color=mau)
    elif k in ("duong", "net_dut"):
        d = np.array(o.get("diem") or [], dtype=float)
        if len(d) >= 2:
            net = k == "net_dut" or o.get("net_dut")
            ax.plot(d[:, 0], d[:, 1], color=_mau(o, "xam" if net else "den"), lw=1.4 if net else 2.2, ls="--" if net else "-", zorder=2)
    elif k == "diem":
        ax.add_patch(patches.Circle((x, y), 0.11, fc=mau, ec=mau, zorder=5))
        lech = {"tren": (0, 0.45), "duoi": (0, -0.45), "trai": (-0.5, 0), "phai": (0.5, 0)}.get(o.get("vi_tri"), (0.35, 0.35))
        _nhan(ax, x + lech[0], y + lech[1], o.get("nhan"), bo_latex, fontsize=15)
    elif k == "mui_ten":
        (x1, y1), (x2, y2) = _mo(o, "tu", [x, y]), _mo(o, "den", [x + 1, y])
        mau = _mau(o, "do")
        ax.annotate("", xy=(x2, y2), xytext=(x1, y1), zorder=5,
                    arrowprops=dict(arrowstyle="-|>", color=mau, lw=float(o.get("day", 2.6)), mutation_scale=22))
        d = math.hypot(x2 - x1, y2 - y1) or 1
        ux, uy = (x2 - x1) / d, (y2 - y1) / d
        _nhan(ax, x2 + 0.45 * ux - 0.4 * uy, y2 + 0.45 * uy + 0.4 * ux, o.get("nhan"), bo_latex, fontsize=17, color=mau)
    elif k == "vat":
        sz, xoay = float(o.get("kichThuoc", 0.8)), float(o.get("xoay", 0))
        mau = _mau(o, "cam")
        if o.get("hinh", "tron") == "tron":
            ax.add_patch(patches.Circle((x, y), sz / 2, fc=mau, ec=MAU["den"], lw=1.4, zorder=4))
        else:
            ax.add_patch(patches.Rectangle((x - sz / 2, y - sz / 2), sz, sz, angle=xoay, rotation_point="center",
                                           fc=mau, ec=MAU["den"], lw=1.4, zorder=4))
        _nhan(ax, x, y, o.get("nhan"), bo_latex, fontsize=13, color="white")
    elif k == "mat_phang":
        (x1, y1), (x2, y2) = _mo(o, "tu", [x - 4, y]), _mo(o, "den", [x + 4, y])
        ax.plot([x1, x2], [y1, y2], color=MAU["den"], lw=2.2, zorder=2)
        d = math.hypot(x2 - x1, y2 - y1) or 1
        n = max(3, int(d / 0.45))
        for i in range(n + 1):
            px, py = x1 + (x2 - x1) * i / n, y1 + (y2 - y1) * i / n
            ax.plot([px, px - 0.25], [py, py - 0.3], color=MAU["xam"], lw=1, zorder=1)
    elif k == "hinh_chu_nhat":
        r, c = float(o.get("rong", 2)), float(o.get("cao", 3))
        ax.add_patch(patches.Rectangle((x, y), r, c, fc=_mau(o, "xam"), alpha=0.25, ec=MAU["den"], lw=1.6, zorder=1))
        ax.add_patch(patches.Rectangle((x, y), r, c, fill=False, ec=MAU["den"], lw=1.6, zorder=1))
        _nhan(ax, x + r / 2, y + c / 2, o.get("nhan"), bo_latex, fontsize=14)
    elif k == "goc":
        r = float(o.get("r", 1.0))
        a, b = float(o.get("tu_do", 0)), float(o.get("den_do", 30))
        ax.add_patch(patches.Arc((x, y), 2 * r, 2 * r, theta1=a, theta2=b, color=MAU["den"], lw=1.5, zorder=3))
        g = math.radians((a + b) / 2)
        _nhan(ax, x + (r + 0.4) * math.cos(g), y + (r + 0.4) * math.sin(g), o.get("nhan"), bo_latex, fontsize=15)
    elif k == "chu":
        _nhan(ax, x, y, o.get("noiDung"), bo_latex, fontsize=float(o.get("co", 16)), color=_mau(o))
    else:
        return _ve_muon(ax, o)
    return True


def _ve_muon(ax, o):
    """Đối tượng điện học / từ học: mượn bộ vẽ của agent Tạo đề nếu chạy trong repo xưởng."""
    try:
        import ve_hinh as VH
        if VH.ve_them(ax, o):
            return True
        import render as R
        R.ve_doi_tuong(ax, o)
        return True
    except ImportError:
        raise ValueError("kiểu đối tượng chưa hỗ trợ: " + str(o.get("kieu")))


def ve_png(spec):
    """spec -> (bytes PNG, số đối tượng lỗi). Nhãn LaTeX hỏng -> vẽ lại bỏ LaTeX."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    for bo_latex in (False, True):
        fig = plt.figure(figsize=(12.8, 7.2), dpi=100)
        ax = fig.add_axes([0, 0, 1, 1])
        x0, x1, y0, y1 = [float(v) for v in (spec.get("khung") or [0, 16, 0, 9])[:4]]
        ax.set_xlim(x0, x1); ax.set_ylim(y0, y1); ax.set_aspect("equal"); ax.axis("off")
        fig.patch.set_facecolor("white")
        loi = 0
        for o in spec.get("doiTuong") or []:
            try:
                ve_doi_tuong(ax, o, bo_latex)
            except Exception as e:  # noqa: BLE001 – bỏ một đối tượng hỏng, kiểm hình sẽ bắt nếu thiếu chi tiết chính
                loi += 1
                print("  Bỏ qua đối tượng lỗi:", json.dumps(o, ensure_ascii=False)[:120], e, flush=True)
        buf = io.BytesIO()
        try:
            fig.savefig(buf, format="png", dpi=110, bbox_inches="tight", pad_inches=0.15, facecolor="white")
            return buf.getvalue(), loi
        except ValueError as e:      # mathtext sai cú pháp
            print("  Nhãn LaTeX lỗi, vẽ lại không LaTeX:", str(e)[:120], flush=True)
        finally:
            plt.close(fig)
    raise ValueError("không vẽ được hình")


def chuan_anh(du_lieu):
    """Ảnh bất kì -> PNG, cạnh dài ≤ CANH_TOI_DA."""
    from PIL import Image
    im = Image.open(io.BytesIO(du_lieu))
    im.load()
    if im.mode not in ("RGB", "RGBA"):
        im = im.convert("RGBA" if "A" in im.getbands() else "RGB")
    im.thumbnail((CANH_TOI_DA, CANH_TOI_DA))
    ra = io.BytesIO()
    im.save(ra, format="PNG")
    return ra.getvalue()


# ============================================================ AI (thay được khi kiểm thử)
def _ngu_canh(muc):
    return ("BÀI: " + str(muc.get("tenBai") or "") + "\nMÀN: " + str(muc.get("tieuDe") or "") +
            "\nNỘI DUNG MÀN: " + str(muc.get("noiDung") or "")[:900] + "\nHỌC LIỆU CẦN CÓ: " + str(muc.get("moTa") or "") +
            ("\nALT GỢI Ý: " + str(muc["alt"]) if muc.get("alt") else ""))


def ai_lap_so_do(muc, gop_y=""):
    import el_ai
    loi_nhac = ("Bạn vẽ hình cho bài giảng E-learning Vật lí THPT (kiểu hình SGK Việt Nam, có màu nhẹ) bằng các ĐỐI TƯỢNG dưới đây.\n"
                + TU_DIEN + "\n\n" + _ngu_canh(muc)
                + (("\n\nLẦN VẼ TRƯỚC CHƯA ĐẠT, cần sửa: " + gop_y) if gop_y else "")
                + "\n\nYÊU CẦU VẬT LÍ: quỹ đạo vẽ bằng \"duong_cong\" với HÀM đúng dạng (ném ngang: parabol đỉnh tại điểm ném, "
                  "ném xiên: parabol có đỉnh ở giữa); vectơ trọng lực/gia tốc g thẳng đứng hướng xuống; vận tốc tiếp tuyến với quỹ đạo; "
                  "các thành phần vận tốc vẽ song song với trục; nhãn ngắn, không đè lên nhau; mọi thứ nằm trong khung, cách mép ≥ 0,5. "
                  "Không ghi đáp số của câu hỏi lên hình.\n"
                  "Trả về JSON: {\"ve_duoc\": true, \"ly_do\": \"\", \"khung\": [0, 16, 0, 9], \"doiTuong\": [ … ], "
                  "\"alt\": \"mô tả thay thế 1-2 câu cho người khiếm thị\"}. Nếu hình KHÔNG vẽ đúng được bằng các đối tượng trên "
                  "(ảnh thực tế, thiết bị phức tạp, 3D…) thì {\"ve_duoc\": false, \"ly_do\": \"…\"}.")
    return el_ai.goi_ai_json(loi_nhac, nhiet_do=0.2, max_tokens=8192)[0]


def ai_kiem_anh(muc, png, la_so_do):
    import base64
    import el_ai
    yc = ("Đây là HÌNH VẼ vừa tạo cho bài giảng Vật lí. Đối chiếu với mô tả: đủ các vật / trục / vectơ / nhãn cần có, "
          "ĐÚNG VẬT LÍ (dạng quỹ đạo, chiều vectơ g hướng xuống, vận tốc tiếp tuyến…), nhãn đọc được, không chồng chéo."
          if la_so_do else
          "Đây là ẢNH minh hoạ cho bài giảng Vật lí. Kiểm tra ảnh đúng chủ đề mô tả, rõ nét, phù hợp học sinh "
          "(không bạo lực, không quảng cáo, không chữ/hình mờ lớn, không người nổi tiếng).")
    loi_nhac = yc + "\n" + _ngu_canh(muc) + "\nTrả về JSON: {\"khop\": true|false, \"loi\": \"các chỗ sai/thiếu, rỗng nếu khớp\"}."
    kq, _ = el_ai.goi_ai_parts_json([{"inline_data": {"mime_type": "image/png", "data": base64.b64encode(png).decode()}},
                                     {"text": loi_nhac}], nhiet_do=0, max_tokens=2048)
    return bool(kq.get("khop")), str(kq.get("loi") or "")[:400]


def ai_goi_y_anh(muc):
    import el_ai
    loi_nhac = (_ngu_canh(muc) + "\n\nĐây là ẢNH minh hoạ thực tế cho bài giảng. Trả về JSON: {\"tuKhoa\": \"2-5 từ khoá tiếng Anh "
                "để tìm ảnh có giấy phép tự do\", \"moTaAnh\": \"mô tả ảnh cần tạo, 1-2 câu\", \"alt\": \"mô tả thay thế tiếng Việt 1 câu\"}.")
    return el_ai.goi_ai_json(loi_nhac, nhiet_do=0.2, max_tokens=1024)[0]


def web_tim_anh(tu_khoa):
    """(bytes, nguồn/giấy phép) từ Wikimedia Commons / Openverse (bộ tìm của tao_de.py) hoặc None."""
    try:
        import tao_de as TD
    except Exception as e:  # noqa: BLE001 – không có bộ tìm ảnh: bỏ bước web
        print(f"  [bỏ qua] không nạp được bộ tìm ảnh web ({type(e).__name__}).", flush=True)
        return None
    thu = tempfile.mkdtemp()
    for ten, f in (("Wikimedia", TD.anh_wikimedia), ("Openverse", TD.anh_openverse)):
        try:
            kq = f(tu_khoa, thu, "web")
            if kq:
                with open(kq[0], "rb") as fh:
                    return fh.read(), kq[1]
        except Exception as e:  # noqa: BLE001
            print(f"  {ten}: {str(e)[:100]}", flush=True)
    return None


def ai_tao_anh(mo_ta):
    import el_ai
    return el_ai.tao_anh_ai(mo_ta)


CONG_CU = {"lap_so_do": ai_lap_so_do, "kiem_anh": ai_kiem_anh, "goi_y_anh": ai_goi_y_anh,
           "web_tim_anh": web_tim_anh, "tao_anh": ai_tao_anh}


# ============================================================ quy trình
def phan_loai(muc):
    loai = muc.get("loai")
    if loai == "so_do":
        return "ve"
    if loai == "anh":
        return "ve" if RE_SO_DO.search(str(muc.get("moTa") or "")) else "anh"
    return None


def _ve_so_do(muc, cc, phien):
    gop_y = ""
    for lan in range(SO_LAN_VE):
        spec = cc["lap_so_do"](muc, gop_y)
        if not spec.get("ve_duoc", True):
            raise ValueError("không vẽ được bằng code: " + str(spec.get("ly_do") or "")[:200])
        if not spec.get("doiTuong"):
            raise ValueError("AI không trả danh sách đối tượng vẽ")
        png, loi_dt = ve_png(spec)
        khop, gop_y = cc["kiem_anh"](muc, png, True)
        phien.nhat_ky("vẽ " + muc["hlId"], f"lần {lan + 1}: {len(spec['doiTuong'])} đối tượng"
                      + (f", {loi_dt} lỗi" if loi_dt else "") + (" → KHỚP" if khop else " → chưa khớp: " + gop_y))
        if khop:
            return {"du_lieu": png, "cach": "ve_code", "alt": str(spec.get("alt") or ""),
                    "nguon": "Hình do xưởng vẽ bằng code (AI hỗ trợ, đã tự kiểm tra)",
                    "banQuyen": "Tự tạo – dùng tự do trong nhà trường", "ghiChu": f"vẽ {lan + 1} lần"}
    raise ValueError(f"vẽ {SO_LAN_VE} lần vẫn chưa khớp mô tả: {gop_y}")


def _tim_anh(muc, cc, phien, trang_thai):
    gy = cc["goi_y_anh"](muc)
    alt = str(gy.get("alt") or "")
    ly_do = []
    if gy.get("tuKhoa"):
        kq = cc["web_tim_anh"](str(gy["tuKhoa"]))
        if kq:
            png = chuan_anh(kq[0])
            khop, loi = cc["kiem_anh"](muc, png, False)
            if khop:
                return {"du_lieu": png, "cach": "web", "alt": alt, "nguon": kq[1],
                        "banQuyen": "Giấy phép tự do – ghi công theo nguồn", "ghiChu": "từ khoá: " + str(gy["tuKhoa"])[:60]}
            ly_do.append("ảnh web không khớp: " + loi)
    if not trang_thai.get("het_anh_ai"):
        try:
            b = cc["tao_anh"](str(gy.get("moTaAnh") or muc.get("moTa") or ""))
        except HetHanMuc as e:
            trang_thai["het_anh_ai"] = True
            phien.canh_bao("Model tạo ảnh hết hạn mức – các ảnh minh hoạ còn lại để giáo viên tự đưa vào. " + str(e)[:100])
            b = None
        if b:
            png = chuan_anh(b)
            khop, loi = cc["kiem_anh"](muc, png, False)
            if khop:
                return {"du_lieu": png, "cach": "ai_anh", "alt": alt, "nguon": "Ảnh do AI tạo (Gemini) – minh hoạ, không phải ảnh thật",
                        "banQuyen": "Ảnh AI tạo – dùng cho học tập", "ghiChu": "AI tạo ảnh"}
            ly_do.append("ảnh AI không khớp: " + loi)
        else:
            ly_do.append("AI không tạo được ảnh")
    raise ValueError("; ".join(ly_do) or "không tìm/tạo được ảnh")


def tao_hoc_lieu(ds, phien, dong_ho=None, cong_cu=None):
    """ds: [{khoa, manHinh, hlId, loai, moTa, alt, tieuDe, noiDung, tenBai}] -> danh sách kết quả
    {khoa, manHinh, hlId, ok, cach, alt, nguon, banQuyen, ghiChu, loi, du_lieu(bytes nếu ok)}."""
    cc = dict(CONG_CU, **(cong_cu or {}))
    ra, trang_thai, het = [], {}, ""
    ds = list(ds)[:TOI_DA_HOC_LIEU]
    for i, muc in enumerate(ds):
        r = {"khoa": muc["khoa"], "manHinh": muc.get("manHinh"), "hlId": muc.get("hlId"), "ok": False, "loi": ""}
        ra.append(r)
        cach = phan_loai(muc)
        if not cach:
            r["loi"] = "loại học liệu này giáo viên tự đưa vào"
            continue
        if het:
            r["loi"] = het
            continue
        if dong_ho is not None and not dong_ho.con_gio(120):
            r["loi"] = "hết thời gian lượt chạy – bấm tạo lại để làm tiếp"
            continue
        phien.buoc(f"Học liệu {i + 1}/{len(ds)}: {str(muc.get('moTa') or '')[:50]}", 5 + 90 * i // max(1, len(ds)))
        try:
            kq = _ve_so_do(muc, cc, phien) if cach == "ve" else _tim_anh(muc, cc, phien, trang_thai)
            r.update(kq, ok=True)
            if not r.get("alt"):
                r["alt"] = str(muc.get("alt") or muc.get("moTa") or "")[:200]
        except HetHanMuc as e:
            het = "Gemini hết hạn mức – " + str(e)[:120]
            r["loi"] = het
            phien.canh_bao(het)
        except Exception as e:  # noqa: BLE001 – một học liệu lỗi không làm hỏng học liệu khác
            r["loi"] = str(e)[:300]
            phien.canh_bao(f"[{muc.get('manHinh')}] {str(muc.get('moTa') or '')[:50]}: {r['loi']}")
    if het and not any(r["ok"] for r in ra):
        raise HetHanMuc(het)
    return ra
