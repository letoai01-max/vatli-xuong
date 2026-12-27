"""dung_anh.py – (kiem_thu_web) KẾT XUẤT LẠI ẢNH DỰ PHÒNG từ chính lớp 3D của trang: ui-assets/icons-3d/*.webp và ui-assets/fallbacks/*.webp.   [27/12/2026]
Chạy sau khi đổi mô hình hoặc vật liệu 3D: cd kiem_thu_web && NPM=/đường/dẫn/node_modules python dung_anh.py   (yêu cầu như xem.py, thêm pillow)
Tuỳ chọn KHUNG_PHIM=<thư mục>: xuất thêm 145 khung mỗi biểu tượng để dựng phim giới thiệu."""
import base64, io, json, math, os
import xem
from PIL import Image
from playwright.sync_api import sync_playwright

UI = os.path.join(xem.REPO, "ui-assets")
MA = ["nguyen-tu", "kho-chung", "khao-thi", "giao-an", "hsg", "thu-thap", "stem", "bao-ve", "meta", "nghien-cuu", "video"]
PHIM = os.environ.get("KHUNG_PHIM", "")


def tuyen(r):
    if "api.github.com" in r.request.url:                      # ảnh dự phòng ở trạng thái nghỉ, không có lượt chạy nào
        return r.fulfill(status=200, content_type="application/json", body=json.dumps({"total_count": 0, "workflow_runs": []}))
    return xem.route(r)


def anh(pg, ma, co, u):
    return Image.open(io.BytesIO(base64.b64decode(pg.evaluate("([m,c,u]) => VLXBT._anh(m,c,u)", [ma, co, u]).split(",")[1])))


with sync_playwright() as p:
    b = p.chromium.launch(args=["--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--ignore-gpu-blocklist"])
    pg = b.new_page(viewport={"width": 1500, "height": 1000})
    pg.route("**/*", tuyen)
    pg.goto("http://127.0.0.1:%d/index.html" % xem.PORT)
    pg.wait_for_function("document.documentElement.classList.contains('vlx-3d')", timeout=60000)
    for ma in MA:
        ten = "logo" if ma == "nguyen-tu" else ma
        co = 640 if ten == "logo" else 480
        anh(pg, ma, co * 2, 0.0).resize((co, co), Image.LANCZOS).save(os.path.join(UI, "icons-3d", ten + ".webp"), quality=88, method=6)
        if PHIM:
            os.makedirs(os.path.join(PHIM, ten), exist_ok=True)
            for i in range(145):
                anh(pg, ma, 640, -1 + 2 * i / 144).save(os.path.join(PHIM, ten, "%03d.webp" % i), quality=90, method=2)
        print("✔", ten, flush=True)
    pg.close()
    pg = b.new_page(viewport={"width": 1500, "height": 1000}, device_scale_factor=1.6)
    pg.route("**/*", tuyen)
    pg.goto("http://127.0.0.1:%d/index.html#/quy-trinh" % xem.PORT)
    pg.wait_for_function("window.VLX3D && VLX3D._R()", timeout=60000)
    pg.add_style_tag(content=".vlx-qt-canh .nhan-tram,.vlx-qt-canh .goc,.vlx-giam-sat{display:none!important}.vlx-qt-canh{border:0!important;border-radius:0!important}")
    for c in json.load(open(os.path.join(UI, "workflows-3d", "danh_muc.json"), encoding="utf-8"))["canh"]:
        pg.evaluate("c => VLX3D._moCanh(c)", c["ma"])
        pg.wait_for_timeout(3500)
        d = pg.locator(".vlx-qt-canh")
        d.scroll_into_view_if_needed()
        Image.open(io.BytesIO(d.screenshot(timeout=90000))).convert("RGB").save(os.path.join(UI, "fallbacks", c["ma"] + ".webp"), quality=84, method=6)
        print("✔ quy trình", c["ma"], flush=True)
    b.close()
