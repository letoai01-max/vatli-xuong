"""kiem_thu_giao_dien.py – (kiem_thu_web) kiểm thử giao diện 7 phân hệ (Playwright, GitHub giả lập). In TẤT CẢ ĐẠT hoặc thoát mã 1. [27/12/2026]
Chạy: cd kiem_thu_web && NPM=/đường/dẫn/node_modules python kiem_thu_giao_dien.py   (xem yêu cầu ở đầu xem.py)"""
import json, sys
import xem
from playwright.sync_api import sync_playwright

LOI = []
def kiem(ten, dk, ct=""):
    print(("  ✔ " if dk else "  ✘ ") + ten + ("" if dk else "  → " + str(ct)[:300]))
    if not dk: LOI.append(ten)

def mo(p, init="", che_do=None, webgl=True, w=1440, h=950):
    b = p.chromium.launch(args=["--use-gl=swiftshader", "--enable-unsafe-swiftshader", "--ignore-gpu-blocklist"] if webgl else ["--disable-webgl", "--disable-3d-apis"])
    pg = b.new_page(viewport={"width": w, "height": h})
    st = {"req": [], "loi": []}
    pg.on("request", lambda r: st["req"].append((r.method, r.url)))
    pg.on("pageerror", lambda e: st["loi"].append(str(e)))
    def route(r):
        if che_do == "403" and "api.github.com" in r.request.url:
            return r.fulfill(status=403, headers={"x-ratelimit-reset": "1999999999"}, body="{}")
        if r.request.method == "POST" and "api.github.com" in r.request.url:
            return r.fulfill(status=202, body="")
        return xem.route(r)
    pg.route("**/*", route)
    pg.add_init_script("try{localStorage.setItem('quotaPhut_kho','letoai01-max/vatli-xuong');}catch(e){}" + init)
    return b, pg, st

