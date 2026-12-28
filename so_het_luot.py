"""
so_het_luot.py – SỔ CHUNG "KHOÁ NÀO ĐÃ HẾT LƯỢT" CHO MỌI TÁC VỤ CỦA XƯỞNG [28/12/2026]

Vì sao có tệp này: mỗi tác vụ GitHub là một lần chạy mới, không biết khoá nào đã hết lượt ngày nên cứ gọi lại
(28/12: một khoá gemini-3.6-flash bị gọi 109 lượt trong ngày, trần thật là 20). Lượt gọi hỏng làm chậm việc.

  • HẾT LƯỢT NGÀY: ghi vào tab KhoaHetLuot (Kho chung), tác vụ sau đọc rồi bỏ qua tới giờ mở lại.
      Gemini mở lại lúc 0 giờ Thái Bình Dương (15:00 hoặc 14:00 giờ VN); Groq mở lại theo thời gian Groq báo.
  • QUÁ LƯỢT PHÚT: chỉ nhớ trong lượt chạy này; lần gọi sau chọn khoá khác, không gõ lại khoá đang nghẽn.

Chỉ ghi TÊN khoá, không bao giờ ghi giá trị. Không đọc / ghi được Sheet thì chỉ nhớ trong lượt chạy, việc chính vẫn chạy.
Tắt: SO_HET_LUOT = 0. Muốn thử lại mọi khoá ngay: xoá các dòng trong tab KhoaHetLuot.
"""
import atexit, datetime as dt, json, os, re, sys, threading, time

try:
    from zoneinfo import ZoneInfo
    _TZ_MY = ZoneInfo("America/Los_Angeles")
except Exception:
    _TZ_MY = dt.timezone(dt.timedelta(hours=-8))
_TZ_VN = dt.timezone(dt.timedelta(hours=7))

TAB = "KhoaHetLuot"
COT = ["Mở lại lúc (giây)", "Model", "Tên khoá", "Mở lại (giờ VN)", "Ghi bởi"]
NHIP_DOC, NHIP_GHI, SO_DONG_DON = 600, 30, 3000
_KHOA, _KHOA_SHEET = threading.RLock(), threading.Lock()
_LIEN = {}                                        # {(tên khoá, model): số lần 429 liền nhau}
_SO, _PHUT, _CHO_GHI = {}, {}, []                 # {(tên khoá, model): mở lại lúc}, như trên cho lượt phút, dòng chờ ghi
_TT = {"doc": 0.0, "ghi": 0.0, "ban": False, "tat_sheet": False, "bo_qua": 0}


def bat():
    return os.environ.get("SO_HET_LUOT", "1").strip().lower() not in ("0", "false", "no", "off", "tat", "tắt")


def dat_lai():
    """Chỉ dùng khi kiểm thử."""
    with _KHOA:
        _SO.clear(); _PHUT.clear(); _LIEN.clear(); _CHO_GHI.clear()
        _TT.update(doc=0.0, ghi=0.0, ban=False, tat_sheet=False, bo_qua=0)


def nua_dem_my(luc=None):
    """Thời điểm hạn mức ngày của Gemini mở lại."""
    d = dt.datetime.fromtimestamp(luc or time.time(), _TZ_MY)
    m = dt.datetime.combine(d.date() + dt.timedelta(days=1), dt.time(0, 0), tzinfo=_TZ_MY)
    return m.timestamp()


def _mo_tab():
    """Trang tính KhoaHetLuot, hoặc None khi tác vụ không có quyền vào Kho chung."""
    if not os.environ.get("GOOGLE_CREDENTIALS", "").strip():
        return None
    import gspread
    from google.oauth2 import service_account
    X = sys.modules.get("doc_de")
    if X is None:
        import doc_de as X
    cred = service_account.Credentials.from_service_account_info(
        json.loads(os.environ["GOOGLE_CREDENTIALS"]), scopes=["https://www.googleapis.com/auth/spreadsheets"])
    gc = gspread.authorize(cred)
    try:
        gc.set_timeout(20)
    except Exception:
        pass
    kho = gc.open_by_key(X.ID_KHO_CHUNG)
    try:
        return kho.worksheet(TAB)
    except gspread.WorksheetNotFound:
        ws = kho.add_worksheet(TAB, rows=200, cols=len(COT))
        ws.update(range_name="A1", values=[COT], value_input_option="RAW")
        return ws


def _dong_bo():
    """Ghi các dòng đang chờ, rồi đọc sổ. Mọi lỗi đều bị nuốt; hỏng thì thôi dùng Sheet trong lượt chạy này."""
    with _KHOA_SHEET:
        try:
            ws = _mo_tab()
            if ws is None:
                _TT["tat_sheet"] = True
                return
            with _KHOA:
                dong = list(_CHO_GHI); del _CHO_GHI[:]
            if dong:
                ws.append_rows(dong, value_input_option="RAW")
            ds, nay = ws.get("A2:C", value_render_option="UNFORMATTED_VALUE") or [], time.time()
            with _KHOA:
                for r in ds:
                    try:
                        den, model, ten = float(r[0]), str(r[1]), str(r[2])
                    except (ValueError, IndexError, TypeError):
                        continue
                    if nay < den <= nay + 26 * 3600 and ten and model:
                        _SO[(ten, model)] = max(den, _SO.get((ten, model), 0))
            if len(ds) > SO_DONG_DON:                       # dọn phần đầu, chỉ khi mọi dòng ở đó đã quá hạn
                bo = next((i for i, r in enumerate(ds) if r and isinstance(r[0], (int, float)) and r[0] > nay - 86400), len(ds))
                bo = min(bo, len(ds) - 1)                   # Sheets không cho xoá hết dòng
                if bo > 0:
                    ws.delete_rows(2, bo + 1)
        except Exception as e:
            _TT["tat_sheet"] = True
            print("⚠️ Sổ hết lượt: không dùng được tab %s, chỉ nhớ trong lượt chạy này (%s)." % (TAB, type(e).__name__), flush=True)
        finally:
            _TT["ban"] = False


