"""
sua_de_xuong.py – SỬA CÂU THEO YÊU CẦU CỦA THẦY cho đề do xưởng tạo (gói loai = "sua_cau"; chạy sua_de.yml).

[22/12/2026] Tệp BỔ SUNG – cài đặt loại việc "sua_cau" đã khai báo trong giao_thuc.py (trước đây tao_de.py ghi "Chưa có").
Dùng lại tao_de.py (soạn JSON, chuẩn hoá, cổng chất lượng, vẽ hình) và xuat_de_v2.py (xuất Word) – không sửa hai tệp đó.

GÓI (goi_de_<SD-…>.json)
  phienBan 2 · loai "sua_cau" · ma "SD-221226-191500"
  cauHinh, trangThai0, tuyChon, thamSo : CHÉP NGUYÊN từ gói tạo đề gốc (TD-…) – để giữ đúng khối, chỉ báo, mẫu Word
  phieu {de: {phan1..4} (deThi của ket_qua gốc), cau: [{phan, so, y: ""|"a".."d", kieu, lyDo}], tuDo: ""}
  nguon {ma: "TD-…", kq: <id ket_qua gốc>}
  dich  {docxHS, docxGV}  = HAI TỆP WORD CỦA ĐỀ GỐC (ghi đè tại chỗ, link không đổi; Apps Script đã sao lưu bản cũ)

QUY TRÌNH
  1. Mỗi phần có câu cần sửa: một lượt Gemini soạn lại ĐÚNG các câu đó theo yêu cầu (giữ chỉ báo, mức độ, mã chỉ báo, thực tiễn).
     Sửa MỘT ý Phần II: 3 ý còn lại và Đ/S của chúng được chép nguyên văn từ câu cũ (máy ép, không tin AI).
  2. Cổng chất lượng CHỈ trên các câu vừa sửa (giải độc lập bằng code + Groq); lệch → soạn lại 1 lần; còn lệch → cảnh báo.
  3. Hình: câu KHÔNG sửa lấy lại nguyên ảnh trong file Word GV cũ (không vẽ lại, không tốn lượt); câu sửa có hình thì vẽ mới.
  4. Xuất Word HS, GV → ghi đè hai tệp gốc. ket_qua: deThi mới, tomTat {daSua, ...}. Apps Script chép deThi mới về ket_qua gốc.
  Hết hạn mức → HOAN (Apps Script gửi lại sau).
"""
import copy
import datetime as dt
import io
import json
import os
import re
import shutil
import tempfile

import tao_de as TD

X, GT, XD, CD = TD.X, TD.GT, TD.XD, TD.CD
LA_MA = ["", "I", "II", "III", "IV"]
KIEU = {
    "doiCau": "Thay bằng MỘT CÂU KHÁC cùng chỉ báo, cùng mức độ, cùng dạng (không chỉ đổi số liệu).",
    "dapAn": "Đáp án hoặc lời giải đang SAI: giải lại cẩn thận, sửa cho đúng (sửa đề nếu đề mơ hồ).",
    "soLieu": "Sửa số liệu, đơn vị cho hợp lí, thực tế; tính lại đáp án.",
    "loiVan": "Viết lại lời văn cho rõ ràng, chính xác; KHÔNG đổi kiến thức, số liệu, đáp án.",
    "mucDo": "Đổi mức độ theo ghi chú của giáo viên (dễ hơn hoặc khó hơn), giữ chỉ báo.",
    "hinh": "Thêm hoặc sửa hình, bảng số liệu, đồ thị cho câu (trường hinhAnh).",
    "khac": "Làm theo ghi chú của giáo viên.",
    "hienThi": "",      # chỉ vá lỗi hiển thị công thức, đơn vị rồi xuất lại Word – KHÔNG gọi AI, không đổi nội dung
}

