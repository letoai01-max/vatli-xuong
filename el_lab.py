"""el_lab.py – AI VIRTUAL LAB (Quy hoạch module 04): phòng thí nghiệm ảo theo tham số (việc el_lab, xưởng GitHub Actions)

Tương tác "phong_thi_nghiem" do player vẽ bằng canvas: thanh trượt tham số → hoạt hình vật theo CÔNG THỨC x(t), y(t)
→ bảng số liệu mỗi lần chạy → đồ thị số liệu so với đường lí thuyết → nhiệm vụ Dự đoán – Quan sát – Giải thích – Kết luận.
  1. MAU_NEM_NGANG: mẫu dựng sẵn (bài kiểm thử mẫu của Quy hoạch mục 14.3) – không cần AI.
  2. kiem_lab(tt): kiểm NGHIÊM mọi biểu thức trên toàn miền tham số (tổ hợp min/mặc định/max): parse an toàn (el_bieu_thuc),
     tKetThuc > 0, toạ độ hữu hạn, đại lượng đo hữu hạn; dự đoán đúng 1 phương án; đồ thị trỏ đúng tham số/đại lượng.
  3. tao_lab(...): Gemini chọn màn phù hợp + viết cấu hình; sai -> gửi lỗi cho AI sửa 1 lần; vẫn sai -> không dùng.
[18/12/2026] Tạo mới (v2.0).
"""
import itertools
import json
import math
import re

from el_chung import HetHanMuc, an_toan

MAU_NEM_NGANG = {
    "loai": "phong_thi_nghiem", "cauHoi": "Khảo sát tầm xa của vật ném ngang theo độ cao và vận tốc ban đầu.",
    "thamSo": [{"kyHieu": "h", "ten": "Độ cao ném", "donVi": "m", "min": 5, "max": 45, "buoc": 5, "macDinh": 20},
               {"kyHieu": "v0", "ten": "Vận tốc ban đầu", "donVi": "m/s", "min": 2, "max": 20, "buoc": 1, "macDinh": 10}],
    "hangSo": {"g": 9.8},
    "nen": [{"kieu": "mat_dat"}, {"kieu": "cot", "x": "0", "y": "0", "cao": "h", "rong": "1.5"}],
    "vat": [{"ten": "Vật", "x": "v0*t", "y": "h-0.5*g*t^2", "tKetThuc": "sqrt(2*h/g)", "mau": "cam", "vet": True,
             "vecto": [{"dx": "v0", "dy": "0", "tiLe": 0.35, "nhan": "vx", "mau": "luc"},
                       {"dx": "0", "dy": "-g*t", "tiLe": 0.35, "nhan": "vy", "mau": "luc"}]}],
    "doDac": [{"ten": "Thời gian rơi", "bieuThuc": "sqrt(2*h/g)", "donVi": "s"},
              {"ten": "Tầm xa L", "bieuThuc": "v0*sqrt(2*h/g)", "donVi": "m"}],
    "doThi": {"thamSo": "h", "doDac": 1},
    "nhiemVu": {"duDoan": {"cauHoi": "Giữ nguyên $v_0$, tăng độ cao $h$ lên 4 lần thì tầm xa $L$ thay đổi thế nào?",
                           "luaChon": [{"noiDung": "Tăng 4 lần", "dung": False}, {"noiDung": "Tăng 2 lần", "dung": True},
                                       {"noiDung": "Không đổi", "dung": False}, {"noiDung": "Giảm 2 lần", "dung": False}],
                           "giaiThich": "$L = v_0\\sqrt{2h/g}$ nên $L$ tỉ lệ với $\\sqrt{h}$: $h$ tăng 4 lần thì $L$ tăng 2 lần."},
                "ketLuan": "Tầm xa tỉ lệ thuận với $v_0$ và với căn bậc hai của độ cao $h$; thời gian rơi chỉ phụ thuộc $h$."},
    "tocDo": 1, "gioiHanMoHinh": "Bỏ qua sức cản không khí; lấy g = 9,8 m/s².",
}
KY_HIEU = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")


