"""xem.py – (kiem_thu_web) khung chạy trang xưởng trong Chromium (Playwright) với CDN thay bằng bản cục bộ và GitHub API giả lập. [27/12/2026]
Cần: pip install playwright && playwright install chromium; npm i @tailwindcss/browser@4 @fortawesome/fontawesome-free@6.4.0 three@0.128.0
Biến môi trường: REPO (thư mục repo, mặc định thư mục cha của tệp này), NPM (thư mục node_modules)."""
import json, os, re, sys, threading, http.server, functools, time, datetime as dt
from playwright.sync_api import sync_playwright

REPO = os.environ.get("REPO", os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
NPM = os.environ.get("NPM", os.path.join(os.getcwd(), "node_modules"))
PORT = int(os.environ.get("PORT", "8765"))

class H(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
srv = http.server.ThreadingHTTPServer(("127.0.0.1", PORT), functools.partial(H, directory=REPO))
threading.Thread(target=srv.serve_forever, daemon=True).start()

def bay_gio(p=0):
    return (dt.datetime.now(dt.timezone.utc) - dt.timedelta(minutes=p)).strftime("%Y-%m-%dT%H:%M:%SZ")

def runs():
    ds = []
    mau = [("duyet_cau", "in_progress", None, 12), ("doc_de", "in_progress", None, 140), ("tu_giai", "queued", None, 2),
           ("tu_giai", "queued", None, 1), ("chi_muc_trung", "completed", "success", 60), ("Xuat_de", "completed", "failure", 90),
           ("tao_de", "completed", "success", 300), ("kiem_dinh_de", "completed", "success", 320), ("soan_giao_an", "completed", "cancelled", 500),
           ("phan_tich_de", "completed", "success", 700), ("bo_nao", "completed", "success", 800), ("video", "completed", "failure", 900),
           ("tim_kiem", "completed", "success", 1000), ("chi_muc_ngu_nghia", "completed", "success", 400)]
    for i, (wf, st, kl, p) in enumerate(mau):
        ds.append({"id": 9000 + i, "name": wf, "path": ".github/workflows/%s.yml" % wf, "status": st, "conclusion": kl,
                   "event": "schedule" if i % 2 else "workflow_dispatch", "run_started_at": bay_gio(p), "created_at": bay_gio(p),
                   "updated_at": bay_gio(max(0, p - 8)) if st == "completed" else bay_gio(0), "html_url": "https://github.com/x/y/actions/runs/%d" % (9000 + i),
                   "run_attempt": 1, "display_title": wf})
    return {"total_count": len(ds), "workflow_runs": ds}

def route(r):
    u = r.request.url
    if u.startswith("http://127.0.0.1"):
        return r.continue_()
    if "cdn.tailwindcss.com" in u:
        return r.fulfill(path=NPM + "/@tailwindcss/browser/dist/index.global.js", content_type="application/javascript")
    m = re.search(r"font-awesome/6\.4\.0/(css|webfonts)/(.+)$", u)
    if m:
        return r.fulfill(path=NPM + "/@fortawesome/fontawesome-free/%s/%s" % (m[1], m[2].split("?")[0]))
    m = re.search(r"three@0\.128\.0/(.+)$", u)
    if m and os.environ.get("KHONG_3D") != "1":
        return r.fulfill(path=NPM + "/three/" + m[1].split("?")[0], content_type="application/javascript")
    if "api.github.com" in u and "/jobs" in u:
        st = [{"name": n, "status": t, "conclusion": "success" if t == "completed" else None} for n, t in
              [("Set up job", "completed"), ("Checkout", "completed"), ("Cổng ngân sách phút", "completed"), ("Cài thư viện", "completed"), ("Duyệt câu theo lô", "in_progress"), ("Đưa kết quả lên", "queued")]]
        return r.fulfill(status=200, content_type="application/json", body=json.dumps({"jobs": [{"steps": st}]}))
    if "api.github.com" in u and re.search(r"/actions/(workflows/[\w.]+/)?runs", u):
        return r.fulfill(status=200, content_type="application/json", body=json.dumps(runs()))
    if "api.github.com" in u:
        return r.fulfill(status=200, content_type="application/json", body="[]")
    if "raw.githubusercontent.com" in u:
        p = os.path.join(REPO, u.split("/HEAD/", 1)[-1].split("?")[0])
        return r.fulfill(path=p) if os.path.isfile(p) else r.fulfill(status=404, body="")
    return r.abort()

def chup(ten, w=1440, h=950, cuon=None, js=None, cho=2500, toan=False, webgl=True, keo=None):
    with sync_playwright() as p:
        args = [] if webgl else ["--disable-webgl", "--disable-3d-apis"]
        if webgl: args += ["--use-gl=swiftshader", "--enable-unsafe-swiftshader", "--ignore-gpu-blocklist"]
        b = p.chromium.launch(args=args)
        pg = b.new_page(viewport={"width": w, "height": h})
        loi = []
        pg.on("pageerror", lambda e: loi.append(str(e)))
        pg.on("console", lambda m: loi.append("console." + m.type + ": " + m.text) if m.type in ("error", "warning") else None)
        pg.route("**/*", route)
        pg.add_init_script(os.environ.get("INIT_JS", "try{localStorage.setItem('quotaPhut_kho','letoai01-max/vatli-xuong');}catch(e){}"))
        pg.goto("http://127.0.0.1:%d/index.html" % PORT, wait_until="domcontentloaded")
        pg.wait_for_timeout(cho)
        if keo:
            pg.evaluate("location.hash=%r" % keo); pg.wait_for_timeout(cho)
        if js:
            pg.evaluate(js); pg.wait_for_timeout(1200)
        if cuon:
            pg.evaluate("document.querySelector(%r) && document.querySelector(%r).scrollIntoView()" % (cuon, cuon)); pg.wait_for_timeout(800)
        pg.screenshot(path="%s.png" % ten, full_page=toan)
        b.close()
        return loi

if __name__ == "__main__":
    loi = chup(sys.argv[1] if len(sys.argv) > 1 else "goc", toan=True)
    print("\n".join(loi[:30]))