# ============================================================ vá LaTeX bị JSON nuốt dấu "\"
# AI viết \text{kg} với MỘT dấu "\" → JSON đọc "\t" thành dấu TAB → "2000<tab>ext{kg}" → Word hiện "2000extkg".
# Tương tự \frac (\f), \beta (\b), \rho (\r), \nu (\n). Chỉ vá khi ký tự điều khiển đứng ngay trước đuôi một lệnh LaTeX quen.
_DUOI_LENH = {       # ký tự điều khiển → (chữ cái của lệnh, đuôi lệnh LaTeX hay gặp)
    "\t": ("t", r"ext|imes|au(?![a-z])|heta|an(?![a-z])|o(?![a-z])|frac|ilde|riangle"),
    "\f": ("f", r"rac|orall"),
    "\b": ("b", r"eta|ar(?![a-z])|oldsymbol|egin|ig|ullet"),
    "\r": ("r", r"ho(?![a-z])|ightarrow|ight(?![a-z])|m(?![a-z])|angle"),
    "\n": ("n", r"u(?![a-z])|eq(?![a-z])|abla|ot(?![a-z])|ewline"),
}
_RE_VA = [(re.compile(re.escape(k) + r"(?=(?:%s))" % duoi), "\\" + chu) for k, (chu, duoi) in _DUOI_LENH.items()]


def va_latex(v):
    """Chuỗi / danh sách / dict: trả lại dấu "\\" cho lệnh LaTeX bị đọc thành ký tự điều khiển."""
    if isinstance(v, str):
        for r, thay in _RE_VA:
            v = r.sub(lambda m, t=thay: t, v)
        return v
    if isinstance(v, list):
        return [va_latex(x) for x in v]
    if isinstance(v, dict):
        return {k: va_latex(x) for k, x in v.items()}
    return v


# ============================================================ phiếu
def doc_phieu(goi):
    """→ ({phan: [(so, y, kieu, lyDo)]}, tuDo, loi[]). Kiểm số câu có trong đề."""
    ph = goi.get("phieu") or {}
    de = ph.get("de") or {}
    theo, loi = {}, []
    for c in ph.get("cau") or []:
        try:
            p, so = int(c.get("phan")), int(c.get("so"))
        except (TypeError, ValueError):
            loi.append("dòng phiếu thiếu phần/câu: %r" % c)
            continue
        n = len(de.get("phan%d" % p) or []) if 1 <= p <= 4 else 0
        if not (1 <= so <= n):
            loi.append("Phần %s không có câu %d (đề có %d câu)." % (LA_MA[p] if 1 <= p <= 4 else p, so, n))
            continue
        y = str(c.get("y") or "").strip().lower()
        y = y if p == 2 and y in ("a", "b", "c", "d") else ""
        lst = theo.setdefault(p, [])
        if not any(x[0] == so and x[1] == y for x in lst):
            lst.append((so, y, str(c.get("kieu") or "khac"), str(c.get("lyDo") or "").strip()[:600]))
    return theo, str(ph.get("tuDo") or "").strip()[:1200], loi


# ============================================================ soạn lại
def lenh_sua_phan(goi, de, p, muc, tu_do):
    t0 = goi.get("trangThai0") or {}
    dm = (t0.get("dm") or {}).get("p%d" % p) or []
    ds = de["phan%d" % p]
    cau = []
    for so, y, kieu, ly in muc:
        o = {"so": so, "yeuCauSua": KIEU.get(kieu, KIEU["khac"]), "cauHienTai": ds[so - 1],
             "yeuCauDacTa": dm[so - 1] if so - 1 < len(dm) else ""}
        if ly:
            o["ghiChuGiaoVien"] = ly
        if y:
            o["chiSuaY"] = ("%s) – CHỈ viết lại ý %s (trường %s); ba ý còn lại giữ NGUYÊN VĂN và giữ nguyên Đ/S; dapAn ghi đủ 4 ý; "
                            "sau khi sửa câu vẫn phải đủ 2 ý định lượng – 2 ý định tính và 2 Đúng – 2 Sai, ghi loaiY đủ 4 ý" % (y, y, y.upper()))
        cau.append(o)
    return ("Giáo viên yêu cầu SỬA các câu PHẦN %d dưới đây của đề đã duyệt. Với MỖI câu: làm đúng yêu cầu, rồi TỰ GIẢI LẠI từng bước để đáp án chắc chắn đúng. "
            "Giữ nguyên chỉ báo, mức độ, chủ đề, độ gọn (trừ khi giáo viên yêu cầu khác). %s%s%s\n\nCÁC CÂU CẦN SỬA:\n%s\n\n"
            "Trả về ĐÚNG dạng {\"cau\": [ ... ]} (khoá ngoài cùng là \"cau\"), mỗi phần tử là câu đã sửa có thêm trường \"so\" (số câu như trên) "
            "và các trường giống MỘT phần tử trong mẫu sau (chỉ lấy cấu trúc một câu, KHÔNG dùng khoá phan1…phan4): %s") % (
        p, TD.LUAT[p], TD.quy_dinh_phan(p), ("\nYêu cầu chung của giáo viên: " + tu_do) if tu_do else "",
        json.dumps(cau, ensure_ascii=False), TD.MAU[p])


