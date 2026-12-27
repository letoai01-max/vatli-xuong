/* =====================================================================================
   ui-assets/ui/quy-trinh-3d.js - PHÂN HỆ 03 · QUY TRÌNH 3D                         [27/12/2026]
   Nạp bởi dieu-hanh.js khi mở phân hệ (không tải khi mở trang). Đọc ui-assets/workflows-3d/danh_muc.json và mô hình .glb
   dựng bằng dung_glb.py. Thư viện: three.js r128 (jsDelivr), GLTFLoader, OrbitControls; kinh-holo.js.

   TRẠNG THÁI THẬT, KHÔNG GIẢ LẬP (đề án D.3, F.1):
   - Trạm sáng / chuyển động CHỈ khi workflow gắn với trạm có lượt đang chạy trên GitHub Actions.
   - Nhiều trạm dùng chung một workflow (theo_buoc): trạm đang sáng = số bước GitHub báo (x/y bước). Không có số bước thì
     sáng cả nhóm trạm và ghi rõ "GitHub chưa báo số bước".
   - Trạm không có workflow (chạy trên Apps Script) không bao giờ sáng.
   - [27/12/2026, bản 4] Vật liệu kính phát sáng (kinh-holo.js). Mô hình trạm chỉ đung đưa nhẹ quanh mặt trước (một nhịp 18 giây; trạm
     đang chạy 9 giây, biên độ lớn hơn), không quay trọn vòng. Màu vòng, độ sáng và hạt dữ liệu vẫn chỉ đổi theo trạng thái thật.
   Không có WebGL / không tải được thư viện / màn hẹp: hiện ảnh dựng sẵn (ui-assets/fallbacks) và danh sách trạm, đủ thông tin.
   Giảm chuyển động (prefers-reduced-motion) hoặc bỏ chọn "Hoạt ảnh": đứng yên, vẫn đổi màu theo trạng thái.
   ===================================================================================== */
