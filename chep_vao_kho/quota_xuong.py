"""
quota_xuong.py – GHI LƯỢT DÙNG GEMINI / GROQ CỦA XƯỞNG PYTHON VÀO TAB Quota_SuDung (Kho chung)

Cùng khuôn với QuotaKhoChung.gs của Apps Script: mỗi NGÀY QUOTA (giờ Thái Bình Dương) × MODEL một dòng, dòng mới ở trên.
Các dòng của xưởng có tên model bắt đầu bằng "xưởng " (ví dụ "xưởng gemini-3.8-flash", "xưởng groq-gpt-oss-120b",
"xưởng gemini-3.8-flash [GEMINI_API_KEY_2]") để không trộn với lượt gọi của Apps Script.

Dùng:  import quota_xuong as Q
       Q.ghi_luot(Q.nhan_gemini(model, ten_khoa), ma_http, usage)   # sau mỗi lượt gọi
       Q.ghi_sheet(kho)                                              # một lần ở cuối lượt chạy
Mọi lỗi ở đây đều bị bỏ qua: ghi hạn mức hỏng không bao giờ làm hỏng việc chính.
"""
import atexit, datetime as dt, json, os, re, threading, time, urllib.request

try:
    from zoneinfo import ZoneInfo
    _TZ_QUOTA, _TZ_VN = ZoneInfo("America/Los_Angeles"), ZoneInfo("Asia/Ho_Chi_Minh")
except Exception:                                  # máy thiếu dữ liệu múi giờ: lấy gần đúng
    _TZ_QUOTA, _TZ_VN = dt.timezone(dt.timedelta(hours=-8)), dt.timezone(dt.timedelta(hours=7))

TAB = "Quota_SuDung"
COT = ["Ngày quota (giờ Mỹ)", "Model", "Lượt gọi", "Thành công", "Hết hạn mức (429)", "Lỗi khác", "Treo",
       "Token vào", "Token ra", "Lần gọi cuối (giờ VN)", "Giới hạn/ngày", "% đã dùng"]
SO_DONG_DOC = 80
TEP_JSON = os.environ.get("QUOTA_GEMINI_JSON", "quota_gemini.json")   # đặt CẠNH index.html (mặc định: gốc repo)
_DEM = {}
_KHOA = threading.Lock()   # [21/11/2026] duyet_cau.py gọi Gemini/Groq từ nhiều luồng: cộng số đếm dưới khoá để không mất lượt

# [30/11/2026] Hạn mức theo MODEL (free tier). "rpd" = trần cấu hình (thấp hơn trần thật để chừa biên);
# "that" = (RPM, TPM, RPD) thật đọc từ Google AI Studio / console Groq. Model không có trong bảng: gioi_han = null.
GIOI_HAN = {
    "gemini-3.5-flash-lite": {"rpd": 450, "that": (15, 250_000, 500)},
    "gemini-3.1-flash-lite": {"rpd": 450, "that": (15, 250_000, 500)},
    "gemini-3.8-flash":      {"rpd": 15,  "that": (5, 250_000, 20)},
    "gemini-3.6-flash":      {"rpd": 15,  "that": (5, 250_000, 20)},
    "gemini-3-flash":        {"rpd": 15,  "that": (5, 250_000, 20)},
    "gemini-2.5-flash":      {"rpd": 15,  "that": (5, 250_000, 20)},
    "gemini-2.5-flash-lite": {"rpd": 15,  "that": (10, 250_000, 20)},
    "gemini-4-hydrogen":     {"rpd": 15,  "that": (5, 250_000, 20)},
    "groq-gpt-oss-120b":     {"rpd": 90,  "that": (10, 8_000, 100)},      # [26/12] Groq giảm gói miễn phí từ 14/12/2026
    "groq-qwen3.8-27b":      {"rpd": 90,  "that": (10, 8_000, 100)},
    "groq-gpt-oss-20b":      {"rpd": 90,  "that": (10, 8_000, 100)},
}


def gioi_han_ngay(model_goc):
    g = GIOI_HAN.get(model_goc)
    return g["rpd"] if g else None