with sync_playwright() as p:
    print("1. Tải trang: không ghi, không gọi workflow, không lỗi JS")
    b, pg, st = mo(p)
    pg.goto("http://127.0.0.1:%d/index.html" % xem.PORT); pg.wait_for_timeout(4000)
    for h in ["#/tac-vu", "#/agent", "#/quy-trinh", "#/bo-nao", "#/kho", "#/phan-tich", "#/quan-tri", "#/tong-quan"]:
        pg.evaluate("h => location.hash = h", h); pg.wait_for_timeout(1500 if h != "#/quy-trinh" else 5000)
    ghi = [r for r in st["req"] if r[0] != "GET" and ("github.com" in r[1] or "script.google.com" in r[1])]
    kiem("không có lượt POST/PUT nào tới GitHub hay Apps Script khi mở đủ 8 trang", not ghi, ghi)
    kiem("không có lượt gọi dispatches (chạy workflow)", not any("dispatches" in r[1] for r in st["req"]), [r for r in st["req"] if "dispatches" in r[1]])
    kiem("không lỗi JavaScript", not st["loi"], st["loi"])
    so_runs = sum(1 for r in st["req"] if r[1].endswith("/actions/runs?per_page=100"))
    kiem("đọc danh sách lượt chạy có giãn nhịp (≤ 3 lượt trong ~20 giây, không mã đọc)", 1 <= so_runs <= 3, so_runs)
    kiem("chỉ 1 phân hệ hiện tại một thời điểm", pg.evaluate("() => document.querySelectorAll('.vlx-dau-ph:not(.vlx-an)').length") == 1)
    kiem("khung nghiệp vụ cũ vẫn còn trong trang (ẩn, không xoá)", pg.evaluate("() => ['quota-phut-section','lich-luot-section','han-muc-khoa-section','duyet-cau-section','cuu-cau-section','terminal-log'].every(id => document.getElementById(id))"))
    pg.evaluate("() => location.hash = '#duyet-cau-section'"); pg.wait_for_timeout(800)
    kiem("liên kết cũ (#duyet-cau-section) tự mở đúng phân hệ Kho dữ liệu", pg.evaluate("() => !document.getElementById('duyet-cau-section').classList.contains('vlx-an') && document.querySelector('a.muc[aria-current]').href.endsWith('#/kho')"))
    b.close()

    print("2. Nút Huỷ / Chạy lại: khoá khi chưa có mã ghi")
    b, pg, st = mo(p)
    pg.goto("http://127.0.0.1:%d/index.html#/tac-vu" % xem.PORT); pg.wait_for_timeout(3500)
    kiem("chưa có mã ghi → mọi nút Huỷ bị khoá", pg.evaluate("() => [...document.querySelectorAll('[data-huy]')].every(b => b.disabled)"))
    kiem("chưa có mã ghi → nút Chạy lại bị khoá", pg.evaluate("() => [...document.querySelectorAll('[data-chay-lai]')].every(b => b.disabled)"))
    b.close()

    print("3. Có mã ghi: phải xác nhận; huỷ hộp thoại thì không gửi gì")
    b, pg, st = mo(p, init="try{sessionStorage.setItem('lichLuot_maGhi','ghp_thu');}catch(e){}")
    pg.goto("http://127.0.0.1:%d/index.html#/tac-vu" % xem.PORT); pg.wait_for_timeout(3500)
    hop = []
    pg.once("dialog", lambda d: (hop.append(d.message), d.dismiss()))
    pg.click("[data-huy]"); pg.wait_for_timeout(800)
    kiem("bấm Huỷ → hiện hộp xác nhận nêu tên lượt và không hoàn tác được", hop and "HUỶ" in hop[0] and "Không hoàn tác" in hop[0], hop)
    kiem("bấm Không → không có lượt POST", not [r for r in st["req"] if r[0] == "POST"])
    pg.once("dialog", lambda d: d.accept())
    pg.click("[data-huy]"); pg.wait_for_timeout(1500)
    post = [r for r in st["req"] if r[0] == "POST"]
    kiem("bấm Đồng ý → đúng 1 lượt POST .../cancel", len(post) == 1 and post[0][1].endswith("/cancel"), post)
    nk = pg.evaluate("() => JSON.parse(localStorage.getItem('vlx_nhat_ky_thao_tac') || '[]')")
    kiem("thao tác được ghi nhật kí thao tác", nk and "huỷ" in nk[0]["viec"], nk)
    # Xuất dữ liệu lỗi, không có lượt khác đang chạy → nút chạy lại bật; Tự giải đang có 2 lượt → (không lỗi nên không có nút)
    kiem("lượt lỗi không có lượt cùng tác vụ đang chạy → nút Chạy lại bật", pg.evaluate("() => [...document.querySelectorAll('[data-chay-lai]')].some(b => !b.disabled)"))
    b.close()

    print("4. Chống chạy trùng: lượt lỗi của tác vụ đang có lượt chạy → khoá Chạy lại")
    xem_cu = xem.runs
    def runs2():
        d = xem_cu(); d["workflow_runs"].append(dict(d["workflow_runs"][5], id=9999, status="in_progress", conclusion=None)); return d
    xem.runs = runs2
    b, pg, st = mo(p, init="try{sessionStorage.setItem('lichLuot_maGhi','ghp_thu');}catch(e){}")
    pg.goto("http://127.0.0.1:%d/index.html#/tac-vu" % xem.PORT); pg.wait_for_timeout(3500)
    t = pg.evaluate("() => [...document.querySelectorAll('[data-chay-lai]')].map(x => [x.closest('li').querySelector('b').textContent, x.disabled, x.title])")
    xd = [x for x in t if x[0] == "Xuất dữ liệu"]; vd = [x for x in t if x[0] == "Video"]
    kiem("Xuất dữ liệu đang chạy lại → nút Chạy lại của lượt lỗi bị khoá, có lí do", xd and xd[0][1] and "chạy trùng" in xd[0][2], t)
    kiem("Video (không có lượt đang chạy) → nút Chạy lại vẫn bật", vd and not vd[0][1], t)
    kiem("có cảnh báo 'lượt cùng lúc'", "lượt cùng lúc" in pg.inner_text("#vlx-tcc"))
    xem.runs = xem_cu
    b.close()

    print("5. GitHub giới hạn lượt đọc (403): báo rõ, không lỗi")
    b, pg, st = mo(p, che_do="403")
    pg.goto("http://127.0.0.1:%d/index.html#/tac-vu" % xem.PORT); pg.wait_for_timeout(3500)
    kiem("hiện thông báo giới hạn lượt đọc", "giới hạn lượt đọc" in pg.inner_text("#vlx-tcc"), pg.inner_text("#vlx-tcc")[:200])
    kiem("không lỗi JavaScript", not st["loi"], st["loi"])
    b.close()

    print("6. Không WebGL: quy trình 3D dùng ảnh dựng sẵn, vẫn đủ thông tin trạm")
    b, pg, st = mo(p, webgl=False)
    pg.goto("http://127.0.0.1:%d/index.html#/quy-trinh" % xem.PORT); pg.wait_for_timeout(4000)
    kiem("hiện ảnh dự phòng", pg.evaluate("() => !!document.querySelector('.vlx-qt-canh img.du-phong')"))
    kiem("không WebGL → biểu tượng agent dùng ảnh webp cũ (không lớp 3D)", pg.evaluate("() => !document.documentElement.classList.contains('vlx-3d') && !document.querySelector('.vlx-lop-3d') && getComputedStyle(document.querySelector('.vlx-vong button img')).opacity === '1'"))
    kiem("không tải three.js khi không có WebGL", not any("three@" in r[1] for r in st["req"]))
    kiem("danh sách trạm có đủ 5 trạm và chi tiết", pg.evaluate("() => document.querySelectorAll('.vlx-qt-ds button').length") == 5 and "Đầu vào" in pg.inner_text(".vlx-qt-panel"))
    b.close()

    print("7. Quy trình 3D: chỉ tải thư viện khi mở phân hệ; trạm sáng theo trạng thái thật")
    b, pg, st = mo(p)
    pg.goto("http://127.0.0.1:%d/index.html" % xem.PORT); pg.wait_for_timeout(3000)
    kiem("mở trang (Tổng quan) không tải GLB quy trình", not any("workflows-3d" in r[1] and ".glb" in r[1] for r in st["req"]))
    pg.wait_for_timeout(5000)
    kiem("biểu tượng agent là khối 3D: lớp WebGL sẵn sàng, đủ 12 mô hình, ảnh cũ chỉ giữ chỗ", pg.evaluate("() => document.documentElement.classList.contains('vlx-3d') && Object.keys(VLXBT._mo()).length === 12 && getComputedStyle(document.querySelector('.vlx-vong button img')).opacity === '0'"))
    kiem("lớp 3D không chặn chuột (bấm agent vẫn được)", pg.evaluate("() => getComputedStyle(document.querySelector('.vlx-lop-3d')).pointerEvents === 'none'"))
    pg.evaluate("() => location.hash = '#/quy-trinh'"); pg.wait_for_timeout(6000)
    kiem("mở phân hệ → tải GLB của đúng 1 cảnh", sum(1 for r in st["req"] if "workflows-3d" in r[1] and ".glb" in r[1]) == 1)
    # [27/12/2026] luồng vẽ riêng (nguyen-tu-worker.js) có bản three.js của nó: trong TRANG vẫn chỉ được một thẻ script
    n3 = pg.evaluate("() => document.querySelectorAll('script[src*=\"build/three.min.js\"]').length")
    kiem("three.js chỉ tải một lần dù có cả biểu tượng 3D và quy trình 3D", n3 == 1, n3)
    ds = pg.evaluate("() => VLX3D._R().ds.map(x => x.st)")
    kiem("Kho chung: Đọc đề + Duyệt câu đang chạy, Tự giải chờ, Chống trùng xong, Xuất dữ liệu lỗi (khớp GitHub giả lập)", ds == ["chay", "chay", "cho", "xong", "loi"], ds)
    pg.evaluate("() => VLX3D._moCanh('stem')"); pg.wait_for_timeout(3000)
    ds = pg.evaluate("() => VLX3D._R().ds.map(x => x.st)")
    kiem("STEM (không có workflow) → không trạm nào sáng", all(x == "khong" for x in ds), ds)
    pg.evaluate("() => VLX3D._moCanh('giao-an')"); pg.wait_for_timeout(3000)
    pg.evaluate("""() => { const D = VLXDH.DL; D.runs.push({id: 7777, wf: 'soan_giao_an', ten: 'Soạn giáo án', st: 'in_progress', kl: null, su: 'workflow_dispatch', bd: new Date(Date.now()-600000).toISOString(), cn: new Date().toISOString(), url: 'x', lan: 1});
        D.jobs[7777] = {buoc: Array.from({length: 12}, (_, i) => ({ten: 'b' + i, st: i < 6 ? 'completed' : i == 6 ? 'in_progress' : 'queued'})), xong: 6, dang: 'b6'}; VLX3D.capNhat(); }""")
    pg.wait_for_timeout(500)
    ds = pg.evaluate("() => VLX3D._R().ds.map(x => x.st)")
    kiem("Soạn giáo án 6/12 bước → trạm 4/6 sáng, trước đó 'đã qua', sau đó 'chờ' (không đoán)", ds == ["qua", "qua", "qua", "chay", "cho", "cho"], ds)
    b.close()

    print("8. Quay lui")
    b, pg, st = mo(p)
    pg.goto("http://127.0.0.1:%d/index.html#/quan-tri" % xem.PORT); pg.wait_for_timeout(2500)
    pg.click("[data-cu-dai]"); pg.wait_for_timeout(3000)
    kiem("'Dùng bố cục cuộn dài' → tắt 7 phân hệ, không còn khung nào bị ẩn", pg.evaluate("() => !document.documentElement.classList.contains('vlx-ph') && !document.querySelector('.vlx-an')"))
    kiem("có nút bật lại 7 phân hệ", "Dùng 7 phân hệ" in pg.inner_text(".vlx-nav"))
    b.close()

    print("9. Màn hẹp 390 px")
    b, pg, st = mo(p, w=390, h=844)
    pg.goto("http://127.0.0.1:%d/index.html#/tac-vu" % xem.PORT); pg.wait_for_timeout(3000)
    kiem("không tràn ngang", pg.evaluate("() => document.documentElement.scrollWidth <= innerWidth + 1"), pg.evaluate("() => [document.documentElement.scrollWidth, innerWidth]"))
    pg.evaluate("() => location.hash = '#/quy-trinh'"); pg.wait_for_timeout(3000)
    kiem("màn hẹp → cảnh quy trình dùng ảnh dựng sẵn, không tải GLB quy trình, có nút mở 3D", not any("workflows-3d" in r[1] and ".glb" in r[1] for r in st["req"]) and pg.evaluate("() => !!document.querySelector('.vlx-qt-canh img.du-phong') && !!document.querySelector('[data-mo-3d]')"))
    kiem("không lỗi JavaScript", not st["loi"], st["loi"])
    b.close()

    # [28/12/2026] E-learning: quy trình riêng, tia sáng, mô phỏng, trang e-learning.html
    print("10. E-learning")
    def el_runs():
        d = xem.runs_goc()
        for i, (t, st, kl, p) in enumerate([("E-learning · el_video", "in_progress", None, 5), ("E-learning · el_storyboard", "completed", "success", 60), ("E-learning · el_kiem_dinh", "completed", "failure", 90)]):
            d["workflow_runs"].insert(0, {"id": 500 + i, "name": "elearning", "path": ".github/workflows/elearning.yml", "status": st, "conclusion": kl, "event": "workflow_dispatch", "run_started_at": xem.bay_gio(p),
                                          "created_at": xem.bay_gio(p), "updated_at": xem.bay_gio(max(0, p - 4)), "html_url": "https://github.com/x/y/actions/runs/1", "run_attempt": 1, "display_title": t})
        return d
    xem.runs_goc = xem.runs
    b, pg, st = mo(p)
    pg.goto("http://127.0.0.1:%d/e-learning.html" % xem.PORT); pg.wait_for_timeout(7000)
    kiem("trang E-learning có đủ sơ đồ 12 trạm, 14 đường nối", pg.evaluate("() => VLX3D._R().c.ma === 'e-learning' && VLX3D._R().tram.length === 12 && VLX3D._R().tia.length === 14"))
    kiem("không có lượt chạy → mô phỏng, nhãn góc ghi MÔ PHỎNG, trạng thái thật (R.ds) và chip không đổi",
         pg.evaluate("() => { const R = VLX3D._R(); return !!R.mp && R.bang.textContent.includes('MÔ PHỎNG') && !R.ds.some(x => x.st === 'chay') && !document.querySelector('.vlx-qt-ds .vlx-chip.chay'); }"))
    pg.evaluate("() => VLX3D._tua(4 * 3.15 + 2.6)")
    kiem("mô phỏng tới Storyboard: 4 tia bay cùng lúc sang học liệu / video / lời giảng / thí nghiệm", pg.evaluate("() => VLX3D._R().tia.filter(e => e.dau.visible).length") == 4)
    pg.click("[data-mp]"); pg.wait_for_timeout(300)
    kiem("bỏ chọn mô phỏng → tắt tia, ẩn nhãn, cảnh đứng yên", pg.evaluate("() => { const R = VLX3D._R(); return !R.mp && R.bang.hidden && !R.tia.some(e => e.dau.visible); }"))
    pg.goto("http://127.0.0.1:%d/index.html" % xem.PORT); pg.wait_for_timeout(5000)
    kiem("agent E-learning có thẻ, có trong vòng quỹ đạo và lưới sức khoẻ", pg.evaluate("() => document.querySelectorAll('.vlx-the').length === 11 && document.querySelectorAll('.vlx-vong button').length === 11 && document.querySelectorAll('.agent-card').length === 11"))
    kiem("không lỗi JavaScript", not st["loi"], st["loi"]); b.close()
    xem.runs = el_runs
    b, pg, st = mo(p)
    pg.goto("http://127.0.0.1:%d/e-learning.html" % xem.PORT); pg.wait_for_timeout(7000)
    ds = pg.evaluate("() => VLX3D._R().ds.map(x => x.st)")
    kiem("tên lượt chạy có loại việc → đúng trạm Video sáng, Storyboard xong, Kiểm định lỗi", ds[6] == "chay" and ds[4] == "xong" and ds[10] == "loi" and ds.count("chay") == 1, ds)
    kiem("có lượt thật → không mô phỏng, nhãn ghi ĐANG CHẠY THẬT", pg.evaluate("() => !VLX3D._R().mp && VLX3D._R().bang.textContent.includes('ĐANG CHẠY THẬT')"))
    kiem("trang E-learning chỉ đọc (không POST) và không lỗi JavaScript", not [r for r in st["req"] if r[0] != "GET"] and not st["loi"], st["loi"]); b.close()
    b, pg, st = mo(p)
    pg.goto("http://127.0.0.1:%d/kiem_thu_web/xem.py" % xem.PORT)
    pg.set_content("<iframe id=o src='/e-learning.html?nhung=1' style='width:1200px;height:720px'></iframe>"); pg.wait_for_timeout(7000)
    pg.evaluate("""() => o.contentWindow.postMessage({nguon: 'vlx-elearning', viec: [{loai: 'el_storyboard', trangThai: 'XONG'}, {loai: 'el_lab', trangThai: 'DANG_LAM', phanTram: 45, buoc: '<img src=x onerror=alert(1)>'}, {loai: 'la', trangThai: 'DANG_LAM'}]}, '*')"""); pg.wait_for_timeout(500)
    f = pg.frames[1]; f.evaluate("() => document.querySelectorAll('.vlx-qt-ds button')[8].click()")
    kiem("nhúng: agent báo el_lab 45% → đúng trạm sáng, chữ lạ được thoát ký tự", f.evaluate("() => VLX3D._R().ds[8].st === 'chay' && VLX3D._R().ds[4].st === 'xong' && document.querySelector('.vlx-qt-panel').textContent.includes('45% <img') && !document.querySelector('.vlx-qt-panel dd img')"))
    b.close()
    b, pg, st = mo(p, w=390, h=844)
    pg.goto("http://127.0.0.1:%d/e-learning.html" % xem.PORT); pg.wait_for_timeout(3500)
    kiem("trang E-learning trên màn 390 px: không tràn ngang, có ảnh dự phòng", pg.evaluate("() => document.documentElement.scrollWidth <= innerWidth + 1 && document.querySelector('.du-phong').naturalWidth > 0"), pg.evaluate("() => document.documentElement.scrollWidth"))
    b.close(); xem.runs = xem.runs_goc

if LOI:
    print("\n❌ HỎNG %d ca: %s" % (len(LOI), "; ".join(LOI))); sys.exit(1)
print("\nTẤT CẢ ĐẠT")
