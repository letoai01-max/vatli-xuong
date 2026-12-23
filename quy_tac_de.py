"""quy_tac_de.py – Bộ quy tắc kiểm soát chất lượng đề thi (bản tổng hợp, cập nhật quy tắc câu Đúng/Sai) cho xưởng.

[22/12/2026] Một nguồn duy nhất cho:
  1) chỉ dẫn soạn đề rút gọn từ các mục I–IX của Bộ quy tắc (gắn vào chỉ dẫn hệ thống khi soạn, tự sửa, sửa đề);
  2) quy định câu Đúng/Sai mục XII: 4 ý, ĐỒNG THỜI 2 định lượng + 2 định tính và 2 Đúng + 2 Sai, vị trí không cố định;
  3) kiểm bằng code (không cần AI): tỉ lệ Đ/S, phân loại ý, phương án "tất cả đều đúng", phương án trùng, câu trùng, quy luật vị trí;
  4) báo cáo kiểm định mục XIV (ĐẠT / ĐẠT SAU KHI SỬA / CHƯA ĐẠT) + kiểm tệp sau xuất mục XV;
  5) khoá xuất bản mục XIII: còn lỗi nghiêm trọng hoặc lớn → KHÔNG xuất bản Học sinh, bản Giáo viên là bản nháp có báo cáo.

Không phụ thuộc tao_de.py (tao_de.py và sua_de_xuong.py nạp mô-đun này). python-docx chỉ nạp khi ghi báo cáo vào Word.
Công tắc: biến môi trường QUY_TAC_DE=0 tắt phần kiểm và khoá (chỉ dẫn soạn vẫn gắn); gói việc tuyChon.khoaXuatBan = false tắt riêng khoá bản HS.
"""
import os
import re
import unicodedata

PHIEN_BAN = "22/12/2026"
BAT = os.environ.get("QUY_TAC_DE", "1") != "0"
TIEN_TO_KHOA = "(CHƯA ĐẠT – KHOÁ) "
NGHIEM_TRONG, LON, NHO = "nghiêm trọng", "lớn", "nhỏ"
DL, DT = "định lượng", "định tính"

# ------------------------------------------------------------------ 1. CHỈ DẪN SOẠN (mục I–IX, rút gọn để gắn vào prompt)
CHI_DAN_CHUNG = (
    "BỘ QUY TẮC KIỂM SOÁT CHẤT LƯỢNG ĐỀ THI (bắt buộc):\n"
    "- Đúng chương trình, yêu cầu cần đạt, phạm vi và thuật ngữ của tài liệu nguồn/đặc tả; không dùng kiến thức vượt phạm vi; không bịa dữ kiện.\n"
    "- Tính đúng đắn khoa học ưu tiên hơn đủ số lượng hay hình thức: không bẻ cong kiến thức, không tạo dữ kiện sai để làm phương án nhiễu.\n"
    "- Mỗi câu có MỘT mục tiêu đánh giá, một cách hiểu, dữ kiện đủ và không thừa gây rối; nêu đủ điều kiện áp dụng; không đánh đố, không mẹo chữ, không phủ định kép.\n"
    "- Tự giải độc lập từng câu từ dữ kiện ban đầu: kiểm công thức, dấu, thay số, đơn vị, thứ nguyên, độ lớn hợp lí; không làm tròn sớm; "
    "nêu rõ cách làm tròn khi ảnh hưởng đáp án; đáp án duy nhất; số liệu trong hình/bảng khớp phần chữ và lời giải.\n"
    "- Không trùng lặp nguyên văn hay trùng ý tưởng giữa các câu; câu sau không tiết lộ đáp án câu trước; mỗi câu làm được độc lập (trừ cụm câu chủ ý).\n"
    "- Mức độ khó đến từ yêu cầu tư duy đúng mức (nhận biết/thông hiểu/vận dụng), không từ câu chữ rối.\n"
    "- Trắc nghiệm nhiều lựa chọn: phương án nhiễu hợp lí (lỗi sai thường gặp), bốn phương án tương đồng về cấu trúc, độ dài, ngữ pháp; "
    "không để đáp án đúng dài hơn hẳn hay lặp nguyên cụm từ câu dẫn; KHÔNG dùng \"tất cả đều đúng/sai\", \"cả A và B\", \"không có đáp án nào\"; "
    "không để các câu dồn một chữ cái đáp án.\n"
    "- Ngữ cảnh quen thuộc hoặc được giải thích đủ, công bằng với mọi học sinh; thống nhất kí hiệu, đơn vị.")

# ------------------------------------------------------------------ 2. CÂU ĐÚNG/SAI (mục XII)
QUY_DINH_DS = (
    "QUY ĐỊNH BẮT BUỘC VỀ CÂU TRẮC NGHIỆM ĐÚNG/SAI (Bộ quy tắc mục XII):\n"
    "1) Mỗi câu có ĐÚNG 4 ý a), b), c), d) và phải ĐỒNG THỜI đạt hai tỉ lệ: "
    "(i) theo nội dung: ĐÚNG 2 ý ĐỊNH LƯỢNG và 2 ý ĐỊNH TÍNH; (ii) theo đáp án: ĐÚNG 2 ý Đúng và 2 ý Sai. "
    "Không chấp nhận 3–1, 1–3, 4–0, 0–4 ở bất kỳ tiêu chí nào.\n"
    "2) Ý ĐỊNH LƯỢNG: phải tính toán, thay số vào công thức, xác định giá trị đại lượng, xử lí số liệu hoặc so sánh kết quả bằng số; "
    "số liệu, đơn vị, điều kiện đầy đủ; nêu cách làm tròn khi cần; không phụ thuộc giả định chưa nêu.\n"
    "3) Ý ĐỊNH TÍNH: nhận xét, giải thích bản chất hiện tượng, xác định mối quan hệ giữa các đại lượng, đánh giá phát biểu vật lí; "
    "KHÔNG cần phép tính số học để xác định đúng/sai; kiểm chứng được bằng kiến thức và lập luận, không cảm tính.\n"
    "4) Không cố định vị trí ý định lượng/định tính hay ý Đúng/Sai; không tạo quy luật lặp lại dễ đoán giữa các câu; "
    "phân bố Đúng/Sai giữa hai nhóm linh hoạt (không bắt buộc mỗi nhóm một Đúng một Sai).\n"
    "5) Mỗi ý rõ ràng, đơn nghĩa, độc lập (không dùng kết quả ý khác), xác định chắc chắn được Đúng hoặc Sai; ý Sai phải sai rõ về kiến thức hoặc số liệu, "
    "không sai vì chữ nghĩa mập mờ; không bẻ cong kiến thức hay tạo ý gượng ép để đủ tỉ lệ.\n"
    '6) Mỗi câu ghi thêm trường "loaiY": mảng 4 phần tử theo thứ tự ý a, b, c, d, mỗi phần tử là "định lượng" hoặc "định tính".\n'
    "7) Trước khi trả lời, với TỪNG câu: phân loại 4 ý, tự giải/lập luận từng ý, đếm lại 2 định lượng – 2 định tính VÀ 2 Đúng – 2 Sai; "
    "chưa đạt thì sửa NỘI DUNG ý (không chỉ đổi đáp án). Bảng đáp án phải khớp đúng 2 Đ và 2 S mỗi câu.")

