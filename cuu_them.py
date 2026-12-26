"""
cuu_them.py – CỨU CÂU "LOẠI" TỰ ĐỘNG THÊM. Dùng bởi duyet_cau.py (bước 3).   [viết lại 26/12/2026]

Bản gốc 24/11 không còn trong kho mã; tệp này viết lại theo đúng các chỗ duyet_cau.py đang gọi và mô tả ở đầu duyet_cau.py.
MỌI CỜ MẶC ĐỊNH TẮT → xưởng chạy y như khi chưa có tệp này. CUU_THEM=true bật tất cả; đặt CUU_xxx=false để tắt riêng từng bậc
(hoặc chỉ bật riêng CUU_xxx=true). Đặt ở env của .github/workflows/duyet_cau.yml.

  CUU_SO_MANH        đọc số mạnh hơn: 2,5.10^-3 · 2.5e-3 · 1.234,5 · 10⁻³
  CUU_SO_SANH_MOI    HDC và máy giải chỉ khác đơn vị (5 cm ↔ 0,05 m) hoặc chỉ khác g (10 ↔ 9,8) → coi là khớp, rồi theo đúng luật cũ
  CUU_SO_LIEU_LAN2   "số liệu chưa có trong bản lưu": đọc lại đề gốc lần 2 bằng model khác; lần 2 không thấy lệch thì bỏ cờ
  CUU_GIAI_LAI       thêm một phiếu Gemini giải lại từ đầu (có chạy code)
  CUU_TRONG_TAI      thêm một phiếu trọng tài: xét các đáp án đang tranh chấp (không nói đáp án nào của ai)
  CUU_DEM_PA         đếm cả nhãn A/ A- (A) [A], chỉ khi đủ chuỗi A→B→C→D
  CUU_TRUNG_HINH     trùng chữ, cùng file nhưng hình khác nhau → không coi là trùng
  CUU_TRUNG_GOC      câu Loại vì trùng một câu mà chính câu đó đã bị Loại → duyệt lại
  CUU_LOAI_BAC2      duyệt lại một lần nữa câu Loại vì bất đồng đáp án / lệch số liệu
  CUU_THONG_KE       tab ThongKeLoai: số câu Loại theo lí do, mỗi ngày một dòng
  CUU_DO_CHINH_XAC   mỗi tuần thử trên câu giáo viên đã duyệt (duyet_cau.do_chinh_xac); tụt thì tự tắt các bậc cứu

CỔNG CHẤT LƯỢNG KHÔNG NỚI: thêm phiếu chỉ thắng khi ≥ 3 phiếu, hơn nhóm sau ≥ 2, có Gemini VÀ (HDC gốc hoặc Groq/OpenRouter), trong đó ít nhất
2 phiếu không phải trọng tài (trọng tài đã nhìn thấy các đáp án nên không độc lập). Muốn khác HDC gốc phải ≥ 4 phiếu.
Không import duyet_cau (nó đang chạy dưới tên __main__); các hàm cần dùng được truyền qua ctx. Kiểm thử: kiem_thu_cuu_them.py.
"""
import hashlib, json, os, re
from urllib.parse import unquote

try:
    import cuu_nghi_van as CN
except Exception:
    CN = None

TAT_TAM = False          # duyet_cau đặt True khi tab DoChinhXac báo TAT
_BAT = ("true", "1", "yes", "on", "bat", "bật")
_TAT = ("false", "0", "no", "off", "tat", "tắt")


def bat(ten, anh_huong=True):
    """Cờ có bật không. anh_huong=True: bậc có thể đổi kết quả duyệt → tắt theo TAT_TAM; False: chỉ thống kê / đo."""
    if anh_huong and TAT_TAM:
        return False
    v = os.environ.get(ten, "").strip().lower()
    if v in _BAT: return True
    if v in _TAT: return False
    return os.environ.get("CUU_THEM", "").strip().lower() in _BAT


# ============================== ĐỌC SỐ ==============================
_MU = str.maketrans("⁰¹²³⁴⁵⁶⁷⁸⁹⁻⁺", "0123456789-+")
_RE_MU = re.compile(r"(?<![\d.,])([-+]?\d+(?:[.,]\d+)?)?\s*(\\cdot|\\times|[.·×x*∙])?\s*10\s*\^\s*\{?\s*([-+]?\d+)\s*\}?")
_RE_E = re.compile(r"(?<![\d.,A-Za-z])([-+]?\d+(?:[.,]\d+)?)[eE]([-+]?\d+)(?![\d.,])")
_RE_NGHIN = re.compile(r"(?<![\d.,])([-+]?)(\d{1,3})((?:\.\d{3})+)(,\d+)?(?![\d.,])|(?<![\d.,])([-+]?)(\d{1,3})((?:,\d{3})+)(\.\d+)?(?![\d.,])")


