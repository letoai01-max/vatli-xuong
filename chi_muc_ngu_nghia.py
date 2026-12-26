"""
chi_muc_ngu_nghia.py – CHỈ MỤC NGỮ NGHĨA CHO NGÂN HÀNG CÂU HỎI (Python, GitHub Actions)                     [27/12/2026]

Bổ sung cho chi_muc_trung.py (so chữ, 3 từ liên tiếp): tìm câu CÙNG Ý dù diễn đạt khác, đổi thứ tự, đổi cách hỏi.
  • Nhúng véc-tơ từng câu bằng Cloudflare Workers AI (bge-m3, đọc tốt tiếng Việt) – sở trường rẻ nhất của khoá Cloudflare.
  • Chỉ nhúng câu MỚI hoặc câu ĐÃ SỬA (so mã băm nội dung), câu chờ duyệt trước. Hết trần neuron trong ngày thì dừng,
    lượt sau làm tiếp. Lần đầu (cả ngân hàng) mất vài ngày, sau đó mỗi ngày chỉ còn vài trăm câu mới.
  • Véc-tơ 1024 chiều được chiếu xuống 256 chiều (phép chiếu trực giao cố định) và lưu int8: 1 câu ≈ 256 byte.
    Kho véc-tơ nằm trong bộ nhớ đệm của GitHub Actions (không làm phình repo). Mất bộ nhớ đệm thì tự nhúng lại dần.

CHỈ ĐỌC NganHangCauHoi. Ghi:
  1. Tab ChiMucNguNghia (ghi đè mỗi lượt): Mã câu | Giống ý nhất | Giống ý (%) | Câu 2 | % | Câu 3 | % | Cập nhật
     – chỉ câu có câu khác giống ý từ NGUONG_GHI_NN% (mặc định 88). duyet_cau.py (tầng 1) đọc tab này để GHI CHÚ, không tự loại.
  2. chi_muc_ngu_nghia/tuong_tu.json (công khai, nhỏ): câu cùng ý của các câu đang chờ duyệt trong questions.json, cho trang web.
  3. cf_su_dung.json: số neuron Cloudflare đã dùng (qua cf_ai.ghi_so).
Lưu ý: véc-tơ ngữ nghĩa gần như không phân biệt số liệu, nên "cùng ý" gồm cả câu đổi số. Kết hợp với ChiMucTrung để biết chép lại hay đổi số.

Biến môi trường: GOOGLE_CREDENTIALS, CF_API_TOKEN, CF_ACCOUNT_ID; tuỳ chọn THU_MUC_CHI_MUC (chi_muc_ngu_nghia_kho),
  NGUONG_GHI_NN (88), THOI_GIAN_TOI_DA_PHUT (15), CHI_MUC_NGU_NGHIA = false (tắt), NN_SONG_SONG (3).
"""
import datetime as dt
import hashlib
import json
import os
import re
import sys
import time
from concurrent.futures import ThreadPoolExecutor

import numpy as np

import cf_ai as CF

try:
    import su_kien as SK
except Exception:
    SK = None

TAB_NH, TAB_NN = "NganHangCauHoi", "ChiMucNguNghia"
TIEU_DE = ["Mã câu", "Giống ý nhất", "Giống ý (%)", "Câu 2", "Giống ý 2 (%)", "Câu 3", "Giống ý 3 (%)", "Cập nhật"]
TEN_AGENT = "Xưởng chỉ mục ngữ nghĩa (Python)"
THU_MUC = os.environ.get("THU_MUC_CHI_MUC", "chi_muc_ngu_nghia_kho")
TEP_KHO = "chi_muc.npz"
TEP_CHIEU = "phep_chieu.npy"
TEP_WEB = os.path.join("chi_muc_ngu_nghia", "tuong_tu.json")
SO_CHIEU_GOC, SO_CHIEU = 1024, 256
HAT_GIONG = 20261227
NGUONG_GHI = float(os.environ.get("NGUONG_GHI_NN", "88"))
NGUONG_WEB = 82.0
THOI_GIAN_TOI_DA = float(os.environ.get("THOI_GIAN_TOI_DA_PHUT", "15")) * 60
SONG_SONG = max(1, min(6, int(os.environ.get("NN_SONG_SONG", "3") or 3)))
TRANG_THAI_CHO = ("", "chưa duyệt", "cần người xem", "cần sửa")
BAT_DAU = time.time()
TZ = dt.timezone(dt.timedelta(hours=7))