# ---------------------------------------------------------------------------------------------
# [01/12/2026] ĐẨY TRỰC TIẾP SANG META (Apps Script web app). Cần 2 biến môi trường (secret GitHub):
#   META_WEBAPP_URL (link /exec của Meta), META_XUONG_TOKEN (chuỗi bí mật, trùng Script property XUONG_TOKEN của Meta).
# Thiếu một trong hai thì bỏ qua, xưởng chạy y như cũ. Gửi ảnh chụp TÍCH LUỸ của lượt chạy này (không phải số gia tăng),
# nên gửi lặp hay gửi trễ cũng không đếm trùng: Meta ghi đè theo (mã lượt chạy, nhãn).
# ---------------------------------------------------------------------------------------------
META_URL = os.environ.get("META_WEBAPP_URL", "").strip()
META_TOKEN = os.environ.get("META_XUONG_TOKEN", "").strip()
NHIP_DAY_GIAY = 15
RUN_ID = "%s-%s-%d" % (os.environ.get("GITHUB_RUN_ID", "local"), os.environ.get("GITHUB_JOB", "job"), os.getpid())
_TONG = {}                 # tích luỹ cả lượt chạy, KHÔNG bị xoá khi ghi_sheet
_DAY = {"lan_cuoi": 0.0, "dang_gui": False, "luong": None}


# [26/12/2026] KHOÁ THẦY CHO NGHỈ trên trang điều phối: Meta kèm TÊN khoá trong câu trả lời, xưởng xếp các khoá đó xuống CUỐI hàng
# (không bỏ hẳn: khoá khác hết lượt thì vẫn dùng). Tắt: NGHI_KHOA_META = 0. Meta bản cũ không gửi tên thì không có gì thay đổi.
_NGHI = {"ten": frozenset(), "da_hoi": False}
_KHOA_HOI = threading.Lock()


def _nhan_nghi(tra_loi):
    try:
        ds = json.loads(tra_loi.decode("utf-8")).get("nghi")
        if not isinstance(ds, list):
            return
        moi = frozenset(str(t) for t in ds)
        if moi != _NGHI["ten"]:
            print("🛌 Khoá đang nghỉ theo lệnh trên trang điều phối: %s" % (", ".join(sorted(moi)) or "không còn khoá nào"), flush=True)
        _NGHI["ten"] = moi
    except Exception:
        pass                                    # câu trả lời lạ (Meta/CongXuong bản cũ): giữ nguyên


def khoa_nghi():
    """Tập TÊN khoá đang nghỉ. Lần đầu hỏi Meta một lượt (tối đa 12 giây), sau đó cập nhật theo mỗi nhịp đẩy số liệu."""
    if os.environ.get("NGHI_KHOA_META", "1").strip() == "0" or not (META_URL and META_TOKEN):
        return frozenset()
    with _KHOA_HOI:
        if not _NGHI["da_hoi"]:
            _NGHI["da_hoi"] = True
            try:
                goi = json.dumps({"token": META_TOKEN, "run": RUN_ID, "dong": {}}).encode("utf-8")
                req = urllib.request.Request(META_URL, data=goi, headers={"Content-Type": "application/json"}, method="POST")
                _nhan_nghi(urllib.request.urlopen(req, timeout=12).read())
            except Exception:
                pass
    return _NGHI["ten"]


def xep_nghi(ds):
    """[(tên, giá trị)] → cùng danh sách, khoá đang nghỉ xuống cuối, giữ nguyên thứ tự còn lại."""
    try:
        nghi = khoa_nghi()
        return sorted(ds, key=lambda x: x[0] in nghi) if nghi else ds
    except Exception:
        return ds


def _gui_meta():
    """Gửi ảnh chụp _TONG sang Meta. Mọi lỗi đều bị nuốt."""
    try:
        with _KHOA:
            anh = {k: dict(v) for k, v in _TONG.items()}
        if not anh:
            return
        goi = json.dumps({"token": META_TOKEN, "run": RUN_ID, "ngay": dt.datetime.now(_TZ_QUOTA).strftime("%Y-%m-%d"),
                          "dong": anh}, ensure_ascii=False).encode("utf-8")
        req = urllib.request.Request(META_URL, data=goi, headers={"Content-Type": "application/json"}, method="POST")
        _nhan_nghi(urllib.request.urlopen(req, timeout=20).read())
    except Exception as e:
        print("⚠️ Không đẩy được sang Meta (bỏ qua): %s" % str(e)[:120], flush=True)
    finally:
        _DAY["dang_gui"] = False


def day_meta(ngay=False, doi=False):
    """ngay=True: gửi ngay (bỏ qua nhịp). doi=True: chờ gửi xong (dùng lúc kết thúc)."""
    if not (META_URL and META_TOKEN):
        return
    try:
        if _DAY["dang_gui"]:
            if doi and _DAY["luong"]:
                _DAY["luong"].join(25)
            else:
                return
        now = time.time()
        if not ngay and now - _DAY["lan_cuoi"] < NHIP_DAY_GIAY:
            return
        _DAY["lan_cuoi"], _DAY["dang_gui"] = now, True
        t = threading.Thread(target=_gui_meta, daemon=True)
        _DAY["luong"] = t
        t.start()
        if doi:
            t.join(25)
    except Exception:
        pass


