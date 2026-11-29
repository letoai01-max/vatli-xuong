"""
kiem_thu_bo_nao.py – kiểm thử bo_nao.py, không cần khoá thật. Chạy: python kiem_thu_bo_nao.py
"""
import bo_nao as B


def main():
    dong, cb = B.sinh_nang_luc()
    ma = {d["maViec"]: d for d in dong}
    wf = B.doc_workflow()
    if len(wf) < 28:
        print("CHƯA KIỂM ĐƯỢC: thư mục này chỉ có %d workflow. Chạy kiem_thu_bo_nao.py trong repo xưởng đủ workflow (28 + bo_nao)." % len(wf))
        raise SystemExit(2)
    # mỗi workflow đúng một dòng xưởng
    assert sum(1 for d in dong if d["noiChay"] == "xuong_python") == len(wf)
    # các bước BoNao.gs gọi phải có trong sổ
    for b in ("kho_chung_ngu_canh", "tao_de", "ve_hinh", "kiem_dinh_lop1", "kiem_dinh_lop2", "chuan_hoa_cong_thuc", "xuat_word", "de_cuong", "bo_nao_nghiem_thu"):
        assert b in ma, "thiếu bước " + b
    assert ma["tao_de"]["phutToiDa"] == 45 and ma["tao_de"]["mucQuanTrong"] == 5
    assert ma["cuu_loai"]["khaiBao"] in ("code", "json")
    # quét lệch phải thấy các việc chưa khai báo trong JSON
    if ma["phan_tich_de"]["khaiBao"] == "mac_dinh":
        assert any(c.startswith("phan_tich_de") for c in cb)
    # mặc định cho việc chưa khai báo phải KHỚP quota_phut.py (một nguồn sự thật)
    md = B.doc_gan_trong_code("CAU_HINH_MAC_DINH_LA")
    assert md and all(B.MAC_DINH_LA[k] == md[k] for k in ("muc", "loai", "phut")), "MAC_DINH_LA lệch quota_phut.py"
    # lịch cron đổi giờ VN đúng
    assert B.cron_gio_vn("47 16 * * *") == "23:47" and B.cron_gio_vn("30 18 * * *") == "01:30"
    # mọi dòng đủ cột
    for d in dong:
        assert all(k in d for k in B.TIEU_DE), d["maViec"]
    print("kiem_thu_bo_nao: TẤT CẢ ĐẠT (%d dòng, %d cảnh báo)" % (len(dong), len(cb)))


if __name__ == "__main__":
    main()
