"""el_mau.py – DỮ LIỆU MẪU cho kiểm thử và trình diễn (xưởng)

  tao_giao_an_mau(): giáo án Vật lí 10 "Chuyển động ném ngang" dạng DOCX (bảng, công thức OMML, hình).
  storyboard_mau(): storyboard đủ 10 loại tương tác, dùng để test bộ chấm, kiểm định, xuất bản
  và để giáo viên xem thử Studio. Không gọi mạng.
[18/12/2026] Tạo mới.
"""
import base64
import io

PNG_1x1 = base64.b64decode(
    "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mP8z8BQDwAEhQGAhKmMIQAAAABJRU5ErkJggg==")


def tao_giao_an_mau(thieu_danh_gia=False):
    import docx
    from docx.oxml import parse_xml
    d = docx.Document()
    d.add_paragraph("KẾ HOẠCH BÀI DẠY")
    d.add_paragraph("Môn: Vật lí; Lớp: 10")
    d.add_paragraph("Bài 12: Chuyển động ném ngang")
    d.add_paragraph("Thời gian thực hiện: 2 tiết")
    d.add_heading("I. MỤC TIÊU", 1)
    d.add_paragraph("1. Kiến thức: Mô tả được chuyển động ném ngang.")
    d.add_paragraph("2. Năng lực: Vận dụng công thức tầm xa.")
    d.add_heading("II. THIẾT BỊ DẠY HỌC VÀ HỌC LIỆU", 1)
    d.add_paragraph("Máy chiếu, video thí nghiệm ném ngang.")
    d.add_heading("III. TIẾN TRÌNH DẠY HỌC", 1)
    d.add_heading("Hoạt động 1: Khởi động", 2)
    d.add_paragraph("GV đặt câu hỏi: vì sao quả bóng ném ngang lại rơi theo đường cong?")
    p = d.add_paragraph("Tầm xa: ")
    p._p.append(parse_xml(
        '<m:oMath xmlns:m="http://schemas.openxmlformats.org/officeDocument/2006/math">'
        '<m:r><m:t>L=</m:t></m:r><m:sSub><m:e><m:r><m:t>v</m:t></m:r></m:e><m:sub><m:r><m:t>0</m:t></m:r></m:sub></m:sSub>'
        '<m:rad><m:radPr><m:degHide m:val="1"/></m:radPr><m:deg/><m:e><m:f><m:num><m:r><m:t>2h</m:t></m:r></m:num>'
        '<m:den><m:r><m:t>g</m:t></m:r></m:den></m:f></m:e></m:rad></m:oMath>'))
    d.add_heading("Hoạt động 2: Hình thành kiến thức", 2)
    d.add_paragraph("HS làm việc nhóm phân tích chuyển động thành hai thành phần.")
    t = d.add_table(rows=2, cols=2)
    t.cell(0, 0).text, t.cell(0, 1).text = "Phương ngang", "Phương thẳng đứng"
    t.cell(1, 0).text, t.cell(1, 1).text = "Chuyển động thẳng đều", "Rơi tự do"
    d.add_picture(io.BytesIO(PNG_1x1))
    d.add_heading("Hoạt động 3: Luyện tập", 2)
    d.add_paragraph("Câu 1: Một vật ném ngang từ độ cao 20 m với v0 = 10 m/s, g = 10 m/s². Tầm xa là")
    d.add_paragraph("A. 10 m   B. 20 m   C. 30 m   D. 40 m")
    if not thieu_danh_gia:
        d.add_heading("Hoạt động 4: Vận dụng", 2)
        d.add_paragraph("Thiết kế máng ném ngang đo tầm xa. Ghi lại vật lý kết quả.")
        d.add_paragraph("Ghi lại vật lí kết quả vào phiếu.")
    b = io.BytesIO()
    d.save(b)
    return b.getvalue()