def _goi_dong_bo(cho=False):
    with _KHOA:
        if _TT["ban"] or _TT["tat_sheet"]:
            return
        _TT["ban"], _TT["doc"], _TT["ghi"] = True, time.time(), time.time()
    if cho:
        _dong_bo()
    else:
        threading.Thread(target=_dong_bo, daemon=True).start()


def het(ten, model):
    """(tên khoá, model) đang hết lượt ngày? Lần hỏi đầu tiên đọc sổ chung, sau đó 10 phút đọc lại một lần ở luồng phụ."""
    if not bat() or not ten:
        return False
    try:
        if not _TT["doc"]:
            _goi_dong_bo(cho=True)
        elif time.time() - _TT["doc"] > NHIP_DOC:
            _goi_dong_bo()
        with _KHOA:
            co = _SO.get((ten, model), 0) > time.time()
            _TT["bo_qua"] += co
        return co
    except Exception:
        return False


def danh_dau(ten, model, den=None):
    """Ghi nhận hết lượt ngày. den = lúc mở lại (mặc định: 0 giờ Thái Bình Dương)."""
    if not bat() or not ten:
        return
    try:
        den = den or nua_dem_my()
        with _KHOA:
            if _SO.get((ten, model), 0) >= den - 60:
                return
            _SO[(ten, model)] = den
            _CHO_GHI.append([int(den), model, ten, dt.datetime.fromtimestamp(den, _TZ_VN).strftime("%H:%M %d/%m/%Y"),
                             os.path.basename(sys.argv[0] or "")])
        if time.time() - _TT["ghi"] > NHIP_GHI:
            _goi_dong_bo()
    except Exception:
        pass


def groq_mo_lai(loi):
    """Đọc "Please try again in 1h2m3.4s" của Groq → lúc mở lại (tối thiểu 10 phút, tối đa 12 giờ; không thấy thì 1 giờ)."""
    if re.search(r"try again in\s+[\d.]+ms", str(loi or ""), re.I):
        return time.time() + 600
    m = re.search(r"try again in\s+(?:(\d+)h)?(?:(\d+)m(?!s))?(?:([\d.]+)s)?", str(loi or ""), re.I)
    giay = (int(m.group(1) or 0) * 3600 + int(m.group(2) or 0) * 60 + float((m.group(3) or "0").rstrip(".") or 0)) if m else 0
    return time.time() + min(12 * 3600, max(600, giay or 3600))


def nghen(ten, model, giay):
    """Khoá quá lượt phút: nghỉ chừng ấy giây. Nghỉ đủ rồi mà vẫn 429 lần thứ ba liền thì đó không còn là chuyện theo phút
    (Google không ghi rõ loại hạn mức): nghỉ 2, 4, 8… phút, tối đa 30 phút, tới khi có một lượt gọi được."""
    if bat():
        with _KHOA:
            k, nay = (ten, model), time.time()
            if _PHUT.get(k, 0) > nay:                    # luồng khác vừa ghi: cùng một lần nghẽn
                return
            n = _LIEN[k] = _LIEN.get(k, 0) + 1
            _PHUT[k] = nay + (min(1800, 120 * 2 ** (n - 3)) if n >= 3 else min(90, max(5, giay or 30)))


def thong(ten, model):
    """Vừa gọi được: xoá chuỗi nghẽn."""
    with _KHOA:
        _LIEN.pop((ten, model), None)


def con_nghen(ten, model):
    """Số giây còn phải nghỉ, 0 = gọi được."""
    with _KHOA:
        return max(0.0, _PHUT.get((ten, model), 0) - time.time()) if bat() else 0.0


def ten_khoa(gia_tri, dau="GEMINI_API_KEY"):
    """Tên biến môi trường đang chứa khoá này, '' nếu không thấy."""
    return next((t for t in sorted(os.environ) if re.fullmatch(re.escape(dau) + r"(?:_\w+)?", t) and os.environ[t].strip() == gia_tri), "")


def _ket_thuc():
    try:
        if _CHO_GHI and not _TT["tat_sheet"]:
            with _KHOA_SHEET:                                # chờ luồng phụ (nếu có) xong
                pass
            _TT["ban"] = False
            _goi_dong_bo(cho=True)
        if _TT["bo_qua"]:
            print("📒 Sổ hết lượt: đã tránh %d lần chọn trúng khoá hết lượt ngày." % _TT["bo_qua"], flush=True)
    except Exception:
        pass


atexit.register(_ket_thuc)