LUAT_P2 = ("Mỗi câu có đúng 4 ý a), b), c), d) (trường A, B, C, D), ĐỒNG THỜI 2 ý định lượng + 2 ý định tính VÀ 2 ý Đúng + 2 ý Sai; "
           'ghi "loaiY" theo thứ tự a–d; vị trí ý Đúng và ý định lượng thay đổi giữa các câu, không theo quy luật.')
MAU_P2 = ('{"phan2": [{"cauHoi": "nội dung dẫn...", "A": "ý a", "B": "ý b", "C": "ý c", "D": "ý d", '
          '"loaiY": ["định tính", "định lượng", "định lượng", "định tính"], "dapAn": "a) Đ, b) S, c) Đ, d) S"}]}')


def he_thong(goc, co_dung_sai):
    """Chỉ dẫn hệ thống = gốc + Bộ quy tắc (+ quy định Đúng/Sai khi lệnh có câu Đúng/Sai)."""
    them = [CHI_DAN_CHUNG] + ([QUY_DINH_DS] if co_dung_sai else [])
    return goc + "".join("\n\n" + t for t in them if t[:60] not in goc)


# ------------------------------------------------------------------ 3. KIỂM BẰNG CODE
def _s(x):
    return "" if x is None else str(x)


def _bo_dau(s):
    s = unicodedata.normalize("NFD", _s(s).lower()).replace("đ", "d")
    return "".join(ch for ch in s if unicodedata.category(ch) != "Mn")


def chuan_loai(x):
    """'định lượng'/'DL'/'dinhLuong'/'quantitative' → DL; tương tự DT; không rõ → ''."""
    t = re.sub(r"[^a-z]", "", _bo_dau(x))
    if t in ("dinhluong", "dl", "luong", "quantitative", "tinhtoan", "q"):
        return DL
    if t in ("dinhtinh", "dt", "tinh", "qualitative", "lythuyet", "lithuyet"):
        return DT
    return ""


_RE_SO_DON_VI = re.compile(r"\d(?:[\d.,]*\d)?\s*(?:\\[,;:!]|~|\s)*(?:\\text\{\s*|\\mathrm\{\s*)?(?:[a-zA-Zμ°Ω%]|\\(?:mu|Omega|circ|%))")
_RE_SO_SO_SANH = re.compile(r"(?:=|≈|\\approx|\\simeq)\s*-?\d|\d\s*lần|gấp\s+\S*\d|\d+\s*/\s*\d+")


def doan_loai_y(text):
    """Suy đoán khi AI không ghi loaiY: có số kèm đơn vị, có phép so sánh bằng số → định lượng; còn lại định tính."""
    t = _s(text)
    return DL if (_RE_SO_DON_VI.search(t) or _RE_SO_SO_SANH.search(t)) else DT


def tach_dap_an_ds(dap_an):
    """'a) Đ, b) Sai, ...' → {'a': 'Đ', ...}."""
    ra = {}
    for k, v in re.findall(r"([a-dA-D])\s*\)\s*(Đúng|Sai|Đ|S)(?![A-Za-zÀ-ỹ])", _s(dap_an), flags=re.I):
        ra[k.lower()] = "Đ" if v.lower() in ("đ", "đúng") else "S"
    return ra


