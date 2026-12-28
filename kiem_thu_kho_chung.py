"""kiem_thu_kho_chung.py – kiểm thử tự động trang "Kho chung Vật lí" (Apps Script) trong Chromium, không cần mạng. [28/12/2026]

Trang Kho chung chạy trên Apps Script nhưng đọc nhiều tệp công khai của xưởng (GitHub Pages): kc3d.js + kho-chung-3d.glb,
kho-3d.js + ảnh xoay, chi_muc_ngu_nghia/tuong_tu.json, cf_su_dung.json. Bộ này nạp bản sao GiaoDien.html (cùng thư mục) với
google.script.run giả lập (mock_google.js) và chuyển mọi yêu cầu tới github.io/vatli-xuong/ về chính repo này, nên khi xưởng đổi
một tệp mà trang Kho chung đang dùng, kiểm thử báo ngay.

GiaoDien.html ở đây là BẢN SAO: mỗi lần sửa GiaoDien.html của dự án Kho chung thì chép bản mới vào thư mục này.
Chạy: pip install playwright && python -m playwright install chromium && npm i three@0.128.0
      NPM=<thư mục node_modules> python kiem_thu_web/kho_chung/kiem_thu_kho_chung.py
In "TẤT CẢ ĐẠT" và thoát 0 khi mọi ca đạt; thoát 1 nếu có ca hỏng.
"""
import json
import os
import re
import sys

from playwright.sync_api import sync_playwright

DAY = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(DAY))
NPM = os.environ.get("NPM", os.path.join(os.getcwd(), "node_modules"))
TRANG = "file://" + os.path.join(DAY, "_trang.html")
loi = []


def kiem(ten, dk, them=""):
    print(("  ✅ " if dk else "  ❌ ") + ten + ((" – " + str(them)) if (them and not dk) else ""), flush=True)
    if not dk:
        loi.append(ten)


def dung_trang(ma_thu):
    html = open(os.path.join(DAY, "GiaoDien.html"), encoding="utf-8").read()
    mock = open(os.path.join(DAY, "mock_google.js"), encoding="utf-8").read()
    dau = "<script>window.__MA_GAN_NGHIA=%s;</script><script>%s</script>" % (json.dumps(ma_thu), mock)
    open(os.path.join(DAY, "_trang.html"), "w", encoding="utf-8").write(html.replace("<head>", "<head>" + dau, 1))


def lam_route(chan_xuong=False):
    def route(r):
        u = r.request.url
        if u.startswith("file:"):
            return r.continue_()
        if "cdnjs.cloudflare.com/ajax/libs/three.js" in u:
            return r.fulfill(path=os.path.join(NPM, "three/build/three.min.js"), content_type="application/javascript")
        m = re.search(r"three@0\.128\.0/(.+?)(\?|$)", u)
        if m:
            return r.fulfill(path=os.path.join(NPM, "three", m.group(1)), content_type="application/javascript")
        m = re.search(r"github\.io/vatli-xuong/(.+?)(\?|$)", u)
        if m and not chan_xuong:
            p = os.path.join(REPO, m.group(1))
            if os.path.isfile(p):
                return r.fulfill(path=p, headers={"Access-Control-Allow-Origin": "*"})
            return r.fulfill(status=404, body="khong co")
        return r.abort()
    return route


def mo(b, w=1440, h=900, chan_xuong=False):
    pg = b.new_page(viewport={"width": w, "height": h})
    ds_loi = []
    pg.on("pageerror", lambda e: ds_loi.append(str(e)))
    pg.route("**/*", lam_route(chan_xuong))
    pg.goto(TRANG)
    pg.wait_for_timeout(2500)
    return pg, ds_loi


def goi(pg, ten):
    return pg.evaluate("(window.__GOI||[]).filter(x=>x[0]===%s)" % json.dumps(ten))


