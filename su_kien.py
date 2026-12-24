"""
su_kien.py – GHI SỰ KIỆN CHUẨN CỦA XƯỞNG VÀO TAB "SuKien" CỦA KHO CHUNG (GitHub Actions).   [25/12/2026]

Dùng chung khuôn với CommandCenter.gs (Apps Script) để AI Command Center thấy tiến độ thật của xưởng:
  event_id | timestamp | job_id | agent_id | event_type | status | stage | message | metrics
  - job_id = "GH-<GITHUB_RUN_ID>" (CommandCenter.gs suy ra cùng mã từ đường dẫn lượt chạy → truy vết được một nhiệm vụ).
  - status theo bộ chuẩn: queued, assigned, running, waiting_human, retrying, completed, warning, failed, cancelled.

Cách dùng trong một việc của xưởng:
    import su_kien as SK
    SK.bat_dau(kho, "duyetCau", "Bắt đầu lượt duyệt")          # ghi ngay
    SK.ghi("progress_updated", "running", "Lô 2/5 …", {...})     # gom lại
    SK.day()                                                      # ghi phần đã gom (gọi sau mỗi lô / mỗi file)
    SK.ket_thuc(True, "Lượt …: 40 AI duyệt …")                   # ghi + đóng
    SK.loi_cuoi("thông báo lỗi")                                  # trong khối except cuối

NGUYÊN TẮC: phần phụ không làm hỏng việc chính. Mọi lỗi ghi sự kiện chỉ in cảnh báo và bị bỏ qua.
Công tắc: GHI_SU_KIEN = false → không ghi gì (y như bản cũ).
"""
import datetime as dt, json, os, random

BAT = os.environ.get("GHI_SU_KIEN", "true").strip().lower() not in ("false", "0", "no", "off", "tat", "tắt")
TAB = "SuKien"
COT = ["event_id", "timestamp", "job_id", "agent_id", "event_type", "status", "stage", "message", "metrics"]
CONG_DOAN = {"docDe": "doc_de", "locHinh": "xu_ly_hinh", "lamGon": "chuan_hoa", "duyetCau": "kiem_dinh", "tuGiai": "kiem_dinh",
             "sangLoc": "duyet", "raSoat": "kiem_dinh", "kiemTrung": "kiem_dinh", "cuuLoai": "kiem_dinh", "cauMau": "xuat", "xuatDuLieu": "xuat"}
TZ = dt.timezone(dt.timedelta(hours=7))

_hien = {"tab": None, "agent": "", "job": "", "cho": [], "da_bao": set(), "da_dong": False}


def job_id():
    rid = os.environ.get("GITHUB_RUN_ID", "").strip()
    return ("GH-" + rid) if rid else "PY-" + dt.datetime.now(TZ).strftime("%Y%m%d%H%M%S")


def dong(agent, loai, trang_thai, tin, so_lieu=None, job=None, luc=None):
    """Một dòng đúng khuôn (hàm thuần, kiểm thử được)."""
    luc = luc or dt.datetime.now(TZ)
    eid = "EVT-%s-%04d" % (luc.strftime("%Y%m%d-%H%M%S"), random.randint(0, 9999))
    return [eid, luc.strftime("%Y-%m-%d %H:%M:%S"), job or _hien["job"] or job_id(), agent, loai, trang_thai,
            CONG_DOAN.get(agent, ""), str(tin or "")[:300], json.dumps(so_lieu, ensure_ascii=False)[:500] if so_lieu else ""]


def _tab(kho):
    try:
        return kho.worksheet(TAB)
    except Exception:                                   # chưa có tab → tạo (Apps Script cũng tạo đúng tiêu đề này)
        t = kho.add_worksheet(title=TAB, rows=1000, cols=len(COT))
        t.update(range_name="A1", values=[COT])
        return t


def bat_dau(kho, agent, tin="Bắt đầu lượt", so_lieu=None):
    if not BAT: return
    try:
        _hien.update(tab=_tab(kho), agent=agent, job=job_id(), cho=[], da_bao=set(), da_dong=False)
        _hien["cho"].append(dong(agent, "agent_started", "running", tin, so_lieu))
        day()
    except Exception as e:
        print("⚠️ Không ghi được sự kiện (bỏ qua):", str(e)[:120], flush=True)
        _hien["tab"] = None


def ghi(loai, trang_thai, tin, so_lieu=None, agent=None, mot_lan=None):
    """Gom một sự kiện. mot_lan="khoá" → mỗi lượt chỉ ghi một lần (VD báo chuyển model)."""
    if not BAT or not _hien["tab"]: return
    if mot_lan:
        if mot_lan in _hien["da_bao"]: return
        _hien["da_bao"].add(mot_lan)
    _hien["cho"].append(dong(agent or _hien["agent"], loai, trang_thai, tin, so_lieu))


def day():
    if not BAT or not _hien["tab"] or not _hien["cho"]: return
    try:
        _hien["tab"].append_rows(_hien["cho"], value_input_option="USER_ENTERED")   # timestamp → kiểu ngày giờ của Sheets
        _hien["cho"] = []
    except Exception as e:
        print("⚠️ Không ghi được sự kiện (bỏ qua):", str(e)[:120], flush=True)
        _hien["cho"] = _hien["cho"][-50:]                                           # giữ phần mới nhất để lần sau thử lại


def ket_thuc(ok, tin, so_lieu=None, het_han_muc=False):
    if not BAT or not _hien["tab"] or _hien["da_dong"]: return
    if het_han_muc: ghi("quota_exceeded", "warning", "Dừng vì hết hạn mức Gemini, lượt sau làm tiếp", mot_lan="het_han_muc")
    ghi("stage_completed" if ok else "agent_failed", "completed" if ok else "failed", tin, so_lieu)
    day()
    _hien["da_dong"] = True


def loi_cuoi(tin):
    if _hien["tab"] and not _hien["da_dong"]:
        ket_thuc(False, "Lỗi: " + str(tin)[:250])