(function () {
    'use strict';
    const CDN = 'https://cdn.jsdelivr.net/npm/three@0.128.0/';
    const GOC = 'ui-assets/workflows-3d/', DU_PHONG = 'ui-assets/fallbacks/';
    const esc = s => String(s == null ? '' : s).replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
    const giam = !!(window.matchMedia && matchMedia('(prefers-reduced-motion: reduce)').matches);
    const NHAN = { chay: 'Đang chạy', cho: 'Đang chờ', loi: 'Lỗi gần đây', xong: 'Xong (24 giờ)', qua: 'Đã qua trong lượt', nghi: 'Không hoạt động', khong: 'Chưa có dữ liệu GitHub' };
    const CHIP = { chay: 'chay', cho: 'cho', loi: 'loi', xong: 'xong', qua: 'xong', nghi: 'huy', khong: 'huy' };
    let X = null, DM = null, el = null, chonCanh = '', chonTram = 0, R = null, dungLai = true, che3D = null;

    function napScript(src) {
        return new Promise((ok, loi) => {
            const s = document.createElement('script'); s.src = src; s.async = false;
            const h = setTimeout(() => loi(new Error('Tải thư viện 3D quá lâu')), 15000);
            s.onload = () => { clearTimeout(h); ok(); }; s.onerror = () => { clearTimeout(h); loi(new Error('Không tải được ' + src.split('/').pop())); };
            document.head.appendChild(s);
        });
    }
    let napThuVien = null;
    function thuVien() {
        if (!napThuVien) napThuVien = (async () => {
            if (!window.THREE) await napScript(CDN + 'build/three.min.js');
            await Promise.all([!THREE.GLTFLoader && napScript(CDN + 'examples/js/loaders/GLTFLoader.js'), !THREE.OrbitControls && napScript(CDN + 'examples/js/controls/OrbitControls.js'),
                !window.VLXKINH && napScript('ui-assets/ui/kinh-holo.js?v=4')].filter(Boolean));   // biểu tượng 3D có thể đã nạp sẵn
        })().catch(e => { napThuVien = null; throw e; });
        return napThuVien;
    }
    function coWebGL() { try { const c = document.createElement('canvas'); return !!(window.WebGLRenderingContext && (c.getContext('webgl2') || c.getContext('webgl'))); } catch (e) { return false; } }

    // ---------------- trạng thái từng trạm từ lượt chạy thật ----------------
    function trangThai(canh, DL) {
        const runs = DL.runs || [], bay = Date.now();
        const cua = w => runs.filter(r => w === '*' || r.wf === w);
        const ds = canh.tram.map(t => {
            if (!t.wf.length) return { st: 'khong' };
            if (t.wf[0] === '*') { const n = runs.filter(r => X.nhom(r) === 'chay').length; return { st: n ? 'chay' : 'nghi', dem: n }; }
            const rs = [].concat(...t.wf.map(cua)).sort((a, b) => new Date(b.bd) - new Date(a.bd));
            const dang = rs.find(r => X.nhom(r) === 'chay'), cho = rs.find(r => X.nhom(r) === 'cho'), cuoi = rs.find(r => ['xong', 'loi', 'can'].indexOf(X.nhom(r)) >= 0);
            if (dang) return { st: 'chay', run: dang };
            if (cho) return { st: 'cho', run: cho };
            if (cuoi && bay - new Date(cuoi.cn) < 864e5) return { st: X.nhom(cuoi) === 'xong' ? 'xong' : 'loi', run: cuoi };
            return { st: 'nghi', run: cuoi || null };
        });
        // theo_buoc: các trạm chung một workflow đang chạy → trạm sáng theo số bước GitHub báo
        const nhomBuoc = {};
        canh.tram.forEach((t, i) => { if (t.theo_buoc && ds[i].st === 'chay' && ds[i].run) (nhomBuoc[ds[i].run.id] = nhomBuoc[ds[i].run.id] || []).push(i); });
        Object.keys(nhomBuoc).forEach(id => {
            const cac = nhomBuoc[id], j = DL.jobs && DL.jobs[id];
            if (!j || !j.buoc.length) { cac.forEach(i => { ds[i].ghi = 'GitHub chưa báo số bước: sáng cả nhóm trạm của lượt này'; }); return; }
            const k = Math.min(cac.length - 1, Math.floor(j.xong / j.buoc.length * cac.length));
            cac.forEach((i, n) => { ds[i].buoc = j; if (n < k) ds[i].st = 'qua'; else if (n > k) ds[i].st = 'cho'; });
        });
        return ds;
    }
    function tomTatCanh(canh, DL) {
        const ds = trangThai(canh, DL);
        if (ds.some(x => x.st === 'chay')) return 'chay';
        if (ds.some(x => x.st === 'loi')) return 'loi';
        if (ds.some(x => x.st === 'cho')) return 'cho';
        if (ds.every(x => x.st === 'khong')) return 'khong';
        return ds.some(x => x.st === 'xong') ? 'xong' : 'nghi';
    }

    // ---------------- khung giao diện ----------------
    function dungKhung() {
        el.innerHTML = '<div class="vlx-o-dau"><h3>Dây chuyền xử lí</h3><span class="vlx-nguon">trạng thái từ GitHub Actions · mô hình GLB dựng bằng mã</span>' +
            '<label class="vlx-nguon" style="margin-left:auto"><input type="checkbox" data-hoat ' + (giam ? '' : 'checked') + '> Hoạt ảnh</label></div>' +
            '<div class="vlx-qt-chon" role="group" aria-label="Chọn quy trình"></div>' +
            '<div class="vlx-qt-khung"><div class="vlx-qt-canh" aria-label="Cảnh 3D của quy trình (dùng danh sách trạm bên cạnh để đọc thông tin)"></div><aside class="vlx-qt-panel" aria-live="polite"></aside></div>' +
            '<p class="vlx-chu-thich">Kéo để xoay, cuộn hoặc chụm hai ngón để phóng to, bấm vào trạm hoặc nhãn để xem chi tiết. Trạm chỉ sáng và chuyển động khi tác vụ gắn với trạm đang chạy thật.</p>';
        el.querySelector('.vlx-qt-chon').addEventListener('click', e => { const b = e.target.closest('button[data-canh]'); if (b) moCanh(b.dataset.canh); });
        el.querySelector('.vlx-qt-panel').addEventListener('click', e => {
            const b = e.target.closest('button[data-tram]'); if (b) { chonTram = +b.dataset.tram; vePanel(); veNhan(); }
            if (e.target.closest('[data-mo-3d]')) { che3D = '3d'; moCanh(chonCanh, true); }
        });
        el.querySelector('[data-hoat]').addEventListener('change', () => { if (R) { R.can = true; R._tr = 0; } chay(); });
    }
    function veNutCanh() {
        const DL = X.DL, o = el.querySelector('.vlx-qt-chon');
        o.innerHTML = DM.canh.map(c => { const s = tomTatCanh(c, DL); return '<button type="button" data-canh="' + c.ma + '" aria-pressed="' + (c.ma === chonCanh) + '" style="--m:' + c.mau + '">' + esc(c.ten) + ' <span class="vlx-chip ' + CHIP[s] + '">' + NHAN[s] + '</span></button>'; }).join('');
    }
    function vePanel() {
        const c = DM.canh.find(x => x.ma === chonCanh); if (!c) return;
        const ds = trangThai(c, X.DL), t = c.tram[chonTram], s = ds[chonTram] || { st: 'khong' }, p = el.querySelector('.vlx-qt-panel');
        const r = s.run, j = s.buoc || (r && X.DL.jobs && X.DL.jobs[r.id]);
        const tienDo = s.st === 'chay' && j && j.buoc.length ? 'bước ' + j.xong + '/' + j.buoc.length + (j.dang ? ': ' + esc(j.dang) : '') : s.st === 'chay' && s.dem != null ? s.dem + ' lượt đang chạy' : s.ghi ? esc(s.ghi) : '–';
        p.innerHTML = '<h4>' + (chonTram + 1) + '. ' + esc(t.ten) + '</h4><p>' + esc(t.mo) + '</p>' +
            '<p><span class="vlx-chip ' + CHIP[s.st] + '">' + NHAN[s.st] + '</span></p>' +
            '<dl><dt>Đầu vào</dt><dd>' + esc(t.vao) + '</dd><dt>Thực hiện</dt><dd>' + esc(t.lam) + '</dd><dt>Đầu ra</dt><dd>' + esc(t.ra) + '</dd>' +
            '<dt>Tác vụ</dt><dd>' + (t.wf.length ? t.wf[0] === '*' ? 'mọi workflow của xưởng' : t.wf.map(w => esc(X.tenWf(w))).join(', ') : 'chạy trên Apps Script (không có trên GitHub)') + '</dd>' +
            '<dt>Tiến độ</dt><dd>' + tienDo + '</dd>' +
            (r ? '<dt>Lượt gần nhất</dt><dd>' + esc(X.tenWf(r.wf)) + ' · ' + new Date(r.bd).toLocaleString('vi-VN', { hour: '2-digit', minute: '2-digit', day: '2-digit', month: '2-digit' }) + ' · <a href="' + esc(r.url) + '" target="_blank" rel="noopener">nhật kí ↗</a></dd>' : '') +
            (s.st === 'loi' ? '<dt>Lỗi</dt><dd>Lượt gần nhất kết thúc lỗi. Mở nhật kí để xem bước hỏng.</dd>' : '') + '</dl>' +
            '<ul class="vlx-qt-ds" aria-label="Các trạm của quy trình">' + c.tram.map((x, i) => '<li><button type="button" data-tram="' + i + '" aria-pressed="' + (i === chonTram) + '"><span class="so">' + (i + 1) + '</span>' + esc(x.ten) + ' <span class="vlx-chip ' + CHIP[(ds[i] || {}).st || 'khong'] + '" style="margin-left:auto">' + NHAN[(ds[i] || {}).st || 'khong'] + '</span></button></li>').join('') + '</ul>' +
            (che3D === 'anh' && coWebGL() ? '<p><button type="button" class="vlx-nut-nho" data-mo-3d>Mở cảnh 3D tương tác</button></p>' : '');
    }

    // ---------------- cảnh 3D ----------------
    function huyCanh() {
        if (!R) return;
        cancelAnimationFrame(R.raf); R.ro.disconnect();
        R.sc.traverse(o => { if (o.geometry) o.geometry.dispose(); if (o.material) [].concat(o.material).forEach(m => { Object.values(m).forEach(v => { if (v && v.isTexture) v.dispose(); }); m.dispose(); }); });
        R.rd.dispose(); R.rd.forceContextLoss && R.rd.forceContextLoss();
        R = null;
    }
    function hienAnh(c, ly) {
        huyCanh(); che3D = 'anh';
        const k = el.querySelector('.vlx-qt-canh');
        k.innerHTML = '<img class="du-phong" src="' + DU_PHONG + c.ma + '.webp" alt="Ảnh dựng sẵn của quy trình ' + esc(c.ten) + '"><div class="goc">' + esc(ly) + '</div>';
    }
    async function moCanh(ma, ep) {
        const c = DM.canh.find(x => x.ma === ma) || DM.canh[0];
        if (c.ma !== chonCanh) chonTram = 0;
        chonCanh = c.ma; veNutCanh(); vePanel();
        const hep = innerWidth < 720;
        if (!coWebGL()) return hienAnh(c, 'Thiết bị không hỗ trợ WebGL: hiện ảnh dựng sẵn, thông tin trạm ở danh sách bên cạnh.');
        if (hep && !ep && che3D !== '3d') { hienAnh(c, 'Màn hẹp: hiện ảnh để tiết kiệm pin. Bấm "Mở cảnh 3D tương tác" nếu cần.'); vePanel(); return; }
        const k = el.querySelector('.vlx-qt-canh');
        k.innerHTML = '<div class="goc">Đang tải mô hình…</div>';
        try { await thuVien(); } catch (e) { return hienAnh(c, e.message + ': hiện ảnh dựng sẵn.'); }
        if (chonCanh !== c.ma) return;
        try { await dungCanh(c, k); che3D = '3d'; } catch (e) { console.warn('Quy trình 3D:', e); hienAnh(c, 'Không dựng được cảnh 3D (' + e.message + '): hiện ảnh dựng sẵn.'); }
        vePanel();
    }
    function dungCanh(c, k) {
        return new Promise((ok, loi) => {
            huyCanh();
            const T = window.THREE, W = () => k.clientWidth || 800, H = () => k.clientHeight || 520;
            const rd = new T.WebGLRenderer({ antialias: true, alpha: true, preserveDrawingBuffer: true });
            rd.setPixelRatio(Math.min(devicePixelRatio || 1, 1.75)); rd.setSize(W(), H());
            rd.domElement.setAttribute('aria-hidden', 'true');
            const sc = new T.Scene(), cam = new T.PerspectiveCamera(38, W() / H(), 0.1, 200);
            const K = window.VLXKINH(T);      // vật liệu tự tính ánh sáng: không cần đèn, bóng đổ, bản đồ môi trường
            new T.GLTFLoader().load(GOC + c.tep + '?v=' + (DM.phien_ban || 1), g => {
                if (chonCanh !== c.ma) { rd.dispose(); return; }
                const goc = g.scene; sc.add(goc);
                const tram = c.tram.map((t, i) => ({ be: goc.getObjectByName('tram_' + i + '_be'), vong: goc.getObjectByName('tram_' + i + '_vong'), mh: goc.getObjectByName('tram_' + i + '_mh'), sang: goc.getObjectByName('tram_' + i + '_sang') }));
                const luoiMesh = []; goc.traverse(o => { if (o.isMesh) luoiMesh.push(o); });
                luoiMesh.forEach(o => {
                    const vl = (o.material && o.material.name) || '', ten = o.name; o.material.dispose();
                    if (!/luoi/.test(ten)) o.geometry = K.phap(o.geometry);
                    if (/^san/.test(ten)) K.phu(o, K.kinh('#16375c', { giua: 0.34, mep: 0.5, vien: 0.35, bong: 0.05, lechMau: 0 }));
                    else if (/luoi/.test(ten)) o.material = K.sang('#1d4f7d', { i: 0.35, trang: 0 });
                    else if (/vien_san/.test(ten)) o.material = K.sang(c.mau, { i: 0.8, trang: 0.2 });
                    else if (/_be$/.test(ten)) { K.phu(o, K.kinh('#4f8fd0', { giua: 0.16, mep: 0.6, vien: 0.7, bong: 0.3 })); K.canh(o, c.mau, 0.5); }
                    else if (/_dia$/.test(ten)) o.material = K.sang(c.mau, { i: 0.12, trang: 0 });
                    else if (/_vong$|_sang$/.test(ten)) o.material = K.sang(c.mau, { i: 0.6, trang: 0.45 });
                    else if (/^bang/.test(ten)) { K.phu(o, K.kinh('#5aa9e6', { giua: 0.1, mep: 0.55, vien: 0.6, bong: 0.3 })); K.canh(o, '#4f9fdc', 0.28); }
                    else if (/giay/.test(vl)) { K.phu(o, K.kinh('#bfe0ff', { giua: 0.34, mep: 0.8, vien: 0.8, bong: 0.45, lechMau: 0 })); K.canh(o, '#cfe8ff', 0.5); }
                    else if (/kinh/.test(vl)) K.phu(o, K.kinh(c.mau, { giua: 0.1, mep: 0.7, vien: 1.4, bong: 1 }));
                    else { K.phu(o, K.kinh(c.mau, { giua: 0.24, mep: 0.8, vien: 1.2, bong: 0.8 })); K.canh(o, c.mau, 0.6); }       // thân máy: kính màu của quy trình
                });
                tram.forEach((t, i) => { [t.be, t.vong, t.mh, t.sang, goc.getObjectByName('tram_' + i + '_dia')].forEach(o => { if (o) o.userData.tram = i; }); t.tam = t.be ? new T.Box3().setFromObject(t.be).getCenter(new T.Vector3()) : new T.Vector3(); });
                k.textContent = '';
                tram.forEach(t => {                    // [27/12/2026] trục quay riêng của từng trạm (đỉnh hình đã mang toạ độ thế giới)
                    const ds = [t.mh, t.sang].filter(Boolean); if (!ds.length) return;
                    t.dinh = Math.max(...ds.map(o => new T.Box3().setFromObject(o).max.y));
                    t.truc = new T.Group(); t.truc.position.set(t.tam.x, 0, t.tam.z); goc.add(t.truc);
                    ds.forEach(o => { o.parent.remove(o); o.position.set(-t.tam.x, 0, -t.tam.z); t.truc.add(o); });
                    t.truc.scale.setScalar(1.6); t.truc.position.y = -0.36 * 0.6;                   // phóng quanh mặt bệ (y = 0,36)
                    t.dinh = 0.36 + (t.dinh - 0.36) * 1.6;
                    const ch = new T.Mesh(new T.CylinderGeometry(1.0, 0.76, 2.3, 48, 1, true), K.chum(c.mau, 0.2)); ch.position.set(t.tam.x, 1.53, t.tam.z); ch.userData.phu = true; goc.add(ch); t.chum = ch.material;
                    const q = K.quang(c.mau, 0.3); q.position.set(t.tam.x, 1.0, t.tam.z); q.scale.setScalar(3.4); goc.add(q); t.quang = q.material;
                });
                const hop = new T.Box3().setFromObject(goc), tam = hop.getCenter(new T.Vector3()), co = hop.getSize(new T.Vector3());
                tam.y = 0.6;
                const ngang = Math.tan(T.MathUtils.degToRad(19)) * (W() / H()), xa = Math.max((co.x / 2) / ngang, (co.z / 2) / Math.tan(T.MathUtils.degToRad(19)), 7) * 0.93;
                cam.position.set(tam.x + xa * 0.04, tam.y + xa * 0.56, tam.z + xa * 0.82); cam.lookAt(tam);
                const dk = new T.OrbitControls(cam, rd.domElement); dk.target.copy(tam); dk.enableDamping = true; dk.dampingFactor = 0.08;
                dk.minDistance = xa * 0.45; dk.maxDistance = xa * 1.6; dk.minPolarAngle = 0.25; dk.maxPolarAngle = 1.32; dk.enablePan = true; dk.screenSpacePanning = true; dk.update();
                // nhãn HTML
                const nhan = c.tram.map((t, i) => { const d = document.createElement('button'); d.type = 'button'; d.className = 'nhan-tram'; d.textContent = (i + 1) + '. ' + t.ten; d.tabIndex = -1; d.onclick = () => { chonTram = i; vePanel(); veNhan(); }; k.appendChild(d); return d; });
                const goi = document.createElement('div'); goi.className = 'goc'; goi.textContent = 'Kéo xoay · cuộn phóng · bấm trạm'; k.appendChild(goi);
                const hat = [], hinh = new T.BoxGeometry(0.16, 0.1, 0.16);
                R = { T, K, rd, sc, cam, dk, goc, tram, nhan, k, c, hat, hinh, ds: [], can: true, raf: 0, ro: null, t0: performance.now() };
                k.prepend(rd.domElement);
                R.ro = new ResizeObserver(() => { rd.setSize(W(), H()); cam.aspect = W() / H(); cam.updateProjectionMatrix(); R.can = true; chay(); }); R.ro.observe(k);
                dk.addEventListener('change', () => { R.can = true; chay(); });
                // chọn trạm bằng chuột
                const ray = new T.Raycaster(), v = new T.Vector2(); let xuong = null;
                rd.domElement.addEventListener('pointerdown', e => { xuong = [e.clientX, e.clientY]; });
                rd.domElement.addEventListener('pointerup', e => {
                    if (!xuong || Math.hypot(e.clientX - xuong[0], e.clientY - xuong[1]) > 5) return;
                    const b = rd.domElement.getBoundingClientRect(); v.set((e.clientX - b.left) / b.width * 2 - 1, -(e.clientY - b.top) / b.height * 2 + 1);
                    ray.setFromCamera(v, cam); const h = ray.intersectObjects(goc.children, true).find(x => x.object.userData.tram != null && !x.object.isLineSegments);
                    if (h) { chonTram = h.object.userData.tram; vePanel(); veNhan(); }
                });
                apTrangThai(); chay(); ok();
            }, undefined, e => loi(new Error('không tải được ' + c.tep)));
        });
    }
    function apTrangThai() {
        if (!R) return;
        const T = R.T, ds = trangThai(R.c, X.DL), L = h => new T.Color(h).convertSRGBToLinear(), mauCanh = L(R.c.mau);
        R.ds = ds;
        const MAU = { chay: mauCanh, cho: L('#F4B740'), loi: L('#FB7185'), xong: L('#34D399'), qua: L('#34D399'), nghi: L('#5b84ad'), khong: L('#46617f') };
        R.tram.forEach((t, i) => {
            const s = ds[i].st, m = MAU[s];
            if (t.vong) { t.vong.material.color.copy(m); t.vong.material.emissive.copy(m); t.vong.material.emissiveIntensity = s === 'chay' ? 1.3 : s === 'nghi' || s === 'khong' ? 0.3 : 0.9; }
            if (t.sang && s !== 'chay') t.sang.position.y = 0;      // x, z giữ độ lệch về trục quay
            if (t.sang) { t.sang.material.emissive.copy(mauCanh); t.sang.material.emissiveIntensity = s === 'chay' ? 1.3 : s === 'khong' ? 0.35 : 0.6; }
            if (t.chum) { t.chum.uniforms.uI.value = s === 'chay' ? 0.5 : s === 'khong' ? 0.06 : 0.14; t.quang.uniforms.uI.value = s === 'chay' ? 0.5 : s === 'khong' ? 0.06 : 0.16; }     // chùm sáng mạnh chỉ ở trạm đang chạy thật
        });
        const ich = ds.findIndex(x => x.st === 'chay');
        if (ich < 0) { R.hat.forEach(m => { R.sc.remove(m); m.material.dispose(); }); R.hat.length = 0; }   // hết lượt chạy: không để sót hạt dữ liệu
        veNhan(); R.can = true; chay();
    }
    function veNhan() {
        if (!R) return;
        const T = R.T, b = R.k.getBoundingClientRect();
        R.nhan.forEach((d, i) => {
            const tr = R.tram[i]; if (!tr.tam) return;
            const p = new T.Vector3(tr.tam.x, (tr.dinh || 1.2) + 0.25, tr.tam.z).project(R.cam);
            const nua = d.offsetWidth / 2 + 6; d.style.left = Math.max(nua, Math.min(b.width - nua, (p.x + 1) / 2 * b.width)) + 'px'; d.style.top = ((1 - p.y) / 2 * b.height) + 'px';
            const s = (R.ds[i] || {}).st; d.dataset.st = s === 'chay' ? 'chay' : s === 'loi' ? 'loi' : '';
            if (i === chonTram) d.setAttribute('data-chon', ''); else d.removeAttribute('data-chon');
        });
    }
    function hoat() { const o = el && el.querySelector('[data-hoat]'); return !giam && (!o || o.checked); }
    function chay() { if (R && !R.raf && !dungLai) R.raf = requestAnimationFrame(khung); }
    function khung(t) {
        if (!R) return;
        R.raf = 0;
        const T = R.T, dang = R.ds.map((x, i) => x.st === 'chay' ? i : -1).filter(i => i >= 0), dong = hoat() && dang.length > 0, quay = hoat();
        const dt = Math.min(0.05, ((t - (R._tr || t)) / 1000)); R._tr = t;
        R.tram.forEach((tr, i) => {                        // đung đưa nhẹ; pha tích luỹ nên đổi trạng thái không bị giật
            if (!tr.truc) return; const ch = R.ds[i] && R.ds[i].st === 'chay';
            if (quay) { tr.pha = (tr.pha == null ? i * 0.9 : tr.pha) + dt * Math.PI * 2 / (ch ? 9 : 18); tr.bd = (tr.bd || 0.3) + ((ch ? 0.5 : 0.3) - (tr.bd || 0.3)) * Math.min(1, dt * 2); }
            tr.truc.rotation.y = -0.15 + (tr.bd || 0.3) * Math.sin(tr.pha == null ? 0 : tr.pha);
        });
        if (dong) {
            const nhip = (Math.sin(t / 420) + 1) / 2;
            dang.forEach(i => {
                const tr = R.tram[i];
                if (tr.vong) tr.vong.material.emissiveIntensity = 0.9 + 0.5 * nhip;
                if (tr.sang) tr.sang.position.y = 0.05 * Math.sin((t - R.t0) / 380);   // phần phát sáng của trạm đang chạy nhấp nhô tại chỗ
            });
            // hạt dữ liệu chạy trên băng chuyền ra khỏi trạm đang chạy
            if (!R._lan || t - R._lan > 650) {
                R._lan = t;
                dang.forEach(i => {
                    if (!R.tram[i + 1]) return;
                    const m = new T.Mesh(R.hinh, R.K.sang(R.c.mau, { i: 1.3, trang: 0.8 }));
                    const pa = R.tram[i].tam.clone(), pb = R.tram[i + 1].tam.clone();
                    m.userData = { pa, pb, t0: t }; R.sc.add(m); R.hat.push(m);
                });
            }
        }
        for (let i = R.hat.length - 1; i >= 0; i--) {
            const m = R.hat[i], u = (t - m.userData.t0) / 2400;
            if (u >= 1 || !dong) { R.sc.remove(m); m.material.dispose(); R.hat.splice(i, 1); continue; }
            const x = m.userData.pa.x + 1.1 + (m.userData.pb.x - m.userData.pa.x - 2.2) * u;
            m.position.set(x, 0.62, m.userData.pa.z);
        }
        const tat = R.dk.update();
        if (quay || dong || tat || R.can || R.hat.length) { R.rd.render(R.sc, R.cam); veNhan(); }
        R.can = false;
        if (quay || dong || tat || R.hat.length) R.raf = requestAnimationFrame(khung); else R._tr = 0;
    }

    window.VLX3D = {
        async khoiTao(o, ctx) {
            X = ctx; el = o; dungKhung();
            try { const r = await fetch(GOC + 'danh_muc.json?t=' + Date.now()); DM = await r.json(); }
            catch (e) { el.innerHTML = '<p class="vlx-bao canh">Không đọc được danh mục quy trình (ui-assets/workflows-3d/danh_muc.json).</p>'; return; }
            dungLai = false;
            let dau = DM.canh.find(c => tomTatCanh(c, X.DL) === 'chay') || DM.canh[0];
            moCanh(dau.ma);
        },
        capNhat() { if (!DM || !el) return; veNutCanh(); vePanel(); apTrangThai(); },
        tamDung(v) { dungLai = !!v; if (v && R && R.raf) { cancelAnimationFrame(R.raf); R.raf = 0; } else if (!v && R) { R.can = true; chay(); } },
        _anh() { if (!R) return ''; R.rd.render(R.sc, R.cam); return R.rd.domElement.toDataURL('image/png'); },
        _moCanh: moCanh,                    // hai hàm dưới chỉ dùng cho kiểm thử (kiem_thu_web)
        _R: () => R
    };
})();