def tat(v):
    return str(v).strip().lower() in ("false", "0", "no", "off", "tat", "tắt")


# ============================== HÀM THUẦN (kiểm thử không cần mạng) ==============================
def van_ban_cau(noi_dung, phuong_an, dang=""):
    """Chuỗi đem nhúng: giữ chữ có dấu và số liệu, bỏ vỏ LaTeX để model đọc như văn bản thường."""
    s = "%s\n%s" % (noi_dung or "", phuong_an or "")
    s = re.sub(r"\\(?:text|mathrm|mathbf|textbf|operatorname)\s*\{([^{}]*)\}", r"\1", s)
    s = re.sub(r"\\frac\s*\{([^{}]*)\}\s*\{([^{}]*)\}", r"(\1)/(\2)", s)
    s = re.sub(r"\\(cdot|times)", "*", s)
    s = re.sub(r"\\([a-zA-Z]+)", r"\1", s)              # \alpha → alpha, \Delta → Delta
    s = re.sub(r"[${}^_~]", " ", s)
    s = re.sub(r"[ \t]+", " ", s)
    s = re.sub(r"\n\s*\n+", "\n", s).strip()
    return (("[%s] " % dang) if dang else "") + s[:1500]


def bam(chu):
    return hashlib.md5(chu.encode("utf-8")).hexdigest()[:12]


def phep_chieu(so_goc=SO_CHIEU_GOC, so_moi=SO_CHIEU, hat=HAT_GIONG):
    """Ma trận chiếu trực giao cố định (so_goc × so_moi). RandomState cho kết quả như nhau trên mọi máy."""
    a = np.random.RandomState(hat).standard_normal((so_goc, so_moi))
    q, _ = np.linalg.qr(a)
    return q.astype(np.float32)


def nen(vec, chieu):
    """Véc-tơ gốc → int8 đã chuẩn hoá (cos giữ gần đúng: sai lệch ~0,01 với cặp rất giống)."""
    v = np.asarray(vec, dtype=np.float32).reshape(len(vec), -1) @ chieu
    v /= np.maximum(np.linalg.norm(v, axis=1, keepdims=True), 1e-9)
    return np.clip(np.rint(v * 127), -127, 127).astype(np.int8)


def lang_gieng(v_i8, k=3, khoi=2048):
    """Mỗi hàng → k hàng giống nhất (khác chính nó). Trả (chỉ số [n,k], cos [n,k]). Tính theo khối để không tốn bộ nhớ."""
    n = len(v_i8)
    if n < 2:
        return np.zeros((n, 0), int), np.zeros((n, 0), np.float32)
    k = min(k, n - 1)
    v = v_i8.astype(np.float32) / 127.0
    v /= np.maximum(np.linalg.norm(v, axis=1, keepdims=True), 1e-9)
    ci, cs = np.zeros((n, k), np.int64), np.zeros((n, k), np.float32)
    for a in range(0, n, khoi):
        s = v[a:a + khoi] @ v.T
        s[np.arange(len(s)), np.arange(a, a + len(s))] = -2.0          # bỏ chính nó
        p = np.argpartition(-s, k, axis=1)[:, :k] if n - 1 > k else np.argsort(-s, axis=1)[:, :k]
        sp = np.take_along_axis(s, p, axis=1)
        o = np.argsort(-sp, axis=1)
        ci[a:a + khoi], cs[a:a + khoi] = np.take_along_axis(p, o, axis=1), np.take_along_axis(sp, o, axis=1)
    return ci, cs


def thu_tu_can_nhung(cau, kho_bam):
    """Câu chưa có véc-tơ hoặc đã sửa nội dung. Câu đang chờ duyệt trước, rồi câu mới (dòng dưới) trước."""
    can = [c for c in cau if kho_bam.get(c["ma"]) != c["bam"]]
    can.sort(key=lambda c: (0 if c["cho"] else 1, -c["dong"]))
    return can


