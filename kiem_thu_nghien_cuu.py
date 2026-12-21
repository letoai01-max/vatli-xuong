"""
kiem_thu_nghien_cuu.py – KIỂM THỬ nghien_cuu.py (không cần khoá, không gọi mạng).
Chạy: python kiem_thu_nghien_cuu.py   → thoát mã khác 0 nếu có ca sai.
[21/12/2026] Tệp mới cùng nghien_cuu.py.
"""
import os
import sys
import tempfile

import nghien_cuu as N

LOI = []


def kiem(ten, dk):
    print(("✅ " if dk else "❌ ") + ten, flush=True)
    if not dk:
        LOI.append(ten)


class PhienGia:
    """Thay giao_thuc.Phien: không ghi Drive."""
    def __init__(self):
        self.extra, self.canh_bao, self.nhat_ky = {}, [], []

    def tien_do(self, *a, **k):
        self.nhat_ky.append(a)

    def ghi_nhat_ky(self, *a):
        self.nhat_ky.append(a)

    def them_canh_bao(self, t):
        self.canh_bao.append(t)


# ---- kiểm gói ----
kiem("gói rỗng báo đủ lỗi", len(N.kiem_goi_nc({})) >= 3)
kiem("gói ai_buoc hợp lệ", N.kiem_goi_nc({"phienBan": 1, "loai": "ai_buoc", "ma": "X", "buoc": [{"ma": "a", "he": "h", "nguoi": "n"}]}) == [])
kiem("ai_buoc thiếu he bị bắt", any("buoc[0]" in x for x in N.kiem_goi_nc({"phienBan": 1, "loai": "ai_buoc", "ma": "X", "buoc": [{"ma": "a", "nguoi": "n"}]})))
kiem("word_mau thiếu dich bị bắt", any("dich" in x for x in N.kiem_goi_nc({"phienBan": 1, "loai": "word_mau", "ma": "X", "duLieu": {}})))
kiem("loại lạ bị bắt", any("loai" in x for x in N.kiem_goi_nc({"phienBan": 1, "loai": "tao_de", "ma": "X"})))

# ---- liên kết ----
ds = N.tach_lien_ket("Xem https://a.vn/x, và https://a.vn/x. DOI 10.1000/abc123; https://doi.org/10.1000/abc123")
kiem("tách URL, DOI, bỏ trùng và dấu câu", ds == ["https://a.vn/x", "https://doi.org/10.1000/abc123"])
kq = N.kiem_lien_ket(["https://ok", "https://404", "https://403", "https://hong"],
                     lay=lambda u: {"https://ok": 200, "https://404": 404, "https://403": 403}.get(u, -1))
kiem("kết luận liên kết", [x["ketLuan"][:1] for x in kq] == ["✓", "✗", "?", "✗"])
kiem("giới hạn số liên kết", len(N.kiem_lien_ket(["https://x/%d" % i for i in range(20)], lay=lambda u: 200)) == N.TOI_DA_LIEN_KET + 1)

# ---- số liệu lạ ----
nguon = "Số liệu: soạn đề trước 6 giờ, sau 1,5 giờ; 12 đề; 1.234 lượt; tỉ lệ 85%"
viet = "1. Thời gian giảm từ 6 giờ còn 1.5 giờ trên 12 đề.\n2. Học sinh đạt 92% và 1234 lượt, 3 lớp, 47 em."
la = N.so_la(viet, nguon)
kiem("phát hiện 92%% và 47 (không có trong dữ liệu): %s" % la, la == ["92%", "47"])
kiem("số thứ tự đầu dòng và số nhỏ không tính", "1" not in la and "3" not in la)
kiem("1,5 = 1.5 và 1.234 = 1234 coi là khớp", "1.5" not in la and "1234" not in la)

# ---- chỗ giữ ----
n = N.thay_cho("Tóm tắt: {{NOI_DUNG}} | {{LIEN_KET}}", {"II_3": "abc"}, "- x: ✓")
kiem("thay {{NOI_DUNG}} và {{LIEN_KET}}", "[II_3]\nabc" in n and "- x: ✓" in n)

# ---- chạy ai_buoc với Gemini giả ----
goi = {"phienBan": 1, "loai": "ai_buoc", "ma": "SKKN-1", "kiemLienKet": "https://a.vn/1",
       "buoc": [{"ma": "IV_1", "he": "quy tắc", "nguoi": "Dữ liệu: 6 giờ → 1,5 giờ"},
                {"ma": "M01_3", "he": "quy tắc", "nguoi": "Tóm tắt {{NOI_DUNG}}; liên kết {{LIEN_KET}}"}]}
