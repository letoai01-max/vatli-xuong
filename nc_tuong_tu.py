"""
nc_tuong_tu.py – TÌM ĐỀ TÀI / SÁNG KIẾN GẦN GIỐNG BẰNG CLOUDFLARE WORKERS AI (bge-m3)                   [27/12/2026]
Cho Agent Nghiên cứu & Sáng kiến (capability research.similarity_warning). Gọi từ NangCapV24.gs qua workflow
nghien_cuu_cf.yml. Tệp MỚI: không sửa nghien_cuu.py, cf_ai.py hay workflow nào đang chạy.

CHỈ CẢNH BÁO THAM KHẢO, KHÔNG KẾT LUẬN TRÙNG LẶP
  Nhúng tên + tóm tắt của đề tài đang làm và của các đề tài/sáng kiến khác mà Apps Script gửi kèm, rồi trả về
  những mục có độ giống nghĩa cao nhất (cosine). Giáo viên tự đọc và quyết định. Không sinh nội dung, không sửa hồ sơ.

MỌI LƯỢT GỌI CLOUDFLARE ĐI QUA CỔNG cf_ai.py, NÊN META - AGENT ĐIỀU PHỐI ĐƯỢC
  - Trần neuron cả ngày và sổ tab CF_SuDung dùng chung với chỉ mục ngữ nghĩa, tu_giai…;
  - Lượt gọi ghi vào Quota_SuDung với nhãn "xưởng cloudflare-bge-m3 [CLOUDFLARE_API_TOKEN]" và đẩy sang Meta (quota_xuong);
  - Thầy cho khoá CLOUDFLARE_API_TOKEN "nghỉ" trên trang điều phối của Meta → việc này bỏ qua, không gọi Cloudflare;
  - Tab CauHinh của Kho chung: NC_CF_SEARCH = false → tắt cho cả xưởng.
  Thiếu khoá, Meta cho nghỉ, đang tắt, hết trần: vẫn trả XONG với ganGiong rỗng và boQua = lí do. Hồ sơ không bị ảnh hưởng.

GÓI  goi_nc_TT_<mã>.json  (Apps Script chỉ gửi TÊN và TÓM TẮT, không gửi tên học sinh hay thông tin cá nhân)
  {"phienBan":1, "ma":"TT_SKKN-…", "loai":"tuong_tu", "truyVan":{"id":"SKKN-…","ten":"…","tomTat":"…"},
   "kho":[{"id":"…","ten":"…","tomTat":"…","nguon":"Sáng kiến đã công nhận"}, …], "nguong":0.72, "toiDa":6}
KẾT QUẢ (giao_thuc.Phien) XONG: {"ganGiong":[{"id","ten","nguon","diem"}], "soSoSanh":n, "model":"…", "neuron":x, "boQua":""}

BIẾN: NC_CF_TRAN (trần neuron mỗi lượt, mặc định 300), cùng các biến CF_* của cf_ai.py. Nhật ký không in nội dung đề tài.
"""
import base64
import json
import math
import os
import re
import sys
import unicodedata

LOAI = "tuong_tu"
TOI_DA_KHO = 400            # số mục so sánh tối đa mỗi lượt
TOI_DA_CHU = 600            # mỗi mục chỉ lấy chừng này kí tự (tên + tóm tắt)
NGUONG_MAC_DINH = 0.72
TOI_DA_TRA = 6
TEN_KHOA_META = ("CLOUDFLARE_API_TOKEN", "CF_API_TOKEN")


# ---------------- hàm thuần (kiểm thử không cần mạng) ----------------
def kiem_goi_tt(goi):
    loi = []
    if not isinstance(goi, dict):
        return ["gói không phải JSON object"]
    if goi.get("loai") != LOAI:
        loi.append("loai phải là '%s'" % LOAI)
    if not str(goi.get("ma") or "").strip():
        loi.append("thiếu ma")
    tv = goi.get("truyVan")
    if not isinstance(tv, dict) or not str(tv.get("ten") or "").strip():
        loi.append("thiếu truyVan.ten")
    if not isinstance(goi.get("kho"), list):
        loi.append("kho phải là danh sách")
    return loi


def _bo_dau(s):
    s = unicodedata.normalize("NFD", str(s or "").lower().replace("đ", "d"))
    return "".join(c for c in s if unicodedata.category(c) != "Mn")


def khoa_so_sanh(x):
    """Chuỗi chuẩn hoá để bỏ mục trùng y hệt (không dấu, gộp khoảng trắng, bỏ dấu câu)."""
    return re.sub(r"\s+", " ", re.sub(r"[^\w\s]", " ", _bo_dau(x))).strip()