def kiem_cau_ds(c, so):
    """Một câu Đúng/Sai → {cau, y:[{k, loai, tuDoan, dapAn}], soDL, soDT, soD, soS, dat, loi:[...], canh:[...]}."""
    c = c if isinstance(c, dict) else {}
    da = tach_dap_an_ds(c.get("dapAn"))
    khai = c.get("loaiY")
    khai = khai if isinstance(khai, list) else []
    y, loi, canh = [], [], []
    for j, k in enumerate("abcd"):
        noi_dung = _s(c.get(k.upper()))
        loai = chuan_loai(khai[j]) if j < len(khai) else ""
        tu_doan = not loai
        if tu_doan:
            loai = doan_loai_y(noi_dung)
        elif loai == DT and _RE_SO_DON_VI.search(noi_dung) and _RE_SO_SO_SANH.search(noi_dung):
            canh.append("Phần II câu %d ý %s: khai định tính nhưng có giá trị số kèm phép so sánh – xem lại có phải tính toán không." % (so, k))
        elif loai == DL and not re.search(r"\d", noi_dung):
            canh.append("Phần II câu %d ý %s: khai định lượng nhưng không có số liệu – xem lại có thật cần tính toán không." % (so, k))
        y.append({"k": k, "loai": loai, "tuDoan": tu_doan, "dapAn": da.get(k, "?")})
    so_dl = sum(1 for x in y if x["loai"] == DL)
    so_d = sum(1 for x in y if x["dapAn"] == "Đ")
    so_s = sum(1 for x in y if x["dapAn"] == "S")
    thieu_y = [x["k"] for x in y if not _s(c.get(x["k"].upper())).strip()]
    if thieu_y or len(da) != 4:
        loi.append("Phần II câu %d: phải có đủ 4 ý a, b, c, d và đáp án đủ 4 ý (đang thiếu %s)." % (so, ", ".join(thieu_y) or "đáp án của ý"))
    if len(da) == 4 and so_d != 2:
        loi.append("Phần II câu %d: đang có %d ý Đúng – %d ý Sai; bắt buộc ĐÚNG 2 Đúng – 2 Sai. Sửa NỘI DUNG ý (không chỉ đổi đáp án)." % (so, so_d, so_s))
    if so_dl != 2:
        nguon = "theo suy đoán vì thiếu loaiY" if all(x["tuDoan"] for x in y) else "theo loaiY"
        loi.append("Phần II câu %d: đang có %d ý định lượng – %d ý định tính (%s); bắt buộc ĐÚNG 2 định lượng (phải tính toán bằng số) "
                   "và 2 định tính (không cần phép tính). Viết lại ý cho đủ tỉ lệ và ghi \"loaiY\"." % (so, so_dl, 4 - so_dl, nguon))
    elif any(x["tuDoan"] for x in y):
        canh.append("Phần II câu %d: thiếu \"loaiY\" – phân loại ý theo suy đoán của máy (2 định lượng – 2 định tính)." % so)
    return {"cau": so, "y": y, "soDL": so_dl, "soDT": 4 - so_dl, "soD": so_d, "soS": so_s, "dat": not loi, "loi": loi, "canh": canh}


_RE_CAM_P1 = re.compile(
    r"tất cả\s+(?:các\s+)?(?:đáp án|phương án|ý|câu|phát biểu|nhận định)?\s*(?:trên\s+)?(?:đều\s+)?(?:đúng|sai)"
    r"|cả\s+(?:bốn|ba|hai|4|3|2)\s+(?:phương án|đáp án|ý|phát biểu)"
    r"|cả\s+[A-D]\s*(?:,|và)\s*[A-D]"
    r"|không\s+có\s+(?:đáp án|phương án|phát biểu)\s+nào"
    r"|(?:phương án|đáp án)\s+[A-D]\s+và\s+[A-D]", re.I)


def _chuan_so_sanh(s):
    s = re.sub(r"\\text\{([^}]*)\}", r"\1", _bo_dau(s))
    return re.sub(r"[^a-z0-9]+", " ", s).strip()


def _giong(a, b):
    wa, wb = set(_chuan_so_sanh(a).split()), set(_chuan_so_sanh(b).split())
    if len(wa) < 8 or len(wb) < 8:
        return False
    return len(wa & wb) / float(len(wa | wb)) >= 0.85


def kiem_de(de):
    """→ {"loi": [{viTri, moTa, mucDo, deXuat}], "canh": [chuỗi], "bangDS": [kết quả kiem_cau_ds]}. Lỗi nghiêm trọng/lớn đưa vào vòng tự sửa."""
    de = de if isinstance(de, dict) else {}
    loi, canh, bang = [], [], []

    def them(vi_tri, mo_ta, muc, de_xuat):
        loi.append({"viTri": vi_tri, "moTa": mo_ta, "mucDo": muc, "deXuat": de_xuat})

    p1 = [c for c in (de.get("phan1") or []) if isinstance(c, dict)]
    for i, c in enumerate(p1, 1):
        pa = {k: _s(c.get(k)) for k in "ABCD"}
        cam = [k for k, v in pa.items() if _RE_CAM_P1.search(v)]
        if cam:
            them("Phần I câu %d" % i, "phương án %s dùng kiểu \"tất cả đều đúng/sai\", \"cả A và B\" hoặc \"không có đáp án nào\"" % ", ".join(cam),
                 LON, "thay bằng phương án nhiễu độc lập, phản ánh lỗi sai thường gặp")
        chuan = [(k, _chuan_so_sanh(v)) for k, v in pa.items() if _chuan_so_sanh(v)]
        trung = sorted({k for k, v in chuan for k2, v2 in chuan if k != k2 and v == v2})
        if trung:
            them("Phần I câu %d" % i, "các phương án %s trùng nhau" % ", ".join(trung), LON, "viết lại để bốn phương án khác nhau")
        dung = _s(c.get("dapAn")).strip().upper()
        if dung in pa and pa[dung]:
            khac = [len(v) for k, v in pa.items() if k != dung and v]
            if khac and len(pa[dung]) > 1.7 * max(khac) and len(pa[dung]) - max(khac) > 25:
                canh.append("Phần I câu %d: đáp án đúng %s dài hơn hẳn các phương án khác – dễ lộ đáp án." % (i, dung))
    if len(p1) >= 8:
        dem = {}
        for c in p1:
            dem[_s(c.get("dapAn")).strip().upper()] = dem.get(_s(c.get("dapAn")).strip().upper(), 0) + 1
        k, n = max(dem.items(), key=lambda x: x[1])
        if n > len(p1) / 2.0:
            canh.append("Phần I: %d/%d câu có đáp án %s – phân bố đáp án dễ đoán." % (n, len(p1), k))

    p2 = de.get("phan2") or []
    for i, c in enumerate(p2, 1):
        kq = kiem_cau_ds(c, i)
        bang.append(kq)
        for l in kq["loi"]:
            them("Phần II câu %d" % i, l.split(": ", 1)[-1], NGHIEM_TRONG, "viết lại nội dung ý cho đủ 2 định lượng – 2 định tính và 2 Đúng – 2 Sai")
        canh.extend(kq["canh"])
        ys = [(k, _chuan_so_sanh((c or {}).get(k.upper()) if isinstance(c, dict) else "")) for k in "abcd"]
        tr = sorted({k for k, v in ys for k2, v2 in ys if k != k2 and v and v == v2})
        if tr:
            them("Phần II câu %d" % i, "các ý %s trùng nhau" % ", ".join(tr), LON, "viết lại để 4 ý độc lập, khác nhau")
    du = [b for b in bang if all(x["dapAn"] in ("Đ", "S") for x in b["y"])]
    if len(du) >= 3:
        mau_d = {"".join(x["dapAn"] for x in b["y"]) for b in du}
        if len(mau_d) == 1:
            them("Phần II", "mọi câu có cùng vị trí ý Đúng/Sai (%s) – tạo quy luật dễ đoán" % next(iter(mau_d)), LON,
                 "đổi vị trí ý Đúng giữa các câu")
        mau_l = {"".join("L" if x["loai"] == DL else "T" for x in b["y"]) for b in du}
        if len(mau_l) == 1:
            canh.append("Phần II: mọi câu đặt ý định lượng ở cùng vị trí – nên đổi vị trí giữa các câu.")

    for s in kiem_trung_du_kien(de):            # [23/12/2026]
        them(_vi_tri(s), _mo_ta(s), LON, "đổi số liệu hoặc đổi tình huống để mỗi câu kiểm tra một ý riêng")
    tat_ca = [("Phần %s câu %d" % (["", "I", "II", "III", "IV"][p], i), _s((c or {}).get("cauHoi") if isinstance(c, dict) else c))
              for p in (1, 2, 3, 4) for i, c in enumerate(de.get("phan%d" % p) or [], 1)]
    da_bao = set()
    for a in range(len(tat_ca)):
        for b in range(a + 1, len(tat_ca)):
            if tat_ca[b][0] not in da_bao and _giong(tat_ca[a][1], tat_ca[b][1]):
                da_bao.add(tat_ca[b][0])
                them(tat_ca[b][0], "trùng gần nguyên văn với %s" % tat_ca[a][0], LON, "soạn câu khác ý tưởng hoặc dữ kiện")

    for i, c in enumerate(de.get("phan3") or [], 1):
        if not isinstance(c, dict):
            continue
        da = _s(c.get("dapAn")).strip()
        if re.search(r"\d[.,]\d", da) and not re.search(r"làm tròn|chính xác đến|lấy đến|lấy gần đúng|kết quả đến", _s(c.get("cauHoi")), re.I):
            canh.append("Phần III câu %d: đáp án số thập phân nhưng đề chưa nêu cách làm tròn." % i)
    return {"loi": loi, "canh": canh, "bangDS": bang}


