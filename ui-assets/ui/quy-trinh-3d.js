/* =====================================================================================
   ui-assets/ui/quy-trinh-3d.js - PHÂN HỆ 03 · QUY TRÌNH 3D                         [27/12/2026]
   Nạp bởi dieu-hanh.js khi mở phân hệ (không tải khi mở trang). Đọc ui-assets/workflows-3d/danh_muc.json và bộ trạm
   dùng chung tram.glb (dựng bằng dung_tram_glb.py). Thư viện: three.js r128 (jsDelivr), GLTFLoader, OrbitControls; kinh-holo.js.

   TRẠNG THÁI THẬT, KHÔNG GIẢ LẬP (đề án D.3, F.1):
   - Trạm sáng / chuyển động CHỈ khi workflow gắn với trạm có lượt đang chạy trên GitHub Actions.
   - Nhiều trạm dùng chung một workflow (theo_buoc): trạm đang sáng = số bước GitHub báo (x/y bước). Không có số bước thì
     sáng cả nhóm trạm và ghi rõ "GitHub chưa báo số bước".
   - Trạm không có workflow (chạy trên Apps Script) không bao giờ sáng.
   - [27/12/2026, bản 5] Dựng lại cảnh: 27 mẫu trạm mới cùng chất lượng với biểu tượng agent, bệ tròn, đường nối cong, xếp so le, khung nhìn
     tự căn vừa ô, nhãn nằm dưới bệ nên không đè nhau. Mỗi "kieu" là một mô hình, trang tự xếp theo danh_muc.json (cột "tep" cũ không dùng nữa).
     Trạm đứng yên; CHỈ trạm đang chạy thật mới đung đưa nhẹ và phát hạt dữ liệu. Không có lượt chạy thì không vẽ liên tục (đỡ tốn pin).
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
                !window.MeshoptDecoder && napScript(CDN + 'examples/js/libs/meshopt_decoder.js'), !window.VLXKINH && napScript('ui-assets/ui/kinh-holo.js?v=4')].filter(Boolean));   // biểu tượng 3D có thể đã nạp sẵn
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
    const KIEU = 'html.vlx .vlx-qt-canh{background:radial-gradient(70% 62% at 50% 56%,#15324f,#0a1626 62%,#08111e)}' +
        '@media(min-width:721px){html.vlx .vlx-qt-canh{height:390px}html.vlx .vlx-qt-panel{max-height:390px;box-sizing:border-box}}' +
        'html.vlx .vlx-qt-canh .nhan-tram{transform:translate(-50%,0);width:max-content;max-width:128px;white-space:normal;text-align:center;line-height:1.3;padding:4px 9px;background:#08111ecc}' +
        'html.vlx .vlx-qt-canh .nhan-tram::before{content:"";display:inline-block;width:7px;height:7px;border-radius:50%;margin-right:6px;vertical-align:1px;background:var(--st,#5b7491)}' +
        '.nhan-tram[data-tt=chay]{--st:#2dd4bf}.nhan-tram[data-tt=cho]{--st:#F4B740}.nhan-tram[data-tt=loi]{--st:#FB7185}.nhan-tram[data-tt=xong],.nhan-tram[data-tt=qua]{--st:#34D399}';
    function dungKhung() {
        if (!document.getElementById('vlx-qt-kieu')) { const k = document.createElement('style'); k.id = 'vlx-qt-kieu'; k.textContent = KIEU; document.head.appendChild(k); }
        el.innerHTML = '<div class="vlx-o-dau"><h3>Dây chuyền xử lí</h3><span class="vlx-nguon">trạng thái từ GitHub Actions · mô hình 3D dựng bằng mã</span>' +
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
    // bộ trạm dùng chung: tải một lần, mỗi cảnh nhân bản các trạm cần
    let khoTram = null;
    function napTram() {
        if (!khoTram) khoTram = new Promise((ok, loi) => {
            const l = new window.THREE.GLTFLoader(); if (window.MeshoptDecoder) l.setMeshoptDecoder(window.MeshoptDecoder);
            l.load(GOC + 'tram.glb?v=' + (DM.phien_ban || 1), g => {
                const o = {}; g.scene.updateMatrixWorld(true);
                g.scene.children.slice().forEach(m => { const x = /^(.+)_mh_([a-z]+)$/.exec(m.name); if (x) (o[x[1]] = o[x[1]] || []).push([m, x[2]]); });
                ok(o);
            }, undefined, () => loi(new Error('không tải được tram.glb')));
        }).catch(e => { khoTram = null; throw e; });
        return khoTram;
    }
    const GOC_TRAM = -0.2, LE = 0.74, CACH = 1.72;      // góc nghỉ của mô hình; độ so le trước–sau; khoảng cách ngang giữa hai trạm
    function vatLieu(K, ten, mau) {                      // tên vật liệu trong tram.glb → [vật liệu, độ sáng đường cạnh]
        if (ten === 'than') return [K.kinh(mau, { giua: 0.22, mep: 0.74, vien: 1.15, bong: 0.6 }), 0.42];
        if (ten === 'phu') return [K.kinh(mau, { giua: 0.34, mep: 0.8, vien: 0.8, bong: 0.4 }), 0.2];
        if (ten === 'giay') return [K.kinh('#cfe6ff', { giua: 0.4, mep: 0.85, vien: 0.8, bong: 0.4, lechMau: 0 }), 0.3];
        if (ten === 'trong') return [K.kinh(mau, { giua: 0.07, mep: 0.62, vien: 1.5, bong: 1, mu: 2.4 }), 0];
        if (ten === 'kim') return [K.kim('#cfdcee', { mauVien: mau }), 0];
        if (ten === 'trang') return [K.sang('#ffffff', { i: 1.0, trang: 0.4 }), 0];
        return [K.sang(mau, { i: 1.15, trang: 0.55 }), 0];
    }
    function sanLuoi(T, mau, rong, sau) {                // sàn: lưới mảnh mờ dần ra mép
        const c = new T.Color(mau), m = new T.ShaderMaterial({
            transparent: true, depthWrite: false, blending: T.CustomBlending, blendEquation: T.AddEquation, blendSrc: T.OneFactor, blendDst: T.OneFactor, blendSrcAlpha: T.ZeroFactor, blendDstAlpha: T.OneFactor,
            extensions: { derivatives: true }, uniforms: { uE: { value: new T.Vector3(c.r, c.g, c.b) }, uK: { value: new T.Vector2(rong / 2, sau / 2) } },
            vertexShader: 'varying vec2 vP; void main(){ vP = position.xy; gl_Position = projectionMatrix*modelViewMatrix*vec4(position,1.); }',
            fragmentShader: 'varying vec2 vP; uniform vec3 uE; uniform vec2 uK; void main(){ vec2 q = vP/.43; vec2 d = abs(fract(q-.5)-.5)/fwidth(q); float l = 1.-min(min(d.x,d.y),1.); float r = length(vP/uK); float m = smoothstep(1.,.25,r); gl_FragColor = vec4(uE*(l*.13+.035)*m, 0.); }'
        });
        const o = new T.Mesh(new T.PlaneGeometry(rong, sau), m); o.rotation.x = -Math.PI / 2; o.position.y = -0.1; o.renderOrder = -4; o.userData.phu = true; return o;
    }
    async function dungCanh(c, k) {
        huyCanh();
        const kho = await napTram(); if (chonCanh !== c.ma) return;
        huyCanh();
        const T = window.THREE, W = () => k.clientWidth || 800, H = () => k.clientHeight || 390;
        const rd = new T.WebGLRenderer({ antialias: true, alpha: true, preserveDrawingBuffer: true });
        rd.setPixelRatio(Math.min(devicePixelRatio || 1, 2)); rd.setSize(W(), H());
        rd.domElement.setAttribute('aria-hidden', 'true');
        const sc = new T.Scene(), cam = new T.PerspectiveCamera(24, W() / H(), 0.1, 200), K = window.VLXKINH(T), goc = new T.Group(), n = c.tram.length; sc.add(goc);
        const them = (o, x, y, z, cha) => { o.position.set(x, y, z); (cha || goc).add(o); return o; };
        goc.add(sanLuoi(T, c.mau, n * CACH + 4.5, 6.4));
        const bien = [[0.001, -0.09], [0.56, -0.09], [0.59, -0.08], [0.605, -0.055], [0.605, -0.035], [0.59, -0.01], [0.56, 0], [0.001, 0]].map(p => new T.Vector2(p[0], p[1]));
        const hinhBe = new T.LatheGeometry(bien, 72), hinhVong = new T.TorusGeometry(0.6, 0.02, 10, 96), hinhTrong = new T.TorusGeometry(0.45, 0.005, 6, 80);
        const tram = c.tram.map((t, i) => {
            const x = (i - (n - 1) / 2) * CACH, z = (i % 2 ? -1 : 1) * LE, g = new T.Group(), truc = new T.Group(); them(g, x, 0, z); g.add(truc); truc.rotation.y = GOC_TRAM;
            const be = them(new T.Mesh(hinhBe), 0, 0, 0, g); K.phu(be, K.kinh(c.mau, { giua: 0.09, mep: 0.42, vien: 0.6, bong: 0.2 }));
            const vong = them(new T.Mesh(hinhVong, K.sang(c.mau, { i: 0.6, trang: 0.45 })), 0, -0.03, 0, g); vong.rotation.x = Math.PI / 2;
            const trong = them(new T.Mesh(hinhTrong, K.sang(c.mau, { i: 0.5, trang: 0 })), 0, 0.004, 0, g); trong.rotation.x = Math.PI / 2;
            const q = them(K.quang(c.mau, 0.4, true), 0, -0.095, 0, g); q.rotation.x = -Math.PI / 2; q.scale.setScalar(2.2);
            const ch = them(new T.Mesh(new T.CylinderGeometry(0.66, 0.5, 1.15, 48, 1, true), K.chum(c.mau, 0.2)), 0, 0.575, 0, g);
            const nen = them(K.quang(c.mau, 0.26), 0, 0.62, -0.1, g); nen.scale.setScalar(2);
            (kho[t.kieu] || kho.tai_lieu || []).forEach(m => { const o = m[0].clone(false), v = vatLieu(K, m[1], c.mau); K.phu(o, v[0]); if (v[1]) K.canh(o, c.mau, v[1]); truc.add(o); });
            g.traverse(o => { o.userData = Object.assign({}, o.userData, { tram: i }); });
            return { g, truc, vong, tam: new T.Vector3(x, 0, z), chum: ch.material, quang: nen.material, duoi: q.material };
        });
        // đường nối cong giữa hai trạm: ống sáng mảnh + mũi chỉ hướng
        const hinhMui = new T.ConeGeometry(0.075, 0.2, 24), len = new T.Vector3(0, 1, 0);
        for (let i = 0; i < n - 1; i++) {
            const a = tram[i].tam, b = tram[i + 1].tam, y = -0.06, r0 = 0.64, h = new T.Vector3().subVectors(b, a).normalize(), v1 = new T.Vector3(0.82, 0, h.z * 0.57).normalize();
            const A = a.clone().addScaledVector(v1, r0), B = b.clone().addScaledVector(v1, -r0); A.y = B.y = y;
            const d = A.distanceTo(B) * 0.2, dg = new T.CubicBezierCurve3(A, A.clone().add(new T.Vector3(d, 0, 0)), B.clone().add(new T.Vector3(-d, 0, 0)), B);
            tram[i].duong = dg;
            goc.add(new T.Mesh(new T.TubeGeometry(dg, 40, 0.014, 8), K.sang(c.mau, { i: 0.75, trang: 0.3 })));
            const m = new T.Mesh(hinhMui, K.sang(c.mau, { i: 1.1, trang: 0.5 })); const p = dg.getPoint(0.5), t = dg.getTangent(0.5);
            m.position.copy(p); m.quaternion.setFromUnitVectors(len, t); goc.add(m);
        }
        k.textContent = '';
        const dk = new T.OrbitControls(cam, rd.domElement); dk.enableDamping = true; dk.dampingFactor = 0.08; dk.minPolarAngle = 0.25; dk.maxPolarAngle = 1.45; dk.enablePan = true; dk.screenSpacePanning = true;
        let tuCan = true; dk.addEventListener('start', () => { tuCan = false; });
        // tự căn: lùi máy ảnh tới khi mọi trạm (kể cả chỗ cho nhãn ở dưới) nằm gọn trong ô, rồi đặt giữa
        function can() {
            const huong = new T.Vector3(0, Math.sin(0.5), Math.cos(0.5)), v = new T.Vector3(), diem = [];
            tram.forEach(t => [[-0.72, 0], [0.72, 0], [0, 0.62], [0, -0.62]].forEach(e => { diem.push([t.tam.x + e[0], -0.1, t.tam.z + e[1]]); diem.push([t.tam.x + e[0] * 0.9, 1.3, t.tam.z]); }));
            cam.aspect = W() / H(); cam.updateProjectionMatrix();
            const day = 2 * 58 / H(), tren = 2 * 20 / H(), ben = 2 * 22 / W(); let xa = 4, ty = 0.45;
            for (let l = 0; l < 60; l++) {
                cam.position.set(0, ty, 0).addScaledVector(huong, xa); cam.lookAt(0, ty, 0); cam.updateMatrixWorld();
                let x1 = 0, y0 = 9, y1 = -9; diem.forEach(d => { v.set(d[0], d[1], d[2]).project(cam); x1 = Math.max(x1, Math.abs(v.x)); y0 = Math.min(y0, v.y); y1 = Math.max(y1, v.y); });
                const lechY = ((y1 + tren) + (y0 - day)) / 2; ty += lechY * xa * Math.tan(cam.fov * Math.PI / 360) * 0.9;
                const he = Math.max(x1 / (1 - ben), (y1 - y0) / (2 - day - tren)); if (Math.abs(he - 1) < 0.004 && Math.abs(lechY) < 0.004) break; xa *= 1 + (he - 1) * 0.85;
            }
            dk.target.set(0, ty, 0); dk.minDistance = xa * 0.4; dk.maxDistance = xa * 1.6; dk.update();
        }
        can();
        const nhan = c.tram.map((t, i) => { const d = document.createElement('button'); d.type = 'button'; d.className = 'nhan-tram'; d.textContent = (i + 1) + '. ' + t.ten; d.tabIndex = -1; d.onclick = () => { chonTram = i; vePanel(); veNhan(); }; k.appendChild(d); return d; });
        const goi = document.createElement('div'); goi.className = 'goc'; goi.textContent = 'Kéo xoay · cuộn phóng · bấm trạm'; k.appendChild(goi);
        R = { T, K, rd, sc, cam, dk, goc, tram, nhan, k, c, hat: [], hinh: new T.SphereGeometry(0.045, 16, 12), ds: [], can: true, raf: 0, ro: null, t0: performance.now() };
        const RR = R; k.prepend(rd.domElement);
        R.ro = new ResizeObserver(() => { if (R !== RR || k.clientWidth < 10) return; rd.setSize(W(), H()); if (tuCan) can(); else { cam.aspect = W() / H(); cam.updateProjectionMatrix(); } R.can = true; chay(); }); R.ro.observe(k);
        dk.addEventListener('change', () => { if (R === RR) { R.can = true; chay(); } });
        // chọn trạm bằng chuột
        const ray = new T.Raycaster(), v = new T.Vector2(); let xuong = null;
        rd.domElement.addEventListener('pointerdown', e => { xuong = [e.clientX, e.clientY]; });
        rd.domElement.addEventListener('pointerup', e => {
            if (!xuong || Math.hypot(e.clientX - xuong[0], e.clientY - xuong[1]) > 5) return;
            const b = rd.domElement.getBoundingClientRect(); v.set((e.clientX - b.left) / b.width * 2 - 1, -(e.clientY - b.top) / b.height * 2 + 1);
            ray.setFromCamera(v, cam); const h = ray.intersectObjects(goc.children, true).find(x => x.object.userData.tram != null && !x.object.isLineSegments && x.object.geometry.type !== 'PlaneGeometry');
            if (h) { chonTram = h.object.userData.tram; vePanel(); veNhan(); }
        });
        apTrangThai(); chay();
    }
    function boHat(i) { const m = R.hat[i]; R.sc.remove(m); m.traverse(o => { if (o.material) o.material.dispose(); }); R.hat.splice(i, 1); }
    function apTrangThai() {
        if (!R) return;
        const T = R.T, ds = trangThai(R.c, X.DL), L = h => new T.Color(h).convertSRGBToLinear();
        R.ds = ds;
        const MAU = { chay: L('#2dd4bf'), cho: L('#F4B740'), loi: L('#FB7185'), xong: L('#34D399'), qua: L('#34D399'), nghi: L('#5b84ad'), khong: L('#46617f') };
        R.tram.forEach((t, i) => {                          // vòng quanh bệ = màu trạng thái thật; chùm sáng mạnh chỉ ở trạm đang chạy
            const s = ds[i].st, yen = s === 'khong' || s === 'nghi';
            t.vong.material.emissive.copy(MAU[s]); t.vong.material.emissiveIntensity = s === 'chay' ? 1.3 : yen ? 0.55 : 1;
            t.chum.uniforms.uI.value = s === 'chay' ? 0.5 : 0.18; t.quang.uniforms.uI.value = s === 'chay' ? 0.5 : 0.24; t.duoi.uniforms.uI.value = s === 'chay' ? 0.7 : 0.36;
            if (s !== 'chay') { t.truc.rotation.y = GOC_TRAM; t.pha = 0; }
        });
        if (!ds.some(x => x.st === 'chay')) while (R.hat.length) boHat(0);          // hết lượt chạy: không để sót hạt dữ liệu
        veNhan(); R.can = true; chay();
    }
    function veNhan() {
        if (!R) return;
        const b = R.k.getBoundingClientRect(), p = new R.T.Vector3();
        const px = i => p.set(R.tram[i].tam.x, 0, 0).project(R.cam).x * b.width / 2, buoc = Math.abs(px(1) - px(0)), gon = b.width < 560, rong = Math.max(88, Math.min(140, buoc * 1.16)) + 'px';      // nhãn không rộng quá một bước trạm
        R.nhan.forEach((d, i) => { if (d.style.maxWidth !== rong) d.style.maxWidth = rong; const c = gon ? '' + (i + 1) : (i + 1) + '. ' + R.c.tram[i].ten; if (d.textContent !== c) d.textContent = c; });      // màn hẹp: chỉ ghi số, tên có ở danh sách trạm
        R.nhan.forEach((d, i) => {
            const t = R.tram[i].tam; p.set(t.x, -0.09, t.z).project(R.cam); const x = p.x; p.set(t.x, -0.09, t.z + 0.62).project(R.cam);
            const nua = d.offsetWidth / 2 + 6; d.style.left = Math.max(nua, Math.min(b.width - nua, (x + 1) / 2 * b.width)) + 'px'; d.style.top = ((1 - p.y) / 2 * b.height + 9) + 'px';
            const s = (R.ds[i] || {}).st || 'khong'; d.dataset.tt = s; d.dataset.st = s === 'chay' ? 'chay' : s === 'loi' ? 'loi' : ''; d.title = NHAN[s];
            if (i === chonTram) d.setAttribute('data-chon', ''); else d.removeAttribute('data-chon');
        });
    }
    function hoat() { const o = el && el.querySelector('[data-hoat]'); return !giam && (!o || o.checked); }
    function chay() { if (R && !R.raf && !dungLai) R.raf = requestAnimationFrame(khung); }
    function khung(t) {
        if (!R) return;
        R.raf = 0;
        const T = R.T, dang = R.ds.map((x, i) => x.st === 'chay' ? i : -1).filter(i => i >= 0), dong = hoat() && dang.length > 0;
        const dt = Math.min(0.05, ((t - (R._tr || t)) / 1000)); R._tr = t;
        if (dong) {
            const nhip = (Math.sin(t / 420) + 1) / 2;
            dang.forEach(i => { const tr = R.tram[i]; tr.pha = (tr.pha || 0) + dt * Math.PI * 2 / 9; tr.truc.rotation.y = GOC_TRAM + 0.42 * Math.sin(tr.pha); tr.vong.material.emissiveIntensity = 0.9 + 0.5 * nhip; });
            if (!R._lan || t - R._lan > 750) {               // hạt dữ liệu chạy theo đường nối ra khỏi trạm đang chạy
                R._lan = t;
                dang.forEach(i => {
                    if (!R.tram[i].duong) return;
                    const m = new T.Mesh(R.hinh, R.K.sang('#ffffff', { i: 1.2, trang: 0.8 })), q = R.K.quang(R.c.mau, 0.9); q.scale.setScalar(0.4); m.add(q);
                    m.userData = { d: R.tram[i].duong, t0: t }; R.sc.add(m); R.hat.push(m);
                });
            }
        }
        for (let i = R.hat.length - 1; i >= 0; i--) {
            const m = R.hat[i], u = (t - m.userData.t0) / 2400;
            if (u >= 1 || !dong) { boHat(i); continue; }
            m.position.copy(m.userData.d.getPoint(u)); m.position.y += 0.03;
        }
        const tat = R.dk.update();
        if (dong || tat || R.can || R.hat.length) { R.rd.render(R.sc, R.cam); veNhan(); }
        R.can = false;
        if (dong || tat || R.hat.length) R.raf = requestAnimationFrame(khung); else R._tr = 0;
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
