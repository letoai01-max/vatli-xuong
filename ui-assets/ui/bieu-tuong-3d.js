/* =====================================================================================
   ui-assets/ui/bieu-tuong-3d.js - BIỂU TƯỢNG AGENT BẰNG KHỐI 3D THẬT, QUAY TẠI CHỖ          [27/12/2026]
   Nạp bởi dieu-hanh.js khi trang rảnh. Mô hình: ui-assets/agents-3d/agents.glb (dựng bằng dung_agent_glb.py).
   Cách vẽ: MỘT khung WebGL trong suốt phủ màn hình (z-index 24, không nhận chuột), vẽ từng mô hình đúng vào ô của ảnh cũ
   (setScissor), nên chỉ tốn một ngữ cảnh WebGL dù có hơn 20 biểu tượng. Ảnh webp cũ vẫn giữ chỗ (chỉ trong suốt) để bố cục,
   nút bấm, rê chuột không đổi. Logo trong thanh bên được chép sang một khung vẽ nhỏ (thanh bên nằm trên lớp WebGL).
   Không có WebGL, tải thư viện lỗi, hoặc gặp lỗi bất kì → bỏ lớp này, ảnh webp hiện lại như cũ.
   Giảm chuyển động (prefers-reduced-motion): vẫn là khối 3D nhưng đứng yên.
   ===================================================================================== */
