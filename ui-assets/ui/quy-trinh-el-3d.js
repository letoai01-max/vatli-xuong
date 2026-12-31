/* =====================================================================================
   ui-assets/ui/quy-trinh-el-3d.js - SƠ ĐỒ 3D CỦA RIÊNG AGENT E-LEARNING                [28/12/2026]
   Tách từ quy-trinh-3d.js để không ảnh hưởng sơ đồ của các agent khác. CHỈ e-learning.html nạp. Đọc ui-assets/workflows-3d/danh_muc_el.json và bộ trạm
   dùng chung tram.glb (dựng bằng dung_tram_glb.py). Thư viện: three.js r128 (jsDelivr), GLTFLoader, OrbitControls; kinh-holo.js.

   TRẠNG THÁI THẬT, KHÔNG GIẢ LẬP (đề án D.3, F.1):
   - Trạm sáng / chuyển động CHỈ khi workflow gắn với trạm có lượt đang chạy trên GitHub Actions.
   - Nhiều trạm dùng chung một workflow (theo_buoc): trạm đang sáng = số bước GitHub báo (x/y bước). Không có số bước thì
     sáng cả nhóm trạm và ghi rõ "GitHub chưa báo số bước".
   - Trạm không có workflow (chạy trên Apps Script) không bao giờ sáng.
   - [27/12/2026, bản 5] Dựng lại cảnh: 27 mẫu trạm mới cùng chất lượng với biểu tượng agent, bệ tròn, đường nối cong, xếp so le, khung nhìn
     tự căn vừa ô, nhãn nằm dưới bệ nên không đè nhau. Mỗi "kieu" là một mô hình, trang tự xếp theo danh_muc.json (cột "tep" cũ không dùng nữa).
     Trạm đứng yên; CHỈ trạm đang chạy thật mới đung đưa nhẹ và phát hạt dữ liệu. Không có lượt chạy thì không vẽ liên tục (đỡ tốn pin).
   - [28/12/2026, bản 6] TIA SÁNG + MÔ PHỎNG LUỒNG (theo yêu cầu của thầy): đường nối là ống dẫn, tia sáng chạy từ trạm này sang trạm kế;
     trạm đang làm có vành quét lên xuống. Có lượt chạy thật → tia chạy ở đúng trạm thật, nhãn góc ghi "ĐANG CHẠY THẬT". Không có lượt nào →
     cảnh tự chạy MÔ PHỎNG lần lượt từng bước, nhãn góc luôn ghi "MÔ PHỎNG", chip trạng thái trong danh sách vẫn là số liệu thật
     (R.ds luôn là trạng thái thật, không bị mô phỏng ghi đè). Tắt: bỏ chọn "Mô phỏng luồng".
     Cảnh có thể rẽ nhánh: tram.o = [x, z] đặt vị trí, canh.noi = [[từ, tới]…]; không khai báo thì xếp một hàng nối tiếp như cũ.
     Trạm có "loai" (E-learning): trạng thái lấy theo loại việc ghi ở tên lượt chạy (run-name trong elearning.yml) hoặc do trang nhúng báo vào DL.el.
   - [29/12/2026] LÀN GIAI ĐOẠN: canh.khu = các làn (tên + tiến độ xong/tổng), canh.duong = đường dẫn vuông góc trên sàn. Đường đã đi qua màu xanh lá,
     đường của trạm đang chạy màu ngọc, đường chưa tới màu lam tối. Trạm chưa tới thì mờ đi; trạm xong có dấu ✓; trạm đang chạy ghi phần trăm thật.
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
    let X = null, DM = null, el = null, chonCanh = '', chonTram = 0, R = null, dungLai = true, che3D = null, chiMot = '';
    let moPhong = true; try { moPhong = localStorage.getItem('vlx_mo_phong') !== 'tat'; } catch (e) { }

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
        const EL = { DANG_LAM: 'chay', CHO: 'cho', HOAN: 'cho', LOI: 'loi', XONG: 'xong', TIEP: 'cho' };
        const ds = canh.tram.map(t => {
            const e = t.loai && DL.el && DL.el[t.loai];                       // trang nhúng trong agent báo trực tiếp từ ket_qua_*.json
            if (e && EL[e.trangThai]) return { st: EL[e.trangThai], el: e };
            if (!t.wf.length) return { st: 'khong' };
            if (t.wf[0] === '*') { const n = runs.filter(r => X.nhom(r) === 'chay').length; return { st: n ? 'chay' : 'nghi', dem: n }; }
            const tat_ = [].concat(...t.wf.map(cua)).sort((a, b) => new Date(b.bd) - new Date(a.bd));
            const rs = t.loai ? tat_.filter(r => String(r.tieuDe || '').indexOf(t.loai) >= 0) : tat_;
            const la = t.loai ? tat_.find(r => X.nhom(r) === 'chay' && !/el_[a-z_]+/.test(r.tieuDe || '')) : null;
            const dang = rs.find(r => X.nhom(r) === 'chay'), cho = rs.find(r => X.nhom(r) === 'cho'), cuoi = rs.find(r => ['xong', 'loi', 'can'].indexOf(X.nhom(r)) >= 0);
            if (dang) return { st: 'chay', run: dang };
            if (cho) return { st: 'cho', run: cho };
            if (cuoi && bay - new Date(cuoi.cn) < 864e5) return { st: X.nhom(cuoi) === 'xong' ? 'xong' : 'loi', run: cuoi };
            return { st: 'nghi', run: cuoi || null, ghi: la ? 'Có lượt E-learning đang chạy nhưng tên lượt chưa ghi loại việc nên không biết thuộc trạm nào' : '' };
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

    // ---------------- sơ đồ: cạnh nối và cấp (bước) của từng trạm ----------------
    const cacNoi = c => c.noi || c.tram.slice(1).map((_, i) => [i, i + 1]);
    function cacCap(c) {
        const cap = c.tram.map(() => 0), noi = cacNoi(c);
        for (let l = 0; l < c.tram.length; l++) noi.forEach(e => { cap[e[1]] = Math.max(cap[e[1]], cap[e[0]] + 1); });
        return cap;
    }
    const LAM = 1.9, BAY = 1.25, NGHI_CUOI = 1.8;       // giây: trạm làm việc · tia sáng bay sang trạm kế · nghỉ cuối vòng
    function luotMoPhong(t, cap) {                        // thời điểm t (giây) → { k: bước, u: vị trí tia 0..1 hoặc -1, st: trạng thái hiển thị từng trạm }
        const n = Math.max.apply(null, cap) + 1, vong = n * (LAM + BAY) - BAY + NGHI_CUOI; t %= vong;
        const k = Math.min(n - 1, Math.floor(t / (LAM + BAY))), du = t - k * (LAM + BAY), het = k === n - 1 && du > LAM, u = !het && du > LAM ? (du - LAM) / BAY : -1;
        return { n, k, u, het, st: cap.map(c => c < k || het ? 'qua' : c === k ? (u >= 0 ? 'qua' : 'chay') : c === k + 1 && u >= 0 ? 'cho' : 'nghi') };
    }

    // ---------------- khung giao diện ----------------
    const KIEU = '.vlx-qt-khung button,.vlx-qt-chon button{font-family:inherit}' +
        'html.vlx .vlx-qt-canh{background:radial-gradient(70% 62% at 50% 56%,#15324f,#0a1626 62%,#08111e)}' +
        '@media(min-width:721px){html.vlx .vlx-qt-canh{height:var(--cao,390px)}html.vlx .vlx-qt-panel{max-height:var(--cao,390px);box-sizing:border-box}}' +
        'html.vlx .vlx-qt-canh .nhan-tram{transform:translate(-50%,0);width:max-content;max-width:128px;white-space:normal;text-align:center;line-height:1.3;padding:4px 9px;background:#08111ecc}' +
        'html.vlx .vlx-qt-canh .nhan-tram::before{content:"";display:inline-block;width:7px;height:7px;border-radius:50%;margin-right:6px;vertical-align:1px;background:var(--st,#5b7491)}' +
        'html.vlx .vlx-qt-canh .nhan-tram:is([data-tt=xong],[data-tt=qua])::before{content:"✓";width:13px;height:13px;font-size:9.5px;line-height:13px;text-align:center;color:#04231a;font-weight:800;margin-right:5px}html.vlx .vlx-qt-canh .nhan-tram:is([data-tt=xong],[data-tt=qua]){border-color:#1f6b52}html.vlx .vlx-qt-canh .nhan-tram:is([data-tt=nghi],[data-tt=khong]){color:#a9bdd3}' +
        '.vlx-qt-canh .nhan-khu{position:absolute;pointer-events:none;color:#cfe0f2;font-size:12.5px;font-weight:650;white-space:nowrap;transform:translateY(-50%);padding:2px 9px;border-radius:6px;background:#0c1c30;border:1px solid #2f5c8c}.nhan-khu[data-tt=chay]{border-color:#2dd4bf}.nhan-khu[data-tt=xong]{border-color:#1f8a68}.nhan-khu small{margin-left:8px;font-size:11.5px;font-weight:600;color:#7f9ab8}.nhan-khu[data-tt=xong] small{color:#34D399}.nhan-khu[data-tt=chay] small{color:#2dd4bf}' +
        'html.vlx .vlx-qt-canh .nhan-tram:is([data-tt=chay],[data-tt=loi],[data-tt=cho])::before{width:13px;height:13px;font-size:8.5px;line-height:13px;text-align:center;font-weight:800;margin-right:5px;color:#04231a}html.vlx .vlx-qt-canh .nhan-tram[data-tt=chay]::before{content:"▶"}html.vlx .vlx-qt-canh .nhan-tram[data-tt=loi]::before{content:"!";font-size:10.5px;color:#3b0610}html.vlx .vlx-qt-canh .nhan-tram[data-tt=cho]::before{content:"…";color:#3a2600}' +
        '.nhan-ql{position:absolute;transform:translate(-100%,-50%);color:#f0b95a;font-size:11px;white-space:nowrap;pointer-events:none;text-shadow:0 1px 3px #000}.nut-phong{position:absolute;right:8px;top:8px;display:grid;gap:4px}.nut-phong button{width:32px;height:32px;border-radius:7px;border:1px solid #2f5c8c;background:#0c1c30;color:#dbe9f7;font-size:17px;line-height:1;cursor:pointer}@media(max-width:560px){.nut-phong{top:4px;right:6px;grid-auto-flow:column}.nut-phong button{width:34px;height:28px}}.nut-phong button:hover{background:#15324f}.nut-phong button:focus-visible{outline:2px solid #2dd4bf;outline-offset:2px}' +
        '.nhan-tram[data-tt=chay]{--st:#2dd4bf}.nhan-tram[data-tt=cho]{--st:#F4B740}.nhan-tram[data-tt=loi]{--st:#FB7185}.nhan-tram[data-tt=xong],.nhan-tram[data-tt=qua]{--st:#34D399}' +
        '.vlx-qt-canh .tt-luong{position:absolute;left:12px;top:12px;max-width:calc(100% - 24px);padding:7px 11px 8px;border-radius:9px;background:#08111ee0;border:1px solid #2a4867;color:#dbe8f6;font-size:12.5px;line-height:1.35;pointer-events:none}' +
        '.vlx-qt-canh .tt-luong.duoi{left:auto;right:8px;top:auto;bottom:7px;padding:4px 9px 5px}.tt-luong.duoi i{margin-top:4px}' +
        '.tt-luong b{display:inline-block;margin-right:8px;padding:0 6px;border-radius:5px;font-size:11px;background:#33475f;color:#fff}.tt-luong[data-l=that] b{background:#0f766e}' +
        '.tt-luong i{display:flex;gap:3px;margin-top:7px}.tt-luong u{flex:1;min-width:14px;height:3px;border-radius:2px;background:#2b4561}.tt-luong u[data-x]{background:var(--m)}';
    function dungKhung() {
        if (!document.getElementById('vlx-qt-kieu')) { const k = document.createElement('style'); k.id = 'vlx-qt-kieu'; k.textContent = KIEU; document.head.appendChild(k); }
        el.innerHTML = '<div class="vlx-o-dau"><h3>Dây chuyền xử lí</h3><span class="vlx-nguon">trạng thái từ GitHub Actions · mô hình 3D dựng bằng mã</span>' +
            '<label class="vlx-nguon" style="margin-left:auto"><input type="checkbox" data-mp ' + (moPhong ? 'checked' : '') + '> Mô phỏng luồng khi không có lượt chạy</label><label class="vlx-nguon"><input type="checkbox" data-hoat ' + (giam ? '' : 'checked') + '> Hoạt ảnh</label></div>' +
            '<div class="vlx-qt-chon" role="group" aria-label="Chọn quy trình"></div>' +
            '<div class="vlx-qt-khung"><div class="vlx-qt-canh" aria-label="Cảnh 3D của quy trình (dùng danh sách trạm bên cạnh để đọc thông tin)"></div><aside class="vlx-qt-panel" aria-live="polite"></aside></div>' +
            '<p class="vlx-chu-thich">Kéo để xoay, cuộn hoặc chụm hai ngón để phóng to, bấm vào trạm hoặc nhãn để xem chi tiết. Có lượt chạy thật thì tia sáng chạy ở đúng trạm đó. Không có thì cảnh mô phỏng lần lượt từng bước (góc dưới bên phải ghi rõ MÔ PHỎNG); chip trạng thái trong danh sách luôn là số liệu thật.</p>';
        el.querySelector('.vlx-qt-chon').addEventListener('click', e => { const b = e.target.closest('button[data-canh]'); if (b) moCanh(b.dataset.canh); });
        el.querySelector('.vlx-qt-panel').addEventListener('click', e => {
            const b = e.target.closest('button[data-tram]'); if (b) doiTram(+b.dataset.tram);
            if (e.target.closest('[data-mo-3d]')) { che3D = '3d'; moCanh(chonCanh, true); }
        });
        el.querySelector('[data-hoat]').addEventListener('change', () => { if (R) { R._tr = 0; apTrangThai(); } });
        el.querySelector('[data-mp]').addEventListener('change', e => { moPhong = e.target.checked; try { localStorage.setItem('vlx_mo_phong', moPhong ? 'bat' : 'tat'); } catch (x) { } if (R) { R.mpT = 0; R._tr = 0; apTrangThai(); } });
        if (chiMot) el.querySelector('.vlx-qt-chon').style.display = 'none';
    }
    function doiTram(i) {
        chonTram = i; vePanel(); veNhan();
        if (X.khiChon) { const c = DM.canh.find(x => x.ma === chonCanh); X.khiChon(c.tram[i], i); }
    }
    function veNutCanh() {
        const DL = X.DL, o = el.querySelector('.vlx-qt-chon');
        o.innerHTML = DM.canh.map(c => { const s = tomTatCanh(c, DL); return '<button type="button" data-canh="' + c.ma + '" aria-pressed="' + (c.ma === chonCanh) + '" style="--m:' + c.mau + '">' + esc(c.ten) + ' <span class="vlx-chip ' + CHIP[s] + '">' + NHAN[s] + '</span></button>'; }).join('');
    }
    function vePanel() {
        const c = DM.canh.find(x => x.ma === chonCanh); if (!c) return;
        const ds = trangThai(c, X.DL), t = c.tram[chonTram], s = ds[chonTram] || { st: 'khong' }, p = el.querySelector('.vlx-qt-panel');
        const r = s.run, j = s.buoc || (r && X.DL.jobs && X.DL.jobs[r.id]);
        const tienDo = s.el ? (s.el.phanTram != null ? Math.round(s.el.phanTram) + '%' : '') + (s.el.buoc ? ' ' + esc(s.el.buoc) : '') || '–' : s.st === 'chay' && j && j.buoc.length ? 'bước ' + j.xong + '/' + j.buoc.length + (j.dang ? ': ' + esc(j.dang) : '') : s.st === 'chay' && s.dem != null ? s.dem + ' lượt đang chạy' : s.ghi ? esc(s.ghi) : '–';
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
        chonCanh = c.ma; el.querySelector('.vlx-qt-khung').style.setProperty('--cao', (c.cao || 390) + 'px'); el.style.setProperty('--m', c.mau); veNutCanh(); vePanel();
        const hep = innerWidth < (X.nguongHep || 720);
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
    const khoTram = {};
    function napTram(tep) {
        if (!khoTram[tep]) khoTram[tep] = new Promise((ok, loi) => {
            const l = new window.THREE.GLTFLoader(); if (window.MeshoptDecoder) l.setMeshoptDecoder(window.MeshoptDecoder);
            l.load(GOC + tep + '?v=' + (DM.phien_ban || 1), g => {
                const o = {}; g.scene.updateMatrixWorld(true);
                g.scene.children.slice().forEach(m => { const x = /^(.+)_mh_([a-z]+)$/.exec(m.name); if (x) (o[x[1]] = o[x[1]] || []).push([m, x[2]]); });
                ok(o);
            }, undefined, () => loi(new Error('không tải được ' + tep)));
        }).catch(e => { delete khoTram[tep]; throw e; });
        return khoTram[tep];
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
    // ống dẫn + tia sáng: uH = vị trí đầu tia (0..1, ngoài khoảng là tắt), uN = độ sáng nền của ống, uI = độ sáng tia
    function vlTia(T, mau, quangRong, mau2) {               // mau → mau2: màu chuyển dần từ trạm nguồn sang trạm đích
        const c = new T.Color(mau), c2 = new T.Color(mau2 || mau);
        return new T.ShaderMaterial({
            transparent: true, depthWrite: false, blending: T.CustomBlending, blendEquation: T.AddEquation, blendSrc: T.OneFactor, blendDst: T.OneFactor, blendSrcAlpha: T.ZeroFactor, blendDstAlpha: T.OneFactor,
            uniforms: { uE: { value: new T.Vector3(c.r, c.g, c.b) }, uE2: { value: new T.Vector3(c2.r, c2.g, c2.b) }, uH: { value: -1 }, uN: { value: 0.3 }, uI: { value: 1 }, uD: { value: 1 }, uG: { value: 0 } },
            vertexShader: 'varying float vX; varying vec3 vN; varying vec3 vV; void main(){ vX = uv.x; vec4 mv = modelViewMatrix*vec4(position,1.); vN = normalMatrix*normal; vV = -mv.xyz; gl_Position = projectionMatrix*mv; }',
            fragmentShader: 'varying float vX; varying vec3 vN; varying vec3 vV; uniform vec3 uE; uniform vec3 uE2; uniform float uH; uniform float uN; uniform float uI; uniform float uD; uniform float uG; void main(){ vec3 E = mix(uE, uE2, vX); float net = uG > 0. ? smoothstep(.40,.46,fract(vX*uG)) : 1.; float g = clamp(dot(normalize(vN),normalize(vV)),0.,1.);' +
                ' float d = (uH - vX)*uD; float duoi = d > 0. ? exp(-d*2.1) : exp(d*16.); float dau = exp(-d*d*26.); float bat = step(-.5,uH)*uI;' +
                (quangRong ? ' float a = pow(g,2.4); gl_FragColor = vec4(E*a*(uN*net*.22 + bat*(duoi*.55 + dau*.5)), 0.); }'
                    : ' vec3 m = E*(uN*net + bat*duoi*1.1) + vec3(1.)*bat*(dau*.95 + duoi*.25); gl_FragColor = vec4(m, 0.); }')
        });
    }
    // đường gấp khúc trên sàn, bo góc: trả một T.Curve đi đều theo độ dài
    function duongSan(T, diem, y, bo) {
        const P = diem.map(p => new T.Vector3(p[0], y, p[1])), o = [P[0]];
        for (let i = 1; i < P.length - 1; i++) {
            const a = P[i - 1], b = P[i], c = P[i + 1], r = Math.min(bo, a.distanceTo(b) / 2, b.distanceTo(c) / 2), u = b.clone().add(a.clone().sub(b).setLength(r)), v = b.clone().add(c.clone().sub(b).setLength(r));
            for (let j = 0; j <= 8; j++) { const t = j / 8, q = 1 - t; o.push(new T.Vector3(q * q * u.x + 2 * q * t * b.x + t * t * v.x, y, q * q * u.z + 2 * q * t * b.z + t * t * v.z)); }
        }
        o.push(P[P.length - 1]);
        const L = [0]; for (let i = 1; i < o.length; i++) L.push(L[i - 1] + o[i].distanceTo(o[i - 1]));
        const cv = new T.Curve(), het = L[L.length - 1];
        cv.getPoint = (t, dich) => { const s = Math.max(0, Math.min(1, t)) * het; let i = 1; while (i < L.length - 1 && L[i] < s) i++; return (dich || new T.Vector3()).lerpVectors(o[i - 1], o[i], L[i] > L[i - 1] ? (s - L[i - 1]) / (L[i] - L[i - 1]) : 0); };
        cv.getPointAt = cv.getPoint; cv.getLength = () => het; return cv;
    }
    // tấm làn giai đoạn: nền mờ + viền mảnh, góc bo
    function tamLan(T, o, mau) {
        const w = o[2] - o[0], h = o[3] - o[1], c = new T.Color(mau), m = new T.ShaderMaterial({
            transparent: true, depthWrite: false, extensions: { derivatives: true }, uniforms: { uE: { value: new T.Vector3(c.r, c.g, c.b) }, uK: { value: new T.Vector2(w / 2, h / 2) }, uI: { value: 1 } },
            vertexShader: 'varying vec2 vP; void main(){ vP = position.xy; gl_Position = projectionMatrix*modelViewMatrix*vec4(position,1.); }',
            fragmentShader: 'varying vec2 vP; uniform vec3 uE; uniform vec2 uK; uniform float uI; void main(){ vec2 q = abs(vP) - uK + .32; float d = length(max(q,0.)) + min(max(q.x,q.y),0.) - .3; float w = fwidth(d);' +
                ' float trong = 1.-smoothstep(-w,w,d); float vien = 1.-smoothstep(w*.6,w*1.8,abs(d+w)); float a = trong*.30 + vien*(.35+.35*uI); gl_FragColor = vec4(mix(vec3(.055,.115,.185), uE, vien*.75 + trong*.05*uI), a); }'
        });
        const x = new T.Mesh(new T.PlaneGeometry(w, h), m); x.rotation.x = -Math.PI / 2; x.position.set((o[0] + o[2]) / 2, -0.098, (o[1] + o[3]) / 2); x.renderOrder = -5; x.userData.phu = true; return x;
    }
    async function dungCanh(c, k) {
        huyCanh();
        const laEl = t => t.kieu.indexOf('el_') === 0, kho = Object.assign({}, ...await Promise.all([c.tram.some(t => !laEl(t)) && napTram('tram.glb'), c.tram.some(laEl) && napTram('tram-el.glb')].filter(Boolean))); if (chonCanh !== c.ma) return;
        huyCanh();
        const T = window.THREE, W = () => k.clientWidth || 800, H = () => k.clientHeight || 390;
        const rd = new T.WebGLRenderer({ antialias: true, alpha: true, preserveDrawingBuffer: true });
        rd.setPixelRatio(Math.min(devicePixelRatio || 1, 2)); rd.setSize(W(), H());
        rd.domElement.setAttribute('aria-hidden', 'true');
        const sc = new T.Scene(), cam = new T.PerspectiveCamera(c.tieu_cu || 24, W() / H(), 0.1, 200), K = window.VLXKINH(T), goc = new T.Group(), n = c.tram.length; sc.add(goc);
        const vt = c.tram.map((t, i) => t.o ? t.o.slice() : [(i - (n - 1) / 2) * CACH, (i % 2 ? -1 : 1) * LE]), cuc = j => [Math.min(...vt.map(v => v[j])), Math.max(...vt.map(v => v[j]))], bx = cuc(0), bz = cuc(1), co = c.co || 1;
        const tx = (bx[0] + bx[1]) / 2, tz = (bz[0] + bz[1]) / 2; vt.forEach(v => { v[0] -= tx; v[1] -= tz; });
        const khu = (c.khu || []).map(q => { const o = [q.o[0] - tx, q.o[1] - tz, q.o[2] - tx, q.o[3] - tz], m = tamLan(T, o, '#4d88c4'); goc.add(m); return { ten: q.ten, tram: q.tram, o, vl: m.material }; });
        const them = (o, x, y, z, cha) => { o.position.set(x, y, z); (cha || goc).add(o); return o; };
        goc.add(sanLuoi(T, c.mau, bx[1] - bx[0] + 6.2, bz[1] - bz[0] + 4.9));
        const bien = [[0.001, -0.09], [0.56, -0.09], [0.59, -0.08], [0.605, -0.055], [0.605, -0.035], [0.59, -0.01], [0.56, 0], [0.001, 0]].map(p => new T.Vector2(p[0], p[1]));
        const hinhBe = new T.LatheGeometry(bien, 72), hinhVong = new T.TorusGeometry(0.6, 0.02, 10, 96), hinhTrong = new T.TorusGeometry(0.45, 0.005, 6, 80), hinhQuet = new T.TorusGeometry(0.62, 0.009, 8, 96);
        const tram = c.tram.map((t, i) => {
            const mt = t.mau || c.mau, x = vt[i][0], z = vt[i][1], g = new T.Group(), truc = new T.Group(); them(g, x, 0, z); g.scale.setScalar(co); g.add(truc); truc.rotation.y = GOC_TRAM;
            const be = them(new T.Mesh(hinhBe), 0, 0, 0, g); K.phu(be, K.kinh(mt, { giua: 0.09, mep: 0.42, vien: 0.6, bong: 0.2 }));
            const vong = them(new T.Mesh(hinhVong, K.sang(mt, { i: 0.6, trang: 0.45 })), 0, -0.03, 0, g); vong.rotation.x = Math.PI / 2;
            const trong = them(new T.Mesh(hinhTrong, K.sang(mt, { i: 0.5, trang: 0 })), 0, 0.004, 0, g); trong.rotation.x = Math.PI / 2;
            const q = them(K.quang(mt, 0.4, true), 0, -0.095, 0, g); q.rotation.x = -Math.PI / 2; q.scale.setScalar(2.2);
            const ch = them(new T.Mesh(new T.CylinderGeometry(0.66, 0.5, 1.15, 48, 1, true), K.chum(mt, 0.2)), 0, 0.575, 0, g);
            const nen = them(K.quang(mt, 0.26), 0, 0.62, -0.1, g); nen.scale.setScalar(2);
            (kho[t.kieu] || kho.tai_lieu || []).forEach(m => { const o = m[0].clone(false), v = vatLieu(K, m[1], mt); K.phu(o, v[0]); if (v[1]) K.canh(o, mt, v[1]); truc.add(o); });
            g.traverse(o => { o.userData = Object.assign({}, o.userData, { tram: i }); });
            const quet = new T.Group(); quet.visible = false; g.add(quet);      // vành quét: chỉ hiện ở trạm đang làm
            const v1 = new T.Mesh(hinhQuet, K.sang(mt, { i: 1.3, trang: 0.8 })); v1.rotation.x = Math.PI / 2; quet.add(v1);
            const v2 = K.quang(mt, 0.5, true); v2.rotation.x = -Math.PI / 2; v2.scale.setScalar(1.75); quet.add(v2);
            const vl = []; truc.traverse(o => { if (o.material) [].concat(o.material).forEach(m => { const u = m.uniforms || {}; vl.push(u.uS ? [u.uS, u.uS.value] : u.uI ? [u.uI, u.uI.value] : u.uC ? [u.uC, u.uC.value.clone()] : [m, m.opacity == null ? 1 : m.opacity, 1]); }); });
            return { g, vl, mau: mt, truc, vong, quet, nhan: t.nhan || '', tam: new T.Vector3(x, 0, z), chum: ch.material, quang: nen.material, duoi: q.material };
        });
        // đường nối cong giữa hai trạm: ống sáng mảnh + mũi chỉ hướng
        const hinhMui = new T.ConeGeometry(0.075, 0.2, 24), len = new T.Vector3(0, 1, 0);
        const tia = cacNoi(c).map((e, ie) => {
            const san = c.duong && c.duong[ie];
            const a = tram[e[0]].tam, b = tram[e[1]].tam, y = -0.05, r0 = 0.64 * co, ma = tram[e[0]].mau, mb = tram[e[1]].mau, h = new T.Vector3().subVectors(b, a).normalize(), v1 = new T.Vector3(0.82, 0, h.z * 0.57).normalize();
            const A = a.clone().addScaledVector(v1, r0), B = b.clone().addScaledVector(v1, -r0); A.y = B.y = y;
            const xa = A.distanceTo(B), d = xa * (c.noi ? 0.34 : 0.2), dg = san ? duongSan(T, san.map(p => [p[0] - tx, p[1] - tz]), -0.06, 0.34) : new T.CubicBezierCurve3(A, A.clone().add(new T.Vector3(d, 0, 0)), B.clone().add(new T.Vector3(-d, 0, 0)), B), dai = dg.getLength();
            const sd = san ? Math.max(24, Math.round(dai * 14)) : 64, loi = new T.Mesh(new T.TubeGeometry(dg, sd, san ? 0.03 : 0.017, 8), vlTia(T, ma, false, mb)), vo = new T.Mesh(new T.TubeGeometry(dg, sd, san ? 0.16 : 0.13, 12), vlTia(T, ma, true, mb));
            if (san) [loi, vo].forEach(o => { o.material.blendEquation = T.MaxEquation; });      // nhiều cạnh chung một thanh dẫn: lấy sáng nhất, không cộng dồn
            loi.renderOrder = 4; vo.renderOrder = 3;
            if ((c.phu || []).indexOf(ie) >= 0) [loi, vo].forEach(o => { o.material.uniforms.uG.value = dai * 2.6; });      // việc tuỳ chọn: nét đứt
            [loi, vo].forEach(o => { o.material.uniforms.uD.value = dai * 1.6; o.userData.phu = true; goc.add(o); });
            const dau = K.quang('#ffffff', 0.95), toa = K.quang(mb, 0.8); dau.scale.setScalar(0.44); toa.scale.setScalar(1.3); dau.renderOrder = toa.renderOrder = 5; const g = new T.Group(); g.add(toa, dau); g.visible = false; goc.add(g);
            const m = new T.Mesh(hinhMui, K.sang(mb, { i: 1.1, trang: 0.5 })), um = san ? 1 - 0.12 / dai : 0.5, p = dg.getPoint(um), t = dg.getTangent(um);
            m.position.copy(p); m.quaternion.setFromUnitVectors(len, t); goc.add(m);
            return { a: e[0], b: e[1], dg, san: !!san, dai, mui: m.material, loi: loi.material.uniforms, vo: vo.material.uniforms, dau: g };
        });
        const ql = c.quay_lai && c.quay_lai.duong; let nhanQl = null;      // luồng quay về sửa: chỉ là quan hệ quy trình, không chạy tia sáng
        if (ql) {
            const dg = duongSan(T, ql.map(p => [p[0] - tx, p[1] - tz]), -0.06, 0.2), dai = dg.getLength(), o = new T.Mesh(new T.TubeGeometry(dg, 24, 0.026, 8), vlTia(T, '#e0a030', false)); o.material.uniforms.uN.value = 0.85; o.material.uniforms.uG.value = dai * 6; o.renderOrder = 4; o.userData.phu = true; goc.add(o);
            const m = new T.Mesh(hinhMui, K.sang('#e0a030', { i: 1, trang: 0.2 })); m.position.copy(dg.getPoint(0.94)); m.quaternion.setFromUnitVectors(len, dg.getTangent(0.94)); goc.add(m); nhanQl = { p: dg.getPoint(0.2), chu: c.quay_lai.nhan };
        }
        k.textContent = '';
        const dk = new T.OrbitControls(cam, rd.domElement); dk.enableDamping = true; dk.dampingFactor = 0.08; dk.minPolarAngle = 0.25; dk.maxPolarAngle = 1.45; dk.enablePan = true; dk.screenSpacePanning = true;
        // cuộn chuột trên sơ đồ nhúng thì cuộn trang; giữ Ctrl (hoặc dùng nút +, −) mới phóng to
        if (X.nguongHep === 1) rd.domElement.addEventListener('wheel', e => { if (!e.ctrlKey && !e.metaKey) e.stopImmediatePropagation(); }, { capture: true, passive: true });
        let tuCan = true; dk.addEventListener('start', () => { tuCan = false; });
        // tự căn: lùi máy ảnh tới khi mọi trạm (kể cả chỗ cho nhãn ở dưới) nằm gọn trong ô, rồi đặt giữa
        function can() {
            const gn = c.goc_nhin || 0.5, huong = new T.Vector3(0, Math.sin(gn), Math.cos(gn)), v = new T.Vector3(), diem = [];
            tram.forEach(t => [[-0.72, 0], [0.72, 0], [0, 0.62], [0, -0.62]].forEach(e => { diem.push([t.tam.x + e[0] * co, -0.1, t.tam.z + e[1] * co]); diem.push([t.tam.x + e[0] * 0.9 * co, 1.3 * co, t.tam.z]); if (t.nhan === 'tren') diem.push([t.tam.x, 1.3 * co + 0.75, t.tam.z]); }));
            khu.forEach(q => { const o = q.o; [[o[0] - .5, o[1]], [o[2] + .5, o[1]], [o[0] - .5, o[3]], [o[2] + .5, o[3]]].forEach(e => diem.push([e[0], -0.1, e[1]])); });
            cam.aspect = W() / H(); cam.updateProjectionMatrix();
            const day = 2 * (khu.length ? 34 : 58) / H(), tren = 2 * (khu.length ? 16 : 20) / H(), ben = 2 * (khu.length ? 6 : 22) / W(); let xa = khu.length ? 40 : 4, ty = 0.45;
            for (let l = 0; l < 60; l++) {
                cam.position.set(0, ty, 0).addScaledVector(huong, xa); cam.lookAt(0, ty, 0); cam.updateMatrixWorld();
                let x1 = 0, y0 = 9, y1 = -9; diem.forEach(d => { v.set(d[0], d[1], d[2]).project(cam); x1 = Math.max(x1, Math.abs(v.x)); y0 = Math.min(y0, v.y); y1 = Math.max(y1, v.y); });
                const lechY = ((y1 + tren) + (y0 - day)) / 2; ty += lechY * xa * Math.tan(cam.fov * Math.PI / 360) * 0.9;
                const he = Math.max(x1 / (1 - ben), (y1 - y0) / (2 - day - tren)); if (Math.abs(he - 1) < 0.004 && Math.abs(lechY) < 0.004) break; xa *= 1 + (he - 1) * 0.85;
            }
            dk.target.set(0, ty, 0); dk.minDistance = xa * 0.4; dk.maxDistance = xa * 1.6; dk.update();
        }
        can();
        const nhan = c.tram.map((t, i) => { const d = document.createElement('button'); d.type = 'button'; d.className = 'nhan-tram'; d.textContent = (i + 1) + '. ' + t.ten; d.tabIndex = -1; d.onclick = () => doiTram(i); k.appendChild(d); return d; });
        khu.forEach(q => { q.nhan = document.createElement('div'); q.nhan.className = 'nhan-khu'; k.appendChild(q.nhan); });
        if (nhanQl) { nhanQl.el = document.createElement('div'); nhanQl.el.className = 'nhan-ql'; nhanQl.el.textContent = nhanQl.chu; k.appendChild(nhanQl.el); }
        const phong = he => { const v = cam.position.clone().sub(dk.target), l = Math.max(dk.minDistance, Math.min(dk.maxDistance, v.length() * he)); tuCan = false; cam.position.copy(dk.target).add(v.setLength(l)); dk.update(); R.can = true; chay(); };
        const nutP = document.createElement('div'); nutP.className = 'nut-phong'; nutP.setAttribute('role', 'group'); nutP.setAttribute('aria-label', 'Phóng to, thu nhỏ sơ đồ');
        [['+', 'Phóng to', () => phong(0.82)], ['−', 'Thu nhỏ', () => phong(1.22)], ['⟲', 'Về góc nhìn ban đầu', () => { tuCan = true; can(); R.can = true; chay(); }]].forEach(x => { const b = document.createElement('button'); b.type = 'button'; b.textContent = x[0]; b.title = x[1]; b.setAttribute('aria-label', x[1]); b.onclick = x[2]; nutP.appendChild(b); }); k.appendChild(nutP);
        const goi = document.createElement('div'); goi.className = 'goc'; goi.textContent = X.nguongHep === 1 ? 'Kéo xoay · Ctrl + cuộn để phóng · bấm trạm' : 'Kéo xoay · cuộn phóng · bấm trạm'; k.appendChild(goi);
        const bang = document.createElement('div'); bang.className = 'tt-luong' + (khu.length ? ' duoi' : ''); bang.hidden = true; k.appendChild(bang);
        R = { T, K, rd, sc, cam, dk, goc, khu, nhanQl, tram, tia, nhan, bang, k, c, cap: cacCap(c), mpT: 0, mp: null, hien: [], ds: [], can: true, raf: 0, ro: null, t0: performance.now() };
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
            if (h) doiTram(h.object.userData.tram);
        });
        apTrangThai(); chay();
    }
    const coThat = () => R.ds.some(x => x.st === 'chay'), coMoPhong = () => !!R && moPhong && !(X.DL && X.DL.tinh) && hoat() && !coThat();
    function apTrangThai() {                                // số liệu thật đổi: tính lại R.ds rồi tô cảnh
        if (!R) return;
        R.ds = trangThai(R.c, X.DL);
        if (!coMoPhong()) R.mp = null;
        toCanh(); chay();
    }
    function toCanh() {                                     // tô trạm theo trạng thái đang HIỂN THỊ (thật, hoặc mô phỏng khi không có lượt chạy)
        const T = R.T, L = h => new T.Color(h).convertSRGBToLinear();
        R.hien = R.mp ? R.mp.st : R.ds.map(x => x.st);
        const MAU = { chay: L('#2dd4bf'), cho: L('#F4B740'), loi: L('#FB7185'), xong: L('#34D399'), qua: L('#34D399'), nghi: L('#5b84ad'), khong: L('#46617f') };
        R.tram.forEach((t, i) => {                          // vòng quanh bệ = màu trạng thái; chùm sáng mạnh chỉ ở trạm đang chạy
            const s = R.hien[i], yen = s === 'khong' || s === 'nghi';
            t.vong.material.emissive.copy(MAU[s]); t.vong.material.emissiveIntensity = s === 'chay' ? 1.3 : yen ? 0.55 : 1;
            t.chum.uniforms.uI.value = s === 'chay' ? 0.55 : 0.18; t.quang.uniforms.uI.value = s === 'chay' ? 0.55 : 0.24; t.duoi.uniforms.uI.value = s === 'chay' ? 0.8 : 0.36;
            t.quet.visible = s === 'chay' && hoat();
            if (R.khu.length) { const m = yen ? 0.3 : s === 'cho' ? 0.72 : 1; t.vl.forEach(x => { if (x[2]) x[0].opacity = x[1] * m; else if (typeof x[1] === 'number') x[0].value = x[1] * m; else x[0].value.copy(x[1]).multiplyScalar(m); }); if (yen) { t.chum.uniforms.uI.value = 0.05; t.quang.uniforms.uI.value = 0.08; t.duoi.uniforms.uI.value = 0.12; } }
            if (s !== 'chay') { t.truc.rotation.y = GOC_TRAM; t.pha = 0; }
        });
        R.tia.forEach(e => {
            const qua = R.hien[e.a] === 'qua' || R.hien[e.a] === 'xong', n = qua && (R.hien[e.b] !== 'nghi' && R.hien[e.b] !== 'khong') ? 0.62 : 0.3;
            e.loi.uN.value = e.vo.uN.value = n;
            if (e.san) {                                    // thanh dẫn: màu = tiến độ, không theo màu trạm
                const dang = R.hien[e.b] === 'chay', m = dang ? '#2dd4bf' : qua && R.hien[e.b] !== 'nghi' && R.hien[e.b] !== 'khong' ? '#34D399' : '#4c79a8', cm = new T.Color(m); [e.loi, e.vo].forEach(u => { u.uE.value.set(cm.r, cm.g, cm.b); u.uE2.value.set(cm.r, cm.g, cm.b); u.uN.value = m === '#4c79a8' ? 0.42 : 0.85; }); e.mui.emissive.copy(L(m)); e.mui.emissiveIntensity = m === '#4c79a8' ? 0.55 : 1.1;
            }
            if (!R.mp && !(coThat() && hoat())) datTia(e, -1);
        });
        veBang(); veNhan(); R.can = true;
    }
    function datTia(e, u) {
        e.loi.uH.value = e.vo.uH.value = u; e.dau.visible = u >= 0 && u <= 1;
        if (e.dau.visible) { e.dg.getPoint(u, e.dau.position); }
    }
    function veBang() {                                     // nhãn góc: nói rõ đang chạy thật hay mô phỏng
        const b = R.bang, ten = f => R.c.tram.filter((_, i) => f(i)).map(t => t.ten).join(', '), n = Math.max.apply(null, R.cap) + 1;
        const thanh = k => '<i>' + Array.from({ length: n }, (_, j) => '<u' + (j <= k ? ' data-x' : '') + '></u>').join('') + '</i>';
        if (R.mp) { b.hidden = false; b.dataset.l = 'mp'; b.innerHTML = '<b>MÔ PHỎNG</b>' + (R.mp.het ? 'Hoàn thành ' + n + ' bước' : 'Bước ' + (R.mp.k + 1) + '/' + n + ': ' + esc(ten(i => R.cap[i] === R.mp.k))) + thanh(R.mp.k); }
        else if (coThat()) { const ds = R.ds.map((x, i) => x.st === 'chay' ? i : -1).filter(i => i >= 0); b.hidden = false; b.dataset.l = 'that'; b.innerHTML = '<b>ĐANG CHẠY THẬT</b>' + esc(ten(i => ds.indexOf(i) >= 0)); }
        else b.hidden = true;
    }
    function veNhan() {
        if (!R) return;
        const b = R.k.getBoundingClientRect(), p = new R.T.Vector3();
        const px = i => p.set(R.tram[i].tam.x, 0, 0).project(R.cam).x * b.width / 2, buoc = (R.khu.length ? b.width / 6.4 : R.c.noi ? b.width / 7.6 : Math.abs(px(1) - px(0))), gon = b.width < 560, rong = Math.max(88, Math.min(140, buoc * 1.16)) + 'px';      // nhãn không rộng quá một bước trạm
        const pxz = i => p.set(R.tram[i].tam.x, 0, R.tram[i].tam.z).project(R.cam).x * b.width / 2, kc = (i, j) => R.tram[j] ? Math.max(70, Math.round(Math.abs(pxz(j) - pxz(i)) - 6)) : 128;      // nhãn không rộng hơn khoảng cách hai trạm
        R.nhan.forEach((d, i) => { const mw = R.tram[i].nhan === 'phai' && !gon ? '104px' : R.tram[i].nhan === 'duoi2' && !gon ? kc(4, 5) + 'px' : R.khu.length && !gon ? kc(0, 1) + 'px' : rong; if (d.style.maxWidth !== mw) d.style.maxWidth = mw; const pt = !R.mp && R.hien[i] === 'chay' && R.ds[i].el && R.ds[i].el.phanTram != null ? ' ' + Math.round(R.ds[i].el.phanTram) + '%' : '', c = (gon ? '' + (i + 1) : (i + 1) + '.\u00a0' + R.c.tram[i].ten) + pt; if (d.textContent !== c) d.textContent = c; });      // màn hẹp: chỉ ghi số, tên có ở danh sách trạm
        if (R.nhanQl) { p.copy(R.nhanQl.p).project(R.cam); const e = R.nhanQl.el; e.style.left = (p.x + 1) / 2 * b.width - 9 + 'px'; e.style.top = (1 - p.y) / 2 * b.height + 'px'; e.style.display = gon ? 'none' : ''; }
        R.khu.forEach(q => {
            p.set(q.o[0] + 0.18, -0.09, q.o[1]).project(R.cam); q.nhan.style.left = Math.max(6, (p.x + 1) / 2 * b.width) + 'px'; q.nhan.style.top = (1 - p.y) / 2 * b.height + 'px'; q.nhan.style.display = gon ? 'none' : '';
            const st = q.tram.map(i => R.hien[i]), xong = st.filter(s => s === 'xong' || s === 'qua').length, tt = st.indexOf('chay') >= 0 ? 'chay' : xong === st.length ? 'xong' : '', ch = esc(q.ten) + '<small>' + xong + '/' + st.length + ' xong</small>';
            if (q._c !== ch) { q._c = ch; q.nhan.innerHTML = ch; q.nhan.dataset.tt = tt; q.vl.uniforms.uI.value = tt ? 1.6 : 0.7; }
        });
        R.nhan.forEach((d, i) => {
            const t = R.tram[i].tam, co = R.c.co || 1, kn = gon ? '' : R.tram[i].nhan, nua = d.offsetWidth / 2 + 6; let x, y;
            if (kn === 'phai') { p.set(t.x + 0.68 * co, 0, t.z).project(R.cam); x = (p.x + 1) / 2 * b.width + nua; y = (1 - p.y) / 2 * b.height - d.offsetHeight / 2; }      // bên phải bệ
            else if (kn === 'tren') { p.set(t.x, 1.32 * co, t.z).project(R.cam); x = (p.x + 1) / 2 * b.width; y = (1 - p.y) / 2 * b.height - d.offsetHeight - 6; }
            else if (kn === 'duoi2') { p.set(t.x, -0.09, t.z + (R.c.nhan_bus || 1.24)).project(R.cam); x = (p.x + 1) / 2 * b.width; y = (1 - p.y) / 2 * b.height + 3; }
            else { p.set(t.x, -0.09, t.z).project(R.cam); x = (p.x + 1) / 2 * b.width; p.set(t.x, -0.09, t.z + 0.62 * co).project(R.cam); y = (1 - p.y) / 2 * b.height + 9; }
            d.style.left = Math.max(nua, Math.min(b.width - nua, x)) + 'px'; d.style.top = y + 'px';
            const s = R.hien[i] || 'khong'; d.dataset.tt = s; d.dataset.st = s === 'chay' ? 'chay' : s === 'loi' ? 'loi' : ''; d.title = R.mp ? 'Đang mô phỏng' : NHAN[s];
            if (i === chonTram) d.setAttribute('data-chon', ''); else d.removeAttribute('data-chon');
        });
    }
    function hoat() { const o = el && el.querySelector('[data-hoat]'); return !giam && (!o || o.checked); }
    function chay() { if (R && !R.raf && !dungLai) R.raf = requestAnimationFrame(khung); }
    function khung(t) {
        if (!R) return;
        R.raf = 0;
        const dt = Math.min(0.05, ((t - (R._tr || t)) / 1000)); R._tr = t;
        const dong = buocHoat(dt), tat = R.dk.update();
        if (dong || tat || R.can) { R.rd.render(R.sc, R.cam); veNhan(); }
        R.can = false;
        if (dong || tat) R.raf = requestAnimationFrame(khung); else R._tr = 0;
    }
    function buocHoat(dt) {                                 // tiến hoạt ảnh dt giây; trả false khi không có gì chuyển động
        const mp = coMoPhong(), that = hoat() && coThat(); if (!mp && !that) return false;
        R.gio = (R.gio || 0) + dt;
        if (mp) {
            R.mpT += dt; const m = luotMoPhong(R.mpT, R.cap), cu = R.mp; R.mp = m;
            if (!cu || cu.k !== m.k || cu.het !== m.het || (cu.u >= 0) !== (m.u >= 0)) toCanh();
            R.tia.forEach(e => datTia(e, m.u >= 0 && R.cap[e.a] === m.k ? m.u * m.u * (3 - 2 * m.u) : -1));
        } else R.tia.forEach((e, i) => {                     // chạy thật: tia vào và ra khỏi trạm đang chạy, lặp lại
            datTia(e, R.hien[e.b] === 'chay' || R.hien[e.a] === 'chay' ? ((R.gio / 1.7 + (R.hien[e.a] === 'chay' ? 0.5 : 0)) % 1) * 1.15 : -1);
        });
        const nhip = (Math.sin(R.gio * 2.4) + 1) / 2;
        R.tram.forEach((tr, i) => {
            if (R.hien[i] !== 'chay') return;
            tr.pha = (tr.pha || 0) + dt * Math.PI * 2 / 9; tr.truc.rotation.y = GOC_TRAM + 0.42 * Math.sin(tr.pha * (R.mp ? 2 : 1)); tr.vong.material.emissiveIntensity = 0.9 + 0.5 * nhip;
            tr.quet.position.y = 0.62 - 0.56 * Math.cos(tr.pha * 9 / 1.9);
        });
        return true;
    }

    window.VLX3D = {
        async khoiTao(o, ctx, canhDau) {                     // ctx.chiCanh: chỉ hiện một cảnh (trang e-learning.html)
            X = ctx; el = o; chiMot = ctx.chiCanh || ''; dungKhung();
            try { const r = await fetch(GOC + 'danh_muc_el.json?t=' + Date.now()); DM = await r.json(); }
            catch (e) { el.innerHTML = '<p class="vlx-bao canh">Không đọc được danh mục quy trình (ui-assets/workflows-3d/danh_muc_el.json).</p>'; return; }
            dungLai = false;
            if (chiMot) DM.canh = DM.canh.filter(c => c.ma === chiMot);
            const dau = DM.canh.find(c => c.ma === canhDau) || DM.canh.find(c => tomTatCanh(c, X.DL) === 'chay') || DM.canh[0];
            moCanh(dau.ma);
        },
        capNhat() { if (!DM || !el) return; veNutCanh(); vePanel(); apTrangThai(); },
        tamDung(v) { dungLai = !!v; if (v && R && R.raf) { cancelAnimationFrame(R.raf); R.raf = 0; } else if (!v && R) { R.can = true; chay(); } },
        mo(ma) { if (DM && DM.canh.some(c => c.ma === ma) && ma !== chonCanh) moCanh(ma); },
        _tua(giay) { R.mpT = giay; R.mp = null; buocHoat(0.0001); },      // dựng ảnh / phim: nhảy tới giây thứ … của mô phỏng
        _buoc(dt) { buocHoat(dt); },
        _anh() { if (!R) return ''; R.rd.render(R.sc, R.cam); return R.rd.domElement.toDataURL('image/png'); },
        _moCanh: moCanh,                    // hai hàm dưới chỉ dùng cho kiểm thử (kiem_thu_web)
        _R: () => R
    };
})();