def chuoi_loi(kq):
    """Lỗi cần sửa (nghiêm trọng + lớn) dạng chuỗi cho vòng tự sửa của tao_de."""
    return ["%s: %s. Đề xuất: %s." % (l["viTri"], l["moTa"], l["deXuat"]) for l in kq["loi"] if l["mucDo"] in (NGHIEM_TRONG, LON)]


# ------------------------------------------------------------------ 4. ĐÁNH GIÁ + BÁO CÁO (mục XIII, XIV)
_LA = {"1": "I", "2": "II", "3": "III", "4": "IV"}


def van_de_kiem_dinh(tt, de, xac_minh=True):
    """[23/12/2026] Tóm tắt cổng kiểm định → (lỗi lớn, lỗi nhỏ) dạng chuỗi "Phần X câu n: …".
    Lớn: cổng bị bỏ qua/không tách được câu, câu chưa có lời giải độc lập, 3 nguồn cho 3 đáp án, máy lệch mà chỉ Groq đồng ý agent.
    Nhỏ: câu định tính (máy không đối chiếu bằng số), máy không chắc chắn, gợi ý phương án nhiễu."""
    if not xac_minh:
        return [], []
    tt = tt if isinstance(tt, dict) else {}
    tong_de = sum(len((de or {}).get("phan%d" % p) or []) for p in (1, 2, 3, 4))
    if tt.get("boQua") or not tt.get("tong"):
        return ["Toàn đề: chưa giải độc lập được (%s) – đáp án mới chỉ có một nguồn là AI soạn đề" %
                (tt.get("boQua") or "không tách được danh sách câu hoặc bước kiểm định không chạy")], []
    lon, nho = [], []
    if tong_de and tt["tong"] < tong_de and tt.get("phamVi") != "cauSua":
        lon.append("Toàn đề: chỉ %d/%d câu được giải độc lập" % (tt["tong"], tong_de))
    for c in tt.get("canhCon") or []:
        m = re.match(r"Kiểm định – phần (\d) câu (\d+): (.*)", c)
        if not m:
            continue
        chu = "Phần %s câu %s: %s" % (_LA[m.group(1)], m.group(2), m.group(3))
        if re.search(r"định tính|gợi ý|không chắc chắn", m.group(3)) and not re.search(r"LỆCH|3 nguồn|chưa giải", m.group(3)):
            nho.append(chu)
        else:
            lon.append(chu)
    return lon, nho