(function () {
    'use strict';
    const H = document.documentElement;
    if (!H.classList.contains('vlx') || window.VLXBT) return;
    const CDN = 'https://cdn.jsdelivr.net/npm/three@0.128.0/';
    const giam = !!(window.matchMedia && matchMedia('(prefers-reduced-motion: reduce)').matches);
    try { const c = document.createElement('canvas'); if (!(c.getContext('webgl2') || c.getContext('webgl'))) return; } catch (e) { return; }

    function napScript(src) {
        return new Promise((ok, loi) => { const s = document.createElement('script'); s.src = src; s.async = false; s.onload = ok; s.onerror = () => loi(new Error(src)); document.head.appendChild(s); });
    }
    async function thuVien() {
        if (!window.THREE) await napScript(CDN + 'build/three.min.js');
        const can = [];
        if (!THREE.GLTFLoader) can.push(napScript(CDN + 'examples/js/loaders/GLTFLoader.js'));
        if (!THREE.RoomEnvironment) can.push(napScript(CDN + 'examples/js/environments/RoomEnvironment.js'));
        await Promise.all(can);
    }
    // ô cần vẽ: [bộ chọn, mã (null = lấy theo tên ảnh), tốc độ quay (vòng/giây)]
    const CHON = [['.vlx-vong button img', null, 0.1], ['.vlx-vong > img', 'nguyen-tu', 0.035], ['.vlx-the .vlx-anh', null, 0.08],
                  ['.vlx-ag-dau img', null, 0.08], ['.vlx-chon-ag img', null, 0.06]];
    const maTuAnh = img => { const m = /icons-3d\/([a-z-]+)\.webp/.exec(img.getAttribute('src') || ''); return m ? (m[1] === 'logo' ? 'nguyen-tu' : m[1]) : ''; };

    let T, rd, cv, sc, cam, mo = {}, logoCv = null, logoCtx = null, logoImg = null, raf = 0, t0 = performance.now(), loi = false;

    function dungMoHinh(gltf) {
        const goc = gltf.scene;
        const theoMa = {};
        goc.children.slice().forEach(o => {
            const m = /^([a-z]+(?:-[a-z]+)?)_(.+)$/.exec(o.name); if (!m) return;
            (theoMa[m[1]] = theoMa[m[1]] || []).push([o, m[2]]);
        });
        Object.keys(theoMa).forEach(ma => {
            const g = new T.Group(), quay = new T.Group(); g.add(quay);
            theoMa[ma].forEach(([o, hau]) => { (hau.startsWith('mh') ? quay : g).add(o); if (o.material) { o.material.envMapIntensity = 0.32; if (o.material.emissiveIntensity != null) o.material.emissiveIntensity = /vong_dia/.test(hau) ? 0.4 : /vong/.test(hau) ? 0.55 : 0.75; } });
            const hop = new T.Box3().setFromObject(g), tam = hop.getCenter(new T.Vector3()), co = hop.getSize(new T.Vector3());
            g.visible = false; sc.add(g);
            const x = { g, quay, tam, co, dt: [] };
            if (ma === 'nguyen-tu') {      // ba electron chạy trên ba quỹ đạo nghiêng (khớp dung_agent_glb.py)
                const vl = new T.MeshStandardMaterial({ color: 0xffffff, emissive: 0xbfe9ff, emissiveIntensity: 1.6, roughness: 0.2 });
                [0, 2.09, 4.19].forEach((b, i) => {
                    const k = new T.Group(); k.position.set(0, 0.95, 0); k.rotation.set(1.15, 0, b, 'ZYX');
                    const truc = new T.Group(); k.add(truc);
                    const e = new T.Mesh(new T.SphereGeometry(0.075, 20, 14), vl); e.position.set(0.78, 0, 0); truc.add(e);
                    truc.rotation.y = i * 2.1; quay.add(k); x.dt.push(truc);
                });
            }
            mo[ma] = x;
        });
    }
    function khoiTao() {
        cv = document.createElement('canvas'); cv.className = 'vlx-lop-3d'; cv.setAttribute('aria-hidden', 'true');
        document.body.appendChild(cv);
        rd = new T.WebGLRenderer({ canvas: cv, antialias: true, alpha: true });
        rd.setPixelRatio(Math.min(devicePixelRatio || 1, 2)); rd.setSize(innerWidth, innerHeight, false);
        rd.outputEncoding = T.sRGBEncoding; rd.toneMapping = T.ACESFilmicToneMapping; rd.toneMappingExposure = 0.92;
        rd.setScissorTest(true); rd.setClearColor(0x000000, 0);
        sc = new T.Scene();
        const pm = new T.PMREMGenerator(rd); sc.environment = pm.fromScene(new T.RoomEnvironment(), 0.04).texture; pm.dispose();
        sc.add(new T.HemisphereLight(0xcfe9ff, 0x0b1424, 0.5));
        const k = new T.DirectionalLight(0xffffff, 1.5); k.position.set(-3, 5, 4); sc.add(k);
        const v = new T.DirectionalLight(0x5fc8ff, 1.0); v.position.set(3, 2, -4); sc.add(v);   // đèn viền xanh phía sau
        cam = new T.PerspectiveCamera(28, 1, 0.1, 50);
        addEventListener('resize', () => { rd.setSize(innerWidth, innerHeight, false); veMot(); });
        addEventListener('scroll', () => { if (giam) veMot(); }, { passive: true });
        document.addEventListener('visibilitychange', () => { if (!document.hidden) chay(); });
    }
    function dsO() {
        const ds = [];
        CHON.forEach(([s, maCo, toc]) => document.querySelectorAll(s).forEach(img => { const ma = maCo || maTuAnh(img); if (mo[ma]) ds.push({ img, ma, toc }); }));
        return ds;
    }
    function veO(o, w0, h0, t, i) {
        const r = o.img.getBoundingClientRect();
        if (r.width < 6 || r.bottom < 0 || r.top > h0 || r.right < 0 || r.left > w0) return null;
        const x = mo[o.ma], nhanh = o.img.closest(':hover') ? 3.2 : 1;
        x.g.visible = true;
        x.quay.rotation.y = giam ? 0.5 : (t / 1000) * o.toc * nhanh * Math.PI * 2 + i * 0.9;
        x.dt.forEach((d, k) => { d.rotation.y = giam ? k * 2.1 : (t / 1000) * (0.45 + 0.08 * k) * Math.PI * 2 + k * 2.1; });
        const cao = Math.max(x.co.y, x.co.x * 0.85), d = (cao / 2) / Math.tan(T.MathUtils.degToRad(14)) * (o.ma === 'nguyen-tu' ? 1.35 : 1.22);
        cam.aspect = r.width / r.height; cam.position.set(x.tam.x, x.tam.y + d * 0.3, x.tam.z + d * 0.95); cam.lookAt(x.tam.x, x.tam.y + 0.03, x.tam.z); cam.updateProjectionMatrix();
        const y = h0 - r.bottom;
        rd.setViewport(r.left, y, r.width, r.height); rd.setScissor(r.left, y, r.width, r.height);
        rd.render(sc, cam);
        x.g.visible = false;
        return r;
    }
    function veMot() {
        if (loi || !rd) return;
        const w0 = innerWidth, h0 = innerHeight, t = performance.now() - t0;
        rd.setScissor(0, 0, w0, h0); rd.setViewport(0, 0, w0, h0); rd.clear();
        dsO().forEach((o, i) => veO(o, w0, h0, t, i));
        // logo: vẽ vào đúng chỗ (dưới thanh bên nên không thấy) rồi chép sang khung vẽ nhỏ trong thanh bên
        if (logoImg && logoCv) {
            const r = veO({ img: logoImg, ma: 'nguyen-tu', toc: 0.06 }, w0, h0, t, 0);
            if (r) {
                const p = rd.getPixelRatio(), cw = Math.round(r.width * p), ch = Math.round(r.height * p);
                if (logoCv.width !== cw) { logoCv.width = cw; logoCv.height = ch; }
                logoCtx.clearRect(0, 0, cw, ch);
                logoCtx.drawImage(cv, Math.round(r.left * p), Math.round(r.top * p), cw, ch, 0, 0, cw, ch);
                rd.setScissor(r.left, h0 - r.bottom, r.width, r.height); rd.clear();   // xoá bản vẽ tạm dưới thanh bên
            }
        }
    }
    function chay() {
        if (raf || giam) return;
        const buoc = () => { raf = 0; if (document.hidden || loi) return; try { veMot(); } catch (e) { tat(e); return; } raf = requestAnimationFrame(buoc); };
        raf = requestAnimationFrame(buoc);
    }
    function tat(e) {
        loi = true; console.warn('Biểu tượng 3D tắt, dùng ảnh cũ:', e);
        H.classList.remove('vlx-3d'); if (cv) cv.remove(); if (logoCv) logoCv.remove();
    }
    window.VLXBT = { veMot, _mo: () => mo };

    (async () => {
        try {
            await thuVien(); T = window.THREE;
            khoiTao();
            const gltf = await new Promise((ok, no) => new T.GLTFLoader().load('ui-assets/agents-3d/agents.glb?v=1', ok, undefined, no));
            dungMoHinh(gltf);
            logoImg = document.querySelector('.vlx-nav .vlx-hieu img');
            if (logoImg) { logoCv = document.createElement('canvas'); logoCv.className = 'vlx-logo-3d'; logoCv.setAttribute('aria-hidden', 'true'); logoCtx = logoCv.getContext('2d'); logoImg.after(logoCv); }
            H.classList.add('vlx-3d');
            veMot(); chay();
        } catch (e) { tat(e); }
    })();
})();