def van_ban(muc):
    """Tên + tóm tắt, cắt gọn. Mục không có tên → chuỗi rỗng (bỏ)."""
    ten = re.sub(r"\s+", " ", str((muc or {}).get("ten") or "")).strip()
    if not ten:
        return ""
    tt = re.sub(r"\s+", " ", str((muc or {}).get("tomTat") or "")).strip()
    return (ten + (". " + tt if tt else ""))[:TOI_DA_CHU]


def chon_kho(goi):
    """Lọc kho: bỏ mục rỗng, bỏ chính đề tài đang làm, bỏ trùng y hệt; giữ thứ tự Apps Script gửi (ưu tiên trước)."""
    tv = goi.get("truyVan") or {}
    ma_tv, khoa_tv = str(tv.get("id") or ""), khoa_so_sanh(van_ban(tv))
    da, ra = set(), []
    for m in goi.get("kho") or []:
        if not isinstance(m, dict):
            continue
        vb = van_ban(m)
        k = khoa_so_sanh(vb)
        if not vb or (ma_tv and str(m.get("id") or "") == ma_tv) or k in da:
            continue
        da.add(k)
        ra.append({"id": str(m.get("id") or "")[:60], "ten": str(m.get("ten") or "")[:300], "nguon": str(m.get("nguon") or "")[:60],
                   "vb": vb, "trung_y_het": k == khoa_tv})
        if len(ra) >= TOI_DA_KHO:
            break
    return ra


def cat_theo_ngan_sach(ds, tran, uoc):
    """Giữ các mục đầu danh sách sao cho tổng neuron ước tính (kể cả câu truy vấn, uoc(None)) không vượt trần."""
    con = tran - uoc(None)
    ra = []
    for m in ds:
        n = uoc(m)
        if n > con:
            break
        con -= n
        ra.append(m)
    return ra


def cosine(a, b):
    s = sum(x * y for x, y in zip(a, b))
    na = math.sqrt(sum(x * x for x in a))
    nb = math.sqrt(sum(y * y for y in b))
    return s / (na * nb) if na and nb else 0.0


def xep_hang(vq, vs, ds, nguong=NGUONG_MAC_DINH, toi_da=TOI_DA_TRA):
    """Mục có cosine ≥ ngưỡng (hoặc trùng y hệt chữ), cao trước. Điểm làm tròn 2 chữ số."""
    ra = []
    for v, m in zip(vs, ds):
        d = cosine(vq, v)
        if d >= nguong or m.get("trung_y_het"):
            ra.append({"id": m["id"], "ten": m["ten"], "nguon": m["nguon"], "diem": round(max(d, 1.0 if m.get("trung_y_het") else d), 2)})
    ra.sort(key=lambda x: -x["diem"])
    return ra[:max(1, int(toi_da))]


def ly_do_bo_qua(co_khoa, khoa_nghi, nut):
    """Thứ tự kiểm: công tắc chung → Meta cho nghỉ → thiếu khoá. Trả '' nếu được chạy."""
    if str((nut or {}).get("NC_CF_SEARCH", "true")).strip().lower() in ("0", "false", "no", "off", "tat", "tắt", "khong", "không"):
        return "Tab CauHinh của Kho chung đang tắt NC_CF_SEARCH."
    if any(t in (khoa_nghi or ()) for t in TEN_KHOA_META):
        return "Meta - agent đang cho khoá Cloudflare nghỉ (trang điều phối)."
    if not co_khoa:
        return "Xưởng chưa có CLOUDFLARE_API_TOKEN / CLOUDFLARE_ACCOUNT_ID (hoặc CF_AI = 0)."
    return ""


def chay(goi, nhung, uoc_neuron_vb, tran):
    """Lõi việc: trả dict kết quả. nhung(list[str]) → list[vector]; uoc_neuron_vb(str) → neuron ước tính.
    Ném lại lỗi của nhung (HetNganSach / RuntimeError) cho main xử lí."""
    ds = chon_kho(goi)
    tv = van_ban(goi.get("truyVan") or {})
    ds = cat_theo_ngan_sach(ds, tran, lambda m: uoc_neuron_vb(tv if m is None else m["vb"]))
    if not ds:
        return {"ganGiong": [], "soSoSanh": 0, "boQua": "Không có đề tài nào khác để so sánh." if not goi.get("kho") else ""}
    v = nhung([tv] + [m["vb"] for m in ds])
    if len(v) != len(ds) + 1:
        raise RuntimeError("số véc-tơ không khớp")
    try:
        nguong = min(0.99, max(0.5, float(goi.get("nguong") or NGUONG_MAC_DINH)))
    except (TypeError, ValueError):
        nguong = NGUONG_MAC_DINH
    return {"ganGiong": xep_hang(v[0], v[1:], ds, nguong, goi.get("toiDa") or TOI_DA_TRA), "soSoSanh": len(ds), "nguong": nguong, "boQua": ""}