def doc_bang(d):
    """Giá trị tab NganHangCauHoi → danh sách câu dùng được (bỏ câu Loại, câu quá ngắn, mã trùng)."""
    if not d:
        return []
    td = [str(t).strip() for t in d[0]]
    c = {t: td.index(t) for t in ["Mã câu", "Nội dung", "Phương án", "Trạng thái duyệt", "Dạng", "Lớp"] if t in td}
    if "Mã câu" not in c or "Nội dung" not in c:
        raise ValueError("NganHangCauHoi thiếu cột Mã câu / Nội dung")
    o = lambda r, k: str(r[c[k]]).strip() if k in c and c[k] < len(r) else ""
    cau, da_co = [], set()
    for i, r in enumerate(d[1:], start=2):
        ma, nd, tt = o(r, "Mã câu"), o(r, "Nội dung"), o(r, "Trạng thái duyệt")
        if not ma or ma in da_co or len(nd) < 15 or tt == "Loại":
            continue
        da_co.add(ma)
        chu = van_ban_cau(nd, o(r, "Phương án"), o(r, "Dạng"))
        cau.append({"ma": ma, "chu": chu, "bam": bam(chu), "tt": tt or "Chưa duyệt", "cho": tt.lower() in TRANG_THAI_CHO,
                    "dong": i, "lop": o(r, "Lớp"), "trich": re.sub(r"\s+", " ", nd)[:110]})
    return cau


def hang_tab(ma, ci, cs, nguong, luc):
    """Các dòng của tab ChiMucNguNghia (chỉ câu có câu khác giống ý ≥ ngưỡng)."""
    dong = [TIEU_DE]
    for i in range(len(ma)):
        if not len(cs[i]) or cs[i][0] * 100 < nguong:
            continue
        h = [ma[i]]
        for j, s in zip(ci[i], cs[i]):
            if s * 100 >= nguong:
                h += [ma[j], int(round(float(s) * 100))]
        h += [""] * (len(TIEU_DE) - 1 - len(h)) + [luc]
        dong.append(h)
    return dong


# ============================== KHO VÉC-TƠ ==============================
def nap_kho():
    """(dict mã→(băm, véc-tơ int8), ma trận chiếu). Kho hỏng hoặc khác cấu hình → kho rỗng."""
    os.makedirs(THU_MUC, exist_ok=True)
    p_chieu = os.path.join(THU_MUC, TEP_CHIEU)
    chieu = None
    if os.path.isfile(p_chieu):
        try:
            chieu = np.load(p_chieu)
            if chieu.shape != (SO_CHIEU_GOC, SO_CHIEU):
                chieu = None
        except Exception:
            chieu = None
    if chieu is None:
        chieu = phep_chieu()
        np.save(p_chieu, chieu)
    kho = {}
    p = os.path.join(THU_MUC, TEP_KHO)
    if os.path.isfile(p):
        try:
            z = np.load(p, allow_pickle=False)
            if str(z["model"]) == CF._bien("CF_MODEL_NHUNG", "@cf/baai/bge-m3") and z["v"].shape[1:] == (SO_CHIEU,):
                kho = {str(m): (str(b), v) for m, b, v in zip(z["ma"], z["bam"], z["v"])}
            else:
                print("ℹ️ Kho véc-tơ cũ dùng model/số chiều khác – nhúng lại từ đầu.", flush=True)
        except Exception as e:
            print("⚠️ Kho véc-tơ hỏng (%s) – nhúng lại từ đầu." % type(e).__name__, flush=True)
    return kho, chieu


def luu_kho(kho):
    ma = sorted(kho)
    v = np.stack([kho[m][1] for m in ma]) if ma else np.zeros((0, SO_CHIEU), np.int8)
    tam = os.path.join(THU_MUC, TEP_KHO + ".tmp.npz")
    np.savez_compressed(tam, ma=np.array(ma, dtype=str), bam=np.array([kho[m][0] for m in ma], dtype=str), v=v,
                        model=np.array(CF._bien("CF_MODEL_NHUNG", "@cf/baai/bge-m3")))
    os.replace(tam, os.path.join(THU_MUC, TEP_KHO))


