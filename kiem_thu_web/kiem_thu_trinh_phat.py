"""kiem_thu_trinh_phat.py – KIỂM THỬ TRÌNH PHÁT BÀI GIẢNG (elearning_runtime) trong Chromium.                    [28/12/2026]
Dựng gói HTML5/SCORM từ storyboard mẫu rồi học thử như học sinh: nền tối đọc được, không mất lượt oan, học tiếp trên LMS không mất điểm,
kết quả theo mục tiêu, màn hẹp. Cần: pip install playwright && playwright install chromium. Chạy: python kiem_thu_web/kiem_thu_trinh_phat.py"""
import copy, io, os, sys, tempfile, zipfile
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from playwright.sync_api import sync_playwright
import el_lab, el_mau, el_storyboard, el_xuat_ban as X

LOI = []
def kiem(ten, ok, them=""):
    print(("  ✔ " if ok else "  ✘ ") + ten + ("" if ok else "  → %s" % (them,)))
    if not ok: LOI.append(ten)

def goi_that():                                              # như bài thật: có trợ lí, hỏi tên, bài kiểm tra xáo trộn, hình vẽ, mô phỏng trỏ sai
    import el_hoc_lieu as H
    g = copy.deepcopy(el_mau.storyboard_mau()); png, _ = H.ve_png({"doiTuong": [{"kieu": "do_thi", "duong": [{"diem": [[0, 0], [4, 8]]}]}]})
    g["manHinh"][1]["hocLieu"] = [{"loai": "anh", "moTa": "Đồ thị", "alt": "Đồ thị d theo t", "url": "drive:H", "nguon": "d25", "aiTao": True, "cachTao": "ve_code"}]
    for k in range(5): g["manHinh"].append({"id": "kt%d" % (k + 1), "ten": "Kiểm tra – Câu %d" % (k + 1), "tieuDe": "Câu %d" % (k + 1), "loai": "cau_hoi", "nhom": "kiem_tra", "tuongTac": {"loai": "dien_so", "cauHoi": "1+%d?" % k, "dapAn": 1 + k, "tinhDiem": True}})
    sb = el_storyboard.chuan_hoa(g); sb["kiemTra"] = {"bat": True, "soMaDe": 4}
    for m in sb["manHinh"]: m["hocLieu"] = [h for h in m["hocLieu"] if h["url"] == "drive:H"]
    b = X.ban_hoc_sinh(sb, "KT-2"); b["hocTap"] = {"url": "https://khong.co/x", "khoa": "k", "tutor": True, "hoiTen": True}
    for m in b["manHinh"]:
        for h in m.get("hocLieu") or []: h["url"] = "assets/h.png"
    d = tempfile.mkdtemp(); zipfile.ZipFile(io.BytesIO(X.dung_goi(b, {"assets/h.png": png}, "local"))).extractall(d); return "file://" + d + "/index.html"

def goi(che_do, nhan=1):
    goc = copy.deepcopy(el_mau.storyboard_mau())
    goc["manHinh"].insert(5, {"id": "mhlab", "ten": "Phòng thí nghiệm ảo", "loai": "mo_phong", "mucTieuIds": ["mt2"], "tieuDe": "Khảo sát tầm xa", "tuongTac": copy.deepcopy(el_lab.MAU_NEM_NGANG)})
    sb = el_storyboard.chuan_hoa(goc)
    for m in sb["manHinh"]: m["hocLieu"] = []
    b = X.ban_hoc_sinh(sb, "KT-1")
    d = tempfile.mkdtemp(); zipfile.ZipFile(io.BytesIO(X.dung_goi(b, {}, che_do))).extractall(d)
    return "file://" + d + "/index.html"

# LMS giả: giữ dữ liệu trong window.name để sống qua lần tải lại trang; suspend_data quá 4096 thì từ chối như LMS thật
LMS = """(() => { let D = {}; try { D = JSON.parse(window.name || '{}'); } catch (e) {} window.LMSD = D;
  window.API = { LMSInitialize: () => 'true', LMSGetValue: k => D[k] || '', LMSSetValue: (k, v) => { if (k === 'cmi.suspend_data' && v.length > 4096) { D.tuChoi = 1; return 'false'; } D[k] = v; window.name = JSON.stringify(D); return 'true'; }, LMSCommit: () => 'true', LMSFinish: () => 'true' }; })()"""
TUONG_PHAN = """sel => { const l = c => { const m = c.match(/[\\d.]+/g).map(Number); return [m.slice(0, 3), m.length > 3 ? m[3] : 1]; }, L = c => { const a = c.map(v => { v /= 255; return v <= .03928 ? v / 12.92 : Math.pow((v + .055) / 1.055, 2.4); }); return .2126 * a[0] + .7152 * a[1] + .0722 * a[2]; };
  return Math.min(...[...document.querySelectorAll(sel)].filter(e => e.offsetWidth && e.textContent.trim()).map(e => { let n = e, nen = null; while (n && !nen) { const x = l(getComputedStyle(n).backgroundColor); if (x[1] > .99) nen = x[0]; n = n.parentElement; } nen = nen || [255, 255, 255];
    const a = L(l(getComputedStyle(e).color)[0]), b = L(nen); return (Math.max(a, b) + .05) / (Math.min(a, b) + .05); })); }"""