def danh_gia(de, thong_tin=None, cau_truc=None, lon_them=None, nho_them=None, lech=None, xac_minh=True, da_sua_truoc=0, khoa_bat=True, ghi_chu=None, kd_lon=None):
    """Kết luận cuối cho một đề.
    cau_truc: lỗi cấu trúc còn lại (thiếu câu/ý/đáp án) → nghiêm trọng; lon_them: lỗi lớn khác (chỉ báo, phiếu TLN…);
    nho_them: lỗi nhỏ (độ dài, công thức, hình); lech: [(phần, câu, lý do)] đáp án còn lệch sau giải độc lập → lớn;
    da_sua_truoc: số lỗi nghiêm trọng/lớn đã có trước khi tự sửa (> 0 và hết lỗi → ĐẠT SAU KHI SỬA)."""
    kq = kiem_de(de)
    loi = list(kq["loi"])
    for s in cau_truc or []:
        loi.append({"viTri": _vi_tri(s), "moTa": _mo_ta(s), "mucDo": NGHIEM_TRONG, "deXuat": "bổ sung, sửa theo đúng ma trận/đặc tả"})
    for s in lon_them or []:
        loi.append({"viTri": _vi_tri(s), "moTa": _mo_ta(s), "mucDo": LON, "deXuat": "sửa theo yêu cầu nêu trong mô tả"})
    for s in kd_lon or []:
        loi.append({"viTri": _vi_tri(s), "moTa": _mo_ta(s), "mucDo": LON, "deXuat": "thầy kiểm lại lời giải câu này (chưa đủ hai bằng chứng độc lập)",
                    "kiemDinh": True})
    for p, i, ly in lech or []:
        loi.append({"viTri": "Phần %s câu %s" % (["", "I", "II", "III", "IV"][int(p)] if str(p).isdigit() else p, i),
                    "moTa": "giải độc lập cho kết quả khác đáp án: " + _s(ly)[:220], "mucDo": LON, "deXuat": "thầy kiểm lại lời giải, sửa câu hoặc đáp án",
                    "kiemDinh": True})
    for s in (nho_them or []) + kq["canh"]:
        loi.append({"viTri": _vi_tri(s), "moTa": _mo_ta(s), "mucDo": NHO, "deXuat": "xem lại khi duyệt"})
    for l in loi:
        l["trangThai"] = "đã ghi nhận" if l["mucDo"] == NHO else "chưa xử lí"
    nang = [l for l in loi if l["mucDo"] in (NGHIEM_TRONG, LON)]
    if nang:
        ket_luan = "CHƯA ĐẠT"
    elif da_sua_truoc:
        ket_luan = "ĐẠT SAU KHI SỬA"
    else:
        ket_luan = "ĐẠT"
    bang = kq["bangDS"]
    so_ds_dat = sum(1 for b in bang if b["dat"])

    def muc(ten, xau, bo_qua=False, ghi=""):
        return {"ten": ten, "ketQua": "BỎ QUA" if bo_qua else ("CHƯA ĐẠT" if xau else "ĐẠT"), "ghiChu": ghi}
    hang = [
        muc("Ma trận, cấu trúc, số câu (Vòng 1)", bool(cau_truc), ghi="; ".join(_s(x) for x in (cau_truc or [])[:3])),
        muc("Giải độc lập, đối chiếu đáp án (Vòng 2–3)", bool(lech or kd_lon), bo_qua=not xac_minh,
            ghi=("đã tắt bước xác minh (chế độ nhanh)" if not xac_minh else
                 "; ".join(x for x in (("%d câu còn lệch" % len(lech)) if lech else "", ("%d vấn đề chưa đủ hai bằng chứng" % len(kd_lon)) if kd_lon else "") if x)
                 or "hai bằng chứng độc lập khớp nhau")),
        muc("Câu Đúng/Sai: 4 ý; 2 định lượng – 2 định tính; 2 Đúng – 2 Sai (mục XII)", so_ds_dat < len(bang),
            bo_qua=not bang, ghi="%d/%d câu đạt" % (so_ds_dat, len(bang)) if bang else "đề không có Phần II"),
        muc("Trùng lặp, phương án nhiễu, quy luật đáp án (mục IV–V)",
            any(l["mucDo"] == LON for l in kq["loi"]) or bool(lon_them)),
        muc("Công thức, đơn vị, độ dài, hình (mục VII–VIII)", False, ghi=("%d lưu ý nhỏ" % len(nho_them or [])) if nho_them else "không có lưu ý"),
    ]
    can_cu = ("còn %d lỗi nghiêm trọng, %d lỗi lớn chưa xử lí" % (sum(1 for l in nang if l["mucDo"] == NGHIEM_TRONG), sum(1 for l in nang if l["mucDo"] == LON))
              if nang else ("agent đã tự sửa %d lỗi, kiểm lại không còn lỗi nghiêm trọng hay lỗi lớn" % da_sua_truoc if da_sua_truoc
                            else "không phát hiện lỗi nghiêm trọng hay lỗi lớn"))
    return {"phienBan": PHIEN_BAN, "ketLuan": ket_luan, "canCu": can_cu, "thongTin": thong_tin or {}, "hangMuc": hang,
            "bangDS": [{"cau": b["cau"], "y": b["y"], "soDL": b["soDL"], "soDT": b["soDT"], "soD": b["soD"], "soS": b["soS"], "dat": b["dat"]} for b in bang],
            "loi": loi[:80], "soLoi": {"nghiemTrong": sum(1 for l in loi if l["mucDo"] == NGHIEM_TRONG), "lon": sum(1 for l in loi if l["mucDo"] == LON),
                                       "nho": sum(1 for l in loi if l["mucDo"] == NHO)},
            "khoaHS": bool(nang) and bool(khoa_bat) and BAT, "ghiChu": list(ghi_chu or [])}


def _vi_tri(s):
    m = re.match(r"\s*(Phần\s+(?:\d|IV|III|II|I)(?:\s+câu\s+\d+)?(?:\s+ý\s+[a-d])?)", _s(s))
    if not m:
        return "Toàn đề"
    return re.sub(r"Phần\s+(\d)", lambda x: "Phần " + ["", "I", "II", "III", "IV"][int(x.group(1))], m.group(1))


def _mo_ta(s):
    s = _s(s).strip()
    m = re.match(r"\s*Phần\s+(?:\d|IV|III|II|I)(?:\s+câu\s+\d+)?(?:\s+ý\s+[a-d])?\s*[:\-–]\s*", s)
    return (s[m.end():] if m else s)[:300]


def khoa_bat(goi):
    """tuyChon.khoaXuatBan = false trong gói → không khoá bản HS (vẫn ghi báo cáo)."""
    return ((goi or {}).get("tuyChon") or {}).get("khoaXuatBan") is not False


def thong_tin_de(goi, de, ten_viec=""):
    ch = (goi or {}).get("cauHinh") or {}
    so = {("p%d" % p): len((de or {}).get("phan%d" % p) or []) for p in (1, 2, 3, 4)}
    return {"mon": ch.get("subject", "Vật lí"), "khoi": _s(ch.get("grade")), "thoiGian": _s(ch.get("time") or ch.get("thoiGian") or ""),
            "soCau": so, "ma": (goi or {}).get("ma", ""), "viec": ten_viec}