# ---------------- chạy thật ----------------
def ket_noi():
    """gspread (ghi sổ CF_SuDung / Quota_SuDung) + Drive (đọc gói, ghi kết quả) bằng một tài khoản dịch vụ."""
    import gspread
    from google.oauth2 import service_account
    from googleapiclient.discovery import build
    raw = os.environ["GOOGLE_CREDENTIALS"].strip()
    try:
        tt = json.loads(raw)
    except ValueError:
        tt = json.loads(base64.b64decode(raw).decode("utf-8"))
    if "private_key" in tt:
        tt["private_key"] = tt["private_key"].replace("\\n", "\n")
    cred = service_account.Credentials.from_service_account_info(
        tt, scopes=["https://www.googleapis.com/auth/spreadsheets", "https://www.googleapis.com/auth/drive"])
    return gspread.authorize(cred), build("drive", "v3", credentials=cred, cache_discovery=False)


def doc_nut(kho):
    try:
        return {str(r[0]).strip(): (str(r[1]).strip() if len(r) > 1 else "")
                for r in kho.worksheet("CauHinh").get_all_values()[1:] if r and str(r[0]).strip()}
    except Exception:
        return {}


def main():
    import cf_ai as CF
    import giao_thuc as G
    try:
        import quota_xuong as Q
    except Exception:
        Q = None
    gc, drive = ket_noi()
    goi = G.doc_json_drive(drive, os.environ["GOI_ID"])
    ph = G.Phien(drive, os.environ["KQ_ID"], goi)
    loi = kiem_goi_tt(goi)
    if loi:
        ph.loi("Gói không hợp lệ: " + "; ".join(loi))
        print("❌ Gói %s không hợp lệ: %s" % (goi.get("ma"), "; ".join(loi)), flush=True)
        return
    print("🔎 Việc %s – tìm đề tài gần giống (%d mục gửi kèm)" % (goi["ma"], len(goi.get("kho") or [])), flush=True)
    kho = None
    try:
        import de_cuong as DC
        kho = gc.open_by_key(DC.ID_KHO_CHUNG)
    except Exception as e:
        print("⚠️ Không mở được Kho chung (bỏ qua sổ neuron và công tắc chung): %s" % type(e).__name__, flush=True)
    nghi = frozenset()
    if Q:
        try:
            nghi = Q.khoa_nghi()
        except Exception:
            nghi = frozenset()
    bo = ly_do_bo_qua(CF.co_khoa(), nghi, doc_nut(kho) if kho is not None else {})
    model = CF._bien("CF_MODEL_NHUNG", "@cf/baai/bge-m3")
    if bo:
        print("⏹️ " + bo, flush=True)
        ph.phan_tram, ph.buoc = 100, "bỏ qua"
        ph.ghi("XONG", ep=True, ganGiong=[], soSoSanh=0, model="", neuron=0, boQua=bo)
        return
    ph.ghi("DANG_LAM", ep=True)
    if kho is not None:
        CF.bat_dau(kho)
    truoc = CF.da_dung()
    try:
        tran = float(os.environ.get("NC_CF_TRAN", "300") or 300)
    except ValueError:
        tran = 300.0
    try:
        kq = chay(goi, lambda ds: CF.nhung(ds, model), lambda vb: CF.uoc_neuron(model, CF.uoc_token(vb)), tran)
        kq.update(model=CF.ten_ngan(model), neuron=round(CF.da_dung() - truoc, 1))
        ph.phan_tram, ph.buoc = 100, "xong"
        ph.ghi("XONG", ep=True, **kq)
        print("📦 Xong %s: so %d mục, %d mục gần giống (điểm cao nhất %s), ~%.0f neuron." % (
            goi["ma"], kq.get("soSoSanh", 0), len(kq["ganGiong"]), kq["ganGiong"][0]["diem"] if kq["ganGiong"] else "–", kq["neuron"]), flush=True)
    except CF.HetNganSach as e:
        ph.phan_tram, ph.buoc = 100, "bỏ qua"
        ph.ghi("XONG", ep=True, ganGiong=[], soSoSanh=0, model=CF.ten_ngan(model), neuron=0,
               boQua="Cloudflare hết phần neuron hôm nay (%s). Thử lại sau 7h sáng." % str(e)[:120])
        print("⏸️ Hết trần neuron – bỏ qua, hồ sơ không bị ảnh hưởng.", flush=True)
    except Exception as e:
        ph.loi(type(e).__name__ + ": " + str(e)[:300])
        print("❌ %s" % type(e).__name__, flush=True)
    finally:
        if kho is not None:
            CF.ghi_so(kho)
            if Q:
                try:
                    Q.ghi_sheet(kho)
                except Exception:
                    pass


if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        print("❌ %s" % e, flush=True)
        sys.exit(1)
