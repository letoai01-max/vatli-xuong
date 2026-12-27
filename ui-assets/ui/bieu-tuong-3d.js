/* =====================================================================================
   ui-assets/ui/bieu-tuong-3d.js - BIỂU TƯỢNG AGENT BẰNG KHỐI 3D THẬT, ĐUNG ĐƯA TẠI CHỖ          [27/12/2026, bản 4]
   Nạp bởi dieu-hanh.js khi trang rảnh. Mô hình: ui-assets/agents-3d/agents.glb (dựng bằng dung_agent_glb.py).
   Cách vẽ: MỘT khung WebGL trong suốt phủ màn hình (z-index 24, không nhận chuột), vẽ từng mô hình đúng vào ô của ảnh cũ
   (setScissor), nên chỉ tốn một ngữ cảnh WebGL dù có hơn 20 biểu tượng. Ảnh webp cũ vẫn giữ chỗ (chỉ trong suốt) để bố cục,
   nút bấm, rê chuột không đổi. Logo trong thanh bên được chép sang một khung vẽ nhỏ (thanh bên nằm trên lớp WebGL).
   Bản 4: vật liệu kính phát sáng ở kinh-holo.js (không cần đèn, bản đồ môi trường); khối chỉ đung đưa nhẹ quanh mặt trước nên không
   bao giờ quay cạnh dẹt hay mặt sau ra ngoài; vẽ tối đa 30 khung/giây.
   [27/12/2026, bản 4.1] CHỈ nguyên tử trung tâm quay nhẹ; biểu tượng agent và logo đứng yên ở góc đẹp nhất. Muốn tất cả đung đưa lại: CHI_TAM_QUAY = false.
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
        if (!window.VLXKINH) can.push(napScript('ui-assets/ui/kinh-holo.js?v=4'));
        if (!window.MeshoptDecoder) can.push(napScript(CDN + 'examples/js/libs/meshopt_decoder.js'));   // agents.glb nén meshopt
        await Promise.all(can);
    }
    // ô cần vẽ: [bộ chọn, mã (null = lấy theo tên ảnh)]
    const CHON = [['.vlx-vong button img', null], ['.vlx-vong > img', 'nguyen-tu'], ['.vlx-the .vlx-anh', null], ['.vlx-ag-dau img', null], ['.vlx-chon-ag img', null]];
    const CHU_KI = 18, BIEN_DO = 0.42;      // một nhịp đung đưa 18 giây, lệch tối đa khoảng 24 độ mỗi bên
    const CHI_TAM_QUAY = true;              // true: chỉ nguyên tử trung tâm quay; false: mọi khối đung đưa như bản 4
    const NOI = 1.5;                        // vẽ rộng hơn ô ảnh 50% để quầng sáng và bệ không bị cắt
    const GOC_NGHI = { 'khao-thi': -0.3, video: -0.55, 'bao-ve': -0.22, 'giao-an': -0.12, hsg: 0.12, 'thu-thap': -0.2 };       // góc đẹp nhất của từng khối
    const maTuAnh = img => { const m = /icons-3d\/([a-z-]+)\.webp/.exec(img.getAttribute('src') || ''); return m ? (m[1] === 'logo' ? 'nguyen-tu' : m[1]) : ''; };

    let T, K, rd, cv, sc, cam, mo = {}, logoCv = null, logoCtx = null, logoImg = null, raf = 0, truoc = 0, cuonTruoc = '', t0 = performance.now(), loi = false;

    const MAU_AG = { 'kho-chung': '#A78BFA', 'khao-thi': '#38BDF8', 'giao-an': '#34D399', hsg: '#FBBF24', 'thu-thap': '#22D3EE', stem: '#2DD4BF',
        'bao-ve': '#818CF8', meta: '#FB923C', 'nghien-cuu': '#F472B6', video: '#F87171', 'nguyen-tu': '#35B9E9' };
    // tên vật liệu trong agents.glb → vật liệu kính phát sáng; trả [vật liệu, độ sáng đường cạnh]
    function vatLieu(m, ma) {
        const ten = (m.name || '').replace(/[._]\d+$/, ''), ag = MAU_AG[ma], goc = '#' + m.color.clone().convertLinearToSRGB().getHexString();
        if (ten === 'toi_be') return [K.kinh(ag, { giua: 0.07, mep: 0.4, vien: 0.6, bong: 0.18 }), 0];
        if (ma === 'meta' && /^mau/.test(ten)) return [K.sang(ag, { i: 0.95, trang: 0.15 }), 0];
        if (ten === 'sau_vien') return [K.kinh(ag, { giua: 0.05, mep: 0.6, vien: 1.0, bong: 0.3 }), 0.28];
        if (/^sau/.test(ten)) return [K.kinh(ag, { giua: 0.07, mep: 0.62, vien: 0.95, bong: 0.42, mu: 2.6 }), 0.3];
        if (/^mau/.test(ten)) return [K.kinh(ag, { giua: 0.2, mep: 0.72, vien: 1.15, bong: 0.6 }), 0.5];
        if (ten === 'may') return [K.kinh(ag, { giua: 0.12, mep: 0.75, vien: 1.3, bong: 0.7 }), 0];
        if (/^(trang|giay)/.test(ten)) return [K.kinh('#cfe6ff', { giua: 0.42, mep: 0.85, vien: 0.8, bong: 0.4, lechMau: 0 }), 0.35];
        if (ten === 'kinh') return [K.kinh(ag, { giua: 0.07, mep: 0.62, vien: 1.5, bong: 1, mu: 2.4 }), 0];
        if (ten === 'vang') return [K.kim('#ffbe2e', { vien: 0.8, mauVien: '#fff0a8' }), 0];
        if (/^toi/.test(ten)) return [K.kim('#5b6f96', { mauVien: ag }), 0];
        if (/^kim/.test(ten)) return [K.kim('#cfdcee', { mauVien: ag }), 0];
        if (ten === 'proton') return [K.kinh('#ff6a8b', { giua: 0.55, mep: 0.95, vien: 1.2, bong: 1, lechMau: 0.06 }), 0];
        if (ten === 'notron') return [K.kinh('#4fb9ff', { giua: 0.55, mep: 0.95, vien: 1.2, bong: 1 }), 0];
        if (ten === 'chia_be') return [K.sang(ag, { i: 0.55, trang: 0 }), 0];
        if (ten === 'vien_be') return [K.sang(ag, { i: 1.3, trang: 0.7 }), 0];
        return [K.sang(ten === 'nhan' && m.emissive && m.emissive.r + m.emissive.g + m.emissive.b > 0 ? mauPhat(m) : goc, { i: 1.15, trang: 0.55 }), 0];
    }
    function mauPhat(m) { const e = m.emissive.clone(), k = Math.max(e.r, e.g, e.b, 1e-3); return '#' + e.multiplyScalar(1 / k).convertLinearToSRGB().getHexString(); }
    function dungMoHinh(gltf) {
        const goc = gltf.scene;
        const theoMa = {};
        goc.children.slice().forEach(o => {
            const m = /^([a-z]+(?:-[a-z]+)?)_(.+)$/.exec(o.name); if (!m) return;
            (theoMa[m[1]] = theoMa[m[1]] || []).push([o, m[2]]);
        });
        Object.keys(theoMa).forEach(ma => {
            const g = new T.Group(), quay = new T.Group(); g.add(quay);
            theoMa[ma].forEach(([o, hau]) => { (hau.startsWith('mh') ? quay : g).add(o); if (o.isMesh) { if (!o.geometry.attributes.normal) o.geometry.computeVertexNormals(); const v = vatLieu(o.material, ma); K.phu(o, v[0]); if (v[1]) K.canh(o, MAU_AG[ma], v[1]); } });
            const hop = new T.Box3().setFromObject(g), tam = hop.getCenter(new T.Vector3()), co = hop.getSize(new T.Vector3());
            if (ma !== 'nguyen-tu') {                // quầng nằm dưới bệ + chùm chiếu từ bệ lên + quầng sau lưng khối
                const q = K.quang(MAU_AG[ma], 0.42, true); q.rotation.x = -Math.PI / 2; q.position.y = -0.1; q.scale.setScalar(2.1); g.add(q);
                const c = new T.Mesh(new T.CylinderGeometry(0.66, 0.5, 1.15, 48, 1, true), K.chum(MAU_AG[ma], 0.26)); c.position.y = 0.575; c.renderOrder = 0; g.add(c);
            }
            const nen = K.quang(MAU_AG[ma], ma === 'nguyen-tu' ? 0.42 : 0.34); nen.position.copy(tam); nen.scale.setScalar(Math.max(co.x, co.y) * 1.7); g.add(nen);
            g.visible = false; sc.add(g);
            const x = { g, quay, tam, co, dt: [] };
            if (ma === 'nguyen-tu') {      // ba electron chạy trên ba quỹ đạo nghiêng (khớp dung_agent_glb.py)
                const vl = K.sang('#8fe6ff', { i: 1.3, trang: 0.9 });
                [0, 1.047, -1.047].forEach((b, i) => {
                    const k = new T.Group(); k.position.set(0, 0.95, 0); k.rotation.set(0.35, 0, b, 'ZYX');
                    const truc = new T.Group(); k.add(truc);
                    const e = new T.Mesh(new T.SphereGeometry(0.075, 20, 14), vl); e.position.set(0.78, 0, 0); const h = K.quang('#6fd8ff', 0.8); h.scale.setScalar(0.5); e.add(h); truc.add(e);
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
        rd.setScissorTest(true); rd.setClearColor(0x000000, 0); rd.autoClear = false;      // các ô vẽ rộng hơn ảnh nên chồng mép nhau: không được xoá lẫn nhau
        sc = new T.Scene();                 // vật liệu tự tính ánh sáng (kinh-holo.js): không cần đèn
        cam = new T.PerspectiveCamera(28, 1, 0.1, 50);
        addEventListener('resize', () => { rd.setSize(innerWidth, innerHeight, false); veMot(); });
        addEventListener('scroll', () => { if (giam) veMot(); }, { passive: true });
        document.addEventListener('visibilitychange', () => { if (!document.hidden) chay(); });
    }
    function dsO() {
        const ds = [];
        CHON.forEach(([s, maCo]) => document.querySelectorAll(s).forEach(img => { const ma = maCo || maTuAnh(img); if (mo[ma]) ds.push({ img, ma }); }));
        return ds;
    }
    function veO(o, w0, h0, t, i) {
        const b = o.img.getBoundingClientRect(), nx = b.width * (NOI - 1) / 2, ny = b.height * (NOI - 1) / 2;
        const r = o.gon ? b : { left: b.left - nx, right: b.right + nx, top: b.top - ny, bottom: b.bottom + ny, width: b.width * NOI, height: b.height * NOI };
        if (b.width < 6 || r.bottom < 0 || r.top > h0 || r.right < 0 || r.left > w0) return null;
        const x = mo[o.ma], s = t / 1000, pha = i * 0.8, yen = giam || (CHI_TAM_QUAY && (o.ma !== 'nguyen-tu' || o.gon));
        x.g.visible = true;
        x.quay.rotation.y = (GOC_NGHI[o.ma] || 0) + (yen ? 0 : BIEN_DO * Math.sin(s * Math.PI * 2 / CHU_KI + pha));
        x.quay.position.y = yen || o.ma === 'nguyen-tu' ? 0 : 0.018 * (1 + Math.sin(s * Math.PI * 2 / 7 + pha));      // nổi nhẹ trên bệ
        x.dt.forEach((d, k) => { d.rotation.y = yen ? k * 2.1 : s * (0.08 + 0.015 * k) * Math.PI * 2 + k * 2.1; });
        // khung hình theo hình cầu bao (khối quay nên chiều ngang thay đổi): không cắt đỉnh, không cắt cạnh
        const R = Math.max(x.co.y * 0.5, Math.hypot(x.co.x, x.co.z) * 0.5) * 1.0, nua = T.MathUtils.degToRad(14), d = R / Math.sin(Math.min(nua, Math.atan(Math.tan(nua) * r.width / r.height))) * (o.ma === 'nguyen-tu' ? 1.02 : 1.12) * (o.gon ? 1 : NOI);
        cam.aspect = r.width / r.height; cam.position.set(x.tam.x, x.tam.y + d * 0.3, x.tam.z + d * 0.95); cam.lookAt(x.tam.x, x.tam.y, x.tam.z); cam.updateProjectionMatrix();
        const y = h0 - r.bottom;
        rd.setViewport(r.left, y, r.width, r.height); rd.setScissor(r.left, y, r.width, r.height);
        rd.clearDepth(); rd.render(sc, cam);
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
            const r = veO({ img: logoImg, ma: 'nguyen-tu', gon: true }, w0, h0, t, 0);
            if (r) {
                const p = rd.getPixelRatio(), cw = Math.round(r.width * p), ch = Math.round(r.height * p);
                if (logoCv.width !== cw) { logoCv.width = cw; logoCv.height = ch; }
                logoCtx.clearRect(0, 0, cw, ch);
                logoCtx.drawImage(cv, Math.round(r.left * p), Math.round(r.top * p), cw, ch, 0, 0, cw, ch);
                rd.setScissor(r.left, h0 - r.bottom, r.width, r.height); rd.clear();   // xoá bản vẽ tạm dưới thanh bên
            }
        }
    }
    // chữ kí vị trí các ô: không đổi và nguyên tử trung tâm đang ngoài màn hình thì khỏi vẽ lại (đỡ tốn pin)
    let kiTruoc = '';
    function khoiVe() {
        if (!CHI_TAM_QUAY) return false;
        let tamHien = false;
        const ki = innerWidth + 'x' + innerHeight + dsO().map(o => { const b = o.img.getBoundingClientRect(); if (o.ma === 'nguyen-tu' && b.width > 5 && b.bottom > -b.height && b.top < innerHeight + b.height) tamHien = true;
            return o.ma + Math.round(b.left * 4) + ',' + Math.round(b.top * 4) + ',' + Math.round(b.width * 4); }).join(';');
        const nhu = ki === kiTruoc; kiTruoc = ki; return nhu && !tamHien;
    }
    function chay() {
        if (raf || giam) return;
        const buoc = tg => { raf = 0; if (document.hidden || loi) return; raf = requestAnimationFrame(buoc);
            const cuon = scrollX + '_' + scrollY; if (tg - truoc < 30 && cuon === cuonTruoc) return; truoc = tg; cuonTruoc = cuon;      // đang cuộn thì vẽ đủ nhịp để khối bám theo ô
            try { if (!khoiVe()) veMot(); } catch (e) { tat(e); } };
        raf = requestAnimationFrame(buoc);
    }
    function tat(e) {
        loi = true; cancelAnimationFrame(raf); console.warn('Biểu tượng 3D tắt, dùng ảnh cũ:', e);
        H.classList.remove('vlx-3d'); if (cv) cv.remove(); if (logoCv) logoCv.remove();
    }
    window.VLXBT = { veMot, _mo: () => mo,
        // dựng ảnh / phim (kiem_thu_web/dung_anh.py): một khối, nền trong suốt, u = vị trí trong nhịp đung đưa (-1…1)
        _anh(ma, co, u) {
            loi = true; cancelAnimationFrame(raf); rd.setPixelRatio(1); rd.setSize(co, co, false); rd.setViewport(0, 0, co, co); rd.setScissor(0, 0, co, co); rd.clear();
            const x = mo[ma], R = Math.max(x.co.y * 0.5, Math.hypot(x.co.x, x.co.z) * 0.5), d = R / Math.sin(T.MathUtils.degToRad(14)) * ({ 'nguyen-tu': 1.04, 'nghien-cuu': 1.24, 'bao-ve': 1.22 }[ma] || 1.14);
            x.g.visible = true; x.quay.position.y = 0; x.quay.rotation.y = (GOC_NGHI[ma] || 0) + BIEN_DO * u; x.dt.forEach((e, k) => { e.rotation.y = (0.6 + 0.12 * k) * (u + 1) * Math.PI + k * 2.1; });
            cam.aspect = 1; cam.position.set(x.tam.x, x.tam.y + d * 0.3, x.tam.z + d * 0.95); cam.lookAt(x.tam); cam.updateProjectionMatrix(); rd.render(sc, cam); x.g.visible = false;
            // quầng sáng là màu cộng (alpha = 0): nâng alpha theo độ sáng để ảnh PNG giữ được quầng
            const g = rd.getContext(), a = new Uint8Array(co * co * 4), c2 = document.createElement('canvas'), p = c2.getContext('2d'); g.readPixels(0, 0, co, co, g.RGBA, g.UNSIGNED_BYTE, a);
            c2.width = c2.height = co; const im = p.createImageData(co, co);
            for (let y = 0; y < co; y++) for (let x1 = 0; x1 < co; x1++) {
                const i = ((co - 1 - y) * co + x1) * 4, j = (y * co + x1) * 4, al = Math.max(a[i], a[i + 1], a[i + 2], a[i + 3]);
                for (let k = 0; k < 3; k++) im.data[j + k] = al ? a[i + k] * 255 / al : 0; im.data[j + 3] = al;
            }
            p.putImageData(im, 0, 0); return c2.toDataURL('image/png');
        } };

    (async () => {
        try {
            await thuVien(); T = window.THREE; K = window.VLXKINH(T);
            khoiTao();
            const nap = new T.GLTFLoader(); if (window.MeshoptDecoder) nap.setMeshoptDecoder(window.MeshoptDecoder);
            const gltf = await new Promise((ok, no) => nap.load('ui-assets/agents-3d/agents.glb?v=4', ok, undefined, no));
            dungMoHinh(gltf);
            logoImg = document.querySelector('.vlx-nav .vlx-hieu img');
            if (logoImg) { logoCv = document.createElement('canvas'); logoCv.className = 'vlx-logo-3d'; logoCv.setAttribute('aria-hidden', 'true'); logoCtx = logoCv.getContext('2d'); logoImg.after(logoCv); }
            H.classList.add('vlx-3d');
            veMot(); chay();
        } catch (e) { tat(e); }
    })();
})();