def _sach(s):
    t = str(s or "").replace("−", "-").replace("–", "-").replace("{,}", ",").replace("{.}", ".")
    ds = [d for d in re.findall(r"(?i)đáp\s*số\s*[:=]?([^\n]*)", t) if re.search(r"\d", d)]       # như _lay_so_goc: lấy số sau "Đáp số" cuối cùng
    if ds: t = ds[-1]
    t = re.sub(r"[⁰¹²³⁴⁵⁶⁷⁸⁹⁻⁺]+", lambda m: "^" + m.group(0).translate(_MU), t)
    return t.replace("$", " ").replace("\\,", " ").replace("\\ ", " ")


def _f(s):
    return float(str(s).replace(",", "."))


def cac_cach_doc(s):
    """Các giá trị có thể có của con số đầu tiên. Phần tử đầu là cách đọc chính. [] nếu không có số."""
    t = _sach(s)
    dau = re.search(r"\d", t)
    if not dau: return []
    ung = []
    for re_, f in ((_RE_MU, lambda m: None if (m.group(1) is None) != (m.group(2) is None) else (_f(m.group(1)) if m.group(1) else 1.0) * 10.0 ** int(m.group(3))),
                   (_RE_E, lambda m: _f(m.group(1)) * 10.0 ** int(m.group(2)))):
        m = re_.search(t)
        if m and re.search(r"\d", t[:m.end()]).start() >= m.start() and abs(int(m.group(m.lastindex))) <= 40:   # chỉ khi là con số ĐẦU TIÊN
            v = f(m)
            if v is not None: return [v]
    m = _RE_NGHIN.search(t)
    if m and dau.start() >= m.start():
        d, a, b, c = (m.group(1), m.group(2), m.group(3), m.group(4)) if m.group(2) else (m.group(5), m.group(6), m.group(7), m.group(8))
        nghin = float((d or "") + a + re.sub(r"[.,]", "", b) + ("." + c[1:] if c else ""))
        if c or len(re.findall(r"[.,]", b)) > 1: return [nghin]                       # 1.234,5 · 1.234.567: chỉ có một cách đọc
        ung = [_f((d or "") + a + b), nghin]                                          # 1.234: thập phân (cách cũ) hoặc một nghìn hai trăm…
    if not ung:
        m = re.search(r"[-+]?\d+(?:[.,]\d+)?", re.sub(r"\s", "", t))
        ung = [_f(m.group(0))]
    return ung


def lay_so_manh(s):
    v = cac_cach_doc(s)
    return v[0] if v else float("nan")


def _gan(p, q, ss):
    return abs(p) < 1e-9 if q == 0 else abs(p - q) <= ss * abs(q)


def khop_so(a, b, sai_so):
    """True/False theo mọi cách đọc; None khi không bên nào có dạng đặc biệt → duyet_cau dùng cách so cũ."""
    x, y = cac_cach_doc(a), cac_cach_doc(b)
    if not x or not y: return None
    return any(_gan(p, q, sai_so) for p in x for q in y)


# ============================== ĐƠN VỊ, g = 10 ↔ 9,8 ==============================
_U = None
def _don_vi():
    global _U
    if _U is None:
        try:
            import pint
            _U = pint.UnitRegistry(autoconvert_offset_to_baseunit=False)
        except Exception:
            _U = False
    return _U


def _doc_don_vi(s):
    """Đơn vị đứng ngay sau con số trong đáp án, vd "Đáp số: 2,5.10^-3 m" → m. '' nếu không có / không hiểu."""
    t = re.sub(r"\\(?:text|mathrm|mathbf)\s*\{([^{}]*)\}", r" \1 ", _sach(s))
    t = re.sub(r"\\(?:Omega|Ω)", "Ω", t).replace("\\mu", "μ").replace("^{", "^").replace("}", "")
    m = None
    for re_ in (_RE_MU, _RE_E):
        m = m or re_.search(t)
    m = m or re.search(r"\d+(?:[.,]\d+)*", t)
    if not m: return ""
    duoi = t[m.end():].strip().rstrip(".;,)")
    m2 = re.match(r"[A-Za-zΩμµ°][A-Za-zΩμµ°\d²³^/.·*\-]*", duoi)
    return m2.group(0) if m2 and len(m2.group(0)) <= 14 else ""


