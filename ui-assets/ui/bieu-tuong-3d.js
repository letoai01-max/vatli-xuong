/* =====================================================================================
   ui-assets/ui/bieu-tuong-3d.js - BIỂU TƯỢNG AGENT BẰNG KHỐI 3D THẬT, GẮN TRONG Ô          [27/12/2026, bản 7]
   Nạp bởi dieu-hanh.js khi trang rảnh. Mô hình: ui-assets/agents-3d/agents.glb (dựng bằng dung_agent_glb.py).
   [27/12/2026, bản 5] BIỂU TƯỢNG GẮN CHẶT VÀO Ô: bỏ lớp phủ toàn màn hình. Mỗi khối được vẽ MỘT lần thành hình trong suốt rồi đặt
   vào một <canvas> nằm ngay trong ô (cạnh ảnh webp cũ), nên cuộn trang hay ô nhấc lên thì trình duyệt dời cả hai cùng lúc, không trễ.
   Chỉ nguyên tử trung tâm là khung WebGL sống, cũng nằm hẳn trong ô của nó.
   [27/12/2026, bản 6] Nguyên tử trung tâm VÀ logo góc trên bên trái quay tròn tại chỗ, GIAY_MOT_VONG giây một vòng. 10 biểu tượng agent vẫn đứng yên. Đổi tốc độ: sửa GIAY_MOT_VONG (số lớn hơn = chậm hơn).
   [27/12/2026, bản 7] QUAY MƯỢT: vẽ theo đúng nhịp màn hình (bỏ trần 30 khung/giây), góc quay tính theo mốc thời gian của khung hình;
   logo có khung WebGL riêng (trước đây chép hình từ nguyên tử lớn sang canvas 2D nhỏ, trình duyệt phải kéo ảnh về CPU mỗi khung nên giật).
   Hai nguyên tử vẽ ở LUỒNG RIÊNG (nguyen-tu-worker.js): trang bận việc khác vẫn quay đều. Trình duyệt không hỗ trợ thì vẽ ngay tại đây.
   Máy yếu: tự giảm độ nét của nguyên tử lớn (tối đa hai nấc) để giữ nhịp.
   Ảnh webp cũ vẫn giữ chỗ (chỉ trong suốt) để bố cục, nút bấm, rê chuột không đổi.
   Bản 4: vật liệu kính phát sáng ở kinh-holo.js (không cần đèn, bản đồ môi trường); 
   chỉ vẽ khi đang hiện trên màn hình.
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
    const GIAY_MOT_VONG = 10;               // nguyên tử và logo: 10 giây quay hết một vòng
    const BIEN_DO = 0.42;                   // chỉ dùng khi dựng ảnh/phim (_anh)
    const NOI = 1.5;                        // vẽ rộng hơn ô ảnh 50% để quầng sáng và bệ không bị cắt
    const GOC_NGHI = { 'khao-thi': -0.3, video: -0.55, 'bao-ve': -0.22, 'giao-an': -0.12, hsg: 0.12, 'thu-thap': -0.2, 'e-learning': -0.3 };       // góc đẹp nhất của từng khối
    const maTuAnh = img => { const m = /icons-3d\/([a-z-]+)\.webp/.exec(img.getAttribute('src') || ''); return m ? (m[1] === 'logo' ? 'nguyen-tu' : m[1]) : ''; };

    let T, K, rd, tho = null, cvTam = null, guiCuoi = '', rdLogo = null, rongTam = 0, net = 1, cham = 0, dem = 0, cv, sc, cam, mo = {}, logoCv = null, logoImg = null, tamImg = null, tamHien = false, logoHien = false, raf = 0, truoc = 0, t0 = performance.now(), loi = false, nghe = [];

    const MAU_AG = { 'kho-chung': '#A78BFA', 'khao-thi': '#38BDF8', 'giao-an': '#34D399', hsg: '#FBBF24', 'thu-thap': '#22D3EE', stem: '#2DD4BF',
        'bao-ve': '#818CF8', meta: '#FB923C', 'nghien-cuu': '#F472B6', video: '#F87171', 'e-learning': '#A3E635', 'nguyen-tu': '#35B9E9' };
    // tên vật liệu trong agents.glb → vật liệu kính phát sáng; trả [vật liệu, độ sáng đường cạnh]
    function vatLieu(m, ma) {
        const ten = (m.name || '').replace(/[._]\d+$/, ''), ag = MAU_AG[ma], goc = '#' + m.color.clone().convertLinearToSRGB().getHexString();
        if (ten === 'toi_be') return [K.kinh(ag, { giua: 0.07, mep: 0.4, vien: 0.6, bong: 0.18 }), 0];
        if (ma === 'meta' && /^mau/.test(ten)) return [K.sang(ag, { i: 0.95, trang: 0.15 }), 0];
        if (ten === 'sau_vien') return [K.kinh(ag, { giua: 0.05, mep: 0.6, vien: 1.0, bong: 0.3 }), 0.28];
        if (/^sau/.test(ten)) return [K.kinh(ag, { giua: 0.07, mep: 0.62, vien: 0.95, bong: 0.42, mu: 2.6 }), 0.3];
        if (/^mau/.test(ten)) return [K.kinh(ag, { giua: 0.2, mep: 0.72, vien: 1.15, bong: 0.6 }), 0.5];
        if (ten === 'man') return [K.kinh('#0b2a1c', { giua: 0.86, mep: 0.95, vien: 0.5, bong: 0.55, lechMau: 0, mauVien: ag }), 0.5];   // màn hình tối của agent E-learning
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
    const KIEU = '.vlx-o-3d{position:absolute;pointer-events:none;max-width:none;display:none}html.vlx-3d .vlx-o-3d{display:block}' +
        'html.vlx .vlx-vong .vlx-lop-3d{position:absolute;inset:auto;left:50%;top:46%;width:' + 33 * NOI + '%;height:auto;aspect-ratio:1;transform:translate(-50%,-50%);z-index:auto;pointer-events:none}' +
        'html.vlx-3d .vlx-chon-ag button,html.vlx-3d .vlx-ag-dau{position:relative}' +
        'html.vlx-3d .vlx-the>a,html.vlx-3d .vlx-chon-ag button,html.vlx-3d .vlx-ag-dau{overflow:hidden;overflow:clip}';      // khối và quầng sáng nằm trọn trong ô
    const tiLe = () => Math.min(devicePixelRatio || 1, 2);
    function khoiTao() {
        const k = document.createElement('style'); k.textContent = KIEU; document.head.appendChild(k);
        cv = document.createElement('canvas'); cv.className = 'vlx-lop-3d'; cv.setAttribute('aria-hidden', 'true');
        rd = new T.WebGLRenderer({ canvas: cv, antialias: true, alpha: true });
        rd.setPixelRatio(1); rd.setClearColor(0x000000, 0);
        sc = new T.Scene();                 // vật liệu tự tính ánh sáng (kinh-holo.js): không cần đèn
        cam = new T.PerspectiveCamera(28, 1, 0.1, 50);
        cv.addEventListener('webglcontextlost', () => tat(new Error('mất ngữ cảnh WebGL')));
    }
    // mở luồng vẽ riêng cho hai nguyên tử; trả false nếu trình duyệt không hỗ trợ hoặc quá 8 giây chưa sẵn sàng
    function moTho(imgLogo) {
        return new Promise(ok => {
            const C = window.HTMLCanvasElement && HTMLCanvasElement.prototype;
            if (!window.Worker || !window.OffscreenCanvas || !C.transferControlToOffscreen) return ok(false);
            let w, xong = false; const het = kq => { if (xong) return; xong = true; clearTimeout(h); if (!kq && w) w.terminate(); ok(kq); }, h = setTimeout(() => het(false), 8000);
            try {
                const c1 = document.createElement('canvas'), c2 = imgLogo ? document.createElement('canvas') : null, u = t => new URL(t, document.baseURI).href;
                c1.width = c1.height = 8; if (c2) c2.width = c2.height = 8;
                const o1 = c1.transferControlToOffscreen(), o2 = c2 && c2.transferControlToOffscreen();
                w = new Worker('ui-assets/ui/nguyen-tu-worker.js?v=8');
                w.onerror = e => { e.preventDefault && e.preventDefault(); if (xong && tho) tat(new Error('luồng vẽ: ' + e.message)); else het(false); };
                w.onmessage = e => {
                    if (e.data.viec === 'san') het({ w, c1, c2 });
                    else if (e.data.viec === 'loi') { if (xong && tho) tat(new Error('luồng vẽ: ' + e.data.ly)); else het(false); }
                };
                w.postMessage({ viec: 'mo', tam: o1, logo: o2, cdn: CDN, glb: u('ui-assets/agents-3d/agents.glb?v=5'), kinh: u('ui-assets/ui/kinh-holo.js?v=4'), pxTam: Math.round(330 * tiLe()), pxLogo: Math.round(52 * tiLe()), giay: GIAY_MOT_VONG, giam, NOI }, o2 ? [o1, o2] : [o1]);
            } catch (e) { het(false); }
        });
    }
    const guiHien = () => { if (tho) tho.postMessage({ viec: 'hien', tam: tamHien && !document.hidden, logo: logoHien && !document.hidden }); };
    // vẽ một khối vào khung vuông px × px của rd; t = null: đứng yên ở góc đẹp nhất; gon: khung sát khối (logo)
    function veKhoi(ma, px, t, gon, rr) {
        rr = rr || rd; if (rr.domElement.width !== px || rr.domElement.height !== px) rr.setSize(px, px, false);
        const x = mo[ma], s = (t || 0) / 1000;
        x.quay.rotation.y = (GOC_NGHI[ma] || 0) + (t === null ? 0 : (s / GIAY_MOT_VONG % 1) * Math.PI * 2);
        x.quay.position.y = 0;
        x.dt.forEach((d, k) => { d.rotation.y = t === null ? k * 2.1 : s * (0.08 + 0.015 * k) * Math.PI * 2 + k * 2.1; });
        const R = Math.max(x.co.y * 0.5, Math.hypot(x.co.x, x.co.z) * 0.5), d = R / Math.sin(T.MathUtils.degToRad(14)) * (ma === 'nguyen-tu' ? 1.02 : 1.12) * (gon ? 1 : NOI);
        cam.aspect = 1; cam.position.set(x.tam.x, x.tam.y + d * 0.3, x.tam.z + d * 0.95); cam.lookAt(x.tam.x, x.tam.y, x.tam.z); cam.updateProjectionMatrix();
        x.g.visible = true; rr.render(sc, cam); x.g.visible = false;
    }
    // hình đứng yên của một khối, nhớ lại theo (mã, cỡ). Quầng sáng là màu cộng (alpha = 0) nên nâng alpha theo độ sáng để giữ quầng.
    const hinh = {};
    function layHinh(ma, px, gon) {
        const khoa = ma + px + (gon ? 'g' : ''); if (hinh[khoa]) return hinh[khoa];
        veKhoi(ma, px, null, gon);
        const g = rd.getContext(), a = new Uint8Array(px * px * 4), c = document.createElement('canvas'), p = c.getContext('2d');
        g.readPixels(0, 0, px, px, g.RGBA, g.UNSIGNED_BYTE, a);
        c.width = c.height = px; const im = p.createImageData(px, px), D = im.data;
        for (let y = 0; y < px; y++) for (let x = 0, i = (px - 1 - y) * px * 4, j = y * px * 4; x < px; x++, i += 4, j += 4) {
            const al = Math.max(a[i], a[i + 1], a[i + 2], a[i + 3]); if (!al) continue;
            D[j] = a[i] * 255 / al; D[j + 1] = a[i + 1] * 255 / al; D[j + 2] = a[i + 2] * 255 / al; D[j + 3] = al;
        }
        p.putImageData(im, 0, 0); return (hinh[khoa] = c);
    }
    function dan(cvO, ma, rong, gon) {      // chép hình vào canvas của ô; cỡ làm tròn lên bội 64 để co giãn cửa sổ không phải vẽ lại liên tục
        const px = Math.min(1024, Math.ceil(rong * tiLe() / 64) * 64), khoa = ma + px;
        if (cvO._k === khoa) return; cvO._k = khoa;
        const h = layHinh(ma, px, gon); cvO.width = cvO.height = px; cvO.getContext('2d').drawImage(h, 0, 0);
    }
    const dat = (el, k, v) => { if (el.style[k] !== v) el.style[k] = v; };
    let theoCo = null;
    // gắn hình vào mọi ô đang hiện; ô đang ẩn (cỡ 0) được gắn khi hiện ra (ResizeObserver báo)
    function gan() {
        if (loi || !rd) return;
        CHON.forEach(([s, maCo]) => document.querySelectorAll(s).forEach(img => {
            const ma = maCo || maTuAnh(img); if (!mo[ma]) return;
            if (!img._theo) { img._theo = 1; theoCo.observe(img); if (img.parentElement) theoCo.observe(img.parentElement); }
            const w = img.offsetWidth, h = img.offsetHeight; if (w < 6) return;
            if (ma === 'nguyen-tu') {
                if (cvTam.previousElementSibling !== img) img.after(cvTam);
                if (tamImg !== img) { tamImg = img; theoMat.disconnect(); theoMat.observe(cvTam); }
                return;
            }
            let o = img._o3d; if (!o || !o.isConnected) { o = img._o3d = document.createElement('canvas'); o.className = 'vlx-o-3d'; o.setAttribute('aria-hidden', 'true'); img.after(o); }
            dat(o, 'left', img.offsetLeft - w * (NOI - 1) / 2 + 'px'); dat(o, 'top', img.offsetTop - h * (NOI - 1) / 2 + 'px'); dat(o, 'width', w * NOI + 'px'); dat(o, 'height', h * NOI + 'px');
            dan(o, ma, w * NOI);
        }));
        veTam();                            // khung WebGL vừa dùng để chụp hình tĩnh: vẽ lại nguyên tử ngay trong cùng lượt
    }
    let theoMat = null;
    function veTam(tg) {                    // tg: mốc thời gian của khung hình (requestAnimationFrame); không có: gan() gọi, đo lại cỡ ô
        if (loi) return;
        if (tg == null) { rongTam = tamImg && cvTam.isConnected ? cvTam.offsetWidth : 0; tg = performance.now(); }
        if (tho) {                          // luồng riêng tự vẽ; ở đây chỉ báo cỡ khi đổi
            const c = rongTam >= 6 ? Math.min(1400, Math.round(rongTam * tiLe())) : 0, l = Math.round(52 * tiLe()), k = c + '/' + l;
            if (c && k !== guiCuoi) { guiCuoi = k; tho.postMessage({ viec: 'co', pxTam: c, pxLogo: l }); }
            return;
        }
        const co = rongTam >= 6 && (tamHien || !raf), t = giam ? null : Math.max(0, tg - t0);
        if (co) veKhoi('nguyen-tu', Math.min(1400, Math.round(rongTam * tiLe() * net)), t);
        if (!logoCv) return;
        const px = Math.round(52 * tiLe());
        if (rdLogo) { if (logoHien || !raf) veKhoi('nguyen-tu', px, t, true, rdLogo); return; }
        if (!co) veKhoi('nguyen-tu', px * 2, t, true);      // dự phòng khi máy không cho mở khung WebGL thứ hai; trang khác Tổng quan: nguyên tử lớn đang ẩn, mượn khung của nó vẽ riêng cho logo
        if (logoCv.width !== px) logoCv.width = logoCv.height = px;
        const p = logoCv.getContext('2d'), n = cv.width, c = co ? n / NOI : n; // khung lớn chừa lề NOI: cắt phần giữa cho sát khối
        p.imageSmoothingQuality = 'high'; p.clearRect(0, 0, px, px); p.drawImage(cv, (n - c) / 2, (n - c) / 2, c, c, 0, 0, px, px);
    }
    function theoDoi() {
        const an = f => (...a) => { if (loi) return; try { f(...a); } catch (e) { tat(e); } };
        theoCo = new ResizeObserver(an(gan)); nghe.push(theoCo);
        theoMat = new IntersectionObserver(an(m => { tamHien = m[m.length - 1].isIntersecting; guiHien(); if (tamHien) chay(); })); nghe.push(theoMat);
        if (logoCv) { const m = new IntersectionObserver(an(ds => { logoHien = ds[ds.length - 1].isIntersecting; guiHien(); if (logoHien) chay(); })); m.observe(logoCv); nghe.push(m); }
        // trang vẽ lại danh sách agent → gắn lại trước khi trình duyệt kịp hiện (không chớp)
        const theoCay = new MutationObserver(an(ds => { if (ds.some(m => [...m.addedNodes].some(n => n.nodeType === 1 && !n.classList.contains('vlx-o-3d') && n !== cvTam && (n.tagName === 'IMG' || n.querySelector('img'))))) gan(); }));
        theoCay.observe(document.body, { childList: true, subtree: true }); nghe.push(theoCay);
        document.addEventListener('visibilitychange', () => { guiHien(); if (!document.hidden) chay(); });
        if (document.fonts && document.fonts.ready) document.fonts.ready.then(an(gan));
    }
    function chay() {
        if (tho || raf || giam || loi || !(tamHien || logoHien)) return;
        const buoc = tg => { raf = 0; if (document.hidden || loi || !(tamHien || logoHien)) return; raf = requestAnimationFrame(buoc);
            const gian = tg - truoc; truoc = tg;
            if (tamHien && tg - t0 > 8000 && gian > 0 && gian < 250 && net > 0.6) {     // 45/90 khung hụt nhịp (dưới khoảng 45 khung/giây) → giảm độ nét một nấc
                dem++; if (gian > 22) cham++;
                if (dem >= 90) { if (cham >= 45) net = net > 0.8 ? 0.75 : 0.6; dem = cham = 0; }
            }
            try { veTam(tg); } catch (e) { tat(e); } };
        raf = requestAnimationFrame(buoc);
    }
    function tat(e) {
        if (loi) return; loi = true; cancelAnimationFrame(raf); nghe.forEach(n => n.disconnect()); console.warn('Biểu tượng 3D tắt, dùng ảnh cũ:', e);
        H.classList.remove('vlx-3d'); if (tho) { tho.terminate(); tho = null; } if (cvTam) cvTam.remove(); if (logoCv) logoCv.remove(); document.querySelectorAll('.vlx-o-3d').forEach(o => o.remove());
    }
    window.VLXBT = { veMot: gan, _tho: () => tho, _mo: () => mo,
        _ve(t, px) { cancelAnimationFrame(raf); raf = 1; veKhoi('nguyen-tu', px, t); return cv.toDataURL('image/png'); },      // kiểm thử độ mượt: một khung tại thời điểm t (mili giây)
        // dựng ảnh / phim (kiem_thu_web/dung_anh.py): một khối, nền trong suốt, u = vị trí trong nhịp đung đưa (-1…1)
        _anh(ma, co, u) {
            loi = true; cancelAnimationFrame(raf); rd.setPixelRatio(1); rd.setSize(co, co, false); rd.clear();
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
            const imgLogo = document.querySelector('.vlx-nav .vlx-hieu img');
            await thuVien(); T = window.THREE; K = window.VLXKINH(T);
            khoiTao();
            const nap = new T.GLTFLoader(); if (window.MeshoptDecoder) nap.setMeshoptDecoder(window.MeshoptDecoder);
            const gltf = await new Promise((ok, no) => nap.load('ui-assets/agents-3d/agents.glb?v=5', ok, undefined, no));
            dungMoHinh(gltf);
            const kq = await moTho(imgLogo); logoImg = imgLogo;      // mở sau khi thư viện và mô hình đã tải: luồng riêng lấy lại từ bộ nhớ đệm, không tải thêm qua mạng
            if (kq) { tho = kq.w; cvTam = kq.c1; cvTam.className = 'vlx-lop-3d'; logoCv = kq.c2; }
            else { cvTam = cv; if (logoImg) logoCv = document.createElement('canvas'); }
            cvTam.setAttribute('aria-hidden', 'true');
            if (logoCv) {
                logoCv.className = 'vlx-logo-3d'; logoCv.setAttribute('aria-hidden', 'true'); logoImg.after(logoCv);
                if (!tho) try { rdLogo = new T.WebGLRenderer({ canvas: logoCv, antialias: true, alpha: true }); rdLogo.setPixelRatio(1); rdLogo.setClearColor(0x000000, 0); logoCv.addEventListener('webglcontextlost', () => tat(new Error('mất ngữ cảnh WebGL của logo'))); }
                catch (e) { rdLogo = null; }
            }
            H.classList.add('vlx-3d');
            theoDoi(); gan(); chay();
        } catch (e) { tat(e); }
    })();
})();