def ghep_cau(cu, moi, y):
    """Câu mới từ AI → câu đưa vào đề. Giữ mã chỉ báo, thực tiễn, hình (nếu AI không gửi). Sửa một ý: ép 3 ý kia như cũ."""
    moi = dict(moi)
    for k in ("maChiBao", "maChiBaoY", "thucTien", "hinhAnh"):
        if k not in moi and k in cu:
            moi[k] = cu[k]
    if y:
        cu_ds, moi_ds = _doc_ds(cu.get("dapAn")), _doc_ds(moi.get("dapAn"), du=False)
        ra = dict(cu)
        ra[y.upper()] = moi.get(y.upper()) or cu.get(y.upper())
        gt = dict(cu_ds or {})
        if moi_ds and y in moi_ds:
            gt[y] = moi_ds[y]
        if len(gt) == 4:
            ra["dapAn"] = ", ".join("%s) %s" % (k, "Đ" if gt[k] else "S") for k in "abcd")
        if moi.get("loiGiai"):
            ra["loiGiai"] = moi["loiGiai"]
        lm = moi.get("loaiY")                 # [22/12/2026] Bộ quy tắc: cập nhật phân loại của đúng ý vừa sửa
        if isinstance(lm, list) and len(lm) == 4:
            lc = list(cu.get("loaiY")) if isinstance(cu.get("loaiY"), list) and len(cu.get("loaiY")) == 4 else list(lm)
            lc["abcd".index(y)] = lm["abcd".index(y)]
            ra["loaiY"] = lc
        return ra
    return moi


def _doc_ds(s, du=True):
    """"a) Đ, b) S, c) Đ, d) S" (cả "a: Đúng", "ĐSĐS", dict) → {"a": True, ...}. du=True: thiếu ý → None; du=False: trả các ý có."""
    if isinstance(s, dict):
        d = {str(k).strip().lower()[:1]: not re.match(r"^\s*(s|sai|false)", str(v), re.I) and v is not False for k, v in s.items()}
        d = {k: v for k, v in d.items() if k and k in "abcd"}
    elif isinstance(s, list):
        d = {k: not re.match(r"^\s*(s|sai|false)", str(v), re.I) and v is not False for k, v in zip("abcd", s)}
    else:
        m = re.findall(r"(?<![A-Za-zÀ-ỹ])([a-dA-D])\s*[).:\-–]\s*['\"]?\s*(Đúng|Sai|Đ|S|D)(?![A-Za-zÀ-ỹ])", str(s or ""))
        d = {k.lower(): not v.upper().startswith("S") for k, v in m}
        if not d:
            kt = re.sub(r"[^ĐđSs]", "", str(s or ""))
            if len(kt) == 4:
                d = {k: c in "Đđ" for k, c in zip("abcd", kt)}
    return (d if len(d) == 4 else None) if du else (d or None)


