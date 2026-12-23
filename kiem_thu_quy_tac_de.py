"""
kiem_thu_quy_tac_de.py – kiểm thử quy_tac_de.py và chỗ gắn vào tao_de.py (python kiem_thu_quy_tac_de.py).
Không cần Drive, Gemini. Xuất Word chạy THẬT (xuat_de_v2) nếu máy có pandoc.
"""
import copy
import os
import shutil
import sys
import tempfile
import types

import quy_tac_de as QT

LOI = []


def kiem(dk, ten):
    print(("  ✓ " if dk else "  ✗ ") + ten)
    if not dk:
        LOI.append(ten)


def cau_ds(loai, da, dan="Một vật khối lượng 2 kg rơi tự do từ độ cao 20 m, lấy g = 10 $\\text{m/s}^2$.", y=None):
    y = y or ["Vật chuyển động nhanh dần đều.", "Thời gian rơi là 2 s.", "Vận tốc chạm đất là 20 m/s.", "Cơ năng của vật được bảo toàn."]
    c = {"cauHoi": dan, "A": y[0], "B": y[1], "C": y[2], "D": y[3], "dapAn": da}
    if loai is not None:
        c["loaiY"] = loai
    return c


DAT = ["định tính", "định lượng", "định lượng", "định tính"]


def toan_luong_tao_de(TD, tot, xau):
    """tao_de.main() với Drive, Sheet, Gemini giả; xuất Word thật."""
    import io
    import json
    from docx import Document
    print("== Toàn luồng tao_de.main(): tự sửa đạt → ĐẠT SAU KHI SỬA; tự sửa không đạt → khoá bản HS")
    g = types.ModuleType("google"); ga = types.ModuleType("google.auth"); ga.default = lambda scopes=None: (None, None); g.auth = ga
    gs = types.ModuleType("gspread"); gs.authorize = lambda c: types.SimpleNamespace(open_by_key=lambda k: None)
    gd = types.ModuleType("googleapiclient.discovery"); gd.build = lambda *a, **k: None
    sys.modules.update({"google": g, "google.auth": ga, "gspread": gs, "googleapiclient": types.ModuleType("googleapiclient"), "googleapiclient.discovery": gd})
    TEP, TEN = {}, {}
    TD.GT.doc_json_drive = lambda d, i: json.loads(TEP[i].decode() or "{}")
    TD.GT.ghi_json_drive = lambda d, i, o: TEP.__setitem__(i, json.dumps(o, ensure_ascii=False).encode())
    TD.GT.ghi_docx_vao_tep = lambda d, i, duong, ten_moi=None: TEP.__setitem__(i, open(duong, "rb").read())
    TD.QT.doi_ten_khoa = lambda d, i, khoa: TEN.__setitem__(i, khoa)
    TD.X.doc_cau_hinh = lambda kho: ["gemini-thu"]
    TD.soan_phan = lambda goi, p, cm, gc="", ph=None: (copy.deepcopy(xau["phan%d" % p]), "gemini-thu")
    TD.tham_dinh_chi_bao = lambda goi, de, cm, ph: de
    TD.CCL, TD.KD = types.SimpleNamespace(kiem_dinh=lambda *a: ("", {"tong": 3, "dat": 3}, "")), types.SimpleNamespace(goi_gemini=None)
    TD.kiem_trung_kho = lambda kho, de, ph: None
    TD.ve_hinh_cho_de = lambda de, cm, ph, tm: {}
    TD.bao_telegram = lambda s: None
    TD.Q = None
    goc_ai = TD.goi_json_de
    os.environ["GOI_ID"], os.environ["KQ_ID"] = "GOI", "KQ"
    for ten, sua_tot in (("tự sửa đạt", True), ("tự sửa vẫn sai", False)):
        goi = {"phienBan": 2, "loai": "tao_de", "ma": "TD-221226-000001", "cauHinh": {"grade": "10", "subject": "Vật lí", "tenDe": "ĐỀ THỬ"},
               "trangThai0": {"yc": {"p1": 1, "p2": 2, "p3": 0, "p4": 0}, "dm": {}}, "tuyChon": {}, "dich": {"docxHS": "HS", "docxGV": "GV"}}
        TEP.update({"GOI": json.dumps(goi).encode(), "KQ": b"{}", "HS": b"", "GV": b""})
        TD.goi_json_de = (lambda *a, **k: (copy.deepcopy(tot), "m")) if sua_tot else (lambda *a, **k: (copy.deepcopy(xau), "m"))
        try:
            TD.main()
        finally:
            TD.goi_json_de = goc_ai
        kq = json.loads(TEP["KQ"].decode())
        bc = kq.get("baoCaoQuyTac") or {}
        hs = "\n".join(p.text for p in Document(io.BytesIO(TEP["HS"])).paragraphs)
        gv = "\n".join(p.text for p in Document(io.BytesIO(TEP["GV"])).paragraphs)
        if sua_tot:
            kiem(kq.get("trangThai") == "XONG" and bc.get("ketLuan") == "ĐẠT SAU KHI SỬA" and not bc.get("khoaHS"), ten + ": XONG, ĐẠT SAU KHI SỬA, không khoá")
            kiem("rơi tự do" in hs and "BÁO CÁO" not in hs and TEN.get("HS") is False, ten + ": bản HS là đề thật, tên không có tiền tố khoá")
            kiem("KẾT LUẬN: ĐẠT SAU KHI SỬA" in gv and kq["tomTat"].get("ketLuan") == "ĐẠT SAU KHI SỬA", ten + ": bản GV + tomTat ghi kết luận")
        else:
            kiem(kq.get("trangThai") == "XONG" and bc.get("ketLuan") == "CHƯA ĐẠT" and bc.get("khoaHS"), ten + ": XONG, CHƯA ĐẠT, khoá bản HS")
            kiem("ĐANG KHOÁ" in hs and "rơi tự do" not in hs and TEN.get("HS") is True, ten + ": bản HS bị khoá, đổi tên có tiền tố")
            kiem("rơi tự do" in gv and "KHOÁ XUẤT BẢN" in gv, ten + ": bản GV nháp đủ đề + lời khoá")
            kiem(any("KHOÁ" in c for c in kq.get("canhBao", [])), ten + ": cảnh báo nói rõ bản HS đang khoá")


