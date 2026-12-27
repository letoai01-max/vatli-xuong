/* =====================================================================================
   ui-assets/kho-chung-3d/kc3d.js – BỘ MÁY 3D "KHO CHUNG VẬT LÍ" (holographic glass)          [27/12/2026]
   Thư viện dùng chung cho Kho chung (Apps Script) và trang xưởng. Cần three.js r128 + GLTFLoader + RoomEnvironment
   + meshopt_decoder (tự nạp từ jsDelivr nếu chưa có). Mô hình: kho-chung-3d.glb (dung_kc_glb.py).

   API
     KC3D.cauHinh({ goc: 'https://…/ui-assets/kho-chung-3d/' })      // nơi đặt GLB (mặc định: cùng thư mục với kc3d.js)
     KC3D.san()                    → Promise<boolean>   (false: không WebGL / không tải được → nơi gọi giữ giao diện 2D)
     KC3D.tao(ma, { trangThai })   → bản sao mô hình (THREE.Object3D) để thêm vào cảnh của nơi gọi; có .datTrangThai(tt), .datCot([0..1]),
                                     .capNhat(giay) (gọi mỗi khung hình), .huy()
     KC3D.gan(phanTu, ma, opts)    → vẽ mô hình vào đúng ô của phần tử HTML (một khung WebGL dùng chung, cắt theo ô); trả về như tao()
     KC3D.MA                       → danh sách mã: loi-ai, agent, may-chu, kho-du-lieu, dieu-phoi, kiem-dinh, phan-tich, ket-noi

   TRẠNG THÁI (đề xuất mục 4): running (xanh dương, clip chức năng chạy) · success (xanh lá, loé ngắn rồi ổn định) ·
     warning (vàng cam, sáng nhẹ, không nhấp nháy) · error (đỏ, DỪNG clip, giữ mô hình) · idle/paused (xám, dừng clip) ·
     sync (tím, chạy dòng dữ liệu). Không có trạng thái thật thì là idle: không bao giờ tự diễn "đang chạy".
   Quay trang trí: chỉ trục <ma>_quay, rất chậm (~40 giây/vòng). prefers-reduced-motion: không quay, không clip, vẫn đổi màu.
   ===================================================================================== */