# ============================== NHÚNG ==============================
def nhung_dan(can, kho, chieu):
    """Nhúng theo lô (song song vừa phải) cho tới khi hết việc, hết giờ hoặc hết trần neuron. Trả (số đã nhúng, lí do dừng)."""
    lo = [can[i:i + CF.LO_NHUNG] for i in range(0, len(can), CF.LO_NHUNG)]
    da, dung = 0, ""

    def mot_lo(ds):
        return ds, CF.nhung([c["chu"] for c in ds])

    with ThreadPoolExecutor(SONG_SONG) as ex:
        for k in range(0, len(lo), SONG_SONG):
            if time.time() - BAT_DAU > THOI_GIAN_TOI_DA - 120:
                dung = "hết giờ của lượt"
                break
            tuong_lai = [ex.submit(mot_lo, x) for x in lo[k:k + SONG_SONG]]
            for f in tuong_lai:
                try:
                    ds, vec = f.result()
                except CF.HetNganSach as e:
                    dung = str(e)
                    continue
                except Exception as e:
                    print("  ⚠️ Một lô nhúng lỗi (lượt sau thử lại): %s" % str(e)[:160], flush=True)
                    continue
                q = nen(vec, chieu)
                for c, v in zip(ds, q):
                    kho[c["ma"]] = (c["bam"], v)
                da += len(ds)
            if dung:
                break
            if SK and (k // SONG_SONG) % 10 == 9:
                SK.ghi("progress_updated", "running", "Đã nhúng %d/%d câu" % (da, len(can)), {"da_nhung": da, "can": len(can)})
                SK.day()
    return da, dung


# ============================== CHẠY ==============================
def doc_nut(kho):
    try:
        return {str(r[0]).strip(): (str(r[1]).strip() if len(r) > 1 else "")
                for r in kho.worksheet("CauHinh").get_all_values()[1:] if r and str(r[0]).strip()}
    except Exception:
        return {}


def ghi_tab(kho, dong):
    try:
        tab = kho.worksheet(TAB_NN)
    except Exception:
        tab = kho.add_worksheet(TAB_NN, rows=max(100, len(dong) + 10), cols=len(TIEU_DE))
    if tab.row_count < len(dong) + 5:
        tab.add_rows(len(dong) + 5 - tab.row_count)
    tab.update(range_name="A1", values=dong, value_input_option="RAW")
    if tab.row_count > len(dong):
        tab.batch_clear(["A%d:H%d" % (len(dong) + 1, tab.row_count)])


def ghi_web(cau_theo_ma, ma, ci, cs, tien_do, luc):
    """tuong_tu.json: câu cùng ý của các câu trong questions.json (trang duyệt). Không có questions.json thì bỏ qua."""
    try:
        with open("questions.json", encoding="utf-8") as f:
            ds = json.load(f)
        can = {str(x.get("ma_cau") or "") for x in (ds if isinstance(ds, list) else [])}
    except Exception:
        can = set()
    vi_tri = {m: i for i, m in enumerate(ma)}
    ra = {}
    for m in can:
        i = vi_tri.get(m)
        if i is None:
            continue
        g = []
        for j, s in zip(ci[i], cs[i]):
            if s * 100 < NGUONG_WEB:
                continue
            c = cau_theo_ma.get(ma[j], {})
            g.append({"ma": ma[j], "giong": int(round(float(s) * 100)), "tt": c.get("tt", ""), "trich": c.get("trich", "")})
        if g:
            ra[m] = g
    os.makedirs(os.path.dirname(TEP_WEB), exist_ok=True)
    with open(TEP_WEB, "w", encoding="utf-8") as f:
        json.dump({"cap_nhat": luc, "model": CF._bien("CF_MODEL_NHUNG", "@cf/baai/bge-m3"), "nguong": NGUONG_WEB,
                   "tien_do": tien_do, "cau": ra}, f, ensure_ascii=False, separators=(",", ":"))
    print("🌐 Đã ghi %s (%d câu chờ duyệt có câu cùng ý)." % (TEP_WEB, len(ra)), flush=True)


def nhip(kho, ok, ghi_chu):
    try:
        t = kho.worksheet("Agent")
        ten = t.col_values(1)
        luc = dt.datetime.now(TZ).strftime("%d/%m/%Y %H:%M")
        if TEN_AGENT in ten:
            dong = ten.index(TEN_AGENT) + 1
        else:
            dong = len(ten) + 1
            t.update(range_name="A%d:D%d" % (dong, dong), values=[[TEN_AGENT, "Miễn phí", "", 26]], value_input_option="USER_ENTERED")
        t.update(range_name=("E%d" if ok else "F%d") % dong, values=[[luc]], value_input_option="USER_ENTERED")
        t.update(range_name="G%d" % dong, values=[[ghi_chu[:300]]], value_input_option="RAW")
    except Exception as e:
        print("⚠️ Không ghi được nhịp Agent: %s" % str(e)[:120], flush=True)


def main():
    import doc_de as X
    gc, _, sa = X.ket_noi()
    print("Tài khoản dịch vụ:", sa, flush=True)
    kho_gs = gc.open_by_key(X.ID_KHO_CHUNG)
    nut = doc_nut(kho_gs)
    if tat(os.environ.get("CHI_MUC_NGU_NGHIA", "true")) or tat(nut.get("CHI_MUC_NGU_NGHIA", "true")):
        print("⏹️ CHI_MUC_NGU_NGHIA đang tắt – nghỉ lượt này.", flush=True)
        return
    if not CF.co_khoa():
        print("⏹️ Chưa có CF_API_TOKEN / CF_ACCOUNT_ID (hoặc CF_AI = 0) – bỏ qua chỉ mục ngữ nghĩa, không ảnh hưởng việc khác.", flush=True)
        return
    global NGUONG_GHI
    try:
        NGUONG_GHI = min(99.0, max(70.0, float(nut["NGUONG_GHI_NN"])))
    except (KeyError, ValueError):
        pass
    if SK:
        SK.bat_dau(kho_gs, "chiMucNguNghia", "Bắt đầu lượt chỉ mục ngữ nghĩa")
    CF.bat_dau(kho_gs)
    try:
        cau = doc_bang(kho_gs.worksheet(TAB_NH).get_all_values())
        kho, chieu = nap_kho()
        hien = {c["ma"] for c in cau}
        bo = [m for m in kho if m not in hien]                   # câu đã xoá / đã Loại: bỏ khỏi kho
        for m in bo:
            del kho[m]
        can = thu_tu_can_nhung(cau, {m: b for m, (b, _) in kho.items()})
        print("📚 %d câu dùng được; kho có %d véc-tơ (bỏ %d câu không còn); cần nhúng %d câu (%d câu chờ duyệt)."
              % (len(cau), len(kho), len(bo), len(can), sum(1 for c in can if c["cho"])), flush=True)
        da, dung = nhung_dan(can, kho, chieu) if can else (0, "")
        luu_kho(kho)
        con = len(can) - da
        print("✅ Nhúng thêm %d câu%s. Còn %d câu chưa nhúng." % (da, (" (dừng: %s)" % dung) if dung else "", con), flush=True)

        theo_ma = {c["ma"]: c for c in cau}
        ma = [m for m in sorted(kho) if m in theo_ma]
        v = np.stack([kho[m][1] for m in ma]) if ma else np.zeros((0, SO_CHIEU), np.int8)
        t1 = time.time()
        ci, cs = lang_gieng(v, k=3)
        luc = dt.datetime.now(TZ).strftime("%d/%m/%Y %H:%M")
        dong = hang_tab(ma, ci, cs, NGUONG_GHI, luc)
        ghi_tab(kho_gs, dong)
        tien_do = {"tong": len(cau), "da_nhung": len(ma), "con": max(0, len(cau) - len(ma))}
        ghi_web(theo_ma, ma, ci, cs, tien_do, luc)
        rat = sum(1 for h in dong[1:] if h[2] >= 95)
        tom = ("Chỉ mục ngữ nghĩa %s: đã nhúng %d/%d câu (+%d lượt này), %d câu có câu cùng ý ≥%d%% (%d câu ≥95%%). "
               "Cloudflare hôm nay ~%.0f/%d neuron. So láng giềng %.0f giây." % (
                   luc, len(ma), len(cau), da, len(dong) - 1, NGUONG_GHI, rat, CF.da_dung(), CF.tran_ngay(), time.time() - t1))
        print("📊 " + tom, flush=True)
        nhip(kho_gs, True, tom)
        if SK:
            SK.ket_thuc(True, tom, {"da_nhung": len(ma), "tong": len(cau), "them": da, "cung_y": len(dong) - 1},
                        het_han_muc=bool(dung and "hết" in dung.lower()))
    except Exception as e:
        if SK:
            SK.loi_cuoi(str(e)[:300])
        nhip(kho_gs, False, "Lỗi chỉ mục ngữ nghĩa: %s" % str(e)[:200])
        raise
    finally:
        CF.ghi_so(kho_gs, xuat=True)


if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        print("❌ %s" % e, flush=True)
        sys.exit(1)