def storyboard_mau(ma_du_an="DEMO"):
    return {
        "maDuAn": ma_du_an, "tieuDe": "Chuyển động ném ngang", "mon": "Vật lí", "lop": "10", "phienBan": 1,
        "cauHinh": {"diemDat": 70},
        "mucTieu": [{"id": "mt1", "noiDung": "Mô tả được chuyển động ném ngang là tổng hợp hai chuyển động thành phần.", "nguon": ["d6"]},
                    {"id": "mt2", "noiDung": "Vận dụng công thức tầm xa $L = v_0\\sqrt{2h/g}$.", "nguon": ["d7"]}],
        "manHinh": [
            {"id": "mh1", "ten": "Mở đầu", "loai": "mo_dau", "mucTieuIds": [], "tieuDe": "Chuyển động ném ngang",
             "noiDung": "Sau bài này, em sẽ:\n- mô tả được chuyển động ném ngang;\n- tính được **tầm xa** và **thời gian rơi**.",
             "nguon": ["d1", "d3"], "thoiLuongGiay": 30},
            {"id": "mh2", "ten": "Tình huống", "loai": "tinh_huong", "mucTieuIds": ["mt1"],
             "tieuDe": "Vì sao quả bóng rơi theo đường cong?", "noiDung": "Một bạn đá quả bóng lăn khỏi mép bàn.",
             "nguon": ["d13"], "tuongTac": {"loai": "phan_nhanh", "cauHoi": "Em dự đoán quả bóng sẽ...",
                "luaChon": [{"noiDung": "Rơi thẳng đứng ngay khi rời mép bàn", "phanHoi": "Chưa đúng: bóng vẫn giữ vận tốc ngang.", "denManHinh": "mh3"},
                            {"noiDung": "Vừa bay ngang vừa rơi xuống", "phanHoi": "Dự đoán tốt! Hãy kiểm chứng ở màn sau.", "denManHinh": "mh3"}]}},
            {"id": "mh3", "ten": "Phân tích chuyển động", "loai": "khai_niem", "mucTieuIds": ["mt1"],
             "tieuDe": "Hai chuyển động thành phần",
             "noiDung": "- Phương ngang: chuyển động thẳng đều, $v_x = v_0$.\n- Phương thẳng đứng: rơi tự do, $y = \\frac{1}{2}gt^2$.",
             "nguon": ["d16", "d17"], "hocLieu": [{"loai": "anh", "moTa": "Quỹ đạo parabol của vật ném ngang", "url": "drive:ANH1",
                                                    "alt": "Quỹ đạo parabol", "nguon": "Giáo viên tự vẽ"}],
             "tuongTac": {"loai": "phan_loai", "cauHoi": "Xếp mỗi đặc điểm vào đúng phương.", "nhom": [
                 {"id": "ng", "ten": "Phương ngang", "muc": [{"id": "a", "noiDung": "Vận tốc không đổi"}]},
                 {"id": "dg", "ten": "Phương thẳng đứng", "muc": [{"id": "b", "noiDung": "Gia tốc bằng g"}, {"id": "c", "noiDung": "Vận tốc ban đầu bằng 0"}]}],
                 "giaiThich": "Theo phương ngang không có lực tác dụng; theo phương thẳng đứng vật chịu trọng lực."}},
            {"id": "mh4", "ten": "Kiểm tra nhanh", "loai": "cau_hoi", "mucTieuIds": ["mt1"], "tieuDe": "Đúng hay sai?",
             "nguon": ["d17"], "tuongTac": {"loai": "dung_sai", "cauHoi": "Chọn Đúng/Sai cho mỗi nhận định.", "menhDe": [
                 {"noiDung": "Vận tốc theo phương ngang giảm dần.", "dung": False, "giaiThich": "Không có lực ngang nên $v_x$ không đổi."},
                 {"noiDung": "Thời gian rơi chỉ phụ thuộc độ cao.", "dung": True, "giaiThich": "$t = \\sqrt{2h/g}$."}]}},
            {"id": "mh5", "ten": "Mô phỏng tầm xa", "loai": "mo_phong", "mucTieuIds": ["mt2"], "tieuDe": "Thay đổi $v_0$ và $h$",
             "noiDung": "Kéo thanh trượt và quan sát tầm xa.", "nguon": ["d14"],
             "tuongTac": {"loai": "mo_phong", "cauHoi": "Tầm xa thay đổi thế nào khi tăng $v_0$?", "bien": [
                 {"ten": "Vận tốc đầu", "kyHieu": "v0", "min": 0, "max": 30, "buoc": 1, "macDinh": 10, "donVi": "m/s"},
                 {"ten": "Độ cao", "kyHieu": "h", "min": 1, "max": 50, "buoc": 1, "macDinh": 20, "donVi": "m"},
                 {"ten": "Gia tốc rơi", "kyHieu": "g", "min": 9.7, "max": 9.9, "buoc": 0.01, "macDinh": 9.8, "donVi": "m/s²"}],
                 "dauRa": [{"ten": "Tầm xa", "kyHieu": "L", "bieuThuc": "v0*sqrt(2*h/g)", "donVi": "m", "soLe": 2},
                           {"ten": "Thời gian rơi", "kyHieu": "t", "bieuThuc": "sqrt(2*h/g)", "donVi": "s", "soLe": 2}],
                 "doThi": {"x": "v0", "y": "L"}, "gioiHanMoHinh": "Bỏ qua sức cản không khí; g coi như không đổi."}},
            {"id": "mh6", "ten": "Bài tập 1", "loai": "cau_hoi", "mucTieuIds": ["mt2"], "tieuDe": "Tính tầm xa", "nguon": ["d20", "d21"],
             "tuongTac": {"loai": "mcq_mot", "cauHoi": "Vật ném ngang từ độ cao 20 m với $v_0$ = 10 m/s, g = 10 m/s². Tầm xa là",
                          "phuongAn": [{"id": "A", "noiDung": "10 m", "phanHoi": "Em mới tính quãng đường trong 1 s."},
                                       {"id": "B", "noiDung": "20 m", "dung": True, "phanHoi": "Đúng: t = 2 s, L = 20 m."},
                                       {"id": "C", "noiDung": "30 m", "phanHoi": "Kiểm tra lại thời gian rơi."},
                                       {"id": "D", "noiDung": "40 m", "phanHoi": "Em đã nhân đôi thời gian rơi."}],
                          "goiY": "Tính thời gian rơi trước: $t = \\sqrt{2h/g}$.", "giaiThich": "$t = \\sqrt{2\\cdot 20/10} = 2$ s; $L = 10 \\cdot 2 = 20$ m."}},
            {"id": "mh7", "ten": "Bài tập 2", "loai": "cau_hoi", "mucTieuIds": ["mt2"], "tieuDe": "Thời gian rơi", "nguon": ["d20"],
             "tuongTac": {"loai": "dien_so", "cauHoi": "Với dữ kiện bài 1, thời gian rơi là bao nhiêu giây?", "dapAn": 2, "saiSo": 0.05,
                          "donVi": "s", "giaiThich": "$t = \\sqrt{2h/g} = 2$ s."}},
            {"id": "mh8", "ten": "Điền khuyết", "loai": "cau_hoi", "mucTieuIds": ["mt1"], "tieuDe": "Hoàn thành nhận định", "nguon": ["d17"],
             "tuongTac": {"loai": "dien_khuyet", "cauHoi": "Điền từ thích hợp.", "doanVan": "Theo phương ngang vật chuyển động thẳng [[1]]; theo phương thẳng đứng vật [[2]].",
                          "oTrong": {"1": ["đều"], "2": ["rơi tự do"]}, "giaiThich": "Hai chuyển động thành phần độc lập."}},
            {"id": "mh9", "ten": "Nối cặp", "loai": "cau_hoi", "mucTieuIds": ["mt2"], "tieuDe": "Ghép đại lượng với công thức", "nguon": ["d14"],
             "tuongTac": {"loai": "noi_cap", "cauHoi": "Ghép đại lượng với biểu thức.", "cap": [
                 {"trai": "Thời gian rơi", "phai": "$\\sqrt{2h/g}$"}, {"trai": "Tầm xa", "phai": "$v_0\\sqrt{2h/g}$"},
                 {"trai": "Vận tốc ngang", "phai": "$v_0$"}], "giaiThich": "Tầm xa = vận tốc ngang × thời gian rơi."}},
            {"id": "mh10", "ten": "Sắp xếp", "loai": "quy_trinh", "mucTieuIds": ["mt2"], "tieuDe": "Các bước giải bài ném ngang", "nguon": ["d16"],
             "tuongTac": {"loai": "sap_xep", "cauHoi": "Sắp xếp các bước theo đúng thứ tự.", "buoc": [
                 {"noiDung": "Chọn hệ trục toạ độ"}, {"noiDung": "Viết phương trình theo từng phương"},
                 {"noiDung": "Tính thời gian rơi"}, {"noiDung": "Tính tầm xa"}], "giaiThich": "Phải có thời gian rơi trước khi tính tầm xa."}},
            {"id": "mh11", "ten": "Chọn nhiều", "loai": "cau_hoi", "mucTieuIds": ["mt1"], "tieuDe": "Yếu tố ảnh hưởng tầm xa", "nguon": ["d14"],
             "tuongTac": {"loai": "mcq_nhieu", "cauHoi": "Tầm xa phụ thuộc những đại lượng nào? (bỏ qua sức cản)", "phuongAn": [
                 {"noiDung": "Vận tốc ban đầu", "dung": True, "phanHoi": "Đúng."}, {"noiDung": "Độ cao ném", "dung": True, "phanHoi": "Đúng."},
                 {"noiDung": "Khối lượng vật", "phanHoi": "Không: mọi vật rơi tự do với cùng gia tốc."}], "giaiThich": "$L = v_0\\sqrt{2h/g}$."}},
            {"id": "mh12", "ten": "Tổng kết", "loai": "tong_ket", "mucTieuIds": ["mt1", "mt2"], "tieuDe": "Ghi nhớ",
             "noiDung": "- Ném ngang = thẳng đều (ngang) + rơi tự do (đứng).\n- $t = \\sqrt{2h/g}$, $L = v_0 t$.", "nguon": ["d16"]},
        ],
    }