def tiep(pg): pg.locator(".el-chan button").last.click()
def den(pg, ten):
    pg.evaluate("t => [...document.querySelectorAll('.el-ml-muc')].find(b => b.textContent.includes(t)).click()", ten)

with sync_playwright() as p:
    br = p.chromium.launch()
    def mo(url, che="light", w=1200, h=820, init=None):
        c = br.new_context(viewport={"width": w, "height": h}, color_scheme=che); pg = c.new_page(); L = []; pg.on("pageerror", lambda e: L.append(str(e)))
        if init: pg.add_init_script(init)
        pg.goto(url); pg.wait_for_timeout(300); return pg, L

    print("1. Đọc được ở nền sáng và nền tối (tương phản ≥ 4,5)")
    for che in ("light", "dark"):
        pg, L = mo(goi("local"), che); thap = {}
        for i in range(13):
            pg.wait_for_timeout(60)
            t = pg.evaluate(TUONG_PHAN, ".el-man p, .el-man label, .el-man li, .el-man h2, .el-man button:not(:disabled), .el-man legend, .el-man span:not([class*=katex] *), .el-ml-muc")
            if t < 4.5: thap[i + 1] = round(t, 2)
            if i < 12: tiep(pg)
        kiem("nền %s: mọi màn đủ tương phản, không lỗi JS" % ("sáng" if che == "light" else "tối"), not thap and not L, (thap, L))
    pg.click(".el-cong-cu button >> nth=1"); kiem("nút đổi nền: chuyển sang sáng và được nhớ", pg.evaluate("() => document.documentElement.dataset.elGd === 'sang' && JSON.parse(localStorage.el_hien).g === 'sang'"))
    co = pg.evaluate("() => parseFloat(getComputedStyle(document.querySelector('.el-man')).fontSize)"); pg.click(".el-cong-cu button >> nth=0")
    kiem("nút A+: chữ to hơn", pg.evaluate("() => parseFloat(getComputedStyle(document.querySelector('.el-man')).fontSize)") > co)

    print("2. Không mất lượt oan")
    pg, L = mo(goi("local")); den(pg, "Bài tập 2"); nut = pg.locator(".el-man button:has-text('Kiểm tra')")
    nut.click(); nut.click(); nut.click()
    kiem("bấm Kiểm tra 3 lần khi chưa nhập: chỉ nhắc, chưa tính lượt", "nhập đáp số" in pg.inner_text(".el-phanhoi") and nut.is_enabled(), pg.inner_text(".el-phanhoi"))
    pg.fill(".el-man input", "2"); nut.click(); kiem("sau đó trả lời đúng vẫn được tính đúng", "Chính xác" in pg.inner_text(".el-phanhoi"))
    den(pg, "Kiểm tra nhanh"); pg.locator(".el-man input[type=radio]").first.check(); pg.locator(".el-man button:has-text('Kiểm tra')").click()
    kiem("đúng/sai mới chọn 1 trên 2 ý: nhắc còn 1 ý", "Còn 1 ý" in pg.inner_text(".el-phanhoi"), pg.inner_text(".el-phanhoi"))

    print("3. Phòng thí nghiệm ảo")
    den(pg, "Phòng thí nghiệm"); kiem("máy tính: bảng điều khiển và khung hình nằm cạnh nhau", pg.evaluate("() => { const a = document.querySelector('.el-ptn-dk').getBoundingClientRect(), b = document.querySelector('.el-ptn-cv').getBoundingClientRect(); return b.left > a.right && Math.abs(a.top - b.top) < 4; }"))
    pg.locator(".el-ptn input[type=radio]").nth(1).check()
    for _ in range(2): pg.click("button:has-text('Chạy thí nghiệm')"); pg.wait_for_function("() => [...document.querySelectorAll('.el-ptn button')][0].disabled === false", timeout=9000)
    kiem("chạy 2 lần: 2 dòng số liệu, có đối chiếu dự đoán, không lỗi", pg.locator(".el-ptn-bang tbody tr").count() == 2 and "Đối chiếu" in pg.inner_text(".el-ptn-kl") and not L, L)

    print("4. Học tiếp trên LMS (SCORM 1.2) khi dữ liệu dài")
    u = goi("scorm12"); pg, L = mo(u, init=LMS); den(pg, "Bài tập 2"); pg.fill(".el-man input", "2"); pg.locator(".el-man button:has-text('Kiểm tra')").click()
    d1 = pg.evaluate("() => +LMSD['cmi.core.score.raw']")
    pg.evaluate("() => { const o = JSON.parse(LMSD['cmi.suspend_data']); o.tl.mhlab = { tl: null, lan: 0, xong: true, tiLe: 1, duDoan: 1, lan2: Array.from({length: 90}, () => ({ts: [20, 10], dd: [2.02030508910442, 20.2030508910442]})) }; window.DAI = JSON.stringify(o).length; LMSD['cmi.suspend_data'] = JSON.stringify(o); window.name = JSON.stringify(LMSD); }")
    dai = pg.evaluate("() => DAI"); pg.goto(u); pg.wait_for_timeout(300); den(pg, "Tổng kết")
    d2 = pg.evaluate("() => +LMSD['cmi.core.score.raw']")
    kiem("dữ liệu %d kí tự (> 4096): sau khi học tiếp điểm giữ nguyên %s, LMS không từ chối" % (dai, d1), dai > 4096 and d1 > 0 and d2 == d1 and not pg.evaluate("() => LMSD.tuChoi"), (d1, d2))
    den(pg, "Bài tập 2"); kiem("câu đã làm đúng vẫn hiện là đúng", "Chính xác" in pg.inner_text(".el-phanhoi")); kiem("không lỗi JavaScript", not L, L)

    print("5. Kết quả theo mục tiêu, màn hẹp")
    den(pg, "Tổng kết"); kiem("màn cuối có kết quả từng mục tiêu và nút ôn lại", pg.locator(".el-mt-hang").count() == 2 and pg.locator(".el-mt-on button").count() > 0)
    ten = pg.locator(".el-mt-on button").first.inner_text(); pg.locator(".el-mt-on button").first.click()
    kiem("bấm Ôn lại → tới đúng màn", ten in pg.inner_text(".el-ml-muc.el-dang"), ten)
    pg, L = mo(goi("local"), w=390, h=780); tran = []
    for i in range(13):
        if pg.evaluate("() => document.documentElement.scrollWidth > innerWidth + 1"): tran.append(i + 1)
        if i < 12: tiep(pg)
    kiem("màn 390 px: không màn nào tràn ngang", not tran and not L, (tran, L)); 
    print("6. Bài như thật: mở bài, phóng to hình, trợ lí, câu kiểm tra")
    pg, L = mo(goi_that(), w=1100, h=760); kiem("màn mở bài có tên bài, số màn và mục tiêu", "phút" in pg.inner_text(".el-hoi-ten") and pg.locator(".el-bd-mt li").count() >= 1, pg.inner_text(".el-goc, body"))
    pg.click("button:has-text('Bỏ qua')"); pg.wait_for_timeout(200); tiep(pg)
    kiem("chú thích hình không lộ mã nội bộ", "d25" not in pg.inner_text(".el-hl figcaption") and "xưởng vẽ" in pg.inner_text(".el-hl figcaption"), pg.inner_text(".el-hl"))
    pg.click(".el-phong"); kiem("bấm hình: mở xem lớn", pg.locator(".el-xem img").is_visible()); pg.click(".el-xem img"); w = pg.evaluate("()=>document.querySelector('.el-xem img').getBoundingClientRect().width")
    pg.keyboard.press("Escape"); kiem("chạm lần nữa phóng gấp đôi, Esc đóng và trả tiêu điểm", w > 1100 and not pg.locator(".el-xem").count() and pg.evaluate("()=>document.activeElement.className") == "el-phong", w)
    kiem("câu kiểm tra đánh số 1 → 5 đúng thứ tự hiện ra", [x for x in pg.locator(".el-ml-muc").all_inner_texts() if "Câu" in x and "Kiểm tra –" in x] and
         [int(x.split("Câu")[1].split()[0]) for x in pg.locator(".el-ml-muc").all_inner_texts() if "Kiểm tra –" in x] == [1, 2, 3, 4, 5], pg.locator(".el-ml-muc").all_inner_texts())
    che = pg.evaluate("()=>{const a=document.querySelector('.el-tutor-nut').getBoundingClientRect(),f=document.querySelector('.el-chan').getBoundingClientRect();return a.top>=f.top-1&&[...document.querySelectorAll('.el-chan button')].every(b=>{const r=b.getBoundingClientRect();return r.right<a.left||r.left>a.right})}")
    kiem("nút trợ lí nằm trong thanh dưới, không che nội dung hay nút khác", che); pg.click(".el-tutor-nut"); kiem("mở được khung trợ lí", pg.locator(".el-tutor").is_visible()); pg.click(".el-tutor-nut")
    for _ in range(40):
        if pg.locator(".el-chan button").last.is_disabled(): break
        tiep(pg)
    kiem("màn cuối nhắc câu chưa trả lời và dẫn về đúng câu", pg.locator(".el-con button").count() > 3 and not L, L); t = pg.locator(".el-con button").first.inner_text(); pg.locator(".el-con button").first.click(); kiem("bấm vào → tới đúng câu", t in pg.inner_text(".el-ml-muc.el-dang"))
    pg, L = mo(goi_that(), w=390, h=780); pg.click("button:has-text('Bỏ qua')"); kiem("điện thoại: ba nút dưới không chồng nhau", pg.evaluate("()=>{const a=document.querySelector('.el-tutor-nut').getBoundingClientRect();return [...document.querySelectorAll('.el-chan button')].every(b=>{const r=b.getBoundingClientRect();return r.right<=a.left||r.left>=a.right})}"))
    br.close()
if LOI: print("\n❌ HỎNG %d ca: %s" % (len(LOI), "; ".join(LOI))); sys.exit(1)
print("\nTẤT CẢ ĐẠT")