def main():
    print("== Phân loại và kiểm câu Đúng/Sai (mục XII)")
    kiem(QT.chuan_loai("Định lượng") == QT.DL and QT.chuan_loai("DT") == QT.DT and QT.chuan_loai("dinhTinh") == QT.DT and QT.chuan_loai("?") == "",
         "chuẩn hoá nhãn loaiY (có dấu, viết tắt, camelCase)")
    kiem(QT.doan_loai_y("Vận tốc chạm đất là $20\\text{ m/s}$.") == QT.DL and QT.doan_loai_y("Động năng tăng gấp 4 lần.") == QT.DL
         and QT.doan_loai_y("Cơ năng của vật được bảo toàn.") == QT.DT, "suy đoán loại ý khi thiếu loaiY")
    k = QT.kiem_cau_ds(cau_ds(DAT, "a) Đ, b) S, c) Đ, d) S"), 1)
    kiem(k["dat"] and k["soDL"] == 2 and k["soD"] == 2, "câu chuẩn: 2 ĐL – 2 ĐT, 2 Đ – 2 S → đạt")
    k = QT.kiem_cau_ds(cau_ds(DAT, "a) Đ, b) Đ, c) Đ, d) S"), 1)
    kiem(not k["dat"] and any("3 ý Đúng" in l for l in k["loi"]), "3 Đúng – 1 Sai → lỗi")
    k = QT.kiem_cau_ds(cau_ds(["định lượng", "định lượng", "định lượng", "định tính"], "a) Đ, b) S, c) Đ, d) S"), 1)
    kiem(not k["dat"] and any("3 ý định lượng" in l for l in k["loi"]), "3 định lượng – 1 định tính → lỗi (dù 2Đ–2S)")
    k = QT.kiem_cau_ds(cau_ds(None, "a) S, b) Đ, c) S, d) Đ"), 1)
    kiem(k["dat"] and all(y["tuDoan"] for y in k["y"]) and any("thiếu \"loaiY\"" in c for c in k["canh"]), "thiếu loaiY: máy suy đoán đạt 2–2, chỉ lưu ý")
    k = QT.kiem_cau_ds(cau_ds(None, "a) S, b) Đ, c) S, d) Đ", y=["Vật nhanh dần.", "Không khí cản.", "Vật rơi thẳng.", "Cơ năng bảo toàn."]), 1)
    kiem(not k["dat"] and any("suy đoán" in l for l in k["loi"]), "thiếu loaiY và 4 ý đều định tính → lỗi, yêu cầu ghi loaiY")
    k = QT.kiem_cau_ds(cau_ds(DAT, "a) Đ, b) S, c) Đ"), 1)
    kiem(not k["dat"] and any("đủ 4 ý" in l for l in k["loi"]), "đáp án thiếu ý → lỗi")

    print("== Các kiểm khác (mục IV–V)")
    de = {"phan1": [{"cauHoi": "Chọn phát biểu đúng về lực.", "A": "Lực là đại lượng vectơ.", "B": "Lực không có hướng.", "C": "Lực đo bằng J.",
                     "D": "Tất cả các phương án trên đều đúng.", "dapAn": "A"},
                    {"cauHoi": "Đơn vị công suất là", "A": "W", "B": "W", "C": "J", "D": "N", "dapAn": "A"}],
          "phan2": [cau_ds(DAT, "a) Đ, b) S, c) Đ, d) S") for _ in range(3)],
          "phan3": [{"cauHoi": "Tính quãng đường vật đi được trong 2 s đầu (m).", "dapAn": "2.45"}]}
    de["phan2"][1]["cauHoi"] = "Một ô tô khối lượng 1 tấn tăng tốc từ 0 đến 20 m/s trong 10 s trên đường thẳng nằm ngang."
    de["phan2"][2]["cauHoi"] = "Một con lắc lò xo dao động điều hoà với biên độ 5 cm và chu kì 0,4 s trên mặt phẳng ngang."
    kq = QT.kiem_de(de)
    mo = " | ".join(l["viTri"] + ": " + l["moTa"] for l in kq["loi"])
    kiem("Phần I câu 1" in mo and "tất cả đều đúng" in mo, "bắt phương án \"Tất cả các phương án trên đều đúng\"")
    kiem("Phần I câu 2" in mo and "trùng nhau" in mo, "bắt phương án trùng nhau")
    kiem("cùng vị trí ý Đúng/Sai" in mo, "bắt quy luật vị trí Đ/S lặp ở mọi câu")
    kiem(any("làm tròn" in c for c in kq["canh"]), "Phần III số thập phân chưa nêu cách làm tròn → lưu ý nhỏ")
    de2 = copy.deepcopy(de)
    de2["phan2"][2]["cauHoi"] = de2["phan2"][1]["cauHoi"]
    kiem(any(l["viTri"] == "Phần II câu 3" and "trùng" in l["moTa"] for l in QT.kiem_de(de2)["loi"]), "bắt câu trùng gần nguyên văn")
    kiem(all(s.startswith("Phần") for s in QT.chuoi_loi(kq)) and len(QT.chuoi_loi(kq)) == len([l for l in kq["loi"] if l["mucDo"] != QT.NHO]),
         "chuoi_loi chỉ đưa lỗi nghiêm trọng/lớn vào vòng tự sửa")

    print("== Kết luận và khoá xuất bản (mục XIII–XIV)")
    tot = {"phan1": [{"cauHoi": "Đơn vị của lực là", "A": "N", "B": "J", "C": "W", "D": "Pa", "dapAn": "A"}],
           "phan2": [cau_ds(DAT, "a) Đ, b) S, c) Đ, d) S"), cau_ds(["định lượng", "định tính", "định tính", "định lượng"], "a) S, b) Đ, c) S, d) Đ",
                                                                   dan="Một ô tô khối lượng 1 tấn tăng tốc đều từ 0 đến 20 m/s trong 10 s.",
                                                                   y=["Gia tốc của ô tô là 2 $\\text{m/s}^2$.", "Hợp lực tác dụng lên ô tô cùng hướng chuyển động.",
                                                                      "Ô tô chuyển động chậm dần.", "Quãng đường đi được là 100 m."])],
           "phan3": [], "phan4": []}
    bc = QT.danh_gia(tot)
    kiem(bc["ketLuan"] == "ĐẠT" and not bc["khoaHS"], "đề sạch → ĐẠT, không khoá")
    bc = QT.danh_gia(tot, da_sua_truoc=3)
    kiem(bc["ketLuan"] == "ĐẠT SAU KHI SỬA" and "tự sửa 3" in bc["canCu"], "đã tự sửa rồi sạch → ĐẠT SAU KHI SỬA")
    xau = copy.deepcopy(tot)
    xau["phan2"][0]["dapAn"] = "a) Đ, b) Đ, c) Đ, d) S"
    bc = QT.danh_gia(xau)
    kiem(bc["ketLuan"] == "CHƯA ĐẠT" and bc["khoaHS"] and bc["soLoi"]["nghiemTrong"] >= 1, "câu Đ/S sai tỉ lệ → CHƯA ĐẠT, khoá bản HS")
    kiem(not QT.danh_gia(xau, khoa_bat=False)["khoaHS"], "tuyChon.khoaXuatBan = false → không khoá (vẫn CHƯA ĐẠT)")
    bc = QT.danh_gia(tot, lech=[(1, 1, "giải ra B")])
    kiem(bc["ketLuan"] == "CHƯA ĐẠT" and bc["khoaHS"] and any(l["mucDo"] == QT.LON for l in bc["loi"]), "đáp án còn lệch sau giải độc lập → lỗi lớn, khoá")
    bc = QT.danh_gia(tot, nho_them=["Phần 1 câu 1: câu hỏi dài 400 ký tự"])
    kiem(bc["ketLuan"] == "ĐẠT" and bc["loi"][0]["viTri"] == "Phần I câu 1", "lỗi nhỏ không đổi kết luận; vị trí đổi sang số La Mã")
    bc = QT.danh_gia(tot, xac_minh=False)
    kiem([h for h in bc["hangMuc"] if h["ten"].startswith("Giải độc lập")][0]["ketQua"] == "BỎ QUA", "chế độ nhanh: hạng mục giải độc lập = BỎ QUA")
    kiem("KHOÁ" in QT.tom_tat_ngan(QT.danh_gia(xau)), "tóm tắt một dòng nói rõ bản HS đang khoá")
    s = QT.he_thong("GỐC", True)
    kiem("mục XII" in s and "BỘ QUY TẮC" in s and QT.he_thong(s, True) == s and "XII" not in QT.he_thong("GỐC", False), "chỉ dẫn hệ thống: gắn một lần, Đ/S chỉ khi có câu Đ/S")

    print("== Word: báo cáo, bản khoá, kiểm tệp sau xuất (mục XV)")
    if shutil.which("pandoc") is None:
        print("  (bỏ qua: máy không có pandoc)")
    else:
        import xuat_de_v2 as XD
        from docx import Document
        thu = tempfile.mkdtemp()
        kq = XD.xuat_de(tot, {"grade": "10", "subject": "Vật lí", "tenDe": "ĐỀ THỬ", "thoiGianPhut": 45}, thu, ten_goc="De")
        kiem(QT.kiem_tep_xuat(kq["hs"], kq["gv"], tot) == [], "tệp xuất chuẩn: không lộ đáp án, đủ câu")
        kiem(any("lộ đáp án" in l for l in QT.kiem_tep_xuat(kq["gv"], kq["gv"], tot)), "bản 'HS' có phần đáp án → bắt lỗi lộ đáp án")
        bc = QT.danh_gia(xau, QT.thong_tin_de({"cauHinh": {"grade": "10"}, "ma": "TD-1"}, xau))
        QT.ghi_bao_cao_docx(kq["gv"], bc)
        gv = Document(kq["gv"])
        chu = "\n".join(p.text for p in gv.paragraphs)
        kiem("BÁO CÁO KIỂM ĐỊNH" in chu and "KẾT LUẬN: CHƯA ĐẠT" in chu and "KHOÁ XUẤT BẢN" in chu, "báo cáo cuối bản GV có kết luận và lời khoá")
        bang = gv.tables[-2]
        kiem(any("ĐL" in c.text for c in bang.rows[1].cells) and "CHƯA ĐẠT" in bang.rows[1].cells[-1].text, "bảng kiểm soát Đ/S đánh dấu câu chưa đạt")
        hs_k = QT.tao_docx_khoa(os.path.join(thu, "k.docx"), bc)
        chu_k = "\n".join(p.text for p in Document(hs_k).paragraphs)
        kiem("ĐANG KHOÁ" in chu_k and "rơi tự do" not in chu_k, "bản HS khoá: không có nội dung đề")

        print("== xuat_ban: ghi Drive theo kết luận")
        ghi, ten = {}, {"HS": "De_HS.docx"}

        class Lenh:
            def __init__(self, f): self.f = f
            def execute(self): return self.f()

        class Tep:
            def get(self, fileId, fields): return Lenh(lambda: {"name": ten[fileId]})
            def update(self, fileId, body): return Lenh(lambda: ten.__setitem__(fileId, body["name"]))
        drive = types.SimpleNamespace(files=lambda: Tep())
        GT = types.SimpleNamespace(ghi_docx_vao_tep=lambda d, i, p, ten_moi=None: ghi.__setitem__(i, open(p, "rb").read()))
        kq2 = XD.xuat_de(xau, {"grade": "10", "tenDe": "ĐỀ THỬ"}, thu, ten_goc="De2")
        QT.xuat_ban(drive, GT, {"docxHS": "HS", "docxGV": "GV"}, kq2, bc, thu)
        import io
        hs_txt = "\n".join(p.text for p in Document(io.BytesIO(ghi["HS"])).paragraphs)
        kiem("ĐANG KHOÁ" in hs_txt and ten["HS"].startswith(QT.TIEN_TO_KHOA), "khoá: Drive nhận bản HS khoá, tên có tiền tố (CHƯA ĐẠT – KHOÁ)")
        kq3 = XD.xuat_de(tot, {"grade": "10", "tenDe": "ĐỀ THỬ"}, thu, ten_goc="De3")
        QT.xuat_ban(drive, GT, {"docxHS": "HS", "docxGV": "GV"}, kq3, QT.danh_gia(tot), thu)
        hs_txt = "\n".join(p.text for p in Document(io.BytesIO(ghi["HS"])).paragraphs)
        kiem("ĐANG KHOÁ" not in hs_txt and ten["HS"] == "De_HS.docx", "đạt: bản HS thật, bỏ tiền tố khoá")
        shutil.rmtree(thu, ignore_errors=True)

    print("== Gắn vào tao_de.py")
    import tao_de as TD
    kiem("loaiY" in TD.MAU[2] and "định lượng" in TD.LUAT[2], "mẫu, luật Phần II có loaiY, 2 định lượng – 2 định tính")
    kiem("mục XII" in TD.he_thong_cho(True) and "BỘ QUY TẮC" in TD.he_thong_cho(False), "chỉ dẫn hệ thống khi soạn có Bộ quy tắc")
    t0 = {"yc": {"p1": 1, "p2": 2, "p3": 0, "p4": 0}, "dm": {}, "_khoi": "10"}
    loi = TD.kiem_tra_day_du(xau, t0)
    kiem(sum("2 Đúng – 2 Sai" in l for l in loi) == 1, "kiem_tra_day_du báo lỗi Đ/S đúng MỘT lần (không trùng kiem_theo_khoi)")
    kiem(not [l for l in TD.kiem_tra_day_du(tot, t0) if "Phần II" in l], "đề chuẩn: không có lỗi Phần II")

    class Ph:
        canh_bao = []
        def tien_do(self, *a, **k): pass
        def ghi_nhat_ky(self, *a): pass
        def them_canh_bao(self, t): self.canh_bao.append(t)
    hoi = []

    def ai(nguoi, cm, nhiet_do=0.3, quy_dinh_ds=True):
        hoi.append(nguoi)
        return copy.deepcopy(tot), "m"
    goc = TD.goi_json_de
    TD.goi_json_de = ai
    try:
        de_sua, con = TD.tu_sua_cau_truc({"trangThai0": t0}, copy.deepcopy(xau), ["m"], Ph())
    finally:
        TD.goi_json_de = goc
    kiem(hoi and "2 Đúng – 2 Sai" in hoi[0] and not con and de_sua["phan2"][0]["dapAn"] == "a) Đ, b) S, c) Đ, d) S",
         "vòng tự sửa nhận lỗi Bộ quy tắc, AI sửa xong → hết lỗi")
    kiem(TD.so_loi_nang(xau, t0) >= 1 and TD.so_loi_nang(tot, t0) == 0, "đếm lỗi trước tự sửa (cho ĐẠT SAU KHI SỬA)")

    print("== [23/12/2026] Giải độc lập: không ghi \"khớp\" khi chưa giải")
    lon, nho = QT.van_de_kiem_dinh({"boQua": "cổng kiểm định lỗi: hết lượt"}, tot)
    kiem(len(lon) == 1 and "chưa giải độc lập" in lon[0], "cổng bị bỏ qua → lỗi lớn 'chưa giải độc lập'")
    kiem(QT.van_de_kiem_dinh({}, tot)[0] and QT.van_de_kiem_dinh({"tong": 0}, tot)[0], "không tách được câu / không chạy → lỗi lớn")
    lon, nho = QT.van_de_kiem_dinh({"tong": 3, "canhCon": ["Kiểm định – phần 2 câu 1: 3 nguồn cho 3 đáp án khác nhau", "Kiểm định – phần 4 câu 1: câu định tính, cần thầy xem",
                                                         "Kiểm định – phần 1 câu 1: máy chưa giải được"]}, tot)
    kiem(lon == ["Phần II câu 1: 3 nguồn cho 3 đáp án khác nhau", "Phần I câu 1: máy chưa giải được"] and len(nho) == 1, "3 nguồn khác nhau, máy chưa giải → lớn; định tính → nhỏ")
    kiem(QT.van_de_kiem_dinh({"tong": 2}, tot)[0] == ["Toàn đề: chỉ 2/3 câu được giải độc lập"] and not QT.van_de_kiem_dinh({"tong": 1, "phamVi": "cauSua"}, tot)[0],
         "đếm câu chưa được giải (trừ khi chỉ kiểm câu vừa sửa)")
    bc = QT.danh_gia(tot, kd_lon=lon)
    hm = [h for h in bc["hangMuc"] if h["ten"].startswith("Giải độc lập")][0]
    kiem(bc["ketLuan"] == "CHƯA ĐẠT" and bc["khoaHS"] and hm["ketQua"] == "CHƯA ĐẠT" and "khớp" not in hm["ghiChu"], "báo cáo: hạng mục giải độc lập CHƯA ĐẠT, khoá HS")
    kiem(TD.bao_cao_quy_tac({"trangThai0": t0}, tot, {"hs": "/khong", "gv": "/khong"}, {"boQua": "lỗi"}, True, 0)["ketLuan"] == "CHƯA ĐẠT", "tao_de: cổng lỗi → CHƯA ĐẠT")

    print("== [23/12/2026] Cân đối đáp án Phần I, câu trùng dữ kiện")
    from collections import Counter
    p1 = {"phan1": [{"cauHoi": "q%d" % i, "A": "a%d" % i, "B": "b%d" % i, "C": "c%d" % i, "D": "d%d" % i, "dapAn": "B" if i < 10 else "A", "loiGiai": "Chọn %s." % ("B" if i < 10 else "A")} for i in range(16)]}
    p1["phan1"][0].update({"A": "1 m", "B": "2 m", "C": "3 m", "D": "4 m"})
    p1["phan1"][1].update({"C": "Cả A và B đều đúng"})
    goc = copy.deepcopy(p1)
    d, n = QT.can_doi_dap_an_p1(p1)
    dem = Counter(c["dapAn"] for c in d["phan1"])
    kiem(n > 0 and max(dem.values()) <= 5 and min(dem.get(k, 0) for k in "ABCD") >= 3, "Phần I 10B/6A → mỗi chữ cái 3–5 câu: %s" % dict(dem))
    kiem(all(c[c["dapAn"]] == g[g["dapAn"]] and sorted(c[k] for k in "ABCD") == sorted(g[k] for k in "ABCD") and c["loiGiai"] == "Chọn %s." % c["dapAn"]
             for c, g in zip(d["phan1"], goc["phan1"])), "nội dung đáp án đúng giữ nguyên, chỉ đổi chỗ; lời giải theo chữ cái mới")
    kiem(d["phan1"][0]["dapAn"] == "B" and d["phan1"][1]["dapAn"] == "B", "không đổi câu phương án số xếp tăng dần, câu có 'Cả A và B'")
    tr = {"phan2": [{"cauHoi": "Hai nguồn kết hợp cách nhau 10 cm, bước sóng 2 cm, giao thoa trên mặt nước.", "A": "x", "B": "y", "C": "z", "D": "Có 9 cực đại", "dapAn": "a) Đ, b) S, c) Đ, d) S"}],
          "phan3": [{"cauHoi": "Hai nguồn kết hợp cách nhau 10 cm, bước sóng $2\\text{ cm}$. Số cực đại giao thoa trên đoạn nối hai nguồn?", "dapAn": "9"}]}
    kiem(any(l["viTri"] == "Phần III câu 1" and "trùng dữ kiện" in l["moTa"] and l["mucDo"] == QT.LON for l in QT.kiem_de(tr)["loi"]), "II.2d và III.3 dùng chung 10 cm, 2 cm → lỗi lớn")
    tr["phan3"][0]["cauHoi"] = "Hai nguồn kết hợp cách nhau 9 cm, bước sóng 1,5 cm. Số cực đại giao thoa?"
    kiem(not QT.kiem_trung_du_kien(tr), "đổi số liệu → hết trùng")

    print("== [23/12/2026] Đồ thị: điểm rời hình sin → đường cong trơn; đường gãy khúc thật giữ nguyên")
    import math
    import ham_so_do_thi as HS
    kiem(HS.khop_hinh_sin([[0, 0], [1, 3], [2, 0], [3, -3], [4, 0], [5, 3], [6, 0], [7, -3], [8, 0]]) == {"loai": "cos", "bienDo": 3.0, "chuKi": 4.0, "pha": -math.pi / 2, "doiY": 0.0, "tu": 0.0, "den": 8.0},
         "sóng λ = 4 m cho bằng đỉnh và điểm cắt trục → công thức đúng biên độ, bước sóng")
    kiem(HS.khop_hinh_sin([[0, 0], [1, 2], [2, 4], [3, 4], [4, 2], [5, 0]]) is None and HS.khop_hinh_sin([[0, 0], [2, 4], [4, 4], [6, 0], [8, 0], [10, 4]]) is None
         and HS.khop_hinh_sin([[0, 0], [1, 1], [2, 2], [3, 3], [4, 4]]) is None, "đồ thị v–t gãy khúc, đường thẳng: không bị uốn thành hình sin")
    import chuan_de as CDE
    k = CDE.chuan_hinh_anh({"loai": "dothi", "nhanTrucX": "x (m)", "nhanTrucY": "u (cm)", "duLieu": [{"diem": [[0, 0], [1, 3], [2, 0], [3, -3], [4, 0], [5, 3], [6, 0], [7, -3], [8, 0]]}]})
    kiem(k["hopLe"] and k["vachX"]["ds"] == [0.0, 2.0, 4.0, 6.0, 8.0] and len(k["duLieu"][0]["diem"]) > 80, "chuẩn hoá hình: đường trơn, vạch chia đúng điểm cắt trục 2, 4, 6, 8")

    if shutil.which("pandoc") is not None:
        toan_luong_tao_de(TD, tot, xau)

    print("\n" + ("TẤT CẢ ĐẠT" if not LOI else "LỖI %d: %s" % (len(LOI), LOI)))
    sys.exit(1 if LOI else 0)


if __name__ == "__main__":
    main()