(function () {
    'use strict';
    if (window.KC3D) return;
    const CDN = 'https://cdn.jsdelivr.net/npm/three@0.128.0/';
    const giam = !!(window.matchMedia && matchMedia('(prefers-reduced-motion: reduce)').matches);
    const tuDuong = (document.currentScript && document.currentScript.src || '').replace(/[^/]*$/, '');
    const CH = { goc: tuDuong, glb: 'kho-chung-3d.glb?v=2', vongQuay: 40 };
    const MA = ['loi-ai', 'agent', 'may-chu', 'kho-du-lieu', 'dieu-phoi', 'kiem-dinh', 'phan-tich', 'ket-noi'];
    const MAU_TT = { running: '#3b9bff', success: '#34d399', warning: '#f5a524', error: '#ff4d6a', idle: '#8a9bb4', paused: '#8a9bb4', sync: '#b48cff' };
    const CHAY_CLIP = { running: 1, sync: 1 };
    const LAC = { 'dieu-phoi': 0.5, 'kiem-dinh': 0.55, 'phan-tich': 0.45 };   // mô hình dẹt: lắc nhẹ ±góc (rad) thay vì quay tròn, để luôn thấy mặt trước
    let T, nen = null, goc = null, hoan = null, dangNap = null;

    function napScript(src) {
        return new Promise((ok, loi) => { const s = document.createElement('script'); s.src = src; s.async = false; s.onload = ok; s.onerror = () => loi(new Error('Không tải được ' + src.split('/').pop())); document.head.appendChild(s); });
    }
    function coWebGL() { try { const c = document.createElement('canvas'); return !!(c.getContext('webgl2') || c.getContext('webgl')); } catch (e) { return false; } }

    // ---------- vật liệu kính pha lê [27/12 v2] ----------
    // Kính KHÔNG tán xạ (màu khuếch tán gần đen) nên đèn không phủ lớp xám đục; độ trong thấp ở giữa mặt, đặc dần và sáng màu
    // ở mép theo góc nhìn (Fresnel); phản chiếu sắc nét dải đèn studio → cảm giác pha lê. Vẽ cả mặt sau để thấy độ dày khối kính.
    function vien(m, mau, manh, mu, a0) {
        m.userData.vien = { mau: new T.Color(mau).convertSRGBToLinear().multiplyScalar(manh), mu, a0 };
        m.onBeforeCompile = sh => {
            const v = m.userData.vien;
            sh.uniforms.uVien = { value: v.mau }; sh.uniforms.uMu = { value: v.mu }; sh.uniforms.uA0 = { value: v.a0 };
            sh.fragmentShader = 'uniform vec3 uVien; uniform float uMu; uniform float uA0;\n' + sh.fragmentShader
                .replace('#include <emissivemap_fragment>', '#include <emissivemap_fragment>\n float fr = pow(1.0 - abs(dot(normalize(normal), normalize(vViewPosition))), uMu);\n totalEmissiveRadiance += uVien * fr;')
                .replace('gl_FragColor = vec4( outgoingLight, diffuseColor.a );', uA0OK);
        };
        m.customProgramCacheKey = () => 'kc3d-v2-' + (a0 >= 0 ? 'k' : 'd');
        return m;
    }
    const uA0OK = 'float aK = uA0 >= 0.0 ? clamp(uA0 + (1.0 - uA0) * fr + dot(outgoingLight, vec3(0.12)), 0.0, 1.0) : diffuseColor.a;\n gl_FragColor = vec4( outgoingLight, aK );';
    function vatLieu(m, env) {
        const ten = (m.name || '').replace(/[._]\d+$/, '');
        const P = o => new T.MeshPhysicalMaterial(Object.assign({ envMap: env, name: ten }, o));
        if (ten.startsWith('kinh')) {
            const c = m.color.clone(), cs = '#' + c.clone().convertLinearToSRGB().getHexString();
            const mong = ten === 'kinh_mat' || ten === 'kinh_quet';
            return vien(P({ color: c.clone().multiplyScalar(0.04), metalness: 0, roughness: 0.03, clearcoat: 0.35, clearcoatRoughness: 0.02,
                emissive: c.clone().multiplyScalar(mong ? 0.16 : 0.32), envMapIntensity: 1.0, reflectivity: 0.45,
                transparent: true, depthWrite: false, side: T.DoubleSide }), cs, mong ? 1.6 : 2.4, 3.2, mong ? 0.04 : 0.07);
        }
        if (ten === 'kim') return P({ color: new T.Color('#8a9cb3').convertSRGBToLinear(), metalness: 1, roughness: 0.05, envMapIntensity: 1.25 });
        if (ten === 'vang') return P({ color: new T.Color('#e6c68a').convertSRGBToLinear(), metalness: 1, roughness: 0.08, envMapIntensity: 1.4 });
        if (ten === 'toi_be') return P({ color: new T.Color('#04060b').convertSRGBToLinear(), metalness: 0.2, roughness: 0.04, envMapIntensity: 0.45, clearcoat: 1, clearcoatRoughness: 0.02 });
        if (ten === 'trang') return P({ color: new T.Color(0xf4f8ff), roughness: 0.2, envMapIntensity: 1 });
        const n = m.clone(); n.name = ten; n.envMap = env; n.envMapIntensity = 0.6;
        if (ten === 'nhan') { n.toneMapped = false; n.color.multiplyScalar(0.4); }   // điểm nhấn neon: giữ màu bão hoà
        n.userData.goc = { mau: m.color.clone(), phat: m.emissive.clone() };
        return n;
    }
    // Môi trường phản chiếu: phòng studio tối, vài dải đèn mềm (trắng ấm, lam lạnh) → kim loại và kính có vệt sáng sắc nét trên nền sâu.
    function moiTruong(rd) {
        const sc = new T.Scene(); sc.background = new T.Color('#05070c');
        const hop = new T.BoxGeometry(1, 1, 1);
        const den = (mau, cuong, x, y, z, sx, sy, sz) => { const m = new T.Mesh(hop, new T.MeshBasicMaterial({ color: new T.Color(mau).multiplyScalar(cuong) })); m.position.set(x, y, z); m.scale.set(sx, sy, sz); sc.add(m); };
        den('#ffffff', 2.6, 0, 6, 0, 8, 0.1, 1.6);          // dải trần
        den('#fff3e0', 2.2, -6, 1.5, 1, 0.1, 3, 0.8);        // hộp đèn trái ấm
        den('#cfe9ff', 2.2, 6, 1, -1, 0.1, 2.5, 1.6);          // hộp đèn phải lạnh
        den('#7cc8ff', 2.5, 0, 0.6, -6, 6, 0.25, 0.1);     // vệt lam phía sau (viền)
        den('#ffffff', 0.8, 0, -4, 3, 4, 0.1, 1);            // hắt đáy nhẹ
        den('#0d1a30', 1, 0, -6, 0, 20, 0.1, 20);          // sàn tối ánh lam
        const pm = new T.PMREMGenerator(rd), e = pm.fromScene(sc, 0.02).texture; pm.dispose(); hop.dispose();
        return e;
    }
    let texQuang = null;
    function quangSang() {                                   // quầng sáng tròn mờ sau mô hình (cộng màu, không đục)
        if (texQuang) return texQuang;
        const c = document.createElement('canvas'); c.width = c.height = 128; const g = c.getContext('2d');
        const r = g.createRadialGradient(64, 64, 0, 64, 64, 64); r.addColorStop(0, 'rgba(255,255,255,0.55)'); r.addColorStop(0.35, 'rgba(255,255,255,0.18)'); r.addColorStop(1, 'rgba(255,255,255,0)');
        g.fillStyle = r; g.fillRect(0, 0, 128, 128); texQuang = new T.CanvasTexture(c); return texQuang;
    }

    // ---------- nạp thư viện + GLB (một lần) ----------
    function san() {
        if (hoan) return hoan;
        hoan = (async () => {
            if (!coWebGL()) return false;
            try {
                if (!window.THREE) await napScript(CDN + 'build/three.min.js');
                const can = [];
                if (!THREE.GLTFLoader) can.push(napScript(CDN + 'examples/js/loaders/GLTFLoader.js'));
                if (!THREE.RoomEnvironment) can.push(napScript(CDN + 'examples/js/environments/RoomEnvironment.js'));
                if (!window.MeshoptDecoder) can.push(napScript(CDN + 'examples/js/libs/meshopt_decoder.js'));
                await Promise.all(can);
                T = window.THREE;
                const nap = new T.GLTFLoader(); nap.setMeshoptDecoder(window.MeshoptDecoder);
                const g = await new Promise((ok, no) => nap.load(CH.goc + CH.glb, ok, undefined, no));
                goc = { canh: g.scene, clip: g.animations, extras: (g.parser && g.parser.json && g.parser.json.extras) || {} };
                return true;
            } catch (e) { console.warn('KC3D: không dùng được 3D –', e.message || e); return false; }
        })();
        return hoan;
    }

    // ---------- bản sao mô hình có trạng thái ----------
    function tao(ma, opts, env) {
        if (!goc) throw new Error('KC3D chưa sẵn sàng');
        const mau = goc.canh.getObjectByName(ma); if (!mau) throw new Error('Không có mô hình ' + ma);
        const o = mau.clone(true);
        const matCache = new Map();
        o.traverse(x => { if (x.isMesh) { if (!matCache.has(x.material)) matCache.set(x.material, vatLieu(x.material, env)); x.material = matCache.get(x.material); } });
        o.position.set(0, 0, 0);
        const quay = o.getObjectByName(ma + '_quay');
        const mixer = new T.AnimationMixer(o);
        const hd = goc.clip.filter(c => c.name.split(':')[0] === ma).map(c => { const a = mixer.clipAction(c); a.setLoop(T.LoopRepeat); a.play(); a.paused = true; return a; });
        const nhan = [], loi = [];
        o.traverse(x => { if (x.isMesh && x.material.name === 'nhan') nhan.push(x.material); if (x.isMesh && x.material.name === 'loi') loi.push(x.material); });
        const quang = new T.Sprite(new T.SpriteMaterial({ map: quangSang(), blending: T.AdditiveBlending, depthWrite: false, transparent: true, opacity: 0.0, toneMapped: false }));
        const hopGoc = new T.Box3().setFromObject(o);                       // khung của mô hình, tính TRƯỚC khi thêm quầng sáng
        quang.name = ma + '_quang'; quang.renderOrder = -1; o.add(quang); o.userData.hop = hopGoc;
        { const h = hopGoc, tm = h.getCenter(new T.Vector3()), co = h.getSize(new T.Vector3()); quang.position.set(tm.x, tm.y + co.y * 0.05, tm.z - co.z * 0.6); quang.scale.setScalar(Math.max(co.x, co.y) * 1.35); }
        const cot = ((goc.extras.cot || {}).cot || []).map(n => o.getObjectByName(n)).filter(Boolean);
        let tt = 'idle', loe = 0, t0 = performance.now() / 1000 - (opts && opts.pha != null ? opts.pha : Math.random()) * CH.vongQuay;
        const uniq = a => Array.from(new Set(a));
        function datTrangThai(moi) {
            moi = MAU_TT[moi] ? moi : 'idle';
            if (moi === 'success' && tt !== 'success') loe = 1.2;     // loé xác nhận ngắn
            tt = moi;
            const c = new T.Color(MAU_TT[tt]).convertSRGBToLinear();
            uniq(nhan).forEach(m => { m.emissive.copy(tt === 'idle' || tt === 'paused' ? m.userData.goc.phat.clone().multiplyScalar(0.45) : c.clone().multiplyScalar(0.85)); m.color.copy((tt === 'idle' || tt === 'paused' ? m.userData.goc.mau : c).clone().multiplyScalar(0.3)); });
            quang.material.color.copy(c); quang.material.opacity = tt === 'idle' || tt === 'paused' ? 0.18 : tt === 'error' ? 0.35 : 0.42;
            if (tt === 'idle' || tt === 'paused') quang.material.color.set('#6fb8ff');
            uniq(loi).forEach(m => { m.emissiveIntensity = tt === 'running' || tt === 'sync' ? 1.4 : tt === 'error' ? 0.15 : 0.45; });
            hd.forEach(a => { a.paused = giam || !CHAY_CLIP[tt]; });       // error / idle / warning: dừng clip, giữ tư thế
        }
        function datCot(ds) {                                              // chỉ dùng số liệu thật; không có → cột phẳng
            cot.forEach((c, k) => { const v = ds && ds[k] != null ? Math.max(0.04, Math.min(1, ds[k])) : 0.04; c.scale.set(1, v * 0.85, 1); });
        }
        function capNhat(dt) {
            const bay = performance.now() / 1000;
            if (!giam && quay) quay.rotation.y = LAC[ma] ? LAC[ma] * Math.sin(((bay - t0) / CH.vongQuay) * Math.PI * 2) : ((bay - t0) / CH.vongQuay) * Math.PI * 2;
            mixer.update(giam ? 0 : dt);
            const nhip = (tt === 'running' || tt === 'sync') && !giam ? 0.25 * Math.sin(bay * 2.4) : 0;
            uniq(loi).forEach(m => { m.emissiveIntensity = (tt === 'running' || tt === 'sync' ? 1.35 : tt === 'error' ? 0.15 : 0.45) + nhip + (loe > 0 ? loe : 0); });
            if (loe > 0) { loe = Math.max(0, loe - dt); uniq(nhan).forEach(m => { m.emissiveIntensity = 1 + loe * 1.5; }); }
        }
        function huy() {
            mixer.stopAllAction(); mixer.uncacheRoot(o);
            matCache.forEach(m => m.dispose());                            // geometry dùng chung với bản gốc: không huỷ
            if (o.parent) o.parent.remove(o);
        }
        datTrangThai(opts && opts.trangThai); datCot(opts && opts.cot);
        Object.assign(o.userData, { kc3d: true, ma });
        o.datTrangThai = datTrangThai; o.datCot = datCot; o.capNhat = capNhat; o.huy = huy; o.trangThai = () => tt;
        return o;
    }

    // ---------- vẽ vào ô HTML (một khung WebGL dùng chung) ----------
    function lopNen() {
        if (nen) return nen;
        const cv = document.createElement('canvas'); cv.className = 'kc3d-lop'; cv.setAttribute('aria-hidden', 'true');
        cv.style.cssText = 'position:fixed;inset:0;width:100vw;height:100vh;pointer-events:none;z-index:' + (CH.zIndex || 24);
        document.body.appendChild(cv);
        const rd = new T.WebGLRenderer({ canvas: cv, antialias: true, alpha: true });
        rd.setPixelRatio(Math.min(devicePixelRatio || 1, 2)); rd.setSize(innerWidth, innerHeight, false);
        rd.outputEncoding = T.sRGBEncoding; rd.toneMapping = T.ACESFilmicToneMapping; rd.toneMappingExposure = 1.15;
        rd.setScissorTest(true); rd.setClearColor(0, 0);
        const sc = new T.Scene(), env = moiTruong(rd);
        sc.add(new T.HemisphereLight(0xe3f2ff, 0x0b1426, 0.35));
        const k = new T.DirectionalLight(0xffffff, 0.9); k.position.set(-3, 5, 4); sc.add(k);
        const v = new T.DirectionalLight(0x5fc8ff, 1.3); v.position.set(2, 3, -5); sc.add(v);
        const cam = new T.PerspectiveCamera(28, 1, 0.1, 50);
        nen = { cv, rd, sc, env, cam, o: [], raf: 0, lan: performance.now() };
        addEventListener('resize', () => rd.setSize(innerWidth, innerHeight, false));
        document.addEventListener('visibilitychange', () => { if (!document.hidden) chay(); });
        return nen;
    }
    function chay() {
        if (!nen || nen.raf) return;
        const buoc = () => {
            nen.raf = 0; if (document.hidden) return;
            const bay = performance.now(), dt = Math.min(0.1, (bay - nen.lan) / 1000); nen.lan = bay;
            const { rd, sc, cam } = nen, w0 = innerWidth, h0 = innerHeight;
            rd.setScissor(0, 0, w0, h0); rd.setViewport(0, 0, w0, h0); rd.clear();
            nen.o = nen.o.filter(x => x.el.isConnected || (x.o.huy(), false));
            nen.o.forEach(x => {
                x.o.capNhat(dt);
                const r = x.el.getBoundingClientRect();
                if (r.width < 6 || r.bottom < 0 || r.top > h0 || r.right < 0 || r.left > w0 || getComputedStyle(x.el).visibility === 'hidden') return;
                x.o.visible = true;
                const R = x.R, nua = T.MathUtils.degToRad(14), d = R / Math.sin(Math.min(nua, Math.atan(Math.tan(nua) * r.width / r.height))) * 1.02;
                cam.aspect = r.width / r.height; cam.position.set(x.tam.x, x.tam.y + d * 0.3, x.tam.z + d * 0.95); cam.lookAt(x.tam); cam.updateProjectionMatrix();
                const y = h0 - r.bottom; rd.setViewport(r.left, y, r.width, r.height); rd.setScissor(r.left, y, r.width, r.height);
                rd.render(sc, cam); x.o.visible = false;
            });
            if (nen.o.length) nen.raf = requestAnimationFrame(buoc);
        };
        nen.raf = requestAnimationFrame(buoc);
    }
    function gan(el, ma, opts) {
        const n = lopNen(), o = tao(ma, opts, n.env);
        o.visible = false; n.sc.add(o);
        const hop = o.userData.hop, tam = hop.getCenter(new T.Vector3()), co = hop.getSize(new T.Vector3());
        n.o.push({ el, o, tam, R: Math.max(co.y * 0.5, Math.hypot(co.x, co.z) * 0.5) });
        const huyGoc = o.huy; o.huy = () => { n.o = n.o.filter(x => x.o !== o); huyGoc(); };
        chay();
        return o;
    }

    window.KC3D = {
        MA, MAU_TT,
        cauHinh(o) { Object.assign(CH, o || {}); },
        san,
        tao(ma, opts, env) { return tao(ma, opts, env); },
        gan,
        moiTruong(rd) { return moiTruong(rd); },
        vatLieuVien: vien,
        _nen: () => nen                                                  // cho kiểm thử
    };
})();