def main():
    tt = json.load(open(os.path.join(REPO, "chi_muc_ngu_nghia", "tuong_tu.json"), encoding="utf-8"))
    kiem("hợp đồng tuong_tu.json: có cap_nhat, nguong, tien_do, cau{mã:[{ma,giong,tt,trich}]}",
         all(k in tt for k in ("cap_nhat", "nguong", "tien_do", "cau")) and all({"ma", "giong"} <= set(x) for v in list(tt["cau"].values())[:50] for x in v))
    cf = json.load(open(os.path.join(REPO, "cf_su_dung.json"), encoding="utf-8"))
    kiem("hợp đồng cf_su_dung.json: da_dung, tran_xuong, goi_mien_phi, hom_nay, cap_nhat", all(k in cf for k in ("da_dung", "tran_xuong", "goi_mien_phi", "hom_nay", "cap_nhat")))
    ma_thu = next(iter(tt["cau"]), "KC-1")
    dung_trang(ma_thu)

    with sync_playwright() as p:
        b = p.chromium.launch(args=["--use-gl=swiftshader", "--enable-unsafe-swiftshader", "--ignore-gpu-blocklist"])
        pg, ds_loi = mo(b)
        pg.on("dialog", lambda d: d.dismiss())                    # mặc định: bấm Huỷ ở mọi hộp xác nhận
        kiem("trang mở không lỗi JavaScript", not ds_loi, ds_loi[:3])
        kiem("thanh điều hướng trái có 4 nhóm", pg.evaluate("[...document.querySelectorAll('.kcn-nhom-ten')].map(x=>x.textContent).join('|')") == "Điều hành|Kho tri thức|Kiểm định|Vận hành")
        kiem("11 mục điều hướng (đã bỏ mục trùng 'Không gian 3D')", pg.locator(".kcn-muc").count() == 11)
        pg.wait_for_function("window.__KHO3D===1", timeout=15000)
        kiem("biểu tượng 3D của xưởng (kho-3d.js) đã gắn vào trang", pg.locator("svg[data-k3d]").count() > 5)

        # Kho câu hỏi
        pg.click('.kcn-muc[data-kcn-tab="kho"]')
        kiem("bấm 'Kho câu hỏi' mở đúng tab", pg.evaluate("!document.querySelector('#p-kho').classList.contains('an')"))
        pg.fill("#tkTu", "con lắc"); pg.click("#nutTim"); pg.wait_for_timeout(900)
        pg.click("#kcnXem"); pg.wait_for_timeout(300)
        kiem("dạng bảng: 3 dòng", pg.locator(".kcn-bang tbody tr").count() == 3)
        so_cot = pg.locator(".kcn-bang th").count()
        pg.click(".kcn-cot summary"); pg.uncheck('.kcn-cot input[value="muc"]'); pg.wait_for_timeout(200)
        kiem("bỏ chọn cột 'Mức độ' → bảng bớt 1 cột", pg.locator(".kcn-bang th").count() == so_cot - 1)
        pg.click(".kcn-cot summary")
        pg.wait_for_function("document.querySelectorAll('.kcn-gn-chip').length>0 || [...document.querySelectorAll('.kcn-bang td')].some(t=>/câu ·/.test(t.textContent))", timeout=8000)
        kiem("cột 'Gần nghĩa (xưởng)' đọc từ chỉ mục thật", pg.evaluate("[...document.querySelectorAll('.kcn-bang td')].some(t=>/câu · \\d+%/.test(t.textContent))"))
        pg.click('.kcn-bang tr[data-i="0"]'); pg.wait_for_timeout(300)
        kiem("panel chi tiết mở và có danh sách câu gần nghĩa", pg.is_visible("#kcnPanel") and pg.locator("#kcnPanel .kcn-gn li").count() == len(tt["cau"][ma_thu]))
        pg.keyboard.press("Escape")
        kiem("Esc đóng panel", not pg.is_visible("#kcnPanel"))
        pg.click("#kcnSapY"); pg.wait_for_timeout(700)
        kiem("'Sắp theo ý' gọi wdkSapTheoY với từ khoá và 3 câu", (lambda g: len(g) == 1 and g[0][1][0] == "con lắc" and len(g[0][1][1]) == 3)(goi(pg, "wdkSapTheoY")))

        # Kiểm trùng + gộp câu trùng nghĩa
        pg.click('.kcn-muc[data-kcn-tab="trung"]'); pg.wait_for_timeout(1200)
        kiem("kiểm trùng: hai câu đặt cạnh nhau, có tô phần giống", pg.locator("#kqTrung .kcn-canh").count() >= 1 and pg.locator("#kqTrung mark.kcn-giong").count() > 3)
        kiem("khung chỉ mục ngữ nghĩa hiện số câu đã nhúng", ("%s" % format(tt["tien_do"].get("tong", 0), ",d")).replace(",", ".") in pg.inner_text("#kcnChiMuc"))
        pg.click("#kcnTn summary"); pg.wait_for_timeout(800)
        kiem("hàng chờ trùng nghĩa: 3 cặp", pg.locator(".kcn-tn-cap").count() == 3)
        pg.locator('.kcn-tn-cap[data-i="0"] [data-tn="giu"]').click(); pg.wait_for_timeout(300)
        kiem("bấm Huỷ ở hộp xác nhận → KHÔNG ghi gì", not goi(pg, "wdkTrungNghiaXuLy"))
        pg.evaluate("window.confirm=()=>true")
        pg.locator('.kcn-tn-cap[data-i="1"] [data-tn="loai"]').first.click(); pg.wait_for_timeout(500)
        g = goi(pg, "wdkTrungNghiaXuLy")
        kiem("đồng ý → gọi wdkTrungNghiaXuLy('loai', giữ C-A2, loại C-B2, 90)", len(g) == 1 and g[0][1] == ["loai", "C-A2", "C-B2", 90], g)
        kiem("cặp đã xử lí được đánh dấu xong", pg.locator(".kcn-tn-cap.kcn-tn-xong").count() == 1)
        pg.evaluate("window.confirm=()=>false")

        # Độ phủ → bù câu thiếu
        pg.click('.kcn-muc[data-kcn-tab="dophu"]'); pg.wait_for_timeout(800)
        kiem("độ phủ: khung bù câu thiếu có danh sách bài", pg.locator("#kcnBu .kcn-bu-ds input").count() > 0)
        kiem("độ phủ: nhãn số câu theo mức độ là số thật của bảng", pg.locator("#kcnBu .kcn-bu-nhan span").count() == 5)
        pg.click("#kcnBuGui"); pg.wait_for_timeout(300)
        kiem("bù câu: bấm Huỷ → KHÔNG gửi xưởng", not goi(pg, "wdkBuCauThieu"))
        pg.evaluate("window.confirm=()=>true")
        pg.click("#kcnBuGui"); pg.wait_for_timeout(500)
        g = goi(pg, "wdkBuCauThieu")
        kiem("bù câu: đồng ý → gửi chế độ THỬ, ≤ 8 bài, 3 biến thể", len(g) == 1 and g[0][1][0]["cheDo"] == "thu" and 0 < len(g[0][1][0]["bai"]) <= 8 and g[0][1][0]["soBienThe"] == 3, g)
        pg.evaluate("window.confirm=()=>false")

        # Hạn mức: nhật kí + Cloudflare
        pg.click('.kcn-muc[data-kcn-dich="#nhatKy"]'); pg.wait_for_timeout(1200)
        tat_ca = pg.locator("#nhatKy li").count()
        pg.click('[data-nk-loai="loi"]')
        kiem("nhật kí: lọc 'Lỗi' bớt dòng", 0 < pg.locator("#nhatKy li").count() < tat_ca)
        pg.click("#kcnCfNut"); pg.wait_for_timeout(600)
        kiem("thẻ Cloudflare báo trạng thái", "Sẵn sàng" in pg.inner_text("#kcnCfKq"))
        pg.wait_for_function("document.querySelector('#kcnCfXuong .kcn-cf-xuong-dau')", timeout=8000)
        kiem("thẻ Cloudflare đọc sổ neuron của xưởng", "neuron" in pg.inner_text("#kcnCfXuong"))
        html = pg.content()
        kiem("trang không chứa chuỗi giống khoá bí mật", not re.search(r"Bearer\s+[A-Za-z0-9]|ghp_[A-Za-z0-9]{10}|github_pat_|sk-[A-Za-z0-9]{20}", html))

        # Điều hành: hình kính 3D thay quả cầu
        pg.click('.kcn-muc[data-kcn-tab="dieuhanh"]'); pg.wait_for_timeout(6000)
        kiem("Điều hành: tải được thư viện hình kính KC3D của xưởng", pg.evaluate("CCX.kcHua ? CCX.kcHua.then(v=>v) : false") is True)
        kiem("không lỗi JavaScript sau khi đi qua mọi phân hệ", not ds_loi, ds_loi[:3])
        pg.close()

        # Mất kết nối tới xưởng: trang vẫn chạy, giữ biểu tượng phẳng
        pg, ds_loi = mo(b, chan_xuong=True)
        pg.wait_for_timeout(2000)
        kiem("không tới được xưởng: trang vẫn chạy không lỗi", not ds_loi, ds_loi[:3])
        kiem("không tới được xưởng: ống quy trình giữ biểu tượng phẳng", pg.locator("html.kc3d-ong").count() == 0 and pg.locator("#ong .chang-diem svg").count() >= 6)
        pg.close()

        # Điện thoại
        pg, ds_loi = mo(b, 390, 844)
        kiem("điện thoại: không hiện thanh trái, không tràn ngang", not pg.is_visible(".kcn-ben") and pg.evaluate("document.documentElement.scrollWidth") <= 391)
        kiem("điện thoại: không lỗi JavaScript", not ds_loi, ds_loi[:3])
        b.close()
    try:
        os.remove(os.path.join(DAY, "_trang.html"))
    except OSError:
        pass


if __name__ == "__main__":
    print("Kiểm thử trang Kho chung Vật lí (bản sao GiaoDien.html + tệp công khai của xưởng)")
    try:
        main()
    except Exception as e:                       # lỗi khung (Playwright, thiếu tệp…) cũng là kiểm thử hỏng
        kiem("chạy trọn bộ kiểm thử", False, repr(e)[:300])
    print("TẤT CẢ ĐẠT" if not loi else "CÓ %d CA HỎNG: %s" % (len(loi), "; ".join(loi)))
    sys.exit(1 if loi else 0)