def chuan_cau_ai(it, p):
    """[22/12] Câu AI trả → đúng trường của đề: cauHoi, A–D, dapAn, loiGiai. Nhận ý viết thường a–d, danh sách
    phuongAn/cacY/y, dict, nhãn "a) " ở đầu, đáp án Phần II dạng dict/danh sách/thiếu ý (giữ phần có)."""
    if not isinstance(it, dict):
        return {}
    goc = {str(k).strip(): v for k, v in it.items()}
    thap = {k.lower(): v for k, v in goc.items()}
    co = lambda v: (bool(v) if isinstance(v, (list, dict)) else not TD._rong(v))

    def lay(*ten):
        for t in ten:
            v = thap.get(t.lower())
            if co(v):
                return v
        return None
    ra = {k: v for k, v in goc.items() if k not in ("a", "b", "c", "d")}
    v = lay("cauHoi", "noiDung", "deBai", "cauDan", "loiDan", "dan", "de")
    if v is not None:
        ra["cauHoi"] = v if isinstance(v, str) else json.dumps(v, ensure_ascii=False)
    if p in (1, 2):
        ds = lay("phuongAn", "luaChon", "cacY", "y", "options", "cacPhuongAn")
        if isinstance(ds, dict):
            ds = [ds.get(k) or ds.get(k.lower()) for k in "ABCD"]
        for j, k in enumerate("ABCD"):
            x = goc.get(k) if co(goc.get(k)) else thap.get(k.lower())
            if not co(x) and isinstance(ds, list) and j < len(ds):
                x = ds[j]
            if isinstance(x, dict):
                x = x.get("noiDung") or x.get("text") or x.get("nd") or ""
            if co(x):
                ra[k] = re.sub(r"^\s*[A-Da-d]\s*[.)]\s+", "", str(x)).strip()
    v = lay("dapAn", "dapAnDung", "dap_an", "answer", "dapAnMoi")
    if v is not None:
        if p == 2:
            d = _doc_ds(v, du=False)
            ra["dapAn"] = ", ".join("%s) %s" % (k, "Đ" if d[k] else "S") for k in "abcd" if k in d) if d else str(v)
        else:
            ra["dapAn"] = v if isinstance(v, str) else str(v)
    v = lay("loiGiai", "huongDan", "giai", "giaiThich")
    if v is not None:
        ra["loiGiai"] = v if isinstance(v, str) else json.dumps(v, ensure_ascii=False)
    return ra



def lay_mang_cau(kq, p):
    """[22/12] Câu trả lời của AI → danh sách câu. Nhận {"cau": [...]}, {"phan<p>": [...]} (AI hay chép theo MAU),
    danh sách trơn, một câu đơn, hoặc một khoá bất kì chứa danh sách câu."""
    if isinstance(kq, list):
        return [x for x in kq if isinstance(x, dict)]
    if not isinstance(kq, dict):
        return []
    for k in ("cau", "phan%d" % p, "cauSua", "danhSach", "ketQua", "data"):
        v = kq.get(k)
        if isinstance(v, list):
            return [x for x in v if isinstance(x, dict)]
        if isinstance(v, dict) and ("cauHoi" in v or any(t in v for t in "ABCD")):
            return [v]
    mang = [v for v in kq.values() if isinstance(v, list) and v and isinstance(v[0], dict)]
    if len(mang) == 1:
        return mang[0]
    if "cauHoi" in kq or any(t in kq for t in "ABCD"):
        return [kq]
    return []


def ghep_so(mang, so_yeu_cau):
    """→ {số câu: câu}. Dùng trường so / soCau; thiếu số thì ghép theo thứ tự các câu đã yêu cầu."""
    nhan, khong_so = {}, []
    for it in mang:
        so = None
        for k in ("so", "soCau", "stt", "cauSo"):
            try:
                so = int(str(it.get(k)).strip())
                break
            except (TypeError, ValueError):
                continue
        sach = {k: v for k, v in it.items() if k not in ("so", "soCau", "stt", "cauSo")}
        if so in so_yeu_cau and so not in nhan:
            nhan[so] = sach
        else:
            khong_so.append(sach)
    con = [s for s in so_yeu_cau if s not in nhan]
    for so, it in zip(con, khong_so):
        nhan[so] = it
    return nhan