atexit.register(lambda: day_meta(ngay=True, doi=True))   # lượt chạy kết thúc là gửi nốt số cuối



def nhan_gemini(model, ten_khoa=""):
    ten = "xưởng " + str(model)
    if ten_khoa and ten_khoa != "GEMINI_API_KEY":
        ten += " [%s]" % ten_khoa
    return ten


def nhan_groq(model, ten_khoa=""):
    ten = "xưởng groq-" + str(model).split("/")[-1]
    if ten_khoa and ten_khoa != "GROQ_API_KEY":
        ten += " [%s]" % ten_khoa
    return ten


def ghi_luot(nhan, ma_http=None, tk_vao=0, tk_ra=0, treo=False):
    try:
        with _KHOA:
            d = _DEM.setdefault(nhan, {"goi": 0, "ok": 0, "q429": 0, "loi": 0, "treo": 0, "tkVao": 0, "tkRa": 0})
            d["goi"] += 1
            if treo:
                d["treo"] += 1
            elif ma_http == 200:
                d["ok"] += 1
                d["tkVao"] += int(tk_vao or 0)
                d["tkRa"] += int(tk_ra or 0)
            elif ma_http == 429:
                d["q429"] += 1
            else:
                d["loi"] += 1
        with _KHOA:
            t = _TONG.setdefault(nhan, {"goi": 0, "ok": 0, "q429": 0, "loi": 0, "treo": 0, "tkVao": 0, "tkRa": 0})
            t["goi"] += 1
            if treo:
                t["treo"] += 1
            elif ma_http == 200:
                t["ok"] += 1
                t["tkVao"] += int(tk_vao or 0)
                t["tkRa"] += int(tk_ra or 0)
            elif ma_http == 429:
                t["q429"] += 1
            else:
                t["loi"] += 1
        day_meta()
    except Exception:
        pass


def token_gemini(data):
    u = (data or {}).get("usageMetadata") or {}
    return int(u.get("promptTokenCount") or 0), int(u.get("candidatesTokenCount") or 0) + int(u.get("thoughtsTokenCount") or 0)


def _so(x):
    try:
        return float(str(x).replace(",", ".")) if str(x).strip() != "" else 0
    except ValueError:
        return 0


def _ngay(x):
    return str(x or "").lstrip("'").strip()[:10]


def xuat_json(ws, duong_dan=None):
    """[25/11/2026] Xuất quota_gemini.json cho mục "Hạn mức khoá API" của index.html.
    Đọc lại các dòng HÔM NAY (giờ Mỹ) của xưởng trong tab Quota_SuDung; chỉ ghi nhãn ẩn danh, KHÔNG ghi tên/giá trị khoá."""
    duong_dan = duong_dan or TEP_JSON
    ngay = dt.datetime.now(_TZ_QUOTA).strftime("%Y-%m-%d")
    dong = ws.get("A2:L%d" % (SO_DONG_DOC + 1), value_render_option="UNFORMATTED_VALUE") or []
    ds = []
    for r in dong:
        r = (r + [""] * 12)[:12]
        model = str(r[1])
        if _ngay(r[0]) != ngay or not model.startswith("xưởng "):
            continue
        m = re.search(r"\[(.+?)\]", model)
        ten_khoa = m.group(1) if m else "khoá gốc"
        goc = re.sub(r"\s*\[.+?\]", "", model)[len("xưởng "):]
        goi, ok, q429, loi = _so(r[2]), _so(r[3]), _so(r[4]), _so(r[5])
        gh = gioi_han_ngay(goc) or _so(r[10]) or None
        het = bool(gh and goi >= gh) or (q429 > 0 and ok == 0)
        ds.append({"nhan": (goc, ten_khoa), "da_dung": int(goi),
                   "gioi_han": int(gh) if gh else None, "trang_thai": "het" if het else "con"})
    ds.sort(key=lambda k: k["nhan"])
    # [26/12/2026] Chỉ ghi "khoá gốc" / "khoá phụ N": tệp này công khai nên không để lộ tên secret (GROQ_API_KEY_1, OPENROUTER…)
    phu = sorted({k["nhan"][1] for k in ds if k["nhan"][1] != "khoá gốc"})
    for k in ds:
        goc, ten = k["nhan"]
        k["nhan"] = "%s · %s" % (goc, ten if ten == "khoá gốc" else "khoá phụ %d" % (phu.index(ten) + 1))
    noi_dung = {"cap_nhat": dt.datetime.now(_TZ_VN).isoformat(timespec="seconds"), "khoa": ds}
    with open(duong_dan, "w", encoding="utf-8") as f:
        json.dump(noi_dung, f, ensure_ascii=False, indent=2)
    print("🔑 Đã xuất %s (%d dòng)." % (duong_dan, len(ds)), flush=True)


