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
        if (!window.MeshoptDecoder) can.push(napScript(CDN + 'examples/js/libs/meshopt_decoder.js'));   // agents.glb nén meshopt
        await Promise.all(can);
    }
    // ô cần vẽ: [bộ chọn, mã (null = lấy theo tên ảnh), tốc độ quay (vòng/giây)]
    const CHON = [['.vlx-vong button img', null, 0.07], ['.vlx-vong > img', 'nguyen-tu', 0.03], ['.vlx-the .vlx-anh', null, 0.06],
                  ['.vlx-ag-dau img', null, 0.06], ['.vlx-chon-ag img', null, 0.06]];   // quay nhẹ: khoảng 14–17 giây/vòng
    const maTuAnh = img => { const m = /icons-3d\/([a-z-]+)\.webp/.exec(img.getAttribute('src') || ''); return m ? (m[1] === 'logo' ? 'nguyen-tu' : m[1]) : ''; };

    let T, rd, cv, sc, cam, mo = {}, logoCv = null, logoCtx = null, logoImg = null, raf = 0, t0 = performance.now(), loi = false;

    // [27/12/2026, bản 3] PHONG CÁCH KÍNH PHÁT SÁNG: thân khối là kính màu trong suốt (nhìn xuyên chi tiết bên trong), mép khối tự
    // sáng theo góc nhìn (fresnel), điểm nhấn phát sáng, kim loại sáng bóng. Màu lấy theo agent.
    const MAU_AG = { 'kho-chung': '#A78BFA', 'khao-thi': '#38BDF8', 'giao-an': '#34D399', hsg: '#FBBF24', 'thu-thap': '#22D3EE', stem: '#2DD4BF',
        'bao-ve': '#818CF8', meta: '#FB923C', 'nghien-cuu': '#F472B6', video: '#F87171', 'nguyen-tu': '#35B9E9' };
    function vien(m, mau, manh, mu, aMep) {        // thêm ánh sáng mép (fresnel) + mép đục hơn giữa
        m.userData.vien = { mau: new T.Color(mau).convertSRGBToLinear().multiplyScalar(manh), mu, aMep };
        m.onBeforeCompile = sh => {
            const v = m.userData.vien;
            sh.uniforms.uVien = { value: v.mau }; sh.uniforms.uMu = { value: v.mu }; sh.uniforms.uMep = { value: v.aMep };
            sh.fragmentShader = 'uniform vec3 uVien; uniform float uMu; uniform float uMep;\n' + sh.fragmentShader
                .replace('#include <emissivemap_fragment>', '#include <emissivemap_fragment>\n float fr = pow(1.0 - clamp(dot(normalize(normal), normalize(vViewPosition)), 0.0, 1.0), uMu);\n totalEmissiveRadiance += uVien * fr;')
                .replace('gl_FragColor = vec4( outgoingLight, diffuseColor.a );', 'gl_FragColor = vec4( outgoingLight, mix(diffuseColor.a, 1.0, fr * uMep) );');
        };
        m.customProgramCacheKey = () => 'vien';
        return m;
    }
    function vatLieu(m, ma) {
        const ten = (m.name || '').replace(/[._]\d+$/, ''), ag = MAU_AG[ma] || '#35B9E9';
        const vat = (o) => { const n = new T.MeshPhysicalMaterial(Object.assign({ envMap: sc.environment, clearcoat: 1, clearcoatRoughness: 0.06 }, o)); m.dispose(); return n; };
        let n;
        if (/^(mau|sau|toi|may)/.test(ten) && ten !== 'toi_be') {           // thân: kính màu
            const c = new T.Color(ten === 'toi' || ten.startsWith('toi') ? ag : '#' + m.color.clone().convertLinearToSRGB().getHexString());
            c.offsetHSL(0, 0.12, ten.startsWith('sau') || ten.startsWith('toi') ? -0.02 : 0);
            const cl = c.clone().convertSRGBToLinear();
            n = vien(vat({ color: cl, metalness: 0.0, roughness: 0.1, transparent: true, opacity: ten === 'may' ? 0.82 : 0.62,
                emissive: cl.clone().multiplyScalar(0.55), envMapIntensity: 0.7, side: T.FrontSide }), '#' + c.getHexString(), 1.15, 2.8, 0.55);
        } else if (/^(trang|giay)/.test(ten)) {                             // giấy: trắng mờ đục
            n = vien(vat({ color: new T.Color(0xf4f8ff), metalness: 0, roughness: 0.25, transparent: true, opacity: 0.9, emissive: new T.Color(0x1c2433), envMapIntensity: 0.8 }), ag, 0.7, 3.0, 0.4);
        } else if (ten === 'kinh') {                                        // bình, bóng đèn, mặt kính
            n = vien(vat({ color: m.color, metalness: 0, roughness: 0.04, transparent: true, opacity: 0.2, envMapIntensity: 1.0, depthWrite: false, side: T.DoubleSide }), ag, 1.0, 2.4, 0.7);
        } else if (ten === 'vang') {
            n = vien(vat({ color: new T.Color('#ffc53d').convertSRGBToLinear(), metalness: 1, roughness: 0.14, envMapIntensity: 1.2, emissive: new T.Color('#4a2e00') }), '#ffb800', 0.9, 2.8, 0);
        } else if (ten.startsWith('kim')) {
            n = vien(vat({ color: new T.Color('#dfe8f4').convertSRGBToLinear(), metalness: 1, roughness: 0.16, envMapIntensity: 1.1 }), ag, 0.6, 3.0, 0);
        } else if (ten === 'proton' || ten === 'notron') {
            const c = ten === 'proton' ? '#ff6b5a' : '#4fb9ff';
            n = vien(vat({ color: new T.Color(c).convertSRGBToLinear(), metalness: 0.1, roughness: 0.1, transparent: true, opacity: 0.85, emissive: new T.Color(c).convertSRGBToLinear().multiplyScalar(0.25), envMapIntensity: 1.4 }), c, 1.6, 2.2, 0.6);
        } else if (ten === 'toi_be') {                                      // bệ: kính tối mờ
            n = vien(vat({ color: new T.Color('#101a30').convertSRGBToLinear(), metalness: 0.3, roughness: 0.15, transparent: true, opacity: 0.88, envMapIntensity: 0.6 }), ag, 0.9, 3.2, 0.3);
        } else {                                                            // điểm nhấn phát sáng
            n = m; n.emissiveIntensity = ma === 'nguyen-tu' ? 0.75 : ({ vien_be: 1.6, chia_be: 1.0 }[ten] ?? 1.35); n.envMap = sc.environment; n.envMapIntensity = 0.8;
        }
        return n;
    }
    let _tq = null;
    function texQuang() {
        if (_tq) return _tq;
        const c = document.createElement('canvas'); c.width = c.height = 128; const g = c.getContext('2d'), r = g.createRadialGradient(64, 64, 0, 64, 64, 64);
        r.addColorStop(0, 'rgba(255,255,255,0.9)'); r.addColorStop(0.4, 'rgba(255,255,255,0.3)'); r.addColorStop(0.85, 'rgba(255,255,255,0)'); r.addColorStop(1, 'rgba(255,255,255,0)');
        g.fillStyle = r; g.fillRect(0, 0, 128, 128); _tq = new T.CanvasTexture(c); return _tq;
    }
    function dungMoHinh(gltf) {
        const goc = gltf.scene;
        const theoMa = {};
        goc.children.slice().forEach(o => {
            const m = /^([a-z]+(?:-[a-z]+)?)_(.+)$/.exec(o.name); if (!m) return;
            (theoMa[m[1]] = theoMa[m[1]] || []).push([o, m[2]]);
        });
        Object.keys(theoMa).forEach(ma => {
            const g = new T.Group(), quay = new T.Group(); g.add(quay);
            theoMa[ma].forEach(([o, hau]) => { (hau.startsWith('mh') ? quay : g).add(o); if (o.isMesh) { if (!o.geometry.attributes.normal) o.geometry.computeVertexNormals(); o.material = vatLieu(o.material, ma); } });
            const hop = new T.Box3().setFromObject(g), tam = hop.getCenter(new T.Vector3()), co = hop.getSize(new T.Vector3());
            if (ma !== 'nguyen-tu') {                // quầng sáng màu agent dưới bệ (cộng sáng, không ghi chiều sâu)
                const q = new T.Mesh(new T.PlaneGeometry(1.55, 1.55), new T.MeshBasicMaterial({ map: texQuang(), color: new T.Color(MAU_AG[ma]).convertSRGBToLinear(), transparent: true, opacity: 0.6, blending: T.AdditiveBlending, depthWrite: false, toneMapped: false }));
                q.rotation.x = -Math.PI / 2; q.position.y = -0.1; q.renderOrder = -1; g.add(q);
            }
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
        rd.outputEncoding = T.sRGBEncoding; rd.toneMapping = T.ACESFilmicToneMapping; rd.toneMappingExposure = 1.1;
        rd.setScissorTest(true); rd.setClearColor(0x000000, 0);
        sc = new T.Scene();
        const pm = new T.PMREMGenerator(rd); sc.environment = pm.fromScene(new T.RoomEnvironment(), 0.04).texture; pm.dispose();
        sc.add(new T.HemisphereLight(0xe3f2ff, 0x1a2a44, 0.9));
        const k = new T.DirectionalLight(0xffffff, 1.6); k.position.set(-3, 5, 4); sc.add(k);
        const f = new T.DirectionalLight(0xbcd7ff, 0.45); f.position.set(4, 1.5, 3); sc.add(f);   // đèn phụ làm dịu bóng
        const v = new T.DirectionalLight(0x5fc8ff, 1.4); v.position.set(2, 3, -5); sc.add(v);   // đèn viền xanh phía sau tách khối khỏi nền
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
        const x = mo[o.ma], nhanh = o.img.closest(':hover') ? 1.6 : 1;
        x.g.visible = true;
        x.quay.rotation.y = giam ? 0.5 : (t / 1000) * o.toc * nhanh * Math.PI * 2 + i * 0.9;
        x.dt.forEach((d, k) => { d.rotation.y = giam ? k * 2.1 : (t / 1000) * (0.25 + 0.04 * k) * Math.PI * 2 + k * 2.1; });
        // khung hình theo hình cầu bao (khối quay nên chiều ngang thay đổi): không cắt đỉnh, không cắt cạnh
        const R = Math.max(x.co.y * 0.5, Math.hypot(x.co.x, x.co.z) * 0.5) * 1.0, nua = T.MathUtils.degToRad(14), d = R / Math.sin(Math.min(nua, Math.atan(Math.tan(nua) * r.width / r.height))) * (o.ma === 'nguyen-tu' ? 1.12 : 0.98);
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
            const r = veO({ img: logoImg, ma: 'nguyen-tu', toc: 0.04 }, w0, h0, t, 0);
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
            const nap = new T.GLTFLoader(); if (window.MeshoptDecoder) nap.setMeshoptDecoder(window.MeshoptDecoder);
            const gltf = await new Promise((ok, no) => nap.load('ui-assets/agents-3d/agents.glb?v=3', ok, undefined, no));
            dungMoHinh(gltf);
            logoImg = document.querySelector('.vlx-nav .vlx-hieu img');
            if (logoImg) { logoCv = document.createElement('canvas'); logoCv.className = 'vlx-logo-3d'; logoCv.setAttribute('aria-hidden', 'true'); logoCtx = logoCv.getContext('2d'); logoImg.after(logoCv); }
            H.classList.add('vlx-3d');
            veMot(); chay();
        } catch (e) { tat(e); }
    })();
})();