def soan_sua(goi, de, theo, tu_do, cac_model, ph):
    """→ (đề mới, [(p, so)] đã sửa). Hết hạn mức → ném lên (HOAN)."""
    da_sua = []
    for p in sorted(theo):
        for so, _, kieu, _ in theo[p]:
            if kieu == "hienThi" and (p, so) not in da_sua:
                da_sua.append((p, so))          # chỉ vá hiển thị + xuất lại: không gọi AI
        muc = [m for m in theo[p] if m[2] != "hienThi"]
        if not muc:
            continue
        ph.tien_do("sửa phần %s" % LA_MA[p], None, "câu " + ", ".join("%d%s" % (s, y) for s, y, _, _ in muc))
        ds = de["phan%d" % p]
        so_yc = [m[0] for m in muc]
        qd = p == 2 and not any(y for _, y, _, _ in muc)
        lenh = lenh_sua_phan(goi, de, p, muc, tu_do)
        nhan, kq = {}, None
        for lan in (1, 2):
            try:
                kq, _ = TD.goi_json_de(lenh, cac_model, 0.25 if lan == 1 else 0.1, quy_dinh_ds=qd)
            except X.HetHanMuc:
                raise
            except Exception as e:               # JSON hỏng → hỏi lại một lần
                kq = {"_loi": str(e)[:200]}
            kq = va_latex(kq)
            nhan = ghep_so(lay_mang_cau(kq, p), so_yc)
            if nhan:
                break
            ph.ghi_nhat_ky("AI trả không đúng dạng (lần %d)" % lan, json.dumps(kq, ensure_ascii=False)[:400])
            lenh += ('\n\nLẦN TRƯỚC TRẢ SAI DẠNG. Trả về ĐÚNG MỘT đối tượng JSON dạng {"cau": [{"so": %d, "cauHoi": "...", ...}]} – '
                     'khoá ngoài cùng là "cau", mỗi phần tử có "so" là số câu cần sửa.' % so_yc[0])
        if not nhan:
            ph.them_canh_bao("Phần %s: AI trả không đúng dạng – %s" % (LA_MA[p], json.dumps(kq, ensure_ascii=False)[:160]))
        for so, y, _, _ in muc:
            tho = nhan.get(so)
            moi = chuan_cau_ai(tho, p)
            if y:          # sửa một ý: cần lời ý mới HOẶC Đ/S mới của ý đó (kiểu "đáp án sai" chỉ đổi Đ/S)
                co_y = not TD._rong(moi.get(y.upper())) or y in (_doc_ds(moi.get("dapAn"), du=False) or {})
                thieu = [] if co_y else ["ý %s hoặc đáp án ý %s" % (y, y)]
            else:
                thieu = [t for t in ("cauHoi", "dapAn") if TD._rong(moi.get(t))] + \
                        ([k for k in "ABCD" if TD._rong(moi.get(k)) and not TD._rong(ds[so - 1].get(k))] if p in (1, 2) else [])
            if not tho or thieu:
                ph.them_canh_bao("Phần %s câu %d: %s – giữ nguyên câu cũ." % (LA_MA[p], so, "AI không trả câu này" if not tho else
                                 "AI trả thiếu %s (AI trả các trường: %s)" % (", ".join(thieu), ", ".join(list(tho)[:12]))))
                ph.ghi_nhat_ky("câu AI trả", json.dumps(tho, ensure_ascii=False)[:500])
                continue
            ds[so - 1] = ghep_cau(ds[so - 1], moi, y)
            if (p, so) not in da_sua:
                da_sua.append((p, so))
    return de, da_sua


# ============================================================ kiểm định chỉ câu đã sửa
def de_con(de, cac):
    """Đề chỉ gồm các câu (p, so) → (đề con, ánh xạ {(p, chỉ số con): so gốc})."""
    con, ax = {"phan%d" % p: [] for p in (1, 2, 3, 4)}, {}
    for p, so in sorted(cac):
        con["phan%d" % p].append(de["phan%d" % p][so - 1])
        ax[(p, len(con["phan%d" % p]))] = so
    return con, ax