def _dai_luong(so, dv):
    U = _don_vi()
    if not U or not dv: return None
    s = dv.replace("²", "^2").replace("³", "^3").replace("Ω", "ohm").replace("μ", "u").replace("µ", "u").replace("·", "*")
    s = re.sub(r"(?<=[A-Za-z])\.(?=[A-Za-z])", "*", s)
    if "°" in s or s in ("C", "F"): return U.Quantity(so, "coulomb" if s == "C" else "farad") if s in ("C", "F") else None       # °C, độ: không đổi
    try:
        return U.Quantity(so, U.parse_units(s))
    except Exception:
        return None


_RE_G = re.compile(r"(?<![A-Za-z])g\s*=|gia tốc (?:rơi tự do|trọng trường)", re.I)
_RE_ROI = re.compile(r"(?i)rơi|ném|trọng lực|trọng lượng|thế năng|con lắc|mặt phẳng nghiêng|thẳng đứng|nâng|kéo lên|áp suất|cột nước|cột chất lỏng")


def so_sanh_moi(hdc, may, dv_may, noi_dung, ss):
    """Lí do khớp (chuỗi) khi hai đáp số thật ra bằng nhau, '' nếu vẫn khác.
    Đổi đơn vị chỉ khi đọc được đơn vị CẢ HAI bên và cùng thứ nguyên. g 10 ↔ 9,8 chỉ khi đề không cho g và câu có dính trọng lực."""
    x, y = cac_cach_doc(hdc), cac_cach_doc(may)
    if not x or not y: return ""
    dv_h = _doc_don_vi(hdc)
    p, q = _dai_luong(x[0], dv_h), _dai_luong(y[0], str(dv_may or "").strip() or _doc_don_vi(may))
    if p is not None and q is not None:
        try:
            if p.dimensionality != q.dimensionality: return ""
            a, b = p.to_base_units().magnitude, q.to_base_units().magnitude
        except Exception:
            return ""
        if _gan(b, a, ss) and not _gan(y[0], x[0], ss): return "chỉ khác đơn vị (%s ↔ %s %s)" % (str(hdc).strip()[:30], str(may).strip()[:20], dv_may or "")
    else:
        a, b = x[0], y[0]
    if a and b and a * b > 0 and not _RE_G.search(noi_dung or "") and _RE_ROI.search(noi_dung or ""):
        ti = abs(a / b)
        if any(abs(ti - r) <= 0.003 for r in (10 / 9.8, 9.8 / 10, 10 / 9.81, 9.81 / 10)): return "chỉ khác g = 10 và g = 9,8 m/s² (đề không cho g)"
    return ""


# ============================== PHƯƠNG ÁN, TRÙNG, HÌNH ==============================
def dem_nhan_rong(loai, noi_dung, phuong_an):
    """4 nếu có đủ chuỗi nhãn A→B→C→D (a→b→c→d) theo đúng thứ tự, kể cả A/ A- (A) [A]; thiếu một nhãn → 0."""
    bang = "ABCD" if loai == "TN" else "abcd"
    for t in (str(phuong_an or ""), str(noi_dung or "") + "\n" + str(phuong_an or "")):
        vt = 0
        for ch in bang:
            m = re.compile(r"(?:^|[\s;.,])(?:[(\[]\s*%s\s*[)\]]|[*_$]*%s[*_$]*\s*(?:[.):/]|[-–](?=\s)))\s*(?=\S)" % (ch, ch)).search(t, vt)
            if not m: break
            vt = m.end()
        else:
            return 4
    return 0


def _dau_van_anh(u):
    ten = unquote(u.split("?")[0].split("#")[0]).rsplit("/", 1)[-1]
    try:
        with open(os.path.join("images", ten), "rb") as f:
            return hashlib.md5(f.read()).hexdigest()              # cùng nội dung dù khác tên tệp
    except OSError:
        return ten


def khac_hinh(link_a, link_b, cung_file):
    """Cùng file gốc, cả hai câu đều có hình và không chung hình nào."""
    a, b = ({_dau_van_anh(u) for u in re.split(r"[,;\s]+", str(l or "")) if u} for l in (link_a, link_b))
    return bool(cung_file and a and b and not a & b)


def trung_voi_cau_bi_loai(doan, tt_cua):
    m = re.search(r"Trùng hẳn câu\s+([^\s;|]+)", str(doan or ""))
    return bool(m and str(tt_cua.get(m.group(1), "")).strip() == "Loại")