def kiem_lab(tt):
    """Trả danh sách lỗi (rỗng = hợp lệ)."""
    import el_bieu_thuc as BT
    loi = []
    ts = tt.get("thamSo") or []
    if not 1 <= len(ts) <= 4:
        loi.append("Phòng thí nghiệm cần 1–4 tham số điều khiển.")
    mien = {}
    for p in ts:
        k = str(p.get("kyHieu") or "")
        if not KY_HIEU.match(k) or k == "t":
            loi.append(f"Kí hiệu tham số '{k}' không hợp lệ.")
            continue
        try:
            mn, mx, md = float(p["min"]), float(p["max"]), float(p.get("macDinh", p["min"]))
            if not (mn < mx and mn <= md <= mx and float(p.get("buoc") or 1) > 0):
                raise ValueError
            mien[k] = (mn, md, mx)
        except (KeyError, TypeError, ValueError):
            loi.append(f"Miền giá trị tham số {k} không hợp lệ.")
    hs = {}
    for k, v in (tt.get("hangSo") or {}).items():
        try:
            hs[str(k)] = float(v)
        except (TypeError, ValueError):
            loi.append(f"Hằng số {k} không phải số.")
    vat = tt.get("vat") or []
    if not vat:
        loi.append("Chưa có vật chuyển động.")
    cay = {}

    def p_(s, ten):
        try:
            c = BT.phan_tich(str(s))
        except ValueError as e:
            loi.append(f"Biểu thức {ten} lỗi: {e}")
            return None
        cho_phep = set(mien) | set(hs) | {"t"}
        la = [b for b in BT.ds_bien(c) if b not in cho_phep]
        if la:
            loi.append(f"Biểu thức {ten} dùng kí hiệu chưa khai báo: {', '.join(sorted(set(la)))}")
            return None
        return c
    for i, v in enumerate(vat):
        cay[("v", i)] = [p_(v.get("x", ""), f"x của vật {i + 1}"), p_(v.get("y", ""), f"y của vật {i + 1}"),
                         p_(v.get("tKetThuc", ""), f"thời gian kết thúc vật {i + 1}"),
                         [(p_(a.get("dx", "0"), "vectơ dx"), p_(a.get("dy", "0"), "vectơ dy")) for a in (v.get("vecto") or [])]]
    dd = tt.get("doDac") or []
    if not dd:
        loi.append("Cần ít nhất 1 đại lượng đo.")
    cay_dd = [p_(d.get("bieuThuc", ""), f"đại lượng '{d.get('ten', '')}'") for d in dd]
    if loi:
        return loi
    # đánh giá trên tổ hợp min/mặc định/max
    for to_hop in itertools.product(*[mien[k] for k in mien]):
        b = dict(hs, **dict(zip(mien, to_hop)))
        for i, (cx, cy, ctk, cvt) in ((k[1], cay[k]) for k in cay):
            try:
                tk = BT.tinh(ctk, dict(b, t=0))
            except (ValueError, ZeroDivisionError, OverflowError):
                tk = float("nan")
            if not (isinstance(tk, (int, float)) and math.isfinite(tk) and tk > 0):
                loi.append(f"Vật {i + 1}: thời gian kết thúc không dương/không xác định khi {dict(zip(mien, to_hop))}.")
                return loi
            for k in range(0, 11):
                bb = dict(b, t=tk * k / 10)
                try:
                    xs = [BT.tinh(cx, bb), BT.tinh(cy, bb)] + [BT.tinh(c, bb) for cc in cvt for c in cc]
                except (ValueError, ZeroDivisionError, OverflowError) as e:
                    loi.append(f"Vật {i + 1}: không tính được toạ độ/vectơ ({e}).")
                    return loi
                if not all(isinstance(x, (int, float)) and math.isfinite(x) for x in xs):
                    loi.append(f"Vật {i + 1}: toạ độ/vectơ không hữu hạn tại t = {bb['t']:.2f}.")
                    return loi
        for j, c in enumerate(cay_dd):
            try:
                v = BT.tinh(c, dict(b, t=0))
            except (ValueError, ZeroDivisionError, OverflowError):
                v = float("nan")
            if not (isinstance(v, (int, float)) and math.isfinite(v)):
                loi.append(f"Đại lượng '{dd[j].get('ten', '')}' không xác định khi {dict(zip(mien, to_hop))}.")
                return loi
    dt = tt.get("doThi") or {}
    if dt and (dt.get("thamSo") not in mien or not 0 <= int(dt.get("doDac") or 0) < len(dd)):
        loi.append("Đồ thị trỏ tới tham số/đại lượng không tồn tại.")
    du = ((tt.get("nhiemVu") or {}).get("duDoan") or {})
    if du:
        lc = du.get("luaChon") or []
        if not (2 <= len(lc) <= 5 and sum(1 for c in lc if c.get("dung")) == 1 and du.get("cauHoi")):
            loi.append("Dự đoán cần câu hỏi, 2–5 lựa chọn và đúng 1 lựa chọn đúng.")
    return loi