def tom_tat_ngan(bc):
    """Một dòng cho nhật ký, B17."""
    s = bc["soLoi"]
    return "Kiểm định theo Bộ quy tắc: %s (%d nghiêm trọng, %d lớn, %d nhỏ)%s" % (
        bc["ketLuan"], s["nghiemTrong"], s["lon"], s["nho"], " – bản HS đang KHOÁ, chờ thầy sửa hoặc duyệt" if bc["khoaHS"] else "")


# ------------------------------------------------------------------ 5. WORD: báo cáo cuối bản GV, bản HS khoá, kiểm tệp sau xuất (mục XV)
def _vien_bang(bang):
    from docx.oxml import OxmlElement
    from docx.oxml.ns import qn
    tbl_pr = bang._tbl.tblPr
    vien = OxmlElement("w:tblBorders")
    for canh in ("top", "left", "bottom", "right", "insideH", "insideV"):
        e = OxmlElement("w:" + canh)
        e.set(qn("w:val"), "single")
        e.set(qn("w:sz"), "4")
        e.set(qn("w:space"), "0")
        e.set(qn("w:color"), "808080")
        vien.append(e)
    tbl_pr.append(vien)


def _bang(doc, tieu_de, dong):
    from docx.shared import Pt
    t = doc.add_table(rows=1, cols=len(tieu_de))
    _vien_bang(t)
    for j, h in enumerate(tieu_de):
        r = t.rows[0].cells[j].paragraphs[0].add_run(h)
        r.bold = True
        r.font.size = Pt(10)
    for d in dong:
        o = t.add_row().cells
        for j, v in enumerate(d):
            r = o[j].paragraphs[0].add_run(_s(v))
            r.font.size = Pt(10)
    return t


def _doan(doc, chu, dam=False, co=None, mau=None):
    from docx.shared import Pt, RGBColor
    p = doc.add_paragraph()
    r = p.add_run(chu)
    r.bold = dam
    if co:
        r.font.size = Pt(co)
    if mau:
        r.font.color.rgb = RGBColor.from_string(mau)
    return p


def _noi_dung_bao_cao(doc, bc):
    tt = bc.get("thongTin") or {}
    mau_kl = {"ĐẠT": "1E7B34", "ĐẠT SAU KHI SỬA": "1E5FA8", "CHƯA ĐẠT": "B42318"}.get(bc["ketLuan"], "000000")
    _doan(doc, "BÁO CÁO KIỂM ĐỊNH ĐỀ", True, 14)
    _doan(doc, "Theo Bộ quy tắc kiểm soát chất lượng đề thi (bản %s) – bản dành cho giáo viên, không in cho học sinh." % bc.get("phienBan", PHIEN_BAN), co=10)
    so = tt.get("soCau") or {}
    _doan(doc, "Đề: %s lớp %s%s · mã %s · Phần I: %s câu, Phần II: %s câu, Phần III: %s câu, Phần IV: %s câu." % (
        tt.get("mon", "Vật lí"), tt.get("khoi", ""), (" · " + tt["thoiGian"] + " phút") if tt.get("thoiGian") else "", tt.get("ma", ""),
        so.get("p1", 0), so.get("p2", 0), so.get("p3", 0), so.get("p4", 0)), co=10)
    _doan(doc, "KẾT LUẬN: " + bc["ketLuan"], True, 13, mau_kl)
    _doan(doc, "Căn cứ: " + bc["canCu"] + ".", co=10)
    if bc.get("khoaHS"):
        _doan(doc, "KHOÁ XUẤT BẢN (mục XIII): bản Học sinh chưa được xuất. Đây là bản nháp để thầy duyệt. Sửa các lỗi bên dưới bằng "
                   "\"Yêu cầu sửa đề\" trên trang điều khiển (xưởng tự kiểm lại và mở khoá khi đạt), hoặc bấm \"Duyệt và mở khoá bản HS\" "
                   "nếu thầy xác nhận đề dùng được.", True, 10, "B42318")
    for g in bc.get("ghiChu") or []:
        _doan(doc, g, co=10)
    _doan(doc, "1. Kết quả theo hạng mục", True, 11)
    _bang(doc, ["Hạng mục", "Kết quả", "Ghi chú"], [(h["ten"], h["ketQua"], h["ghiChu"]) for h in bc["hangMuc"]])
    if bc.get("bangDS"):
        _doan(doc, "2. Bảng kiểm soát câu Đúng/Sai (mục XII.7)", True, 11)
        dong = []
        for b in bc["bangDS"]:
            o = ["%s – %s%s" % ("ĐL" if y["loai"] == DL else "ĐT", {"Đ": "Đúng", "S": "Sai"}.get(y["dapAn"], "?"), "*" if y.get("tuDoan") else "") for y in b["y"]]
            dong.append(["Câu %d" % b["cau"]] + o + ["%d ĐL + %d ĐT; %d Đ + %d S" % (b["soDL"], b["soDT"], b["soD"], b["soS"]), "Đạt" if b["dat"] else "CHƯA ĐẠT"])
        _bang(doc, ["Câu", "a", "b", "c", "d", "Tổng kiểm tra", "Kết quả"], dong)
        _doan(doc, "ĐL: định lượng, ĐT: định tính; * = phân loại do máy suy đoán (AI không ghi loaiY). Khi trộn mã đề, nội dung từng ý đi kèm đáp án "
                   "nên tỉ lệ của mỗi câu được giữ nguyên ở mọi mã.", co=9)
    _doan(doc, "3. Danh sách lỗi và lưu ý", True, 11)
    if bc["loi"]:
        _bang(doc, ["Vị trí", "Mô tả", "Mức độ", "Đề xuất sửa", "Trạng thái"],
              [(l["viTri"], l["moTa"], l["mucDo"], l["deXuat"], l["trangThai"]) for l in bc["loi"]])
    else:
        _doan(doc, "Không có lỗi hay lưu ý nào.", co=10)