def loai_cuu_duoc_bac2(doan):
    """Câu Loại đáng thử thêm một lần: bất đồng đáp án, lệch số liệu, khác đơn vị; thiếu phương án chỉ khi bật CUU_DEM_PA."""
    d = str(doan or "")
    if re.search(r"Ngoài chương trình|Lỗi nội dung|Trùng hẳn|quá ngắn", d): return False
    if re.search(r"Thiếu phương án|Thiếu ý", d): return bat("CUU_DEM_PA")
    return bool(re.search(r'chưa thống nhất|HDC gốc|Đáp số HDC|Chỉ có HDC|Không có HDC|Máy giải|Đáp án "|số liệu chưa có|Đơn vị không cùng', d))


# ============================== CỨU MỘT NHÓM CÂU ==============================
LI_DO_SO_LIEU = "Đọc lại đề gốc thấy số liệu chưa có"
LI_DO_SO_SANH = ("Đáp số HDC", "HDC gốc ", "Không có HDC; hai lời giải", "Đơn vị không cùng")


def _bo_li_do(x, bo, ghi):
    x["nghi_van"] = [n for n in x["nghi_van"] if n not in bo]
    x["bat_dong"] = [n for n in x["bat_dong"] if n not in bo]
    x["ghi_chu"].append("[cứu] " + ghi)


def _dang(ctx, x):
    loai = ctx["loai_dang"](x["dang"])
    return loai, ("TLN" if loai == "TL" else loai)


def _ghi_dap_an(ctx, x, loai, lss, thang):
    if not x["dap_an"] or not ctx["khop"](lss, thang, x["dap_an"], ctx["ss"]):
        x["sua"]["dap_an"] = "Đáp số: %s" % thang if loai == "TL" else thang


def _cuu_so_sanh(ctx, x):
    loai, lss = _dang(ctx, x)
    if lss != "TLN" or not x["bat_dong"] or not all(str(l).startswith(LI_DO_SO_SANH) for l in x["bat_dong"]): return False
    g2, g4, bc = x.get("g2") or {}, x.get("g4") or {}, x.get("bc") or {}
    if str(g4.get("tu_tin", "")).lower().startswith("thấp") or not bc.get("may"): return False
    co_hdc = bool(bc.get("hdc"))
    goc = str(g2.get("dap_an_hdc") if co_hdc else g2.get("tu_giai") or "")
    ly = so_sanh_moi(goc, bc["may"], g4.get("don_vi"), x["noi_dung"], ctx["ss"])
    if not ly: return False
    ref = bc["hdc"] if co_hdc else bc.get("tu")
    if not ref: return False
    if ctx["GROQ_CHE_DO"] == "chan" and bc.get("gq") and not ctx["khop"](lss, bc["gq"], ref, ctx["ss"]): return False
    if not co_hdc and x["dap_an"] and not ctx["khop"](lss, ref, x["dap_an"], ctx["ss"]): return False       # luật cũ: không HDC mà khác đáp án đã ghi → không tự duyệt
    _bo_li_do(x, list(x["bat_dong"]), "%s và máy giải khớp nhau, %s" % ("HDC gốc" if co_hdc else "Lời giải lập luận", ly))
    _ghi_dap_an(ctx, x, loai, lss, ref)
    return True


def _doc_van(data):
    return "".join(p.get("text", "") for p in ((data.get("candidates") or [{}])[0].get("content") or {}).get("parts", []))