def kiem_dinh_cau_sua(goi, de, da_sua, model, cac_model, ph):
    if not da_sua or TD.CCL is None or TD.KD is None:
        return de, {}
    tt = {}
    for vong in (0, 1):
        con, ax = de_con(de, da_sua)
        de_md, da_md = TD.dung_md_kiem_dinh(con)
        ph.tien_do("kiểm định đáp án câu đã sửa", 70 + 8 * vong)
        try:
            _, tt, bang_chung = TD.CCL.kiem_dinh(TD.KD.goi_gemini, de_md, da_md, cac_model, model)
        except X.HetHanMuc:
            raise
        except Exception as e:
            ph.them_canh_bao("Cổng kiểm định lỗi, bỏ qua: %s" % str(e)[:150])
            tt = {"boQua": "cổng kiểm định lỗi: %s" % str(e)[:150]}
            break
        sua, canh = TD.phan_loai_bang_chung(bang_chung)
        sua = [(p, ax.get((p, i), 0), ly) for p, i, ly in sua if ax.get((p, i))]
        canh = [re.sub(r"phần (\d) câu (\d+)", lambda m: "phần %s câu %d" % (m.group(1), ax.get((int(m.group(1)), int(m.group(2))), int(m.group(2)))), c) for c in canh]
        ph.ghi_nhat_ky("kiểm định", "%s · lệch %d câu" % (json.dumps(TD.CCL.gon(tt) if hasattr(TD.CCL, "gon") else tt, ensure_ascii=False), len(sua)))
        tt = dict(tt or {}, phamVi="cauSua", canhCon=[c for c in canh if c.startswith("Kiểm định")])   # [23/12/2026] báo cáo theo Bộ quy tắc
        if not sua:
            for c in canh:
                ph.them_canh_bao(c)
            break
        if vong == 1:
            for p, so, ly in sua:
                ph.them_canh_bao("Kiểm định – Phần %s câu %d vẫn lệch sau khi soạn lại: %s" % (LA_MA[p], so, ly[:200]))
            tt["conLech"] = [[p, so, ly[:220]] for p, so, ly in sua]
            break
        de = TD.chuan(TD.soan_lai_cau_lech(goi, de, sua, cac_model, ph), goi["trangThai0"])
    return de, tt


def kiem_dinh_cu(goi, da_sua):
    """[23/12/2026] Lỗi kiểm định của báo cáo trước (Apps Script gửi kèm phieu.baoCaoTruoc) ở các câu KHÔNG sửa lần này:
    giữ lại để sửa một câu khác (hoặc chỉ sửa hiển thị) không làm báo cáo thành "ĐẠT" khi câu cũ vẫn chưa đủ hai bằng chứng."""
    bc = (goi.get("phieu") or {}).get("baoCaoTruoc") or {}
    vua = {"Phần %s câu %d" % (LA_MA[p], so) for p, so in da_sua}
    return ["%s: %s" % (l.get("viTri", ""), l.get("moTa", "")) for l in (bc.get("loi") or [])
            if l.get("kiemDinh") and l.get("viTri") not in vua and l.get("trangThai") != "đã xử lí"][:30]


# ============================================================ hình cũ trong file Word
def lay_hinh_cu(docx_bytes, de, thu_muc, bo_qua=()):
    """{'P<p>_C<i>': đường dẫn ảnh} lấy từ file Word cũ cho câu có hình vẽ / ảnh thực tế, trừ các câu trong bo_qua."""
    import Tron_de_docx as TW
    import tron_de_word
    TW.text_phan_tu = tron_de_word._text_phan_tu_chuan     # bản đọc chữ đúng với python-docx ≥ 1.x
    from docx import Document
    doc = Document(io.BytesIO(docx_bytes))
    els, ct = TW.cau_truc_hien_tai(doc.element.body)
    R = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}embed"
    A = "{http://schemas.openxmlformats.org/drawingml/2006/main}blip"
    ra = {}
    for p in (1, 2, 3, 4):
        ds = de.get("phan%d" % p) or []
        for i, c in enumerate(ds, 1):
            h = c.get("hinhAnh") or {}
            if (p, i) in bo_qua or not (h.get("hopLe") and h.get("loai") in ("hinhve", "anhthuc")) or i > len(ct[p]):
                continue
            k = ct[p][i - 1]
            for e in els[k["start"]:k["end"]]:
                blip = next(iter(e.iter(A)), None)
                if blip is None or not blip.get(R):
                    continue
                part = doc.part.related_parts.get(blip.get(R))
                if part is None:
                    continue
                duoi = os.path.splitext(str(part.partname))[1] or ".png"
                duong = os.path.join(thu_muc, "cu_P%d_C%d%s" % (p, i, duoi))
                with open(duong, "wb") as f:
                    f.write(part.blob)
                ra["P%d_C%d" % (p, i)] = duong
                break
    return ra


