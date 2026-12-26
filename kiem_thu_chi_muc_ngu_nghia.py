"""kiem_thu_chi_muc_ngu_nghia.py – kiểm thử chi_muc_ngu_nghia.py KHÔNG cần mạng / khoá.               [27/12/2026]
Chạy: python kiem_thu_chi_muc_ngu_nghia.py → "TẤT CẢ ĐẠT", thoát mã khác 0 nếu có ca hỏng."""
import json
import os
import sys
import tempfile
import time

import numpy as np

LOI = []


def kiem(ten, dk):
    print(("  ✔ " if dk else "  ✘ ") + ten)
    if not dk:
        LOI.append(ten)


def main():
    tmp = tempfile.mkdtemp()
    os.environ["THU_MUC_CHI_MUC"] = os.path.join(tmp, "kho")
    import chi_muc_ngu_nghia as N
    import cf_ai as CF

    print("1. Chuỗi đem nhúng và mã băm")
    s = N.van_ban_cau("Vật có khối lượng $m=2\\text{ kg}$, $\\frac{1}{2}mv^2$", "A. $10\\,\\text{J}$", "Nhiều lựa chọn")
    kiem("bỏ vỏ LaTeX, giữ chữ có dấu và số", "kg" in s and "khối lượng" in s and "(1)/(2)" in s and "$" not in s and "\\" not in s.replace("\\,", ""))
    kiem("ghi dạng ở đầu", s.startswith("[Nhiều lựa chọn]"))
    kiem("băm ổn định, đổi nội dung thì đổi băm", N.bam("a") == N.bam("a") and N.bam("a") != N.bam("b"))

    print("2. Phép chiếu cố định, nén int8 giữ cos")
    P1, P2 = N.phep_chieu(), N.phep_chieu()
    kiem("phép chiếu giống hệt nhau giữa hai lần tạo", np.array_equal(P1, P2))
    kiem("các cột trực giao chuẩn", np.allclose(P1.T @ P1, np.eye(N.SO_CHIEU), atol=1e-4))
    rng = np.random.RandomState(1)
    goc = rng.standard_normal((40, 1024)).astype(np.float32)
    gan = goc + 0.25 * rng.standard_normal((40, 1024)).astype(np.float32)        # cặp rất giống (cos ~0,97)
    cos_that = np.sum(goc * gan, 1) / np.linalg.norm(goc, axis=1) / np.linalg.norm(gan, axis=1)
    a, b = N.nen(goc, P1).astype(np.float32) / 127, N.nen(gan, P1).astype(np.float32) / 127
    cos_nen = np.sum(a * b, 1) / np.linalg.norm(a, axis=1) / np.linalg.norm(b, axis=1)
    kiem("sai lệch cos sau khi chiếu + nén < 0,03 với cặp rất giống (lớn nhất %.3f)" % np.max(np.abs(cos_that - cos_nen)),
         np.max(np.abs(cos_that - cos_nen)) < 0.03)

    print("3. Láng giềng gần nhất (so với cách tính trực tiếp)")
    v = N.nen(rng.standard_normal((700, 1024)).astype(np.float32), P1)
    ci, cs = N.lang_gieng(v, k=3, khoi=128)
    f = v.astype(np.float32) / 127
    f /= np.linalg.norm(f, axis=1, keepdims=True)
    s_all = f @ f.T
    np.fill_diagonal(s_all, -2)
    dung = np.argsort(-s_all, axis=1)[:, :3]
    kiem("chỉ số khớp cách tính trực tiếp", np.array_equal(ci, dung))
    kiem("không bao giờ tự so với chính nó", not np.any(ci == np.arange(700)[:, None]))
    kiem("điểm giảm dần", np.all(cs[:, 0] >= cs[:, 1]) and np.all(cs[:, 1] >= cs[:, 2]))
    kiem("1 câu → không láng giềng, không lỗi", N.lang_gieng(v[:1])[0].shape == (1, 0))

    print("4. Đọc bảng, thứ tự nhúng")
    d = [["Mã câu", "Lớp", "Dạng", "Nội dung", "Phương án", "Trạng thái duyệt"],
         ["C1", "10", "TN", "Một vật chuyển động thẳng đều với vận tốc 5 m/s", "A. 1", "Đã duyệt"],
         ["C2", "10", "TN", "Một vật rơi tự do từ độ cao 20 m xuống đất", "A. 2", ""],
         ["C3", "11", "TN", "Ngắn", "", ""],
         ["C4", "11", "TN", "Điện trường đều có cường độ 1000 V/m giữa hai bản", "", "Loại"],
         ["C1", "10", "TN", "Mã trùng phải bỏ qua vì đã có ở trên rồi", "", ""],
         ["C5", "12", "TLN", "Hạt nhân phóng xạ có chu kì bán rã 8 ngày đêm", "", "Cần người xem"]]
    cau = N.doc_bang(d)
    kiem("bỏ câu quá ngắn, câu Loại, mã trùng", [c["ma"] for c in cau] == ["C1", "C2", "C5"])
    kiem("nhận câu chờ duyệt (trống, Cần người xem)", [c["cho"] for c in cau] == [False, True, True])
    can = N.thu_tu_can_nhung(cau, {"C1": cau[0]["bam"]})
    kiem("câu đã có véc-tơ đúng băm thì không nhúng lại", [c["ma"] for c in can] == ["C5", "C2"])
    can2 = N.thu_tu_can_nhung(cau, {"C1": "bam-cu"})
    kiem("câu đã sửa nội dung (băm khác) → nhúng lại, câu chờ duyệt trước", [c["ma"] for c in can2] == ["C5", "C2", "C1"])

    print("5. Nhúng dần, dừng khi hết trần, lưu và nạp lại kho")
    kho, chieu = N.nap_kho()
    kiem("lần đầu: kho rỗng, tạo tệp phép chiếu", kho == {} and os.path.isfile(os.path.join(os.environ["THU_MUC_CHI_MUC"], N.TEP_CHIEU)))
    goi = {"n": 0}

    def gia_nhung(ds, model=None):
        goi["n"] += 1
        if goi["n"] > 2:
            raise CF.HetNganSach("Chạm trần neuron nhung")
        r = np.random.RandomState(len(ds) + goi["n"])
        return r.standard_normal((len(ds), 1024)).tolist()
    goc_nhung, CF.nhung = CF.nhung, gia_nhung
    N.SONG_SONG = 1
    nhieu = [{"ma": "M%03d" % i, "chu": "câu %d" % i, "bam": "b%d" % i} for i in range(200)]
    try:
        da, ly_do = N.nhung_dan(nhieu, kho, chieu)
    finally:
        CF.nhung = goc_nhung
    kiem("nhúng 2 lô rồi dừng vì hết trần (%d câu)" % da, da == 2 * CF.LO_NHUNG and "trần" in ly_do)
    kiem("véc-tơ lưu dạng int8 256 chiều", kho["M000"][1].dtype == np.int8 and kho["M000"][1].shape == (256,))
    N.luu_kho(kho)
    kho2, _ = N.nap_kho()
    kiem("nạp lại kho giữ nguyên mã, băm, véc-tơ", set(kho2) == set(kho) and kho2["M001"][0] == "b1"
         and np.array_equal(kho2["M001"][1], kho["M001"][1]))
    os.environ["CF_MODEL_NHUNG"] = "@cf/google/embeddinggemma-2"
    kho3, _ = N.nap_kho()
    kiem("đổi model nhúng → kho cũ bị bỏ (nhúng lại từ đầu)", kho3 == {})
    del os.environ["CF_MODEL_NHUNG"]

    print("6. Dòng tab ChiMucNguNghia và tuong_tu.json")
    ma = ["A", "B", "C"]
    ci = np.array([[1, 2], [0, 2], [0, 1]])
    cs = np.array([[0.97, 0.80], [0.97, 0.90], [0.90, 0.80]], np.float32)
    dong = N.hang_tab(ma, ci, cs, 88, "27/12/2026 22:40")
    kiem("chỉ câu có câu giống ý ≥ ngưỡng, bỏ láng giềng dưới ngưỡng",
         dong[1] == ["A", "B", 97, "", "", "", "", "27/12/2026 22:40"] and dong[2][:5] == ["B", "A", 97, "C", 90] and len(dong) == 4)
    os.chdir(tmp)
    json.dump([{"ma_cau": "A"}, {"ma_cau": "Z"}], open("questions.json", "w"))
    N.ghi_web({"B": {"tt": "Đã duyệt", "trich": "Một vật..."}}, ma, ci, cs, {"tong": 3, "da_nhung": 3, "con": 0}, "x")
    w = json.load(open(N.TEP_WEB, encoding="utf-8"))
    kiem("tuong_tu.json chỉ có câu trong questions.json, kèm trạng thái câu giống",
         list(w["cau"]) == ["A"] and w["cau"]["A"][0] == {"ma": "B", "giong": 97, "tt": "Đã duyệt", "trich": "Một vật..."} and len(w["cau"]["A"]) == 1)

    print("7. Hiệu năng so láng giềng (20.000 câu)")
    lon = N.nen(np.random.RandomState(3).standard_normal((20000, 1024)).astype(np.float32), P1)
    t = time.time()
    N.lang_gieng(lon, k=3)
    giay = time.time() - t
    kiem("20.000 câu so trong %.1f giây (< 60)" % giay, giay < 60)

    print("8. duyet_cau.py đọc tab ChiMucNguNghia: chỉ ghi chú, không đổi trạng thái")
    import datetime as dt
    import duyet_cau as D

    class Tab:
        def __init__(self, v):
            self.v = v

        def get_all_values(self):
            return self.v

    class Kho:
        def __init__(self, v):
            self.v = v

        def worksheet(self, ten):
            if ten != "ChiMucNguNghia":
                raise KeyError(ten)
            return Tab(self.v)
    luc = dt.datetime.now(dt.timezone(dt.timedelta(hours=7))).strftime("%d/%m/%Y %H:%M")
    v = [N.TIEU_DE, ["C9", "C2", "97", "C3", "89", "", "", luc], ["C8", "C2", "90", "", "", "", "", luc]]
    cm = D.doc_chi_muc_ngu_nghia(Kho(v))
    kiem("đọc đúng các cặp cùng ý", cm == {"C9": [("C2", 97.0), ("C3", 89.0)], "C8": [("C2", 90.0)]})
    cu = [N.TIEU_DE, ["C9", "C2", "97", "", "", "", "", "01/01/2026 10:00"]]
    kiem("tab cũ hơn 3 ngày → bỏ qua", D.doc_chi_muc_ngu_nghia(Kho(cu)) == {})
    x = {"ma": "C9", "dong": 50, "ghi_chu": [], "nghi_van": [], "trang_thai": "Chưa duyệt"}
    D.tang1_cung_y(x, cm, {"C2": 10, "C3": 12})
    kiem("ghi chú cùng ý với câu có từ trước, không thêm nghi vấn", len(x["ghi_chu"]) == 1 and "C2" in x["ghi_chu"][0] and x["nghi_van"] == [])
    y = {"ma": "C8", "dong": 50, "ghi_chu": [], "nghi_van": []}
    D.tang1_cung_y(y, cm, {"C2": 10})
    kiem("dưới ngưỡng 95% → không ghi", y["ghi_chu"] == [])
    z = {"ma": "C9", "dong": 5, "ghi_chu": [], "nghi_van": []}
    D.tang1_cung_y(z, cm, {"C2": 10, "C3": 12})
    kiem("câu giống nằm SAU câu đang duyệt → không ghi", z["ghi_chu"] == [])
    w = {"ma": "C9", "dong": 50, "ghi_chu": ["Gần như trùng câu C2 (giống chữ 95%)"], "nghi_van": []}
    D.tang1_cung_y(w, cm, {"C2": 10})
    kiem("chỉ mục chữ đã báo trùng → không ghi lặp", len(w["ghi_chu"]) == 1)
    D.NGU_NGHIA_CHE_DO = "tat"
    kiem("NGU_NGHIA_CHE_DO = tat → không đọc tab", D.doc_chi_muc_ngu_nghia(Kho(v)) == {})
    D.NGU_NGHIA_CHE_DO = "ghi_chu"

    if LOI:
        print("\n❌ HỎNG %d ca: %s" % (len(LOI), "; ".join(LOI)))
        sys.exit(1)
    print("\nTẤT CẢ ĐẠT")


if __name__ == "__main__":
    main()
