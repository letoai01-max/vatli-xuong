"""
kiem_thu_sua_de_xuong.py – kiểm thử sua_de_xuong.py không cần Drive, Gemini (python kiem_thu_sua_de_xuong.py).
Gemini, cổng kiểm định, Drive, Sheet được thay bằng bản giả; xuất Word chạy THẬT (xuat_de_v2 + pandoc) nếu máy có pandoc.
"""
import copy
import io
import json
import os
import shutil
import struct
import sys
import tempfile
import types
import zlib

LOI = []


def kiem(dk, ten):
    print(("  ✓ " if dk else "  ✗ ") + ten)
    if not dk:
        LOI.append(ten)


def png(r, g, b):
    """Ảnh PNG 8×8 một màu (để nhận ra ảnh nào là ảnh nào)."""
    raw = b"".join(b"\x00" + bytes([r, g, b]) * 8 for _ in range(8))
    def chunk(t, d):
        return struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d) & 0xffffffff)
    return b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", 8, 8, 8, 2, 0, 0, 0)) + chunk(b"IDAT", zlib.compress(raw)) + chunk(b"IEND", b"")


import sua_de_xuong as S   # noqa: E402
TD = S.TD

DE = {
    "phan1": [
        {"cauHoi": "Đơn vị của lực là", "A": "N", "B": "J", "C": "W", "D": "Pa", "dapAn": "A", "maChiBao": "CB1"},
        {"cauHoi": "Vật chuyển động thẳng đều có vận tốc", "A": "thay đổi", "B": "không đổi", "C": "tăng", "D": "giảm", "dapAn": "B", "maChiBao": "CB2"},
        {"cauHoi": "Quan sát hình bên, lực tác dụng lên vật có hướng", "A": "lên", "B": "xuống", "C": "trái", "D": "phải", "dapAn": "B", "maChiBao": "CB3",
         "hinhAnh": {"loai": "hinhve", "hopLe": True, "chuThich": "Hình 1", "moTa": "vật trên mặt phẳng"}},
    ],
    "phan2": [{"cauHoi": "Thả rơi tự do một vật từ độ cao 20 m.", "A": "Vật rơi nhanh dần đều.", "B": "Thời gian rơi là 1 s.",
               "C": "Vận tốc chạm đất là 10 m/s.", "D": "Quãng đường giây cuối 15 m.", "dapAn": "a) Đ, b) S, c) Đ, d) Đ", "maChiBao": "CB4"}],
    "phan3": [{"cauHoi": "Tính tốc độ trung bình (m/s).", "dapAn": "2.5", "maChiBao": "CB5"}],
    "phan4": [],
}
T0 = {"yc": {"p1": 3, "p2": 1, "p3": 1, "p4": 0}, "dm": {"p1": ["cb1", "cb2", "cb3"], "p2": ["cb4"], "p3": ["cb5"]}}
CH = {"grade": "10", "subject": "Vật lí", "textbook": "KNTT", "tenDe": "ĐỀ KIỂM TRA THỬ", "thoiGianPhut": 45}


def goi_mau(cau, tu_do=""):
    return {"phienBan": 2, "loai": "sua_cau", "ma": "SD-thu", "cauHinh": CH, "trangThai0": copy.deepcopy(T0), "tuyChon": {},
            "phieu": {"de": copy.deepcopy(DE), "cau": cau, "tuDo": tu_do}, "nguon": {"ma": "TD-thu", "kq": "KQGOC"},
            "dich": {"docxHS": "HS", "docxGV": "GV"}}


class PhGia:
    def __init__(self):
        self.canh_bao, self.nhat_ky, self.trang_thai, self.de, self.tom = [], [], "", None, None
    def tien_do(self, *a, **k): self.nhat_ky.append(a)
    def ghi_nhat_ky(self, *a): self.nhat_ky.append(a)
    def them_canh_bao(self, t): self.canh_bao.append(t)
    def xong(self, de, tep=None, tom_tat=None, model=""): self.trang_thai, self.de, self.tom = "XONG", de, tom_tat
    def loi(self, t): self.trang_thai = "LOI:" + t
    def hoan(self, ly, phut, **k): self.trang_thai = "HOAN"


# AI giả: trả câu sửa theo phần được hỏi
GOI_AI = []