def _goi_giai(ctx, ds, loi_dau, tranh_cai=None):
    """Gọi Gemini (có chạy code) cho ≤ 8 câu một lần → {mã: kết quả thô}."""
    kq = {}
    for k in range(0, len(ds), 8):
        if not ctx["con_gio"](300): break
        lo = ds[k:k + 8]
        du_lieu = [dict({"ma_cau": x["ma"], "dang": x["dang"], "noi_dung": x["noi_dung"][:1500], "phuong_an": x["phuong_an"][:800]},
                        **({"cac_dap_an_dang_tranh_cai": tranh_cai[x["ma"]]} if tranh_cai else {})) for x in lo]
        loi = (loi_dau + " BẮT BUỘC dùng công cụ chạy code Python cho mọi phép tính số.\nCUỐI CÙNG trả về MỘT khối ```json``` là mảng: "
               "[{\"ma_cau\": \"…\", \"phuong_an_dung\": [\"B\"], \"y_ds\": {\"a\": \"Đ\", \"b\": \"S\", \"c\": \"Đ\", \"d\": \"S\"}, \"dap_so\": 2.02, \"don_vi\": \"s\", "
               "\"tu_tin\": \"cao|vừa|thấp\"}] (bỏ trường không dùng; dap_so là số, dấu chấm thập phân).\nCÁC CÂU:\n" + json.dumps(du_lieu, ensure_ascii=False))
        data, _ = ctx["goi_gemini"]({"contents": [{"role": "user", "parts": [{"text": loi}]}], "tools": [{"code_execution": {}}],
                                     "generationConfig": {"temperature": 0.5, "maxOutputTokens": 30000}},
                                    sorted(ctx["cac_model"], key=lambda m: "lite" in m))
        for g in ctx["json_cuoi"](_doc_van(data)) or []:
            if isinstance(g, dict) and g.get("ma_cau") and not str(g.get("tu_tin", "")).lower().startswith("thấp"): kq[str(g["ma_cau"])] = g
    return kq


def _bo_phieu(ctx, x):
    loai, lss = _dang(ctx, x)
    phieu = {k: v for k, v in (x.get("bc") or {}).items() if v}
    kq = CN.bo_phieu(lss, phieu, ctx["khop"], ctx["ss"], bat_buoc="", toi_thieu=3, cach_biet=2)
    if not kq: return False
    thang, nguon = kq
    if not any(n in ("tu", "may", "lai") for n in nguon) or not any(n == "hdc" or n.startswith("gq") for n in nguon): return False
    if sum(n != "trong_tai" for n in nguon) < 2 or (phieu.get("hdc") and "hdc" not in nguon and len(nguon) < 4): return False
    cu = list(x["bat_dong"])
    _bo_li_do(x, cu, "Thêm phiếu: %s (%d phiếu: %s)%s – trước đó: %s" % (
        thang, len(nguon), ", ".join(nguon), " khác HDC gốc" if phieu.get("hdc") and "hdc" not in nguon else "", " | ".join(cu)[:200]))
    _ghi_dap_an(ctx, x, loai, lss, thang)
    return True


def cuu_file(ds, tep, ctx):
    """Trả {"code", "phieu", "lan2"} = số câu mỗi bậc xử lí được. HetHanMuc ném lên cho duyet_cau xử lí; kết quả đã cứu trước đó được giữ."""
    tk = {"code": 0, "phieu": 0, "lan2": 0}
    con = lambda: [x for x in ds if x["bat_dong"] and not x["loi_nang"] and not x["hoan"]]
    if bat("CUU_SO_SANH_MOI"):
        tk["code"] = sum(1 for x in con() if _cuu_so_sanh(ctx, x))                    # 0 lượt AI nên làm trước
    if bat("CUU_SO_LIEU_LAN2") and tep and ctx["con_gio"](300):
        lech = [x for x in con() if any(str(l).startswith(LI_DO_SO_LIEU) for l in x["bat_dong"])][:ctx["toi_da"]]
        if lech:
            doc = ctx["tang3"](tep, lech, [m for m in ctx["cac_model"] if "lite" not in m] or ctx["cac_model"])       # lần 1 dùng model lite
            for x in lech:
                so = doc.get(x["ma"])
                if so and not ctx["so_lieu_lech"](x, so):
                    _bo_li_do(x, [l for l in x["bat_dong"] if str(l).startswith(LI_DO_SO_LIEU)], "Đọc lại đề gốc lần 2 (model khác): số liệu trong bản lưu đủ")
                    tk["lan2"] += 1
    if CN and (bat("CUU_GIAI_LAI") or bat("CUU_TRONG_TAI")):
        ung = [x for x in con() if not x["co_hinh"] and x.get("bc") and all(CN.li_do_giai_duoc(l) for l in x["bat_dong"])][:ctx["toi_da"]]
        xong = set()
        if ung and bat("CUU_GIAI_LAI"):
            kq = _goi_giai(ctx, ung, "Bạn là giáo viên Vật lí. GIẢI LẠI TỪ ĐẦU từng câu bằng hai cách khác nhau nếu được, kiểm thứ nguyên và độ lớn rồi mới chốt.")
            for x in ung:
                loai, lss = _dang(ctx, x)
                d = ctx["dap_an_may"](loai, kq.get(x["ma"]))
                if d: x["bc"]["lai"] = ctx["chuan"](lss, d)
                if _bo_phieu(ctx, x): xong.add(x["ma"])
        ung = [x for x in ung if x["ma"] not in xong]
        if ung and bat("CUU_TRONG_TAI"):
            tc = {x["ma"]: sorted({v for v in x["bc"].values() if v}) for x in ung}         # xếp theo chữ, không lộ nguồn
            ung = [x for x in ung if len(tc[x["ma"]]) > 1]
            kq = _goi_giai(ctx, ung, "Bạn là trọng tài chuyên môn Vật lí. Mỗi câu có vài đáp án đang tranh cãi, có thể KHÔNG đáp án nào đúng. Tự giải câu đó, "
                           "chỉ ra đáp án đúng; không chắc thì đặt tu_tin là thấp.", tc) if ung else {}
            for x in ung:
                loai, lss = _dang(ctx, x)
                d = ctx["dap_an_may"](loai, kq.get(x["ma"]))
                if d: x["bc"]["trong_tai"] = ctx["chuan"](lss, d)
                if _bo_phieu(ctx, x): xong.add(x["ma"])
        tk["phieu"] = len(xong)
    return tk