def ai_viet_lab(ds_man, ten_bai, gop_y=""):
    import el_ai
    loi_nhac = ("Bạn thiết kế PHÒNG THÍ NGHIỆM ẢO cho bài giảng Vật lí THPT \"" + str(ten_bai) + "\". Chọn MỘT màn phù hợp nhất "
                "(hiện tượng có đại lượng đo được phụ thuộc tham số) và viết cấu hình theo đúng mẫu JSON sau (mẫu là bài Ném ngang):\n"
                + json.dumps(MAU_NEM_NGANG, ensure_ascii=False) +
                "\nQUY TẮC: vật chuyển động theo công thức ĐÚNG VẬT LÍ của bài (x, y theo t, đơn vị SI, trục y hướng lên, mặt đất y = 0); "
                "tKetThuc là lúc vật dừng/chạm đất; đại lượng đo là công thức lí thuyết; biểu thức chỉ dùng số, tham số, hằng số, t, "
                "+ - * / ^ ( ), sqrt sin cos tan exp ln pi; nhiệm vụ dự đoán có đúng 1 lựa chọn đúng và giải thích.\n"
                "CÁC MÀN: " + json.dumps([{"id": m["manHinh"], "tieuDe": m.get("tieuDe", ""), "noiDung": str(m.get("noiDung") or "")[:300]} for m in ds_man],
                                         ensure_ascii=False) +
                (("\nLẦN TRƯỚC LỖI, cần sửa: " + gop_y) if gop_y else "") +
                "\nTrả về JSON: {\"sauMan\": \"id màn đặt phòng thí nghiệm ngay sau\", \"ten\": \"…\", \"tieuDe\": \"…\", "
                "\"noiDung\": \"hướng dẫn ngắn\", \"tuongTac\": {…cấu hình…}} hoặc {\"phuHop\": false} nếu bài không có hiện tượng mô phỏng được.")
    return el_ai.goi_ai_json(loi_nhac, nhiet_do=0.2, max_tokens=8192)[0]


CONG_CU = {"viet": ai_viet_lab}


def tao_lab(ds_man, ts, phien, cong_cu=None):
    """-> {"ok": bool, "sauMan", "man": {...}, "loi"}."""
    cc = dict(CONG_CU, **(cong_cu or {}))
    if ts.get("mau") == "nem_ngang":
        return {"ok": True, "sauMan": ts.get("sauMan", ""), "man": {"ten": "Phòng thí nghiệm: Ném ngang", "tieuDe": "Thí nghiệm ảo: tầm xa vật ném ngang",
                                                                     "noiDung": "Dự đoán, chạy thí nghiệm với các độ cao khác nhau, rồi đối chiếu đồ thị.",
                                                                     "tuongTac": json.loads(json.dumps(MAU_NEM_NGANG))}}
    gop_y = ""
    hop_le = {m["manHinh"] for m in ds_man}
    for lan in range(2):
        phien.buoc(f"AI thiết kế phòng thí nghiệm ảo (lần {lan + 1})", 20 + 30 * lan)
        try:
            kq = cc["viet"](ds_man, ts.get("tenBai", ""), gop_y)
        except HetHanMuc:
            raise
        if kq.get("phuHop") is False:
            return {"ok": False, "loi": "AI thấy bài không có hiện tượng phù hợp để làm thí nghiệm ảo."}
        from el_storyboard import sua_khoa
        tt = dict(an_toan("sua_khoa", lambda: sua_khoa(kq.get("tuongTac") or {}), kq.get("tuongTac") or {}), loai="phong_thi_nghiem")
        loi = kiem_lab(tt)
        if kq.get("sauMan") not in hop_le:
            loi.append("sauMan không phải id màn có trong bài.")
        if not loi:
            return {"ok": True, "sauMan": kq["sauMan"], "man": {"ten": str(kq.get("ten") or "Phòng thí nghiệm ảo")[:80],
                                                                 "tieuDe": str(kq.get("tieuDe") or "")[:160], "noiDung": str(kq.get("noiDung") or "")[:600],
                                                                 "tuongTac": tt}}
        gop_y = "; ".join(loi[:6])
        phien.nhat_ky("phòng thí nghiệm", f"lần {lan + 1} lỗi: {gop_y}")
    return {"ok": False, "loi": "Cấu hình AI viết chưa hợp lệ sau 2 lần: " + gop_y}
