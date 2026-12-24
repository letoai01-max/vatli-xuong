"""
kiem_thu_dau_ct2018.py – KIỂM THỬ dấu "[CT2018 dd/mm]" do doc_de.py và duyet_cau.py ghi (không cần khoá, không gọi mạng).  [24/12/2026]
Mục đích: Rà soát CT 2018 (Apps Script, ChucNang.gs) bỏ qua câu có dấu này → không kiểm lại câu xưởng đã kiểm.
Chạy: python kiem_thu_dau_ct2018.py   (sai một ca → thoát mã 1)
"""
import importlib, os, sys, types

THU_MUC = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, THU_MUC)
for ten in ["gspread", "latex_chuan", "google", "google.oauth2", "google.oauth2.service_account", "googleapiclient",
            "googleapiclient.discovery", "googleapiclient.http", "requests"]:
    try:
        importlib.import_module(ten)
    except ImportError:
        sys.modules[ten] = types.ModuleType(ten)
sys.modules["google.oauth2"].service_account = sys.modules["google.oauth2.service_account"]
sys.modules["googleapiclient.discovery"].build = lambda *a, **k: None
sys.modules["googleapiclient.http"].MediaIoBaseDownload = object
if not hasattr(sys.modules["latex_chuan"], "chuan_hoa_latex"):
    sys.modules["latex_chuan"].chuan_hoa_latex = lambda x: x

import doc_de as DD
import duyet_cau as DC

LOI = []


def ca(ten, dieu_kien):
    print(("✅ " if dieu_kien else "❌ ") + ten)
    if not dieu_kien:
        LOI.append(ten)


# ---------- doc_de.tao_dong_cau_hoi ----------
YCCD = {"hop_le": {"VL11-B08-TH1"}}
VIEC = {"id": "abcdef123456", "ten": "De thu", "link": "https://x", "chu_de": ""}
D_DE = {"lop": 11}
LUC = "24/12/2026 22:00:00"


def kiem_tra_cua(c):
    dong = DD.tao_dong_cau_hoi(c, 0, D_DE, VIEC, YCCD, LUC)
    return dong[-3], dong[-2]           # cột Kiểm tra, Trạng thái duyệt


kt, tt = kiem_tra_cua({"so_cau": "1", "dang": "TN", "noi_dung": "Con lắc", "phuong_an": ["A", "B"], "ma_yccd": ["VL11-B08-TH1"], "ngoai_ct2018": False})
ca("doc_de: câu thuộc CT → có '[CT2018 24/12] ✓ thuộc chương trình'", "[CT2018 24/12] ✓ thuộc chương trình" in kt and tt == "Chưa duyệt")
kt, tt = kiem_tra_cua({"so_cau": "2", "dang": "TN", "noi_dung": "Đèn điện tử", "phuong_an": ["A", "B"], "ma_yccd": [], "ngoai_ct2018": True, "ly_do_ngoai_ct": "CT 2006"})
ca("doc_de: câu ngoài CT → '[CT2018 24/12] ✗ ngoài chương trình: CT 2006' và Loại", "[CT2018 24/12] ✗ ngoài chương trình: CT 2006" in kt and tt == "Loại")
kt, _ = kiem_tra_cua({"so_cau": "3", "dang": "TN", "noi_dung": "x", "phuong_an": ["A", "B"], "ma_yccd": ["VL11-B08-TH1"]})
ca("doc_de: model không trả ngoai_ct2018 → không ghi dấu", "[CT2018" not in kt)
DD.GHI_DAU_CT2018 = False
kt, _ = kiem_tra_cua({"so_cau": "4", "dang": "TN", "noi_dung": "x", "phuong_an": ["A", "B"], "ma_yccd": ["VL11-B08-TH1"], "ngoai_ct2018": False})
ca("doc_de: công tắc TẮT → y như bản cũ (không dấu)", "[CT2018" not in kt)
DD.GHI_DAU_CT2018 = True

# ---------- duyet_cau.dau_ct2018 ----------
ca("duyet_cau: tầng 2 xác nhận thuộc CT → ' | [CT2018 24/12] ✓ thuộc chương trình'",
   DC.dau_ct2018({"g2": {"ngoai_ct2018": False}, "kiem_tra_cu": ""}, "24/12") == " | [CT2018 24/12] ✓ thuộc chương trình")
ca("duyet_cau: tầng 2 báo ngoài CT → có lí do",
   DC.dau_ct2018({"g2": {"ngoai_ct2018": True, "ly_do_ct": "điốt chân không"}, "kiem_tra_cu": ""}, "24/12") == " | [CT2018 24/12] ✗ ngoài chương trình: điốt chân không")
ca("duyet_cau: đã có dấu cũ → không ghi lặp",
   DC.dau_ct2018({"g2": {"ngoai_ct2018": False}, "kiem_tra_cu": "[CT2018 14/12] ✓ thuộc chương trình"}, "24/12") == "")
ca("duyet_cau: chưa có kết quả tầng 2 → không ghi", DC.dau_ct2018({"g2": None, "kiem_tra_cu": ""}, "24/12") == "")
DC.GHI_DAU_CT2018 = False
ca("duyet_cau: công tắc TẮT → không ghi", DC.dau_ct2018({"g2": {"ngoai_ct2018": False}, "kiem_tra_cu": ""}, "24/12") == "")
DC.GHI_DAU_CT2018 = True

print("\nTẤT CẢ ĐẠT" if not LOI else "\n%d CA SAI" % len(LOI))
sys.exit(1 if LOI else 0)