da_gui = []


def gem(he, nguoi, co_code, ds_model):
    da_gui.append(nguoi)
    return ("Giảm từ 6 giờ còn 1,5 giờ, đạt 97%." if len(da_gui) == 1 else "Tóm tắt."), "gemini-thu"


ph = PhienGia()
kq, la, lk, model = N.chay_ai_buoc(ph, goi, gem, ["gemini-thu"], lay=lambda u: 200)
kiem("ai_buoc: 2 mục, model", list(kq) == ["IV_1", "M01_3"] and model == "gemini-thu")
kiem("ai_buoc: bước sau nhận nội dung bước trước + kết quả liên kết", "Giảm từ 6 giờ" in da_gui[1] and "https://a.vn/1: ✓" in da_gui[1])
kiem("ai_buoc: phát hiện 97%% là số lạ: %s" % la, la == {"IV_1": ["97%"]})
kiem("ai_buoc: phần đã soạn nằm trong extra (để trả khi hết hạn mức)", ph.extra.get("ketQua") == kq)
kiem("nhật ký không chứa nội dung bài", not any("Giảm từ" in str(x) for x in ph.nhat_ky))

# ---- điền Mẫu 01 / 03 ----
import docx  # noqa: E402

du_lieu = {
    "cap": "CẤP THÀNH PHỐ", "kinhGui": "Hiệu trưởng Trường THPT Thủy Sơn",
    "tacGia": [["Lê Văn Toại", "Giáo viên", "THPT Thủy Sơn", "60%"], ["Nguyễn Văn B", "Giáo viên", "THPT Thủy Sơn", "40%"]],
    "ten": "Hệ thống Multi-Agent soạn học liệu Vật lí", "linhVuc": "(4) Khoa học tự nhiên – Vật lí", "ngayApDung": "05/09/2026",
    "tomTat": ["Sáng kiến xây dựng hệ thống…", "Đoạn hai."], "baoMat": "Không",
    "taiLieu": ["Bản sao Quyết định công nhận sáng kiến", "- Báo cáo kết quả HK1"], "camKet": "Tôi cam kết…",
    "vbCoSo": "QĐ 5/QĐ-SGDĐT ngày 01/02/2027", "tenKy": "Lê Văn Toại",
    "ly": {"hoTen": "Lê Văn Toại", "gioiTinh": "Nam", "ngaySinh": "06/05/1980", "chucVuDonVi": "Giáo viên, THPT Thủy Sơn",
           "trinhDo": "Thạc sĩ Vật lí", "hocVi": "Thạc sĩ", "sdt": "0912 345 678"},
    "nhom": [["Lê Văn Toại, Giáo viên", "06/05/1980", "THPT Thủy Sơn", "Thạc sĩ", "0912"], ["Nguyễn Văn B, Giáo viên", "……", "THPT Thủy Sơn", "Cử nhân", "……"]],
    "dongTacGiaKy": ["Nguyễn Văn B"],
    "tenII": "Hệ thống Multi-Agent (công nhận tại QĐ 12/QĐ-THPTTS)", "linhVucII": "(4) Khoa học tự nhiên – Vật lí",
    "muc": {"II_3": ["a) Tình trạng trước", "Đoạn nội dung."], "IV_1": ["Áp dụng tại tổ.", "Tiêu chí | Trước | Sau", "|---|---|---|", "Thời gian | 6 giờ | 1,5 giờ"],
            "IV_2": ["Lợi ích."], "V_1": ["Đối tượng."], "V_2": ["Phương án."]},
    "dsApDung": ["Tổ Vật lí – THPT Thủy Sơn"],
}
with tempfile.TemporaryDirectory() as tm:
    r1, r3 = os.path.join(tm, "1.docx"), os.path.join(tm, "3.docx")
    cb1 = N.dien_mau_01(N.MAU_01, du_lieu, r1)
    cb3 = N.dien_mau_03(N.MAU_03, du_lieu, r3)
    kiem("Mẫu 01, 03 không có cảnh báo thiếu dòng: %s" % (cb1 + cb3), not cb1 and not cb3)
    d1 = docx.Document(r1)
    t1 = "\n".join(p.text for p in d1.paragraphs)
    kiem("Mẫu 01: cấp thành phố", "VÀ KHẢ NĂNG NHÂN RỘNG CẤP THÀNH PHỐ CỦA SÁNG KIẾN" in t1)
    kiem("Mẫu 01: kính gửi, tên, lĩnh vực, ngày", all(x in t1 for x in ("Kính gửi: Hiệu trưởng", "của sáng kiến: Hệ thống Multi-Agent", "áp dụng sáng kiến: (4)", "áp dụng thử: 05/09/2026")))
    kiem("Mẫu 01: tóm tắt nằm ngay sau mục 3", t1.index("(tóm tắt):") < t1.index("Sáng kiến xây dựng") < t1.index("4. Những thông tin"))
    kiem("Mẫu 01: tài liệu kèm theo thành gạch đầu dòng", "- Bản sao Quyết định" in t1 and "- Báo cáo kết quả HK1" in t1 and "- - " not in t1)
    kiem("Mẫu 01: văn bản cấp cơ sở", "đã được công nhận tại văn bản QĐ 5/QĐ-SGDĐT" in t1)
    kiem("Mẫu 01: bỏ dấu chú thích hướng dẫn", not d1.element.body.xpath(".//w:footnoteReference"))
    kiem("Mẫu 01: bảng tác giả 2 người", [c.text for c in d1.tables[0].rows[2].cells] == ["2", "Nguyễn Văn B", "Giáo viên", "THPT Thủy Sơn", "40%"] and len(d1.tables[0].rows) == 3)
    kiem("Mẫu 01: tên người nộp đơn ở ô kí", "Lê Văn Toại" in d1.tables[1].rows[0].cells[0].text)
    kiem("Mẫu 01: không còn dòng chấm ở các mục đã điền", "1. Lĩnh vực áp dụng sáng kiến: …" not in t1)
    d3 = docx.Document(r3)
    t3 = "\n".join(p.text for p in d3.paragraphs)
    kiem("Mẫu 03: lí lịch", all(x in t3 for x in ("Họ và tên: Lê Văn Toại", "Giới tính: Nam", "Sinh ngày: 06/05/1980", "Số điện thoại: 0912 345 678")))
    kiem("Mẫu 03: bảng nhóm tác giả", d3.tables[0].rows[2].cells[1].text == "Nguyễn Văn B, Giáo viên")
    kiem("Mẫu 03: bỏ các dòng hướng dẫn của mẫu", not any(x in t3 for x in ("Nêu giải pháp", "Nêu địa điểm", "(Ghi rõ tên sáng kiến", "Ghi rõ tên, địa chỉ")))
    kiem("Mẫu 03: không còn dòng chấm", "……………" not in t3)
    kiem("Mẫu 03: nội dung đúng thứ tự", t3.index("3. Nội dung của sáng kiến") < t3.index("a) Tình trạng trước") < t3.index("4.1.") < t3.index("Áp dụng tại tổ") < t3.index("4.2.") < t3.index("Lợi ích.") < t3.index("5.1.") < t3.index("Đối tượng.") < t3.index("5.2.") < t3.index("Phương án.") < t3.index("6. Danh sách"))
    bang = [t for t in d3.tables if t.rows[0].cells[0].text == "Tiêu chí"]
    kiem("Mẫu 03: dòng 'a | b | c' thành bảng Word, bỏ dòng kẻ", len(bang) == 1 and len(bang[0].rows) == 2 and bang[0].rows[1].cells[2].text == "1,5 giờ")
    kiem("Mẫu 03: danh sách áp dụng", "- Tổ Vật lí – THPT Thủy Sơn" in t3)
    ky = d3.tables[-1].rows[0].cells[-1].text
    kiem("Mẫu 03: chữ kí tác giả + đồng tác giả", "Lê Văn Toại" in ky and "Nguyễn Văn B" in ky and ky.index("Lê Văn Toại") < ky.index("ĐỒNG TÁC GIẢ") < ky.index("Nguyễn Văn B"))
    # một tác giả, cấp cơ sở
    d2 = dict(du_lieu, cap="CẤP CƠ SỞ", nhom=[], dongTacGiaKy=[], tacGia=[["Lê Văn Toại", "Giáo viên", "THPT Thủy Sơn", "100%"]])
    N.dien_mau_01(N.MAU_01, d2, r1)
    N.dien_mau_03(N.MAU_03, d2, r3)
    t1b = "\n".join(p.text for p in docx.Document(r1).paragraphs)
    d3b = docx.Document(r3)
    t3b = "\n".join(p.text for p in d3b.paragraphs)
    kiem("Một tác giả: bỏ dòng cấp thành phố ở Mẫu 01", "Đối với hồ sơ đề nghị công nhận cấp thành phố" not in t1b and "CẤP CƠ SỞ CỦA SÁNG KIẾN" in t1b)
    kiem("Một tác giả: bỏ bảng nhóm và khối đồng tác giả ở Mẫu 03", "Nếu là nhóm tác giả" not in t3b and len(d3b.tables) == 2 and "ĐỒNG TÁC GIẢ" not in d3b.tables[-1].rows[0].cells[-1].text)
    kiem("Một tác giả: bảng Mẫu 01 còn 1 dòng dữ liệu", len(docx.Document(r1).tables[0].rows) == 2)
    # chạy word_mau qua hàm điều phối (ghi giả)
    da_ghi = {}
    ph = PhienGia()
    tep = N.chay_word_mau(ph, {"ma": "SKKN-1", "duLieu": dict(du_lieu, ten="[CẦN BỔ SUNG: tên]"), "dich": {"mau01": "id1", "mau03": "id3"}},
                          ghi=lambda fid, duong, ten: da_ghi.update({fid: (os.path.getsize(duong) > 1000, ten)}))
    kiem("word_mau: ghi đè 2 tệp đích có tên đúng", da_ghi.get("id1", (0, ""))[0] and "Mẫu 03 - Bản thuyết minh - SKKN-1" in da_ghi.get("id3", (0, ""))[1])
    kiem("word_mau: cảnh báo còn [CẦN BỔ SUNG]", any("CẦN BỔ SUNG" in x for x in ph.canh_bao))