def ghi_bao_cao_docx(duong_dan, bc):
    """Thêm trang 'Báo cáo kiểm định' vào cuối bản GV (sau ngắt trang). Lỗi → bỏ qua, không làm hỏng việc chính."""
    try:
        import docx
        from docx.enum.text import WD_BREAK
        doc = docx.Document(duong_dan)
        doc.add_paragraph().add_run().add_break(WD_BREAK.PAGE)
        _noi_dung_bao_cao(doc, bc)
        doc.save(duong_dan)
        return True
    except Exception as e:                       # noqa: BLE001
        print("Không ghi được báo cáo vào bản GV:", e, flush=True)
        return False


def tao_docx_khoa(duong_dan, bc):
    """Bản HS thay thế khi khoá xuất bản: chỉ có thông báo và danh sách lỗi cần sửa (không có nội dung đề, không lộ đáp án)."""
    import docx
    from docx.shared import Pt
    doc = docx.Document()
    st = doc.styles["Normal"].font
    st.name, st.size = "Times New Roman", Pt(12)
    _doan(doc, "BẢN HỌC SINH ĐANG KHOÁ XUẤT BẢN", True, 16, "B42318")
    _doan(doc, "Đề chưa đạt Bộ quy tắc kiểm soát chất lượng đề thi (mục XIII) nên bản dành cho học sinh chưa được tạo. "
               "Bản giáo viên (cùng thư mục) là bản nháp có đầy đủ đề, đáp án và báo cáo kiểm định ở trang cuối.", co=11)
    _doan(doc, "Cách mở khoá: trên trang điều khiển → Công việc → mở việc này → \"Yêu cầu sửa đề\" cho các câu bên dưới "
               "(xưởng sửa, tự kiểm lại và xuất bản HS khi đạt), hoặc \"Duyệt và mở khoá bản HS\" nếu thầy xác nhận đề dùng được.", co=11)
    nang = [l for l in bc["loi"] if l["mucDo"] in (NGHIEM_TRONG, LON)]
    _bang(doc, ["Vị trí", "Lỗi", "Mức độ"], [(l["viTri"], l["moTa"], l["mucDo"]) for l in nang])
    doc.save(duong_dan)
    return duong_dan


def _chu_docx(duong_dan):
    import docx
    d = docx.Document(duong_dan)
    s = [p.text for p in d.paragraphs]
    for t in d.tables:
        for r in t.rows:
            for c in r.cells:
                s.append(c.text)
    return "\n".join(s)


def kiem_tep_xuat(hs, gv, de):
    """Mục XV: mở lại tệp Word vừa xuất. → danh sách lỗi (chuỗi). Không mở được → một lỗi mô tả."""
    loi = []
    try:
        chu_hs = _chu_docx(hs)
        chu_gv = _chu_docx(gv)
    except Exception as e:                       # noqa: BLE001
        return ["Không mở lại được tệp Word vừa xuất để kiểm: %s" % str(e)[:120]]
    if re.search(r"ĐÁP ÁN VÀ HƯỚNG DẪN|HƯỚNG DẪN CHẤM|LỜI GIẢI CHI TIẾT|BÁO CÁO KIỂM ĐỊNH", chu_hs, re.I):
        loi.append("Bản HS chứa phần đáp án/lời giải/báo cáo – lộ đáp án.")
    tong = sum(len((de or {}).get("phan%d" % p) or []) for p in (1, 2, 3, 4))
    so_cau_hs = len(re.findall(r"(?:^|\n)\s*Câu\s+\d+", chu_hs))
    if tong and so_cau_hs and so_cau_hs < tong:
        loi.append("Bản HS chỉ thấy %d/%d câu – có thể mất câu khi xuất." % (so_cau_hs, tong))
    if tong and not re.search(r"ĐÁP ÁN", chu_gv, re.I):
        loi.append("Bản GV không có phần đáp án.")
    if re.search(r"\\(?:frac|text|sqrt|alpha|omega|Delta)\b|\$[^$\n]{1,80}\$", chu_hs):
        loi.append("Bản HS còn công thức LaTeX chưa chuyển (ký hiệu \\frac, \\text hoặc $…$ hiện nguyên).")
    return loi


def doi_ten_khoa(drive, file_id, khoa):
    """Thêm/bỏ tiền tố '(CHƯA ĐẠT – KHOÁ)' ở tên tệp HS trên Drive. Lỗi → bỏ qua."""
    try:
        ten = drive.files().get(fileId=file_id, fields="name").execute().get("name", "")
        moi = (TIEN_TO_KHOA + ten if not ten.startswith(TIEN_TO_KHOA) else ten) if khoa else ten.replace(TIEN_TO_KHOA, "", 1)
        if moi != ten:
            drive.files().update(fileId=file_id, body={"name": moi}).execute()
    except Exception as e:                       # noqa: BLE001
        print("Không đổi được tên tệp HS:", e, flush=True)


def xuat_ban(drive, GT, dich, kq_xuat, bc, thu_muc):
    """Ghi 2 tệp Word theo kết luận: báo cáo cuối bản GV; khoá → bản HS thay bằng thông báo khoá + đổi tên; đạt → bản HS thật, bỏ tiền tố khoá."""
    ghi_bao_cao_docx(kq_xuat["gv"], bc)
    if bc.get("khoaHS"):
        hs = tao_docx_khoa(os.path.join(thu_muc, "HS_khoa.docx"), bc)
        GT.ghi_docx_vao_tep(drive, dich["docxHS"], hs)
    else:
        GT.ghi_docx_vao_tep(drive, dich["docxHS"], kq_xuat["hs"])
    GT.ghi_docx_vao_tep(drive, dich["docxGV"], kq_xuat["gv"])
    doi_ten_khoa(drive, dich["docxHS"], bc.get("khoaHS"))