# ============================== ĐO ĐỘ CHÍNH XÁC, THỐNG KÊ ==============================
def danh_gia_do_chinh_xac(dung, sai):
    """(BAT | TAT | '', ghi chú). Sai ≥ 2 hoặc chính xác < 90% → TAT. Quá ít câu kết luận được → '' = giữ trạng thái tuần trước."""
    tong = dung + sai
    if sai >= 2 or (tong >= 4 and dung < 0.9 * tong): return "TAT", "Tự tắt các bậc cứu tới khi đo lại đạt. Câu sai:"
    if tong < 4: return "", "Quá ít câu kết luận được, giữ trạng thái trước."
    return "BAT", ""


def doc_trang_thai(kho):
    """True = đang TAT (theo dòng gần nhất có ghi BAT/TAT ở tab DoChinhXac). Không có tab / lỗi đọc → False."""
    try:
        cot = [str(v).strip().upper() for v in kho.worksheet("DoChinhXac").col_values(8)[1:]]
    except Exception:
        return False
    return next((v for v in reversed(cot) if v in ("BAT", "TAT")), "") == "TAT"


NHOM_LI_DO = (("Trùng câu khác", r"Trùng hẳn"), ("Ngoài chương trình 2018", r"Ngoài chương trình"), ("Thiếu phương án / ý", r"Thiếu phương án|Thiếu ý"),
              ("Lỗi nội dung / quá ngắn", r"Lỗi nội dung|quá ngắn"), ("Lệch số liệu với đề gốc", r"số liệu chưa có"), ("Khác đơn vị", r"Đơn vị không cùng"),
              ("Chưa thống nhất đáp án", r'chưa thống nhất|HDC gốc|Đáp số HDC|Chỉ có HDC|Không có HDC|Máy giải|Đáp án "'))


def nhom_li_do(kiem_tra):
    doan = str(kiem_tra or "").rsplit("[5 tầng", 1)
    if len(doan) < 2: return "Giáo viên loại / lí do khác"
    return next((ten for ten, mau in NHOM_LI_DO if re.search(mau, doan[1])), "Giáo viên loại / lí do khác")


def ghi_thong_ke_loai(kho, d, c, ngay):
    """Tab ThongKeLoai: Ngày | Tổng câu Loại | từng lí do. Chạy nhiều lượt trong ngày thì cập nhật đúng dòng của ngày đó."""
    ten = [t for t, _ in NHOM_LI_DO] + ["Giáo viên loại / lí do khác"]
    dem = dict.fromkeys(ten, 0)
    for r in d[1:]:
        if len(r) > c["Trạng thái duyệt"] and r[c["Trạng thái duyệt"]].strip() == "Loại": dem[nhom_li_do(r[c["Kiểm tra"]])] += 1
    dong = [ngay, sum(dem.values())] + [dem[t] for t in ten]
    try:
        tab = kho.worksheet("ThongKeLoai")
    except Exception as e:
        if type(e).__name__ != "WorksheetNotFound": raise
        tab = kho.add_worksheet("ThongKeLoai", rows=400, cols=len(dong))
        tab.update(range_name="A1", values=[["Ngày", "Tổng câu Loại"] + ten], value_input_option="RAW")
    cot = tab.col_values(1)
    vt = cot.index(ngay) + 1 if ngay in cot else len(cot) + 1
    tab.update(range_name="A%d" % vt, values=[dong], value_input_option="RAW")
