"""el_bieu_thuc.py – BỘ PHÂN TÍCH BIỂU THỨC AN TOÀN cho mô phỏng tham số (xưởng)

Cùng ngữ pháp với ELPlayer.BieuThuc (player.js) để storyboard được kiểm trước khi xuất bản:
  số (1, 2.5, 1e-3), biến [A-Za-z_][A-Za-z0-9_]*, + - * / ^, ngoặc, dấu trừ một ngôi,
  hàm: sin cos tan asin acos atan sqrt abs ln log exp; hằng: pi, e.
KHÔNG dùng eval. Hàm thuần, không cần khoá.
[18/12/2026] Tạo mới.
"""
import math
import re

HAM = {"sin": math.sin, "cos": math.cos, "tan": math.tan, "asin": math.asin, "acos": math.acos,
       "atan": math.atan, "sqrt": math.sqrt, "abs": abs, "ln": math.log, "log": math.log10, "exp": math.exp}
HANG = {"pi": math.pi, "e": math.e}
MAU_TOKEN = re.compile(r"\s*(?:(\d+(?:\.\d*)?(?:[eE][+-]?\d+)?|\.\d+)|([A-Za-z_][A-Za-z0-9_]*)|(.))")


class LoiBieuThuc(ValueError):
    pass


def tach_token(chuoi):
    ds = []
    for m in MAU_TOKEN.finditer(chuoi or ""):
        so, ten, kt = m.groups()
        if so is not None:
            ds.append(("so", float(so)))
        elif ten is not None:
            ds.append(("ten", ten))
        elif kt is not None:
            if kt.strip() == "":
                continue
            if kt not in "+-*/^(),":
                raise LoiBieuThuc(f"Kí tự không hợp lệ '{kt}'.")
            ds.append(("kt", kt))
    return ds


class _BoDoc:
    def __init__(self, token):
        self.t, self.i = token, 0

    def xem(self):
        return self.t[self.i] if self.i < len(self.t) else (None, None)

    def lay(self, kt=None):
        tk = self.xem()
        if kt is not None and tk != ("kt", kt):
            raise LoiBieuThuc(f"Thiếu '{kt}'.")
        self.i += 1
        return tk

    def bieu_thuc(self):
        nut = self.hang_tu()
        while self.xem() in (("kt", "+"), ("kt", "-")):
            op = self.lay()[1]
            nut = ("op", op, nut, self.hang_tu())
        return nut

    def hang_tu(self):
        nut = self.mot_ngoi()
        while self.xem() in (("kt", "*"), ("kt", "/")):
            op = self.lay()[1]
            nut = ("op", op, nut, self.mot_ngoi())
        return nut

    def mot_ngoi(self):
        # dấu một ngôi yếu hơn ^ :  -2^2 = -(2^2) = -4
        if self.xem() == ("kt", "-"):
            self.lay()
            return ("am", self.mot_ngoi())
        if self.xem() == ("kt", "+"):
            self.lay()
            return self.mot_ngoi()
        return self.mu()

    def mu(self):
        nut = self.nguyen_to()
        if self.xem() == ("kt", "^"):
            self.lay()
            nut = ("op", "^", nut, self.mot_ngoi())  # kết hợp phải, số mũ được có dấu
        return nut

    def nguyen_to(self):
        loai, gt = self.xem()
        if loai == "so":
            self.lay()
            return ("so", gt)
        if loai == "ten":
            self.lay()
            if self.xem() == ("kt", "("):
                if gt not in HAM:
                    raise LoiBieuThuc(f"Hàm không hỗ trợ '{gt}'.")
                self.lay("(")
                tham = self.bieu_thuc()
                self.lay(")")
                return ("ham", gt, tham)
            return ("bien", gt)
        if (loai, gt) == ("kt", "("):
            self.lay()
            nut = self.bieu_thuc()
            self.lay(")")
            return nut
        raise LoiBieuThuc("Biểu thức không đầy đủ." if loai is None else f"Không mong đợi '{gt}'.")


def phan_tich(chuoi):
    if not str(chuoi or "").strip():
        raise LoiBieuThuc("Biểu thức rỗng.")
    if len(chuoi) > 300:
        raise LoiBieuThuc("Biểu thức quá dài.")
    bd = _BoDoc(tach_token(chuoi))
    cay = bd.bieu_thuc()
    if bd.i != len(bd.t):
        raise LoiBieuThuc(f"Thừa '{bd.t[bd.i][1]}'.")
    return cay


def ds_bien(cay, ra=None):
    ra = set() if ra is None else ra
    if cay[0] == "bien" and cay[1] not in HANG:
        ra.add(cay[1])
    for c in cay[1:]:
        if isinstance(c, tuple):
            ds_bien(c, ra)
    return ra


def tinh(cay, bien):
    k = cay[0]
    if k == "so":
        return cay[1]
    if k == "bien":
        if cay[1] in bien:
            return float(bien[cay[1]])
        if cay[1] in HANG:
            return HANG[cay[1]]
        raise LoiBieuThuc(f"Biến chưa định nghĩa '{cay[1]}'.")
    if k == "am":
        return -tinh(cay[1], bien)
    try:
        if k == "ham":
            return float(HAM[cay[1]](tinh(cay[2], bien)))
        a, b = tinh(cay[2], bien), tinh(cay[3], bien)
        op = cay[1]
        if op == "+":
            return a + b
        if op == "-":
            return a - b
        if op == "*":
            return a * b
        if op == "/":
            return a / b if b != 0 else (math.nan if a == 0 else math.copysign(math.inf, a))
        return math.pow(a, b)
    except ValueError:      # miền xác định (sqrt âm, log 0...) -> NaN như Math.* của JS
        return math.nan
    except OverflowError:
        return math.inf


def tinh_chuoi(chuoi, bien):
    return tinh(phan_tich(chuoi), bien)
