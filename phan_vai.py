"""
phan_vai.py – CHỌN MODEL GEMINI THEO SỞ TRƯỜNG VÀ THEO VIỆC [26/12/2026]

Vì sao: model giỏi (gemini-3.8-flash) chỉ có khoảng 20 lượt/ngày mỗi khoá, model nhanh (flash-lite) khoảng 500. Trước đây mọi việc dùng chung
một thứ tự model và xoay "hết khoá này mới sang khoá khác", nên khoá đầu hết lượt model giỏi là tụt ngay xuống flash-lite dù các khoá sau còn nguyên.
Bây giờ:
  • Việc cần chất lượng (soạn, giải, kiểm định) dùng model giỏi trên MỌI khoá trước, rồi mới xuống model nhanh.
  • Việc số lượng lớn (đọc đề, mô tả ảnh, rà soát mã) dùng model nhanh, không đụng tới lượt model giỏi.
  • Việc chạy đêm có trần lượt model giỏi mỗi lượt chạy, chừa phần cho việc soạn ban ngày.
Danh sách model do nơi gọi đặt riêng (tìm kiếm, vẽ ảnh, tầng giải cần model khác) vẫn được giữ đúng thứ tự.

Cấu hình: phan_vai.json. Ghi đè bằng biến môi trường hoặc tab CauHinhDong (thêm CFG_ do trung_tam.py đặt):
  PHAN_VAI = 0             tắt, xưởng chạy như trước 26/12
  PHAN_VAI_TINH            danh sách model giỏi, cách nhau dấu phẩy
  PHAN_VAI_NHIEU           danh sách model nhanh
"""
import json
import os
import re
import sys
import threading

_KHOA = threading.Lock()
_DEM = {"tinh": 0, "da_bao": False}
_CH = None


def _bien(ten):
    return (os.environ.get(ten) or os.environ.get("CFG_" + ten) or "").strip()


def cau_hinh():
    global _CH
    if _CH is None:
        try:
            with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "phan_vai.json"), encoding="utf-8") as f:
                _CH = json.load(f)
        except Exception as e:
            print("⚠️ Không đọc được phan_vai.json (%s) – chọn model như cũ." % str(e)[:80], flush=True)
            _CH = {}
    return _CH


def viec():
    for a in sys.argv:
        b = os.path.basename(str(a))
        if b.endswith(".py") and b not in ("trung_tam.py", "runpy.py"):
            return b[:-3]
    return ""


def vai():
    """Cấu hình của việc đang chạy, hoặc None khi tắt / việc chưa khai báo (khi đó xưởng chạy y như cũ)."""
    if _bien("PHAN_VAI").lower() in ("0", "false", "tat", "tắt", "off") or not cau_hinh().get("bat"):
        return None
    return (cau_hinh().get("viec") or {}).get(viec())


def nhom(ten):
    ds = [m for m in re.split(r"[,;\s]+", _bien("PHAN_VAI_" + ten.upper())) if m]
    return ds or list((cau_hinh().get("nhom") or {}).get(ten) or [])


def sap_xep(goc):
    """Danh sách model theo CauHinh → danh sách theo sở trường cho việc đang chạy (tối đa 6 model)."""
    v = vai()
    if not v:
        return goc
    tinh, nhieu = nhom("tinh"), nhom("nhieu")
    khac = [m for m in goc if m not in tinh and m not in nhieu]
    if v.get("nhom") == "tinh":
        nhanh = [m for m in khac + goc if "lite" in m and m not in nhieu]
        ds = tinh + [m for m in khac if "lite" not in m] + nhieu + nhanh
    else:
        ds = nhieu + [m for m in khac if "lite" in m]
    ds = list(dict.fromkeys(ds))[:6] or goc
    if not _DEM["da_bao"]:
        _DEM["da_bao"] = True
        print("🎯 Phân vai %s: %s" % (viec(), " → ".join(ds)), flush=True)
    return ds


def con_luot(model):
    """Model giỏi còn trong trần của lượt chạy này không."""
    v = vai() or {}
    tran = int(v.get("tran") or 0)
    if not tran or model not in nhom("tinh"):
        return True
    with _KHOA:
        return _DEM["tinh"] < tran


def da_dung(model):
    if model in nhom("tinh"):
        with _KHOA:
            _DEM["tinh"] += 1


def suy_nghi(model):
    v = vai()
    m = str((v or {}).get("suy_nghi") or "low")
    return m if v and model in nhom("tinh") and m in ("low", "medium", "high") else "low"