def ai_gia(nguoi, cac_model, nhiet_do=0.3, quy_dinh_ds=True):
    GOI_AI.append((nguoi, quy_dinh_ds))
    if "PHẦN 1" in nguoi:
        return {"cau": [{"so": 2, "cauHoi": "Chuyển động thẳng đều là chuyển động có", "A": "gia tốc khác 0", "B": "vận tốc không đổi", "C": "quỹ đạo cong",
                         "D": "tốc độ tăng", "dapAn": "B"}]}, "m"
    if "PHẦN 2" in nguoi:   # AI lỡ viết lại cả các ý khác → máy phải ép giữ nguyên
        return {"cau": [{"so": 1, "cauHoi": "ĐỀ BỊ ĐỔI", "A": "ý a bị đổi", "B": "ý b bị đổi", "C": "Vận tốc chạm đất là 20 m/s.", "D": "ý d bị đổi",
                         "dapAn": "a) S, b) Đ, c) Đ, d) S"}]}, "m"
    return {"cau": []}, "m"


def main():
    TD.goi_json_de = ai_gia

    print("== Phiếu sửa")
    theo, tu_do, loi = S.doc_phieu(goi_mau([{"phan": 1, "so": 2, "kieu": "doiCau"}, {"phan": 2, "so": 1, "y": "c", "kieu": "dapAn", "lyDo": "ý c phải là Đúng"},
                                            {"phan": 3, "so": 4}, {"phan": 1, "so": 2, "kieu": "doiCau"}], "  chung  "))
    kiem(theo == {1: [(2, "", "doiCau", "")], 2: [(1, "c", "dapAn", "ý c phải là Đúng")]} and tu_do == "chung", "đọc phiếu, bỏ dòng trùng")
    kiem(len(loi) == 1 and "Phần III không có câu 4" in loi[0], "báo câu không tồn tại")

    print("== Soạn sửa")
    goi = goi_mau([{"phan": 1, "so": 2, "kieu": "doiCau"}, {"phan": 2, "so": 1, "y": "c", "kieu": "dapAn", "lyDo": "ý c phải là Đúng"}])
    theo, tu_do, _ = S.doc_phieu(goi)
    ph = PhGia()
    de, da_sua = S.soan_sua(goi, copy.deepcopy(DE), theo, tu_do, [], ph)
    kiem(da_sua == [(1, 2), (2, 1)], "sửa đúng 2 câu")
    c12 = de["phan1"][1]
    kiem(c12["cauHoi"].startswith("Chuyển động thẳng đều") and c12["maChiBao"] == "CB2", "Phần I câu 2: câu mới, giữ mã chỉ báo")
    kiem(de["phan1"][0] == DE["phan1"][0] and de["phan1"][2] == DE["phan1"][2], "câu khác Phần I giữ nguyên")
    c21 = de["phan2"][0]
    kiem(c21["cauHoi"] == DE["phan2"][0]["cauHoi"] and [c21[k] for k in "ABD"] == [DE["phan2"][0][k] for k in "ABD"], "sửa ý c: lời dẫn, ý a, b, d giữ NGUYÊN VĂN dù AI đổi")
    kiem(c21["C"] == "Vận tốc chạm đất là 20 m/s." and c21["dapAn"] == "a) Đ, b) S, c) Đ, d) Đ", "ý c mới; Đ/S ý a, b, d giữ như cũ, ý c theo AI")
    kiem(any("PHẦN 2" in n and not q for n, q in GOI_AI), "sửa một ý: không ép quy định 2 Đúng–2 Sai")
    kiem(any('"ghiChuGiaoVien": "ý c phải là Đúng"' in n and "chiSuaY" in n for n, _ in GOI_AI), "lời nhắn có ghi chú GV và chỉ dẫn chỉ sửa ý")

    print("== AI trả nhiều dạng khác nhau")
    moi = {"cauHoi": "Câu mới", "A": "1", "B": "2", "C": "3", "D": "4", "dapAn": "C"}
    for ten, tra in (("theo mẫu phan1", {"phan1": [dict(moi, so=2)]}), ("danh sách trơn, thiếu so", [moi]),
                     ("một câu đơn", moi), ("soCau là chuỗi", {"cau": [dict(moi, soCau="2")]}), ("khoá lạ", {"ketQuaSua": [dict(moi, so=2)]})):
        TD.goi_json_de = lambda *a, tra=tra, **k: (copy.deepcopy(tra), "m")
        d2, ds2 = S.soan_sua(goi, copy.deepcopy(DE), {1: [(2, "", "doiCau", "")]}, "", [], PhGia())
        kiem(ds2 == [(1, 2)] and d2["phan1"][1]["cauHoi"] == "Câu mới", "nhận câu sửa khi AI trả " + ten)
    lan = []
    def sai_roi_dung(nguoi, *a, **k):
        lan.append(nguoi)
        return ({"ghiChu": "xin lỗi"} if len(lan) == 1 else {"cau": [dict(moi, so=2)]}), "m"
    TD.goi_json_de = sai_roi_dung
    d2, ds2 = S.soan_sua(goi, copy.deepcopy(DE), {1: [(2, "", "doiCau", "")]}, "", [], PhGia())
    kiem(len(lan) == 2 and "LẦN TRƯỚC TRẢ SAI DẠNG" in lan[1] and ds2 == [(1, 2)], "trả sai dạng → hỏi lại một lần với chỉ dẫn rõ")
    ph2 = PhGia()
    TD.goi_json_de = lambda *a, **k: ({"ghiChu": "không làm được"}, "m")
    d2, ds2 = S.soan_sua(goi, copy.deepcopy(DE), {1: [(2, "", "doiCau", "")]}, "", [], ph2)
    kiem(ds2 == [] and any("không đúng dạng" in c and "không làm được" in c for c in ph2.canh_bao), "vẫn sai: cảnh báo ghi rõ AI đã trả gì")

    print("== AI ghi câu Phần II theo kiểu khác")
    cu2 = DE["phan2"][0]
    for ten, tra, cho in (
            ("ý viết thường a–d", {"so": 1, "cauHoi": cu2["cauHoi"], "a": "a) x", "b": "y", "c": "Vận tốc chạm đất là 20 m/s.", "d": "z", "dapAn": "a) Đ, b) S, c) Đ, d) Đ"}, "Vận tốc chạm đất là 20 m/s."),
            ("danh sách cacY", {"so": 1, "cacY": ["x", "y", "c) Vận tốc chạm đất là 20 m/s.", "z"], "dapAn": {"a": "Đúng", "b": "Sai", "c": "Đúng", "d": "Đúng"}}, "Vận tốc chạm đất là 20 m/s."),
            ("chỉ đổi Đ/S ý c (không viết lại lời)", {"so": 1, "dapAn": "c) Đ"}, cu2["C"]),
            ("đáp án dạng ĐSĐS", {"so": 1, "C": "Vận tốc chạm đất là 20 m/s.", "dapAn": "ĐSĐĐ"}, "Vận tốc chạm đất là 20 m/s.")):
        TD.goi_json_de = lambda *a, tra=tra, **k: ({"cau": [copy.deepcopy(tra)]}, "m")
        d2, ds2 = S.soan_sua(goi, copy.deepcopy(DE), {2: [(1, "c", "dapAn", "ý c phải là Đúng")]}, "", [], PhGia())
        c = d2["phan2"][0]
        kiem(ds2 == [(2, 1)] and c["C"] == cho and c["dapAn"] == "a) Đ, b) S, c) Đ, d) Đ" and [c[k] for k in "ABD"] == [cu2[k] for k in "ABD"],
             "sửa ý c khi AI trả " + ten)
    TD.goi_json_de = lambda *a, **k: ({"cau": [{"so": 2, "cauHoi": "Câu mới", "A": "1", "B": "2", "dapAn": "A"}]}, "m")
    ph3 = PhGia()
    d2, ds2 = S.soan_sua(goi, copy.deepcopy(DE), {1: [(2, "", "doiCau", "")]}, "", [], ph3)
    kiem(ds2 == [] and any("AI trả thiếu C, D (AI trả các trường: cauHoi, A, B, dapAn)" in x for x in ph3.canh_bao), "câu thiếu phương án: không nhận, báo rõ thiếu gì")
    TD.goi_json_de = ai_gia

    print("== Vá LaTeX bị JSON nuốt dấu \\")
    TD.goi_json_de = lambda *a, **k: ({"cau": [{"so": 1, "cauHoi": "Xe khối lượng $m = 2000\text{ kg}$, $F = \frac{1}{2}mv^2$", "A": "a", "B": "b", "C": "c", "D": "d",
                                                  "dapAn": "a) Đ, b) S, c) Đ, d) S"}]}, "m")
    d2, ds2 = S.soan_sua(goi, copy.deepcopy(DE), {2: [(1, "", "doiCau", "")]}, "", [], PhGia())
    kiem("\\text{ kg}" in d2["phan2"][0]["cauHoi"] and "\\frac{1}{2}" in d2["phan2"][0]["cauHoi"] and "\t" not in d2["phan2"][0]["cauHoi"], "câu AI trả: \\text, \\frac không bị thành tab/form feed")
    hong = copy.deepcopy(DE); hong["phan3"][0]["cauHoi"] = "Tính v khi $a = 0,4\text{ m/s}^2$"
    kiem("\\text{ m/s}" in S.va_latex(hong)["phan3"][0]["cauHoi"], "vá được câu đã hỏng từ trước (không cần AI)")
    goi_ai = []
    TD.goi_json_de = lambda *a, **k: goi_ai.append(1) or ({"cau": []}, "m")
    d2, ds2 = S.soan_sua(goi, copy.deepcopy(DE), {3: [(1, "", "hienThi", "")]}, "", [], PhGia())
    kiem(ds2 == [(3, 1)] and not goi_ai and d2["phan3"][0] == DE["phan3"][0], "kiểu \"lỗi hiển thị\": không gọi AI, không đổi nội dung")
    TD.goi_json_de = ai_gia

    print("== Kiểm định chỉ câu đã sửa")
    goi_cc = []
    class CCL:
        @staticmethod
        def kiem_dinh(gg, de_md, da_md, cm, m):
            goi_cc.append(de_md)
            return "", {"lech": 1}, ("- Câu I.1: LỆCH đáp án (giải ra C)" if len(goi_cc) == 1 else "- Câu I.1: khớp")
    lai = []
    TD.CCL, TD.KD = CCL, types.SimpleNamespace(goi_gemini=None)
    TD.soan_lai_cau_lech = lambda g, d, sua, cm, p: (lai.append(sua), d)[1]
    S.kiem_dinh_cau_sua(goi, de, da_sua, "m", [], PhGia())
    kiem("Câu I.1: Chuyển động thẳng đều" in goi_cc[0] and "Đơn vị của lực" not in goi_cc[0] and "Câu II.1" in goi_cc[0], "chỉ gửi câu đã sửa đi kiểm định")
    kiem(lai and lai[0][0][:2] == (1, 2), "lệch ở câu con I.1 → soạn lại ĐÚNG câu gốc Phần I câu 2")

    print("== Hình cũ trong file Word")
    co_pandoc = shutil.which("pandoc") is not None
    if not co_pandoc:
        print("  (bỏ qua: máy không có pandoc)")
    else:
        thu = tempfile.mkdtemp()
        do = os.path.join(thu, "do.png")
        open(do, "wb").write(png(220, 30, 30))
        kq = TD.XD.xuat_de(TD.chuan(copy.deepcopy(DE), dict(T0, _khoi="10")), CH, thu, hinh_san={"P1_C3": do}, ten_goc="De")
        gv_cu = open(kq["gv"], "rb").read()
        h = S.lay_hinh_cu(gv_cu, DE, thu)
        kiem(list(h) == ["P1_C3"] and open(h["P1_C3"], "rb").read() == open(do, "rb").read(), "lấy đúng ảnh của Phần I câu 3 từ file Word")
        kiem(S.lay_hinh_cu(gv_cu, DE, thu, bo_qua={(1, 3)}) == {}, "câu đang sửa: không lấy ảnh cũ")

        print("== Toàn luồng main() (Drive, Sheet, Gemini giả; xuất Word thật)")
        TEP = {"HS": b"", "GV": gv_cu, "GOI": json.dumps(goi_mau([{"phan": 1, "so": 2, "kieu": "doiCau"}, {"phan": 2, "so": 1, "y": "c", "kieu": "dapAn"}])).encode(), "KQ": b"{}"}
        g = types.ModuleType("google"); ga = types.ModuleType("google.auth"); ga.default = lambda scopes=None: (None, None); g.auth = ga
        gs = types.ModuleType("gspread"); gs.authorize = lambda c: types.SimpleNamespace(open_by_key=lambda k: None)
        gd = types.ModuleType("googleapiclient.discovery"); gd.build = lambda *a, **k: None
        sys.modules.update({"google": g, "google.auth": ga, "gspread": gs, "googleapiclient": types.ModuleType("googleapiclient"), "googleapiclient.discovery": gd})
        import tron_de_word as TWW
        TWW.tai_bytes = lambda d, i: TEP[i]
        S.GT.doc_json_drive = lambda d, i: json.loads(TEP[i].decode() or "{}")
        S.GT.ghi_json_drive = lambda d, i, o: TEP.__setitem__(i, json.dumps(o, ensure_ascii=False).encode())
        S.GT.ghi_docx_vao_tep = lambda d, i, duong, ten_moi=None: TEP.__setitem__(i, open(duong, "rb").read())
        S.X.doc_cau_hinh = lambda kho: ["gemini-thu"]
        CCL_OK = types.SimpleNamespace(kiem_dinh=lambda *a: ("", {"khop": 2}, "- Câu I.1: khớp"))
        TD.CCL = CCL_OK
        TD.ve_hinh_cho_de = lambda de, cm, ph, tm: (_ for _ in ()).throw(AssertionError("không được vẽ lại")) if any(
            (c.get("hinhAnh") or {}).get("loai") == "hinhve" for p in (1, 2, 3, 4) for c in de.get("phan%d" % p) or []) else {}
        os.environ["GOI_ID"], os.environ["KQ_ID"] = "GOI", "KQ"
        S.main()
        kq = json.loads(TEP["KQ"].decode())
        kiem(kq.get("trangThai") == "XONG" and kq["tomTat"]["daSua"] == ["Câu 2 (Phần I)", "Câu 1 (Phần II)"], "ket_qua XONG, liệt kê câu đã sửa")
        kiem(kq["deThi"]["phan1"][1]["cauHoi"].startswith("Chuyển động thẳng đều"), "ket_qua có deThi mới (để chép về đề gốc)")
        from docx import Document
        gv = Document(io.BytesIO(TEP["GV"]))
        chu = "\n".join(p.text for p in gv.paragraphs)
        kiem("Chuyển động thẳng đều" in chu and "Vật chuyển động thẳng đều có vận tốc" not in chu, "file GV đã ghi đè bằng đề mới")
        anh = [r.blob for r in gv.part.related_parts.values() if "image" in r.content_type]
        kiem(open(do, "rb").read() in anh, "hình Phần I câu 3 (không sửa) giữ NGUYÊN ảnh cũ, không vẽ lại")
        kiem(len(TEP["HS"]) > 3000, "file HS đã ghi")

        print("== [22/12/2026] Bộ quy tắc: báo cáo cuối bản GV, khoá bản HS, thầy duyệt mở khoá")
        bc = kq.get("baoCaoQuyTac") or {}
        hs = "\n".join(p.text for p in Document(io.BytesIO(TEP["HS"])).paragraphs)
        gv = Document(io.BytesIO(TEP["GV"]))
        chu_gv = "\n".join(p.text for p in gv.paragraphs)
        kiem(bc.get("ketLuan") == "CHƯA ĐẠT" and bc.get("khoaHS") is True, "Phần II sau sửa chưa đủ 2 ĐL–2 ĐT/2 Đ–2 S → CHƯA ĐẠT, khoá bản HS")
        kiem("ĐANG KHOÁ" in hs and "Chuyển động thẳng đều" not in hs, "bản HS bị thay bằng thông báo khoá, không chứa nội dung đề")
        kiem("BÁO CÁO KIỂM ĐỊNH" in chu_gv and "KẾT LUẬN: CHƯA ĐẠT" in chu_gv and "Chuyển động thẳng đều" in chu_gv, "bản GV giữ đề + báo cáo kiểm định ở cuối")
        kiem(any("Bảng kiểm soát" in p.text for p in gv.paragraphs) and len(gv.tables) >= 2, "bản GV có bảng kiểm soát câu Đúng/Sai")
        kiem(kq["tomTat"].get("ketLuan") == "CHƯA ĐẠT" and kq["tomTat"].get("khoaHS") is True, "tomTat có kết luận + trạng thái khoá")
        goi_mk = goi_mau([])
        goi_mk["phieu"]["de"] = kq["deThi"]
        goi_mk["phieu"]["moKhoa"] = True
        TEP.update({"GOI": json.dumps(goi_mk).encode(), "KQ": b"{}"})
        n_ai = len(GOI_AI)
        try:
            S.main()
        except SystemExit:
            print("  (main thoát):", TEP["KQ"].decode()[:400])
        kq2 = json.loads(TEP["KQ"].decode())
        hs2 = "\n".join(p.text for p in Document(io.BytesIO(TEP["HS"])).paragraphs)
        chu_gv2 = "\n".join(p.text for p in Document(io.BytesIO(TEP["GV"])).paragraphs)
        kiem(kq2.get("trangThai") == "XONG" and len(GOI_AI) == n_ai, "thầy duyệt mở khoá: XONG, không gọi AI")
        kiem("Chuyển động thẳng đều" in hs2 and "ĐANG KHOÁ" not in hs2 and "BÁO CÁO KIỂM ĐỊNH" not in hs2, "mở khoá: bản HS là đề thật, không lộ báo cáo")
        kiem(kq2["baoCaoQuyTac"]["khoaHS"] is False and "đã duyệt và mở khoá" in chu_gv2, "mở khoá: báo cáo ghi rõ thầy đã duyệt")
        shutil.rmtree(thu, ignore_errors=True)

    print("\n" + ("TẤT CẢ ĐẠT" if not LOI else "LỖI %d: %s" % (len(LOI), LOI)))
    sys.exit(1 if LOI else 0)


if __name__ == "__main__":
    main()