# ------------------------------------------------------------------ 6. [23/12/2026] CÂN ĐỐI ĐÁP ÁN PHẦN I (mục V: không dồn một chữ cái) – thuần code
_RE_NHAC_CHU = re.compile(r"(?:phương án|đáp án|câu)\s+[A-D]\b|\b[A-D]\s*(?:và|,)\s*[A-D]\b", re.I)


def _so(v):
    """Phương án dạng số (kèm đơn vị) → giá trị; còn lại → None."""
    t = re.sub(r"\\text\{([^}]*)\}|\\mathrm\{([^}]*)\}", r"\1\2", _s(v)).replace("$", "").strip()
    m = re.match(r"^(-?\d+(?:[.,]\d+)?)(?:\s*(?:\\cdot|\.|×)\s*10\^\{?(-?\d+)\}?)?\s*[^\d\s]{0,8}$", t)
    if not m:
        return None
    return float(m.group(1).replace(",", ".")) * (10 ** int(m.group(2)) if m.group(2) else 1)


def _doi_duoc(c):
    """Câu đổi chỗ phương án được: đủ 4 phương án, không nhắc tên phương án khác, không phải dãy số đã xếp tăng/giảm."""
    pa = [_s(c.get(k)) for k in "ABCD"]
    if not all(x.strip() for x in pa) or any(_RE_NHAC_CHU.search(x) for x in pa):
        return False
    so = [_so(x) for x in pa]
    if all(x is not None for x in so) and (so == sorted(so) or so == sorted(so, reverse=True)):
        return False
    return _s(c.get("dapAn")).strip().upper() in ("A", "B", "C", "D")


def can_doi_dap_an_p1(de):
    """Đổi chỗ NỘI DUNG hai phương án (đáp án đúng ↔ phương án ở chữ cái đang thiếu) cho tới khi mỗi chữ cái A–D
    xuất hiện trong khoảng [⌊n/4⌋−1, ⌈n/4⌉+1]. Nội dung câu không đổi; lời giải cập nhật chữ cái. → (đề, số câu đã đổi)."""
    p1 = [c for c in (de or {}).get("phan1") or [] if isinstance(c, dict)]
    n = len(p1)
    if n < 4:
        return de, 0
    thap, cao = n // 4 - 1, -(-n // 4) + 1
    dem = {k: 0 for k in "ABCD"}
    for c in p1:
        k = _s(c.get("dapAn")).strip().upper()
        if k in dem:
            dem[k] += 1
    doi = 0
    for _ in range(n):
        nhieu = max(dem, key=lambda k: dem[k])
        it = min(dem, key=lambda k: dem[k])
        if dem[nhieu] <= cao and dem[it] >= thap:
            break
        ung = [i for i, c in enumerate(p1) if _s(c.get("dapAn")).strip().upper() == nhieu and _doi_duoc(c) and not c.get("_daDoi")]
        if not ung:
            break
        c = p1[ung[(doi * 7 + n) % len(ung)]]           # rải đều, không luôn lấy câu đầu
        c[nhieu], c[it] = c[it], c[nhieu]
        c["dapAn"], c["_daDoi"] = it, True
        for truong in ("loiGiai", "giaiThich", "huongDan"):
            if isinstance(c.get(truong), str):
                c[truong] = re.sub(r"\b(Chọn|chọn|Đáp án|đáp án|phương án|Phương án)\s+" + nhieu + r"\b", lambda m: m.group(1) + " " + it, c[truong])
        dem[nhieu] -= 1
        dem[it] += 1
        doi += 1
    for c in p1:
        c.pop("_daDoi", None)
    return de, doi


# ------------------------------------------------------------------ 7. [23/12/2026] CÂU TRÙNG DỮ KIỆN GIỮA CÁC PHẦN (mục IV)
_RE_SO_DV = re.compile(r"(\d+(?:[.,]\d+)?)\s*(?:\\,|~|\s)*(?:\\text\{\s*|\\mathrm\{\s*)?(cm|mm|km|m/s|m|s|Hz|kg|g|N|J|W|V|A|Ω|rad/s|µm|nm)(?![A-Za-zÀ-ỹ])")
_TU_CHU_DE = ("dao động", "con lắc", "lò xo", "sóng dừng", "giao thoa", "nguồn kết hợp", "cực đại", "cực tiểu", "bước sóng", "tần số", "chu kì",
              "biên độ", "vận tốc", "gia tốc", "động năng", "thế năng", "cơ năng", "điện trường", "tụ điện", "dòng điện", "khúc xạ", "phản xạ",
              "nhiệt", "áp suất", "từ trường", "điện tích", "công suất", "khe", "vân sáng")


def _dl(c):
    if not isinstance(c, dict):
        return _s(c)
    return " ".join(_s(c.get(k)) for k in ("cauHoi", "A", "B", "C", "D"))


def kiem_trung_du_kien(de):
    """Hai câu KHÁC PHẦN dùng chung ≥ 2 số liệu có đơn vị và ≥ 2 từ chủ đề → câu sau trùng dữ kiện câu trước (vd II.2d và III.3)."""
    ds = [("Phần %s câu %d" % (_LA[str(p)], i), _dl(c), p) for p in (1, 2, 3, 4) for i, c in enumerate((de or {}).get("phan%d" % p) or [], 1)]
    dac = []
    for vt, chu, p in ds:
        so = {(a.replace(",", "."), b) for a, b in _RE_SO_DV.findall(chu)}
        tu = {t for t in _TU_CHU_DE if t in chu.lower()}
        dac.append((vt, so, tu, p))
    ra, da = [], set()
    for a in range(len(dac)):
        for b in range(a + 1, len(dac)):
            va, sa, ta, pa = dac[a]
            vb, sb, tb, pb = dac[b]
            if pa == pb or vb in da:
                continue
            if len(sa & sb) >= 2 and len(ta & tb) >= 2:
                da.add(vb)
                ra.append("%s: dùng lại số liệu %s và cùng chủ đề với %s – trùng dữ kiện, câu này dễ làm lộ hoặc lặp đáp án câu kia" % (
                    vb, ", ".join(sorted(x + " " + y for x, y in sa & sb)[:3]), va))
    return ra