# ---- Mẫu 02 ----
kiem("mau_02 thiếu danh sách bị bắt", any("danhSach" in x for x in N.kiem_goi_nc({"phienBan": 1, "loai": "mau_02", "ma": "X", "dich": {"mau02": "a"}, "duLieu": {}})))
with tempfile.TemporaryDirectory() as tm:
    r2 = os.path.join(tm, "2.docx")
    cb2 = N.dien_mau_02(N.MAU_02, {"donViCapTren": "Sở GD&ĐT Hải Phòng", "donViCoSo": "Trường THPT Thủy Sơn", "soCV": "15/THPTTS", "kinhGui": "Sở Khoa học và Công nghệ Hải Phòng",
                                   "nam": "2027", "soDeNghiCS": "5", "soCongNhanCS": "4", "vbCongNhanCS": "QĐ 20/QĐ-THPTTS ngày 01/02/2027", "soNhan": "Giáo dục và Đào tạo",
                                   "thuTruong": "Nguyễn Văn C",
                                   "danhSach": [["Lê Văn Toại, Giáo viên, THPT Thủy Sơn", "Hệ thống Multi-Agent", "(4) Khoa học tự nhiên"],
                                                ["A; B", "Sáng kiến 2", "(1) QLGD"], ["C", "Sáng kiến 3", "(6) STEM"]]}, r2)
    kiem("Mẫu 02 không cảnh báo thiếu dòng: %s" % cb2, not cb2)
    d2 = docx.Document(r2)
    t2 = "\n".join(p.text for p in d2.paragraphs)
    kiem("Mẫu 02: kính gửi, năm, số lượng, văn bản", all(x in t2 for x in ("Kính gửi: Sở Khoa học", "CẤP CƠ SỞ NĂM 2027", "cấp cơ sở: 5 sáng kiến", "cấp cơ sở: 4 sáng kiến", "QĐ 20/QĐ-THPTTS", "CẤP THÀNH PHỐ NĂM 2027")))
    kiem("Mẫu 02: câu đề nghị đếm đúng 3 sáng kiến", "Đề nghị Sở Giáo dục và Đào tạo tổng hợp" in t2 and "đối với 3 sáng kiến" in t2)
    kiem("Mẫu 02: bảng 3 sáng kiến", len(d2.tables[1].rows) == 4 and d2.tables[1].rows[3].cells[2].text == "Sáng kiến 3")
    kiem("Mẫu 02: dòng ngày theo năm đã nhập", "năm 2027" in d2.tables[0].rows[1].cells[-1].text and "2026" not in d2.tables[0].rows[1].cells[-1].text)
    kiem("Mẫu 02: tên đơn vị, số công văn, thủ trưởng", d2.tables[0].rows[0].cells[0].paragraphs[1].text == "TRƯỜNG THPT THỦY SƠN" and "Số: 15/THPTTS" in d2.tables[0].rows[1].cells[0].text and "Nguyễn Văn C" in d2.tables[-1].rows[0].cells[-1].text)

if LOI:
    print("\n❌ %d ca sai: %s" % (len(LOI), "; ".join(LOI)))
    sys.exit(1)
print("\n✅ Tất cả ca đạt.")