def ghi_sheet(kho=None):
    """Cộng dồn số đếm của lượt chạy vào tab Quota_SuDung. Gọi một lần ở cuối lượt."""
    if not _DEM:
        return
    ws = None
    try:
        if kho is None:
            import doc_de as X
            gc, _, _ = X.ket_noi()
            kho = gc.open_by_key(X.ID_KHO_CHUNG)
        import sys as _sys
        _or = _sys.modules.get("openrouter_xuong")           # [25/12/2026] nhật kí quyết định OpenRouter (nếu lượt này có gọi)
        if _or:
            _or.ghi_nhat_ky(kho)
        import gspread
        try:
            ws = kho.worksheet(TAB)
        except gspread.WorksheetNotFound:
            ws = kho.add_worksheet(TAB, rows=500, cols=len(COT))
            ws.update(range_name="A1", values=[COT], value_input_option="RAW")
        ngay = dt.datetime.now(_TZ_QUOTA).strftime("%Y-%m-%d")
        gio = dt.datetime.now(_TZ_VN).strftime("%H:%M %d/%m/%Y")
        for nhan in list(_DEM):
            d = _DEM[nhan]
            # đọc lại ngay trước khi ghi (Apps Script có thể vừa chèn dòng mới ở trên)
            dong = ws.get("A2:L%d" % (SO_DONG_DOC + 1), value_render_option="UNFORMATTED_VALUE") or []
            i = next((k for k, r in enumerate(dong) if len(r) > 1 and _ngay(r[0]) == ngay and str(r[1]) == nhan), -1)
            if i >= 0:
                r = (dong[i] + [""] * 12)[:12]
                ws.update(range_name="C%d:J%d" % (i + 2, i + 2), value_input_option="RAW", values=[[
                    _so(r[2]) + d["goi"], _so(r[3]) + d["ok"], _so(r[4]) + d["q429"], _so(r[5]) + d["loi"],
                    _so(r[6]) + d["treo"], _so(r[7]) + d["tkVao"], _so(r[8]) + d["tkRa"], gio]])
            else:
                truoc = next((r for r in dong if len(r) > 1 and str(r[1]) == nhan), None)
                gioi_han = gioi_han_ngay(re.sub(r"\s*\[.+?\]", "", nhan)[len("xưởng "):]) or ((truoc + [""] * 12)[10] if truoc else "")
                ws.insert_row(["'" + ngay, nhan, d["goi"], d["ok"], d["q429"], d["loi"], d["treo"], d["tkVao"], d["tkRa"],
                               gio, gioi_han, '=IF(N(K2)=0,"",C2/K2)'], index=2, value_input_option="USER_ENTERED")
                try:
                    ws.format("L2", {"numberFormat": {"type": "PERCENT", "pattern": "0%"}})
                except Exception:
                    pass
            del _DEM[nhan]
        print("📈 Đã ghi lượt dùng của xưởng vào tab %s." % TAB, flush=True)
    except Exception as e:
        print("⚠️ Không ghi được hạn mức vào %s (bỏ qua): %s" % (TAB, str(e)[:150]), flush=True)
    if ws is not None:
        try:
            xuat_json(ws)
        except Exception as e:
            print("⚠️ Không xuất được %s (bỏ qua): %s" % (TEP_JSON, str(e)[:150]), flush=True)


def main():
    """Chạy độc lập (workflow Xuat_de.yml): đọc tab Quota_SuDung → ghi quota_gemini.json. Mọi lỗi chỉ cảnh báo, thoát mã 0."""
    try:
        import doc_de as X
        gc, _, _ = X.ket_noi()
        kho = gc.open_by_key(X.ID_KHO_CHUNG)
        xuat_json(kho.worksheet(TAB))
    except Exception as e:
        print("⚠️ Không xuất được %s (bỏ qua): %s" % (TEP_JSON, str(e)[:200]), flush=True)


if __name__ == "__main__":
    main()
