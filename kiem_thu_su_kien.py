"""
kiem_thu_su_kien.py – KIỂM THỬ su_kien.py (không cần khoá, không gọi mạng).   [25/12/2026]
Sai một ca → thoát mã 1 để Actions báo đỏ.
"""
import os, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
os.environ["GITHUB_RUN_ID"] = "987654"
import su_kien as SK

LOI = []


def ca(ten, dk):
    print(("✅ " if dk else "❌ ") + ten)
    if not dk: LOI.append(ten)


class Tab:
    def __init__(s, hong=False): s.dong, s.hong, s.vio = [], hong, None

    def append_rows(s, rows, value_input_option=None):
        if s.hong: raise RuntimeError("Sheets 503")
        s.dong += rows; s.vio = value_input_option

    def update(s, **k): s.tieu_de = k.get("values")


class Kho:
    def __init__(s, tab=None, co_tab=True): s.tab, s.co = tab or Tab(), co_tab; s.tao = False

    def worksheet(s, ten):
        if not s.co: raise Exception("WorksheetNotFound")
        return s.tab

    def add_worksheet(s, title, rows, cols): s.tao = (title, cols); s.co = True; return s.tab


d = SK.dong("duyetCau", "progress_updated", "running", "Lô 1/2", {"ai": 3})
ca("dòng đúng 9 cột theo khuôn CommandCenter.gs", len(d) == 9 and d[0].startswith("EVT-") and d[2] == "GH-987654" and d[3] == "duyetCau")
ca("timestamp dạng yyyy-mm-dd hh:mm:ss (Sheets tự hiểu là ngày giờ)", len(d[1]) == 19 and d[1][4] == "-" and d[1][10] == " ")
ca("công đoạn theo tác vụ + metrics JSON", d[6] == "kiem_dinh" and d[8] == '{"ai": 3}')

kho = Kho()
SK.bat_dau(kho, "duyetCau", "Bắt đầu")
ca("bat_dau ghi NGAY một sự kiện running, USER_ENTERED", len(kho.tab.dong) == 1 and kho.tab.dong[0][5] == "running" and kho.tab.vio == "USER_ENTERED")
SK.ghi("progress_updated", "running", "Lô 1"); SK.ghi("progress_updated", "running", "Lô 2")
ca("ghi chỉ gom, chưa gửi", len(kho.tab.dong) == 1)
SK.day()
ca("day gửi một lần cả phần đã gom", len(kho.tab.dong) == 3)
SK.ghi("model_switched", "warning", "chuyển model", mot_lan="or"); SK.ghi("model_switched", "warning", "chuyển model", mot_lan="or"); SK.day()
ca("mot_lan: báo chuyển model chỉ một lần mỗi lượt", sum(1 for r in kho.tab.dong if r[4] == "model_switched") == 1)
SK.ket_thuc(True, "Lượt xong", {"ai": 5}, het_han_muc=True)
cuoi = kho.tab.dong[-2:]
ca("ket_thuc: báo hết hạn mức (warning) rồi completed", cuoi[0][4] == "quota_exceeded" and cuoi[1][5] == "completed")
n = len(kho.tab.dong); SK.loi_cuoi("lỗi sau khi đã đóng")
ca("loi_cuoi sau khi đã đóng không ghi thêm", len(kho.tab.dong) == n)

kho2 = Kho(co_tab=False)
SK.bat_dau(kho2, "docDe")
ca("chưa có tab SuKien → tạo tab đúng tiêu đề", kho2.tao == ("SuKien", 9) and kho2.tab.tieu_de == [SK.COT])
SK.loi_cuoi(RuntimeError("API key not valid"))
ca("loi_cuoi khi chưa đóng → sự kiện failed", kho2.tab.dong[-1][5] == "failed" and "API key" in kho2.tab.dong[-1][7])

kho3 = Kho(Tab(hong=True))
try:
    SK.bat_dau(kho3, "tuGiai"); SK.ghi("progress_updated", "running", "x"); SK.day(); SK.ket_thuc(True, "xong")
    ca("Sheets lỗi khi ghi sự kiện → chỉ cảnh báo, không làm sập việc chính", True)
except Exception as e:
    ca("Sheets lỗi khi ghi sự kiện → chỉ cảnh báo, không làm sập việc chính", False)

SK.BAT = False
kho4 = Kho(); SK.bat_dau(kho4, "raSoat"); SK.ghi("x", "running", "y"); SK.day(); SK.ket_thuc(True, "z")
ca("công tắc GHI_SU_KIEN tắt → không ghi gì", kho4.tab.dong == [])

print("\nTẤT CẢ ĐẠT" if not LOI else "\n%d CA SAI" % len(LOI))
sys.exit(1 if LOI else 0)