# ============================================================ chạy
def main():
    import google.auth
    import gspread
    from googleapiclient.discovery import build
    import tron_de_word as TWW
    cred, _ = google.auth.default(scopes=["https://www.googleapis.com/auth/spreadsheets", "https://www.googleapis.com/auth/drive"])
    gc, drive = gspread.authorize(cred), build("drive", "v3", credentials=cred, cache_discovery=False)
    goi = GT.doc_json_drive(drive, os.environ["GOI_ID"])
    ph = GT.Phien(drive, os.environ["KQ_ID"], goi)
    theo, tu_do, loi_phieu = doc_phieu(goi)
    mo_khoa = bool((goi.get("phieu") or {}).get("moKhoa"))    # [22/12/2026] thầy duyệt: xuất lại bản HS, không sửa câu nào
    loi = GT.kiem_goi(goi) + (["gói không phải sua_cau"] if goi.get("loai") != "sua_cau" else []) + loi_phieu
    if not (goi.get("trangThai0") or {}).get("yc"):
        loi.append("thiếu trangThai0 của đề gốc")
    if loi or not (theo or mo_khoa):
        ph.loi("Phiếu sửa không hợp lệ: " + ("; ".join(loi) or "không có câu nào cần sửa"))
        raise SystemExit(1)
    t0 = goi["trangThai0"]
    t0["_khoi"] = str(goi["cauHinh"]["grade"])
    de = copy.deepcopy({k: v for k, v in goi["phieu"]["de"].items() if k in ("phan1", "phan2", "phan3", "phan4")})
    ph.tien_do("đọc phiếu sửa", 3, "; ".join("Phần %s: %s" % (LA_MA[p], ", ".join("câu %d%s" % (s, (" ý " + y) if y else "") for s, y, _, _ in m)) for p, m in sorted(theo.items())))
    hinh_tam, thu = tempfile.mkdtemp(), tempfile.mkdtemp()
    kho = None
    try:
        kho = gc.open_by_key(X.ID_KHO_CHUNG)
        cac_model = X.doc_cau_hinh(kho)
        ph.tien_do("tải file Word cũ", 6)
        gv_cu = TWW.tai_bytes(drive, goi["dich"]["docxGV"])
        de = va_latex(de)                         # vá luôn lỗi cũ của cả đề (vd "2000extkg" do lần soạn trước)
        loi_truoc = TD.so_loi_nang(TD.chuan(copy.deepcopy(de), t0), t0)    # [22/12/2026] hết lỗi sau sửa → "ĐẠT SAU KHI SỬA"
        if mo_khoa:
            da_sua, ai_sua = [], []
            ph.tien_do("thầy duyệt – xuất lại bản HS", 10)
        else:
            de, da_sua = soan_sua(goi, de, theo, tu_do, cac_model, ph)
            ai_sua = [x for x in da_sua if not any(m[0] == x[1] and m[2] == "hienThi" for m in theo.get(x[0], []))]
        if not da_sua and not mo_khoa:
            raise RuntimeError("AI không trả được câu sửa nào – đề giữ nguyên. " + " ".join(ph.canh_bao[-3:])[:400])
        de = TD.chuan(de, t0)
        model = cac_model[0]
        if (goi.get("tuyChon") or {}).get("xacMinh") is not False and ai_sua:
            de, tt = kiem_dinh_cau_sua(goi, de, ai_sua, model, cac_model, ph)
        else:
            tt = {}
        ph.tien_do("chuẩn hoá và kiểm công thức", 82)
        de = TD.chuan(va_latex(de), t0)
        for l in CD.kiem_tra_latex(de):
            ph.them_canh_bao(l)
        ph.tien_do("lấy lại hình cũ, vẽ hình câu sửa", 85)
        hinh_san = {}
        try:
            hinh_san = lay_hinh_cu(gv_cu, de, hinh_tam, bo_qua=set(da_sua))
        except Exception as e:
            ph.them_canh_bao("Không lấy được hình từ file Word cũ (%s) – vẽ lại." % str(e)[:120])
        can_ve = copy.deepcopy(de)
        for p in (1, 2, 3, 4):
            for i, c in enumerate(can_ve.get("phan%d" % p) or [], 1):
                if "P%d_C%d" % (p, i) in hinh_san:
                    c.pop("hinhAnh", None)
        if (goi.get("tuyChon") or {}).get("hinhAnh") is not False:
            hinh_san.update(TD.ve_hinh_cho_de(can_ve, cac_model, ph, hinh_tam))
        ph.tien_do("xuất Word HS và GV", 92)
        mau_b4 = TD.tai_mau_b4(drive, goi, thu) if TD.DUNG_MAU_B4 else None
        kq = XD.xuat_de(de, goi["cauHinh"], thu, hinh_san=hinh_san, ten_goc="De", mau_word=mau_b4)
        for c in kq["canhBao"]:
            ph.them_canh_bao(c)
        ghi = (["Giáo viên đã duyệt và mở khoá bản HS lúc %s – các lỗi trong bảng dưới do thầy chấp nhận." % (dt.datetime.utcnow() + dt.timedelta(hours=7)).strftime("%H:%M %d/%m/%Y")]
               if mo_khoa else (["Đã sửa theo yêu cầu của giáo viên: " + ", ".join("Câu %d (Phần %s)" % (so, LA_MA[p]) for p, so in da_sua) + "."] if da_sua else []))
        bc = TD.bao_cao_quy_tac(goi, de, kq, tt if isinstance(tt, dict) else {}, bool(ai_sua) and (goi.get("tuyChon") or {}).get("xacMinh") is not False,
                                loi_truoc, kq.get("loiLatex"), ghi_chu=ghi, kd_cu=kiem_dinh_cu(goi, da_sua))
        if bc:
            if mo_khoa:
                bc["khoaHS"] = False
            if not ai_sua:                        # không câu nào qua giải độc lập lần này: không ghi "BỎ QUA" gây hiểu nhầm
                for h in bc["hangMuc"]:
                    if h["ten"].startswith("Giải độc lập") and h["ketQua"] == "BỎ QUA":
                        h["ghiChu"] = "giữ kết quả kiểm định của lần soạn trước (lần này không sửa nội dung câu)"
            TD.QT.xuat_ban(drive, GT, goi["dich"], kq, bc, thu)
            ph.extra["baoCaoQuyTac"] = bc
            ph.them_canh_bao(TD.QT.tom_tat_ngan(bc))
        else:
            GT.ghi_docx_vao_tep(drive, goi["dich"]["docxHS"], kq["hs"])
            GT.ghi_docx_vao_tep(drive, goi["dich"]["docxGV"], kq["gv"])
        nhan = ["Câu %d (Phần %s)" % (so, LA_MA[p]) for p, so in da_sua]
        tom = dict(kq["thongKe"])
        tom.update({"daSua": nhan, "kiemDinh": tt, "soHinhGiuNguyen": len([k for k in hinh_san if k not in ["P%d_C%d" % x for x in da_sua]]),
                    "soCanhBao": len(ph.canh_bao), "nguon": (goi.get("nguon") or {}).get("ma", "")})
        if bc:
            tom.update({"ketLuan": bc["ketLuan"], "khoaHS": bc["khoaHS"], "moKhoa": mo_khoa})
        ph.xong(de, tep=goi["dich"], tom_tat=tom, model=model)
        print("✅ %s %s: %s" % ("Thầy duyệt, đã mở khoá bản HS" if mo_khoa else "Đã sửa", (goi.get("nguon") or {}).get("ma", ""), ", ".join(nhan)), flush=True)
    except X.HetHanMuc as e:
        theo_ngay = bool(re.search(r"ngày|day|RPD", str(e), re.I))
        ph.hoan(str(e), TD.CHO_HOAN_PHUT["ngay" if theo_ngay else "phut"])
        print("⏸️ Hết hạn mức Gemini – Apps Script sẽ gửi lại:", str(e)[:150], flush=True)
    except Exception as e:
        ph.loi(str(e))      # KHÔNG đánh dấu lỗi lên tệp Word: tệp vẫn là đề cũ còn dùng được
        raise
    finally:
        shutil.rmtree(hinh_tam, ignore_errors=True)
        shutil.rmtree(thu, ignore_errors=True)
        if TD.Q and kho is not None:
            try:
                TD.Q.ghi_sheet(kho)
            except Exception:
                pass


if __name__ == "__main__":
    main()
