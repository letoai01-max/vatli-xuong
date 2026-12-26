"""test_gan_hinh.py – kiểm thử nhanh logic gắn hình (không cần Sheet). Chạy: python test_gan_hinh.py
Mỗi lần sửa quet_bu_hinh_anh.py hãy chạy lại để chắc không tái phát lỗi gắn sai / gắn dư.
[26/12/2026] Viết lại theo quet_bu_hinh_anh.py hiện tại: bản cũ thử các hàm của phiên bản trước 21/11 (so_hinh_toi_da, cờ "nhieu"…) nên luôn hỏng.
Việc gộp mảnh vụn, bỏ hình quá nhỏ và bỏ phần ĐÁP ÁN nay nằm ở trich_pdf → thử bằng PDF dựng tại chỗ."""
import io

import fitz
from PIL import Image

import quet_bu_hinh_anh as q

PAGES = [{"w": 600, "h": 800, "ncol": 1, "mid": 300}]


def neo(i, y, page=0):
    return {"id": i, "so": i + 1, "page": page, "col": 0, "bbox": (50, y, 120, y + 12), "phan": 1}


def H(b, page=0):
    return {"page": page, "col": 0, "bbox": b, "raster": True, "ids": [], "xrefs": []}


def gan(hinh, ds_neo, pages=PAGES):
    return q.gan_hinh_cho_cau(pages, [], ds_neo, hinh)


def anh(w, h, mau):
    b = io.BytesIO()
    Image.new("RGB", (w, h), mau).save(b, "PNG")
    return b.getvalue()


def pdf(chu, hinh):
    d = fitz.open()
    p = d.new_page(width=600, height=800)
    for y, t in chu:
        p.insert_text((50, y), t, fontsize=11)
    for i, (r, co) in enumerate(hinh):
        p.insert_image(fitz.Rect(*r), stream=anh(*co, (40 * i % 255, 90, 160)))
    return fitz.open(stream=d.tobytes(), filetype="pdf")


def test_hinh_thuoc_cau_dung_ngay_tren():
    r = gan([H((60, 150, 260, 260)), H((60, 430, 260, 500))], [neo(0, 100), neo(1, 400)])
    assert [len(r[i]["hinh"]) for i in (0, 1)] == [1, 1] and r[0]["muc"] == "cao"


def test_hinh_dau_trang_thuoc_cau_truoc_va_ha_muc():
    r = gan([H((60, 40, 260, 120), 1)], [neo(0, 600), neo(1, 300, 1)], PAGES * 2)
    assert len(r[0]["hinh"]) == 1 and r[0]["muc"] == "trung_binh" and not r[1]["hinh"]


def test_qua_nhieu_hinh_thi_cat_va_can_xem():
    r = gan([H((60, 120 + 20 * i, 90, 135 + 20 * i)) for i in range(q.TOI_DA_HINH_MOI_CAU + 2)], [neo(0, 100)])
    assert len(r[0]["hinh"]) == q.TOI_DA_HINH_MOI_CAU and r[0]["muc"] == "can_xem"


def test_so_hinh_de_nhac_toi():
    assert q.so_hinh_neu("Cho mạch điện") == 0 and q.so_hinh_neu("Hình 1 và Hình 2") == 2 and q.so_hinh_neu("Cho hai đồ thị") == 2


def test_mot_hang_xep_trai_sang_phai():
    r = gan([H((300, 152, 400, 200)), H((60, 158, 160, 206))], [neo(0, 100)])
    assert [h["bbox"][0] for h in r[0]["hinh"]] == [60, 300]


def test_pdf_manh_vun_gop_vao_hinh_lon():
    _, _, n, h = q.trich_pdf(pdf([(100, "Câu 1. Cho"), (400, "Câu 2. Cho")], [((60, 150, 260, 260), (400, 220)), ((70, 160, 130, 210), (120, 100))]))
    assert len(n) == 2 and len(h) == 1


def test_pdf_hinh_qua_nho_bi_bo():
    _, _, _, h = q.trich_pdf(pdf([(100, "Câu 1. Cho")], [((60, 150, 72, 160), (400, 330)), ((60, 200, 160, 280), (30, 24))]))
    assert h == []


def test_pdf_phan_dap_an_khong_gan_vao_de():
    chu = [(60, "Câu 1. Cho"), (160, "Câu 2. Cho"), (260, "Câu 3. Cho"), (400, "HƯỚNG DẪN GIẢI"), (420, "Câu 1. Ta có")]
    d = fitz.open()
    p = d.new_page(width=600, height=800)
    for y, t in chu:
        p.insert_htmlbox(fitz.Rect(50, y - 12, 400, y + 6), t)      # có dấu tiếng Việt nên không dùng phông mặc định của insert_text
    p.insert_image(fitz.Rect(60, 80, 200, 150), stream=anh(300, 150, (9, 9, 9)))
    p.insert_image(fitz.Rect(60, 440, 200, 520), stream=anh(300, 150, (99, 9, 9)))
    _, _, n, h = q.trich_pdf(fitz.open(stream=d.tobytes(), filetype="pdf"))
    assert len(n) == 3 and len(h) == 1


if __name__ == "__main__":
    ok = 0
    for ten, f in list(globals().items()):
        if ten.startswith("test_"):
            f()
            ok += 1
            print("✔", ten)
    print(f"Đạt {ok} phép thử.")
