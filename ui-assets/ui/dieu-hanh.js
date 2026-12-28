/* =====================================================================================
   ui-assets/ui/dieu-hanh.js - AI COMMAND CENTER 7 PHÂN HỆ                          [27/12/2026]
   Gói 01 (khung 7 phân hệ, Ctrl+K, thanh giám sát) · Gói 04 (Trung tâm tác vụ) · Gói 06 (Tài nguyên AI)
   · Gói 05 (chỉ mục ngữ nghĩa trên trang) · nạp Gói 02 (quy-trinh-3d.js) khi mở phân hệ Quy trình 3D.

   NGUYÊN TẮC (đề án mục G, H):
   - Chạy SAU commander.js, chỉ khi <html> có class "vlx". Không đổi ID, onclick, href hay hàm sẵn có của index.html:
     các khung cũ vẫn nằm nguyên trong trang, chỉ được gắn vào một phân hệ và ẩn/hiện theo phân hệ đang mở.
   - Tải trang KHÔNG gọi workflow nào. Chỉ ĐỌC: GitHub Actions API (danh sách lượt chạy) và các tệp JSON công khai trong kho.
   - Hai thao tác ghi duy nhất (Huỷ lượt chạy, Chạy lại phần lỗi) phải bấm, xác nhận, dùng mã có quyền ghi thầy đã nhập ở mục
     Lịch tác vụ, và được ghi nhật kí thao tác. Không lưu mã ở đâu khác.
   - Không giả lập tiến độ: chỉ hiện số bước GitHub báo (x/y bước), không có thì không hiện phần trăm.
   - Lỗi ở đây không ảnh hưởng mã nghiệp vụ: bọc try/catch, lỗi thì trả về bố cục cuộn dài của commander.js.
   Tắt riêng lớp này: Quản trị → "Dùng bố cục cuộn dài", hoặc bỏ 2 dòng [27/12/2026] trong index.html.
   ===================================================================================== */
(function () {
    'use strict';
    if (!document.documentElement.classList.contains('vlx')) return;
    const KHOA_TAT = 'vlx_phan_he';
    let tat = false; try { tat = localStorage.getItem(KHOA_TAT) === 'tat'; } catch (e) { }
    const nav = document.querySelector('.vlx-nav');
    if (tat) {
        if (nav) { const b = document.createElement('button'); b.type = 'button'; b.textContent = 'Dùng 7 phân hệ'; b.onclick = () => { try { localStorage.removeItem(KHOA_TAT); } catch (e) { } location.reload(); }; const d = nav.querySelector('.duoi'); if (d) d.prepend(b); }
        return;
    }
    const $ = (s, g) => (g || document).querySelector(s), $$ = (s, g) => Array.from((g || document).querySelectorAll(s));
    const tao = (the, lop, html) => { const e = document.createElement(the); if (lop) e.className = lop; if (html != null) e.innerHTML = html; return e; };
    const esc = s => String(s == null ? '' : s).replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
    const boDau = s => String(s || '').normalize('NFD').replace(/[\u0300-\u036f]/g, '').replace(/đ/g, 'd').replace(/Đ/g, 'D').toLowerCase();
    const so = n => (Math.round(n) || 0).toLocaleString('vi-VN');
    const gio = t => { const d = new Date(t); return isNaN(d) ? '' : d.toLocaleTimeString('vi-VN', { hour: '2-digit', minute: '2-digit' }) + ' ' + d.toLocaleDateString('vi-VN', { day: '2-digit', month: '2-digit' }); };
    const truoc = t => { const p = (Date.now() - new Date(t)) / 60000; if (!(p >= 0)) return ''; if (p < 1) return 'vừa xong'; if (p < 60) return Math.round(p) + ' phút trước'; if (p < 1440) return Math.round(p / 60) + ' giờ trước'; return Math.round(p / 1440) + ' ngày trước'; };
    const thoiLuong = ms => { const p = Math.round(ms / 60000); return p < 1 ? '<1 phút' : p < 60 ? p + ' phút' : Math.floor(p / 60) + ' giờ ' + (p % 60) + ' phút'; };
    const ghiNhatKy = m => { try { if (typeof qpGhiNhatKy === 'function') qpGhiNhatKy(m); } catch (e) { } };

    // ============================ DANH MỤC (một nguồn) ============================
    const AGENT = [
        { ma: 'kho-chung', ten: 'Kho chung', so: 0, mau: '#A78BFA', wf: ['doc_de', 'duyet_cau', 'tu_giai', 'chi_muc_trung', 'chi_muc_ngu_nghia', 'cuu_loai', 'cau_mau', 'ra_soat_ct', 'Xuat_de', 'quet-anh-cron', 'gan_mo_ta_anh', 'do_chat_luong'] },
        { ma: 'khao-thi', ten: 'Khảo thí & Ôn tập', so: 1, mau: '#38BDF8', wf: ['tao_de', 'sua_de', 'kiem_dinh_de', 'tron_de', 'tron_de_word', 'xuat_word', 'tao_kiem_tra_ma_tran_va_dac_ta', 'de_cuong', 've_hinh'] },
        { ma: 'giao-an', ten: 'Giáo án', so: 2, mau: '#34D399', wf: ['soan_giao_an', 'elearning'] },
        { ma: 'hsg', ten: 'Ôn thi HSG', so: 3, mau: '#FBBF24', wf: ['chuyen_de', 'phan_tich_de'] },
        { ma: 'thu-thap', ten: 'Thu thập tài liệu', so: 4, mau: '#22D3EE', wf: ['tim_kiem', 'tai_tai_lieu', 'thu_drive', 'van_ban'] },
        { ma: 'stem', ten: 'STEM & Thí nghiệm', so: 5, mau: '#2DD4BF', wf: [] },
        { ma: 'bao-ve', ten: 'Bảo vệ & Sao lưu', so: 6, mau: '#818CF8', wf: ['canh_gac', 'kiem_thu', 'quota_phut'] },
        { ma: 'meta', ten: 'Meta-Agent', so: 7, mau: '#FB923C', wf: ['bo_nao', 'quota_gemini'] },
        { ma: 'nghien-cuu', ten: 'Nghiên cứu & Sáng kiến', so: 8, mau: '#F472B6', wf: ['nghien_cuu'] },
        { ma: 'video', ten: 'Video bài giảng', so: 9, mau: '#F87171', wf: ['video'] },
        { ma: 'e-learning', ten: 'E-learning', so: null, mau: '#A3E635', wf: [], khongPhim: true }   // [28/12/2026]
    ];
    const TEN_WF = {
        doc_de: 'Đọc đề', duyet_cau: 'Duyệt câu', tu_giai: 'Tự giải', chi_muc_trung: 'Chỉ mục chống trùng', chi_muc_ngu_nghia: 'Chỉ mục ngữ nghĩa',
        cuu_loai: 'Cứu câu bị loại', cau_mau: 'Câu mẫu', ra_soat_ct: 'Rà soát CT 2018', Xuat_de: 'Xuất dữ liệu', 'quet-anh-cron': 'Quét bù hình ảnh',
        gan_mo_ta_anh: 'Gắn mô tả ảnh', do_chat_luong: 'Đo chất lượng', tao_de: 'Tạo đề', sua_de: 'Sửa đề', kiem_dinh_de: 'Kiểm định đề',
        tron_de: 'Trộn đề', tron_de_word: 'Trộn đề từ Word', xuat_word: 'Xuất Word', tao_kiem_tra_ma_tran_va_dac_ta: 'Ma trận & đặc tả',
        de_cuong: 'Đề cương', ve_hinh: 'Vẽ hình', soan_giao_an: 'Soạn giáo án', elearning: 'E-learning', chuyen_de: 'Chuyên đề HSG',
        phan_tich_de: 'Phân tích đề', tim_kiem: 'Tìm tài liệu', tai_tai_lieu: 'Tải tài liệu', thu_drive: 'Thử Drive', van_ban: 'Văn bản',
        canh_gac: 'Canh gác', kiem_thu: 'Kiểm thử', quota_phut: 'Phút chạy', bo_nao: 'Bộ não AI', quota_gemini: 'Hạn mức Gemini',
        nghien_cuu: 'Nghiên cứu', video: 'Video', pages_build_deployment: 'Đăng trang web', sua_de_xuong: 'Sửa đề (xưởng)', quet_bu_hinh_anh: 'Quét bù hình ảnh'
    };
    // Thời gian tối đa (timeout-minutes) đọc từ workflow ngày 27/12/2026. Lượt đang chạy sẽ đọc lại tệp .yml thật nếu được.
    const HAN_PHUT = { Xuat_de: 15, bo_nao: 15, canh_gac: 15, cau_mau: 45, chi_muc_ngu_nghia: 25, chi_muc_trung: 20, chuyen_de: 60, cuu_loai: 80, de_cuong: 45,
        do_chat_luong: 30, doc_de: 120, duyet_cau: 170, elearning: 55, gan_mo_ta_anh: 60, kiem_dinh_de: 40, kiem_thu: 15, nghien_cuu: 30, phan_tich_de: 45,
        'quet-anh-cron': 120, quota_gemini: 5, quota_phut: 10, ra_soat_ct: 115, soan_giao_an: 120, sua_de: 30, tai_tai_lieu: 25, tao_de: 45,
        tao_kiem_tra_ma_tran_va_dac_ta: 45, thu_drive: 5, tim_kiem: 30, tron_de: 30, tron_de_word: 20, tu_giai: 80, van_ban: 30, ve_hinh: 20, video: 40, xuat_word: 15 };
    const agentCuaWf = wf => AGENT.find(a => a.wf.indexOf(wf) >= 0);
    const tenWf = wf => TEN_WF[wf] || wf;

    const PH = [
        { id: 'tong-quan', so: '01', ten: 'Tổng quan', mo: 'Trung tâm chỉ huy: chỉ số chính, tác vụ mới nhất, cảnh báo cần xử lí.' },
        { id: 'tac-vu', so: '', con: true, ten: 'Trung tâm tác vụ', mo: 'Mọi lượt chạy của xưởng trên GitHub Actions: đang chạy, chờ, lỗi, hoàn thành, bị huỷ.' },
        { id: 'agent', so: '02', ten: 'AI Agents', mo: 'Mười một agent: năng lực, trạng thái, tác vụ xưởng và phim giới thiệu.' },
        { id: 'quy-trinh', so: '03', ten: 'Quy trình 3D', mo: 'Dây chuyền xử lí từng agent. Trạm chỉ sáng khi có lượt chạy thật.' },
        { id: 'bo-nao', so: '04', ten: 'Bộ não AI', mo: 'Phân vai model theo sở trường, nguồn khác hãng và quy tắc kiểm định.' },
        { id: 'kho', so: '05', ten: 'Kho dữ liệu', mo: 'Câu hỏi cần duyệt, cứu câu bị loại và chỉ mục ngữ nghĩa (câu cùng ý).' },
        { id: 'phan-tich', so: '06', ten: 'Phân tích', mo: 'Phút chạy, hạn mức khoá API, neuron Cloudflare, tỉ lệ thành công từng tác vụ.' },
        { id: 'quan-tri', so: '07', ten: 'Quản trị', mo: 'Lịch chạy, nhật kí, kho GitHub và mã truy cập, nhật kí thao tác, quay về bố cục cũ.' }
    ];

    // ============================ NGUỒN SỐ LIỆU ============================
    const DL = { runs: null, runsLuc: 0, runsLoi: '', resetLuc: 0, tep: {}, tepLuc: {}, jobs: {}, yml: {}, ngheo: [] };
    const ngheo = f => DL.ngheo.push(f), bao = () => DL.ngheo.forEach(f => { try { f(); } catch (e) { console.warn('dieu-hanh:', e); } });
    function thietLap() {
        let kho = '', maDoc = '', maGhi = '';
        try { kho = (localStorage.getItem('quotaPhut_kho') || '').trim(); maDoc = (localStorage.getItem('quotaPhut_maGitHub') || '').trim(); maGhi = (sessionStorage.getItem('lichLuot_maGhi') || '').trim(); } catch (e) { }
        if (!kho) {
            const h = location.hostname, chu = h.endsWith('.github.io') ? h.split('.')[0] : '';
            if (chu) kho = chu + '/' + (location.pathname.split('/')[1] || 'vatli-xuong').replace(/\.html?$/i, '');
        }
        return { kho, maDoc, maGhi };
    }
    async function goiGh(duong, cach, ma) {
        const t = thietLap(), m = ma || t.maDoc, h = { Accept: 'application/vnd.github+json' };
        if (!t.kho) { const e = new Error('Chưa biết kho GitHub'); e.status = 0; throw e; }
        if (m) h.Authorization = 'Bearer ' + m;
        const r = await fetch('https://api.github.com/repos/' + t.kho + duong, { method: cach || 'GET', headers: h, cache: 'no-store' });
        if (!r.ok) {
            const e = new Error('HTTP ' + r.status); e.status = r.status;
            const rs = parseInt(r.headers.get('x-ratelimit-reset') || '0', 10); if ((r.status === 403 || r.status === 429) && rs) DL.resetLuc = rs * 1000;
            throw e;
        }
        return r.status === 202 || r.status === 204 ? {} : r.json();
    }
    let dangDocRuns = null;
    async function docRuns(lamMoi) {
        if (dangDocRuns) return dangDocRuns;
        if (!lamMoi && DL.runs && Date.now() - DL.runsLuc < 50000) return DL.runs;
        if (DL.resetLuc > Date.now() && !lamMoi) return DL.runs;
        dangDocRuns = (async () => {
            try {
                const j = await goiGh('/actions/runs?per_page=100');
                DL.runs = (j.workflow_runs || []).map(r => {
                    const wf = String(r.path || '').split('/').pop().replace(/\.ya?ml$/i, '') || r.name;
                    return { id: r.id, wf, ten: tenWf(wf), st: r.status, kl: r.conclusion, su: r.event, bd: r.run_started_at || r.created_at, cn: r.updated_at,
                        url: r.html_url, lan: r.run_attempt || 1, tieuDe: r.display_title || '' };
                });
                DL.runsLuc = Date.now(); DL.runsLoi = '';
                try { sessionStorage.setItem('vlx_runs', JSON.stringify({ luc: DL.runsLuc, runs: DL.runs })); } catch (e) { }
                const dang = DL.runs.filter(r => r.st === 'in_progress').slice(0, 3);
                await Promise.all(dang.map(r => docJobs(r).catch(() => null)));
            } catch (e) {
                DL.runsLoi = e.status === 0 ? 'Chưa biết kho GitHub của xưởng: nhập ở Quản trị → Nguồn số liệu.'
                    : (e.status === 403 || e.status === 429) ? 'GitHub tạm giới hạn lượt đọc' + (DL.resetLuc ? ', thử lại lúc ' + new Date(DL.resetLuc).toLocaleTimeString('vi-VN', { hour: '2-digit', minute: '2-digit' }) : '') + '. Nhập mã đọc ở Quản trị để có thêm lượt.'
                    : e.status === 404 ? 'Không thấy kho GitHub (sai tên kho, hoặc kho riêng tư mà chưa có mã đọc).' : 'Không đọc được GitHub (' + e.message + ').';
                if (!DL.runs) { try { const c = JSON.parse(sessionStorage.getItem('vlx_runs') || 'null'); if (c) { DL.runs = c.runs; DL.runsLuc = c.luc; } } catch (x) { } }
            } finally { dangDocRuns = null; bao(); }
            return DL.runs;
        })();
        return dangDocRuns;
    }
    async function docJobs(r) {
        const j = await goiGh('/actions/runs/' + r.id + '/jobs?per_page=20');
        const buoc = []; (j.jobs || []).forEach(x => (x.steps || []).forEach(s => buoc.push({ ten: s.name, st: s.status, kl: s.conclusion })));
        DL.jobs[r.id] = { luc: Date.now(), buoc, xong: buoc.filter(s => s.st === 'completed').length, dang: (buoc.find(s => s.st === 'in_progress') || {}).ten || '' };
        if (!DL.yml[r.wf]) {
            try {
                const t = thietLap(), x = await fetch('https://raw.githubusercontent.com/' + t.kho + '/HEAD/.github/workflows/' + encodeURIComponent(r.wf) + '.yml', { cache: 'no-store' });
                if (x.ok) { const m = (await x.text()).match(/timeout-minutes:\s*(\d+)/g); if (m) DL.yml[r.wf] = Math.max.apply(null, m.map(s => parseInt(s.replace(/\D+/g, ''), 10))); }
            } catch (e) { }
        }
    }
    async function docTep(ten, lamMoi) {
        if (!lamMoi && DL.tepLuc[ten] && Date.now() - DL.tepLuc[ten] < 300000) return DL.tep[ten];
        try { const r = await fetch(ten + '?t=' + Date.now(), { cache: 'no-store' }); DL.tep[ten] = r.ok ? await r.json() : null; }
        catch (e) { DL.tep[ten] = null; }
        DL.tepLuc[ten] = Date.now(); bao();
        return DL.tep[ten];
    }
    const TEP = ['quota_gemini.json', 'cf_su_dung.json', 'suc_khoe_agent.json', 'phan_vai.json', 'openrouter_cau_hinh.json', 'chi_muc_ngu_nghia/tuong_tu.json'];
    const hanCuaRun = r => DL.yml[r.wf] || HAN_PHUT[r.wf] || 60;

    // ============================ PHÂN LOẠI LƯỢT CHẠY ============================
    function nhom(r) {
        if (r.st === 'in_progress') return 'chay';
        if (r.st === 'queued' || r.st === 'waiting' || r.st === 'pending' || r.st === 'requested') return 'cho';
        if (r.kl === 'success') return 'xong';
        if (r.kl === 'cancelled' || r.kl === 'skipped') return 'huy';
        if (r.kl === 'failure' || r.kl === 'timed_out' || r.kl === 'startup_failure') return 'loi';
        if (r.kl === 'action_required') return 'can';
        return 'khac';
    }
    const NHAN_NHOM = { chay: 'Đang chạy', cho: 'Đang chờ', loi: 'Lỗi', can: 'Cần can thiệp', xong: 'Hoàn thành', huy: 'Đã huỷ', khac: 'Khác' };
    function phanTich() {
        const ds = DL.runs || [], bay = Date.now(), dem = { chay: 0, cho: 0, loi: 0, xong: 0, huy: 0, can: 0, khac: 0 }, loi24 = [], quaGio = [], trung = [];
        ds.forEach(r => { dem[nhom(r)]++; });
        ds.forEach(r => {
            const n = nhom(r);
            if ((n === 'loi') && bay - new Date(r.cn) < 864e5) loi24.push(r);
            if (n === 'chay') { const p = (bay - new Date(r.bd)) / 60000, h = hanCuaRun(r); if (p > h * 0.85) quaGio.push({ r, p, h }); }
        });
        const hoatDong = {}; ds.filter(r => nhom(r) === 'chay' || nhom(r) === 'cho').forEach(r => { (hoatDong[r.wf] = hoatDong[r.wf] || []).push(r); });
        Object.keys(hoatDong).forEach(w => { if (hoatDong[w].length > 1) trung.push({ wf: w, ds: hoatDong[w] }); });
        return { dem, loi24, quaGio, trung };
    }
    function canhBao() {
        const c = [], p = DL.runs ? phanTich() : null, q = DL.tep['quota_gemini.json'], cf = DL.tep['cf_su_dung.json'], sk = DL.tep['suc_khoe_agent.json'];
        if (DL.runsLoi) c.push({ muc: 'medium', tieu: 'Chưa đồng bộ GitHub', mo: DL.runsLoi, den: 'quan-tri' });
        if (p) {
            const g = {}; p.loi24.forEach(r => { (g[r.wf] = g[r.wf] || []).push(r); });
            Object.keys(g).forEach(w => c.push({ muc: g[w].length > 1 ? 'critical' : 'high', tieu: tenWf(w) + ' lỗi ' + g[w].length + ' lần trong 24 giờ', mo: 'Lần gần nhất ' + truoc(g[w][0].cn) + '. Mở nhật kí lượt chạy để xem bước hỏng.', url: g[w][0].url, den: 'tac-vu', loc: w }));
            p.quaGio.forEach(x => c.push({ muc: x.p > x.h ? 'critical' : 'high', tieu: tenWf(x.r.wf) + ' chạy lâu bất thường', mo: 'Đã chạy ' + thoiLuong(x.p * 60000) + ', giới hạn ' + x.h + ' phút' + (x.p > x.h ? ' (GitHub sắp dừng lượt này)' : '') + '.', url: x.r.url, den: 'tac-vu' }));
            p.trung.forEach(x => c.push({ muc: 'medium', tieu: tenWf(x.wf) + ': ' + x.ds.length + ' lượt cùng lúc', mo: 'Các lượt cùng nhóm concurrency: lượt đang chờ cũ có thể bị GitHub huỷ. Không bấm chạy thêm.', den: 'tac-vu', loc: x.wf }));
        }
        if (q && Array.isArray(q.khoa)) {
            const het = q.khoa.filter(k => k.trang_thai === 'het'), cu = (Date.now() - Date.parse(q.cap_nhat)) / 36e5;
            if (het.length === q.khoa.length && q.khoa.length) c.push({ muc: 'critical', tieu: 'Mọi khoá API đã hết hạn mức hôm nay', mo: 'Các việc gọi AI sẽ hoãn tới khi hạn mức đặt lại.', den: 'phan-tich' });
            else if (het.length) c.push({ muc: 'medium', tieu: het.length + '/' + q.khoa.length + ' khoá API hết hạn mức', mo: het.slice(0, 3).map(k => k.nhan).join(', ') + (het.length > 3 ? '…' : ''), den: 'phan-tich' });
            if (cu > 36) c.push({ muc: 'low', tieu: 'Số liệu hạn mức khoá đã cũ', mo: 'Cập nhật ' + truoc(q.cap_nhat) + '. Chạy "Xuất dữ liệu" để làm mới.', den: 'phan-tich' });
        }
        if (cf && cf.tran_xuong) {
            const hn = cf.hom_nay === new Date().toISOString().slice(0, 10) ? cf.da_dung : 0, ti = hn / cf.tran_xuong;
            if (ti >= 1) c.push({ muc: 'medium', tieu: 'Cloudflare đã chạm trần neuron hôm nay', mo: 'Chỉ mục ngữ nghĩa và trọng tài tạm dừng tới ' + gio(cf.dat_lai_luc) + '.', den: 'phan-tich' });
            else if (ti >= 0.8) c.push({ muc: 'low', tieu: 'Cloudflare đã dùng ' + Math.round(ti * 100) + '% trần neuron hôm nay', mo: 'Đặt lại lúc ' + gio(cf.dat_lai_luc) + '.', den: 'phan-tich' });
        }
        if (sk && Array.isArray(sk.agent) && sk.agent.length) {
            const xau = sk.agent.filter(a => a.trang_thai === 'chua_tot');
            if (xau.length) c.push({ muc: 'high', tieu: xau.length + ' agent chưa chạy tốt', mo: xau.slice(0, 4).map(a => a.ten + ' (' + a.ly_do + ')').join('; '), den: 'agent' });
        }
        const thu = { critical: 0, high: 1, medium: 2, low: 3, success: 4 };
        c.sort((a, b) => thu[a.muc] - thu[b.muc]);
        if (!c.length && DL.runs) c.push({ muc: 'success', tieu: 'Không có cảnh báo', mo: 'Không có lượt lỗi trong 24 giờ, không lượt nào chạy quá giờ.' });
        return c;
    }
    const NHAN_MUC = { critical: 'Nghiêm trọng', high: 'Cao', medium: 'Trung bình', low: 'Thấp', success: 'Ổn' };

    // ============================ DỰNG KHUNG PHÂN HỆ ============================
    const khung = $('body > .max-w-7xl'), cot = $('.space-y-6', khung);
    if (!khung || !cot || !nav) return;
    document.documentElement.classList.add('vlx-ph');
    const GAN = []; // [phần tử, id phân hệ]
    const gan = (el, ph) => { if (el) { el.dataset.ph = ph; GAN.push([el, ph]); } };
    $$('.vlx-vung').forEach(v => v.classList.add('vlx-an-han'));                      // tên phân khu cũ: thay bằng đầu phân hệ
    gan($('.vlx-hero'), 'tong-quan');
    gan($('.vlx-agents'), 'agent');
    gan($('#vlx-suc-khoe'), 'agent');
    gan($('#quota-phut-section'), 'phan-tich');
    gan($('#han-muc-khoa-section'), 'phan-tich');
    gan($('#duyet-cau-section'), 'kho');
    gan($('#cuu-cau-section'), 'kho');
    gan($('#lich-luot-section'), 'quan-tri');
    gan($('#vlx-nhat-ky'), 'quan-tri');
    Array.from(cot.children).forEach(c => { if (!c.dataset.ph && !c.classList.contains('vlx-vung')) gan(c, 'quan-tri'); });   // khung lạ (bản sau thêm): vẫn tìm thấy ở Quản trị

    const dauPH = {};
    PH.forEach(p => {
        const d = tao('div', 'vlx-dau-ph', '<div><span class="so">' + (p.so || '01') + '</span><h2 id="ph-tieu-' + p.id + '">' + esc(p.ten) + '</h2></div><p>' + esc(p.mo) + '</p>');
        d.setAttribute('role', 'region'); d.setAttribute('aria-labelledby', 'ph-tieu-' + p.id);
        dauPH[p.id] = d; gan(d, p.id);
    });
    const moi = id => { const d = tao('section', 'vlx-o'); d.id = id; return d; };

    // --- 01 Tổng quan
    const kpi = moi('vlx-kpi'); kpi.classList.add('vlx-kpi');
    const tq = tao('div', 'vlx-luoi-2'); const tqTv = moi('vlx-tq-tac-vu'), tqCb = moi('vlx-tq-canh-bao'); tq.append(tqTv, tqCb);
    // --- Trung tâm tác vụ
    const tcc = moi('vlx-tcc');
    // --- 02 Agent: chi tiết từng agent
    const agCt = moi('vlx-agent-chi-tiet');
    // --- 03 Quy trình 3D
    const qt = moi('vlx-quy-trinh');
    // --- 04 Bộ não AI
    const bn = moi('vlx-bo-nao');
    // --- 05 Kho: chỉ mục ngữ nghĩa
    const nn = moi('vlx-ngu-nghia');
    // --- 06 Phân tích
    const pt = moi('vlx-phan-tich-tac-vu'), cfO = moi('vlx-cloudflare');
    // --- 07 Quản trị
    const qtri = moi('vlx-quan-tri');

    const hero = $('.vlx-hero');
    const dau = cot.firstElementChild;
    const chen = (el, ph, truocEl) => { gan(el, ph); cot.insertBefore(el, truocEl || null); };
    // Thứ tự trong cột: đầu phân hệ rồi tới khung của nó. Khung cũ giữ nguyên vị trí tương đối.
    if (hero) { hero.before(dauPH['tong-quan']); hero.after(kpi); kpi.after(tq); gan(kpi, 'tong-quan'); gan(tq, 'tong-quan'); }
    else { chen(dauPH['tong-quan'], 'tong-quan', dau); chen(kpi, 'tong-quan', dau); chen(tq, 'tong-quan', dau); }
    chen(dauPH['tac-vu'], 'tac-vu', dau); chen(tcc, 'tac-vu', dau);
    const ag = $('.vlx-agents'); if (ag) { ag.before(dauPH.agent); ag.after(agCt); gan(agCt, 'agent'); }
    chen(dauPH['quy-trinh'], 'quy-trinh', dau); chen(qt, 'quy-trinh', dau);
    chen(dauPH['bo-nao'], 'bo-nao', dau); chen(bn, 'bo-nao', dau);
    const dc = $('#duyet-cau-section'); chen(dauPH.kho, 'kho', dc || null); chen(nn, 'kho', dc ? dc.nextSibling : null);
    const qpS = $('#quota-phut-section'); chen(dauPH['phan-tich'], 'phan-tich', qpS || null); chen(pt, 'phan-tich', qpS || null); chen(cfO, 'phan-tich', $('#han-muc-khoa-section') ? $('#han-muc-khoa-section').nextSibling : null);
    const llS = $('#lich-luot-section'); chen(dauPH['quan-tri'], 'quan-tri', llS || null); chen(qtri, 'quan-tri', llS || null);

    // ============================ ĐIỀU HƯỚNG ============================
    $$('a.muc, .nhom', nav).forEach(x => x.remove());
    const hieu = $('.vlx-hieu', nav), lkPH = {};
    const timNut = tao('button', 'vlx-tim', '<span>Tìm nhanh…</span><kbd>Ctrl K</kbd>'); timNut.type = 'button'; timNut.setAttribute('aria-label', 'Mở bảng tìm nhanh (Ctrl+K)');
    hieu.after(timNut);
    let truocNut = timNut;
    PH.forEach(p => {
        const a = tao('a', 'muc' + (p.con ? ' con' : ''), (p.so ? '<span class="so">' + p.so + '</span>' : '<span class="so">↳</span>') + '<span class="ten">' + esc(p.ten) + '</span><span class="dem" hidden></span>');
        a.href = '#/' + p.id; lkPH[p.id] = a; truocNut.after(a); truocNut = a;
    });
    let hien = '';
    function moPH(id, cuonToi) {
        if (!PH.some(p => p.id === id)) id = 'tong-quan';
        hien = id;
        GAN.forEach(([el, ph]) => el.classList.toggle('vlx-an', ph !== id));
        Object.keys(lkPH).forEach(k => { if (k === id) lkPH[k].setAttribute('aria-current', 'page'); else lkPH[k].removeAttribute('aria-current'); });
        if (innerWidth <= 1180 && lkPH[id]) nav.scrollTo({ left: lkPH[id].offsetLeft - 80 });
        document.title = (PH.find(p => p.id === id) || {}).ten + ' · Physics Agent Commander';
        if (cuonToi) { const el = document.getElementById(cuonToi); if (el) requestAnimationFrame(() => el.scrollIntoView({ block: 'start' })); }
        else scrollTo({ top: 0 });
        window.dispatchEvent(new Event('resize'));     // biểu đồ cũ vẽ lại theo bề rộng thật
        veTheoPH();
        if (id === 'quy-trinh') napQuyTrinh();
        else if (window.VLX3D) window.VLX3D.tamDung(true);
    }
    function theoHash() {
        const h = decodeURIComponent(location.hash.slice(1));
        if (h.startsWith('/')) { const [id, loc] = h.slice(1).split('?'); if (loc && id === 'tac-vu') locTv.wf = new URLSearchParams(loc).get('wf') || ''; moPH(id); return; }
        const el = h && document.getElementById(h);
        if (el) { const g = GAN.find(([e]) => e === el || e.contains(el)); moPH(g ? g[1] : 'tong-quan', h); return; }
        moPH(hien || 'tong-quan');
    }
    addEventListener('hashchange', theoHash);

    // ============================ VẼ: TỔNG QUAN ============================
    const nhanNguon = (nguon, luc, loi) => '<span class="vlx-nguon' + (loi ? ' loi' : '') + '">' + esc(nguon) + (luc ? ' · ' + esc(truoc(luc)) : '') + (loi ? ' · chưa đồng bộ' : '') + '</span>';
    function veKpi() {
        const p = DL.runs ? phanTich() : null, sk = DL.tep['suc_khoe_agent.json'], q = DL.tep['quota_gemini.json'], cf = DL.tep['cf_su_dung.json'];
        const skCo = sk && Array.isArray(sk.agent) && sk.agent.length, tot = skCo ? sk.agent.filter(a => a.trang_thai === 'tot').length : null;
        const khoa = q && Array.isArray(q.khoa) ? q.khoa : null, con = khoa ? khoa.filter(k => k.trang_thai !== 'het').length : null;
        const cfHn = cf && cf.hom_nay === new Date().toISOString().slice(0, 10) ? cf.da_dung : (cf ? 0 : null);
        const o = (nhan, gt, phu, muc, nguon, den) => '<a class="vlx-kpi-o"' + (muc ? ' data-muc="' + muc + '"' : '') + ' href="#/' + den + '"><span class="nhan">' + nhan + '</span><span class="vlx-so">' + gt + '</span><span class="phu">' + phu + '</span>' + nguon + '</a>';
        kpi.innerHTML =
            o('Agent', String(AGENT.length), 'agent chuyên môn', '', nhanNguon('danh mục', null), 'agent') +
            o('Agent chạy tốt', tot == null ? '–' : tot + '<small> / ' + sk.agent.length + '</small>', tot == null ? 'chưa có số liệu sức khoẻ' : (sk.agent.length - tot) + ' agent chưa tốt / chưa rõ', tot == null ? '' : tot >= 8 ? 'tot' : tot >= 5 ? 'canh' : 'loi', nhanNguon('suc_khoe_agent.json', sk && sk.cap_nhat, !skCo), 'agent') +
            o('Tác vụ đang chạy', p ? p.dem.chay + (p.dem.cho ? '<small> + ' + p.dem.cho + ' chờ</small>' : '') : '–', p ? (p.quaGio.length ? p.quaGio.length + ' lượt chạy lâu bất thường' : 'không lượt nào quá giờ') : 'chưa đọc được GitHub', p ? (p.quaGio.length ? 'canh' : 'tot') : '', nhanNguon('GitHub Actions', DL.runsLuc || null, !!DL.runsLoi), 'tac-vu') +
            o('Tác vụ lỗi 24 giờ', p ? String(p.loi24.length) : '–', p ? (p.loi24.length ? 'xem ở Trung tâm tác vụ' : 'không có lượt lỗi') : 'chưa đọc được GitHub', p ? (p.loi24.length ? 'loi' : 'tot') : '', nhanNguon('GitHub Actions', DL.runsLuc || null, !!DL.runsLoi), 'tac-vu') +
            o('Khoá API còn hạn mức', con == null ? '–' : con + '<small> / ' + khoa.length + '</small>', cf ? 'Cloudflare ' + so(cfHn) + '/' + so(cf.tran_xuong) + ' neuron' : 'Gemini, Groq, OpenRouter', con == null ? '' : con === 0 ? 'loi' : con < khoa.length ? 'canh' : 'tot', nhanNguon('quota_gemini.json', q && q.cap_nhat, !khoa), 'phan-tich');
    }
    const CHIP = { chay: 'chay', cho: 'cho', loi: 'loi', can: 'loi', xong: 'xong', huy: 'huy', khac: 'huy' };
    function dongTv(r, gon) {
        const n = nhom(r), j = DL.jobs[r.id], a = agentCuaWf(r.wf);
        const tien = n === 'chay' && j && j.buoc.length ? '<span class="buoc" title="' + esc(j.dang || '') + '">bước ' + j.xong + '/' + j.buoc.length + (j.dang ? ': ' + esc(j.dang) : '') + '</span>' : '';
        const tg = n === 'chay' ? 'đã chạy ' + thoiLuong(Date.now() - new Date(r.bd)) : n === 'cho' ? 'chờ từ ' + truoc(r.bd) : thoiLuong(new Date(r.cn) - new Date(r.bd)) + ' · ' + truoc(r.cn);
        return '<li class="vlx-tv" data-nhom="' + n + '"><span class="vlx-chip ' + CHIP[n] + '">' + NHAN_NHOM[n] + '</span><div class="than"><b>' + esc(r.ten) + '</b>' +
            (a ? '<span class="ag" style="--m:' + a.mau + '">' + esc(a.ten) + '</span>' : '') + '<span class="tg">' + (r.su === 'schedule' ? 'theo lịch' : r.su === 'workflow_dispatch' ? 'chạy tay' : esc(r.su)) + ' · ' + tg + (r.lan > 1 ? ' · lần ' + r.lan : '') + '</span>' + tien + '</div>' +
            (gon ? '' : nutTv(r, n)) + '<a class="mo" href="' + esc(r.url) + '" target="_blank" rel="noopener" aria-label="Mở nhật kí lượt chạy ' + esc(r.ten) + ' trên GitHub">Nhật kí ↗</a></li>';
    }
    function veTongQuanTv() {
        const ds = (DL.runs || []).slice().sort((a, b) => ({ chay: 0, cho: 1 }[nhom(a)] ?? 2) - ({ chay: 0, cho: 1 }[nhom(b)] ?? 2) || new Date(b.bd) - new Date(a.bd)).slice(0, 7);
        tqTv.innerHTML = '<div class="vlx-o-dau"><h3>Tác vụ mới nhất</h3>' + nhanNguon('GitHub Actions', DL.runsLuc || null, !!DL.runsLoi) + '<a class="vlx-lk" href="#/tac-vu">Tất cả tác vụ →</a></div>' +
            (ds.length ? '<ul class="vlx-ds-tv gon">' + ds.map(r => dongTv(r, true)).join('') + '</ul>' : '<p class="vlx-trong">' + (DL.runsLoi ? esc(DL.runsLoi) : DL.runs ? 'Chưa có lượt chạy nào.' : 'Đang đọc GitHub…') + '</p>');
    }
    function veCanhBao() {
        const c = canhBao();
        const dem = c.filter(x => x.muc !== 'success').length;
        const d = lkPH['tong-quan'] && $('.dem', lkPH['tong-quan']); if (d) { d.hidden = !dem; d.textContent = dem; }
        tqCb.innerHTML = '<div class="vlx-o-dau"><h3>Cảnh báo ưu tiên</h3><span class="vlx-nguon">gom theo tác vụ, nặng trước</span></div>' +
            '<ul class="vlx-ds-cb">' + c.slice(0, 7).map(x => '<li data-muc="' + x.muc + '"><span class="muc">' + NHAN_MUC[x.muc] + '</span><div><b>' + esc(x.tieu) + '</b><span>' + esc(x.mo) + '</span></div>' +
                (x.url ? '<a href="' + esc(x.url) + '" target="_blank" rel="noopener">Nhật kí ↗</a>' : x.den ? '<a href="#/' + x.den + (x.loc ? '?wf=' + encodeURIComponent(x.loc) : '') + '">Xem</a>' : '') + '</li>').join('') + '</ul>' +
            (c.length > 7 ? '<p class="vlx-trong">Còn ' + (c.length - 7) + ' cảnh báo thấp hơn.</p>' : '');
    }

    // ============================ VẼ: TRUNG TÂM TÁC VỤ ============================
    const locTv = { nhom: 'tat-ca', wf: '', chu: '' };
    function nutTv(r, n) {
        const t = thietLap(), coMa = !!t.maGhi, dangHd = (DL.runs || []).some(x => x.wf === r.wf && x.id !== r.id && (nhom(x) === 'chay' || nhom(x) === 'cho'));
        if (n === 'chay' || n === 'cho') return '<button type="button" class="vlx-nut-nho canh" data-huy="' + r.id + '"' + (coMa ? '' : ' disabled title="Cần mã GitHub có quyền ghi (Quản trị → Lịch tác vụ)"') + '>Huỷ</button>';
        if (n === 'loi') return '<button type="button" class="vlx-nut-nho" data-chay-lai="' + r.id + '"' + (!coMa ? ' disabled title="Cần mã GitHub có quyền ghi (Quản trị → Lịch tác vụ)"' : dangHd ? ' disabled title="Tác vụ này đang có lượt chạy/chờ: không chạy lại để tránh chạy trùng"' : '') + '>Chạy lại phần lỗi</button>';
        return '';
    }
    function veTcc() {
        const ds = DL.runs || [], p = DL.runs ? phanTich() : { dem: {} };
        const tab = [['tat-ca', 'Tất cả', ds.length], ['chay', 'Đang chạy', p.dem.chay || 0], ['cho', 'Đang chờ', p.dem.cho || 0], ['loi', 'Lỗi', (p.dem.loi || 0) + (p.dem.can || 0)], ['xong', 'Hoàn thành', p.dem.xong || 0], ['huy', 'Đã huỷ', p.dem.huy || 0]];
        const wfs = Array.from(new Set(ds.map(r => r.wf))).sort((a, b) => tenWf(a).localeCompare(tenWf(b), 'vi'));
        const k = boDau(locTv.chu);
        const loc = ds.filter(r => (locTv.nhom === 'tat-ca' || nhom(r) === locTv.nhom || (locTv.nhom === 'loi' && nhom(r) === 'can')) && (!locTv.wf || r.wf === locTv.wf) && (!k || boDau(r.ten + ' ' + r.wf + ' ' + ((agentCuaWf(r.wf) || {}).ten || '')).includes(k)))
            .sort((a, b) => ({ chay: 0, cho: 1 }[nhom(a)] ?? 2) - ({ chay: 0, cho: 1 }[nhom(b)] ?? 2) || new Date(b.bd) - new Date(a.bd));
        const tt = thietLap();
        tcc.innerHTML = '<div class="vlx-o-dau"><div class="vlx-tab" role="tablist" aria-label="Lọc theo trạng thái">' +
            tab.map(t => '<button type="button" role="tab" aria-selected="' + (locTv.nhom === t[0]) + '" data-nhom="' + t[0] + '">' + t[1] + ' <span>' + t[2] + '</span></button>').join('') + '</div>' +
            '<button type="button" class="vlx-nut-nho" data-lam-moi>Làm mới</button></div>' +
            '<div class="vlx-loc"><label>Tác vụ <select data-wf><option value="">Tất cả tác vụ</option>' + wfs.map(w => '<option value="' + esc(w) + '"' + (w === locTv.wf ? ' selected' : '') + '>' + esc(tenWf(w)) + '</option>').join('') + '</select></label>' +
            '<label>Tìm <input type="search" data-chu value="' + esc(locTv.chu) + '" placeholder="tên tác vụ, agent…"></label>' + nhanNguon('GitHub Actions · 100 lượt gần nhất', DL.runsLuc || null, !!DL.runsLoi) + '</div>' +
            (DL.runsLoi ? '<p class="vlx-bao canh">' + esc(DL.runsLoi) + '</p>' : '') +
            (p.trung && p.trung.length ? '<p class="vlx-bao canh">Chống chạy trùng: ' + p.trung.map(x => esc(tenWf(x.wf)) + ' có ' + x.ds.length + ' lượt cùng lúc').join('; ') + '. Lượt chờ cũ trong cùng nhóm có thể bị GitHub huỷ.</p>' : '') +
            (!tt.maGhi ? '<p class="vlx-bao">Nút Huỷ và Chạy lại cần mã GitHub có quyền ghi Actions, nhập ở <a href="#lich-luot-section">Quản trị → Lịch tác vụ</a> (chỉ giữ trong phiên này).</p>' : '') +
            (loc.length ? '<ul class="vlx-ds-tv">' + loc.slice(0, 60).map(r => dongTv(r, false)).join('') + '</ul>' : '<p class="vlx-trong">' + (DL.runs ? 'Không có lượt chạy khớp bộ lọc.' : 'Đang đọc GitHub…') + '</p>') +
            '<p class="vlx-chu-thich">Tiến độ chỉ hiện số bước GitHub báo cho lượt đang chạy. "Chạy lâu bất thường" khi vượt 85% giới hạn thời gian (timeout-minutes) của workflow.</p>';
    }
    tcc.addEventListener('click', e => {
        const b = e.target.closest('button'); if (!b) return;
        if (b.dataset.nhom) { locTv.nhom = b.dataset.nhom; veTcc(); return; }
        if (b.hasAttribute('data-lam-moi')) { b.disabled = true; docRuns(true); return; }
        if (b.dataset.huy) thaoTac(b, 'huy', +b.dataset.huy);
        if (b.dataset.chayLai) thaoTac(b, 'chay-lai', +b.dataset.chayLai);
    });
    tcc.addEventListener('change', e => { if (e.target.matches('[data-wf]')) { locTv.wf = e.target.value; veTcc(); } });
    tcc.addEventListener('input', e => { if (e.target.matches('[data-chu]')) { locTv.chu = e.target.value; clearTimeout(tcc._t); tcc._t = setTimeout(() => { const v = e.target.selectionStart; veTcc(); const o = $('[data-chu]', tcc); if (o) { o.focus(); o.setSelectionRange(v, v); } }, 250); } });

    // ---- Thao tác ghi: xác nhận + nhật kí thao tác
    function nhatKyThaoTac(viec) {
        let ds = []; try { ds = JSON.parse(localStorage.getItem('vlx_nhat_ky_thao_tac') || '[]'); } catch (e) { }
        ds.unshift({ luc: new Date().toISOString(), viec }); ds = ds.slice(0, 50);
        try { localStorage.setItem('vlx_nhat_ky_thao_tac', JSON.stringify(ds)); } catch (e) { }
        ghiNhatKy('🛡️ ' + viec);
    }
    async function thaoTac(nut, loai, id) {
        const r = (DL.runs || []).find(x => x.id === id); if (!r) return;
        const t = thietLap(); if (!t.maGhi) { alert('Cần mã GitHub có quyền ghi Actions: nhập ở Quản trị → Lịch tác vụ.'); return; }
        if (loai === 'chay-lai' && (DL.runs || []).some(x => x.wf === r.wf && x.id !== r.id && (nhom(x) === 'chay' || nhom(x) === 'cho'))) { alert(r.ten + ' đang có lượt chạy/chờ. Không chạy lại để tránh chạy trùng.'); return; }
        const cau = loai === 'huy' ? 'HUỶ lượt "' + r.ten + '" (bắt đầu ' + gio(r.bd) + ')?\n\nPhần đang làm dở của lượt này dừng lại; dữ liệu đã ghi vẫn giữ. Không hoàn tác được.'
            : 'CHẠY LẠI các bước lỗi của lượt "' + r.ten + '" (bắt đầu ' + gio(r.bd) + ')?\n\nGitHub chạy lại đúng các job bị lỗi của lượt này, có thể tốn phút chạy và lượt gọi AI.';
        if (!confirm(cau)) return;
        nut.disabled = true; nut.textContent = 'Đang gửi…';
        try {
            await goiGh('/actions/runs/' + id + (loai === 'huy' ? '/cancel' : '/rerun-failed-jobs'), 'POST', t.maGhi);
            nhatKyThaoTac((loai === 'huy' ? 'Đã gửi lệnh huỷ lượt ' : 'Đã gửi lệnh chạy lại phần lỗi của lượt ') + r.ten + ' #' + id);
            setTimeout(() => docRuns(true), 2500);
        } catch (e) {
            const ly = e.status === 403 || e.status === 404 ? 'mã chưa có quyền Actions: Read and write cho kho này' : e.status === 409 ? 'lượt này đã đổi trạng thái' : e.message;
            nhatKyThaoTac('Không ' + (loai === 'huy' ? 'huỷ' : 'chạy lại') + ' được lượt ' + r.ten + ' #' + id + ': ' + ly);
            alert('Không gửi được lệnh: ' + ly + '.'); nut.disabled = false; nut.textContent = loai === 'huy' ? 'Huỷ' : 'Chạy lại phần lỗi';
        }
    }

    // ============================ VẼ: AGENT ============================
    let agentChon = '';
    function veAgent() {
        const sk = DL.tep['suc_khoe_agent.json'], dsSk = sk && Array.isArray(sk.agent) ? sk.agent : [];
        const a = AGENT.find(x => x.ma === agentChon) || null;
        const nut = AGENT.map(x => '<button type="button" data-ag="' + x.ma + '" aria-pressed="' + (x.ma === agentChon) + '" style="--m:' + x.mau + '"><img src="ui-assets/icons-3d/' + x.ma + '.webp" alt="" width="40" height="40" loading="lazy">' + esc(x.ten) + '</button>').join('');
        let ct = '<p class="vlx-trong">Chọn một agent để xem năng lực, trạng thái và các tác vụ xưởng của agent đó.</p>';
        if (a) {
            const s = dsSk.find(x => Number(x.so) === a.so), runs = (DL.runs || []).filter(r => a.wf.indexOf(r.wf) >= 0);
            const goc = $$('.vlx-the').find(t => t.querySelector('img.vlx-anh') && t.querySelector('img.vlx-anh').src.indexOf('/' + a.ma + '.webp') >= 0);
            const lk = goc && goc.querySelector('a'), moTa = lk ? (lk.querySelectorAll('span')[1] || {}).textContent || '' : '';
            const ttSk = s ? { tot: 'Tốt', chua_tot: 'Chưa tốt', chua_ro: 'Chưa rõ' }[s.trang_thai] || 'Chưa rõ' : 'Chưa rõ';
            ct = '<div class="vlx-ag-dau" style="--m:' + a.mau + '"><img src="ui-assets/icons-3d/' + a.ma + '.webp" alt="" width="120" height="120"><div><h3>' + (a.so === null ? '' : a.so + '. ') + esc(a.ten) + '</h3><p>' + esc(moTa) + '</p>' +
                '<p><span class="vlx-chip ' + (s && s.trang_thai === 'tot' ? 'xong' : s && s.trang_thai === 'chua_tot' ? 'loi' : 'huy') + '">' + ttSk + '</span> ' + esc(s ? s.ly_do || '' : 'chưa có số liệu sức khoẻ') + (s && s.chay_tot_cuoi ? ' · chạy tốt lần cuối ' + gio(s.chay_tot_cuoi) : '') + '</p>' +
                '<div class="vlx-hang">' + (lk ? '<button type="button" class="vlx-nut" data-mo-agent>Mở agent</button>' : '') + '' + (a.khongPhim ? '' : '<button type="button" class="vlx-nut phu" data-phim>Phim giới thiệu</button>') + (a.wf.length ? '<a class="vlx-nut phu" href="#/quy-trinh">Xem quy trình 3D</a>' : '') + '</div></div></div>' +
                '<h4>Tác vụ xưởng Python của agent</h4>' + (a.wf.length ? '<ul class="vlx-ds-wf">' + a.wf.map(w => {
                    const r = runs.find(x => x.wf === w), n = r ? nhom(r) : '';
                    const tg = !r ? '' : n === 'chay' ? 'đã chạy ' + thoiLuong(Date.now() - new Date(r.bd)) : n === 'cho' ? 'chờ từ ' + truoc(r.bd) : truoc(r.cn);
                    return '<li title="' + esc(w) + '.yml"><b>' + esc(tenWf(w)) + '</b>' + (r ? '<span class="vlx-chip ' + CHIP[n] + '">' + NHAN_NHOM[n] + '</span><span class="tg">' + tg + '</span><a href="' + esc(r.url) + '" target="_blank" rel="noopener" aria-label="Nhật kí ' + esc(tenWf(w)) + '">Nhật kí ↗</a>' : '<span class="tg">chưa chạy trong 100 lượt gần nhất</span>') + '</li>';
                }).join('') + '</ul>' : '<p class="vlx-trong">Agent này chạy trên Apps Script, chưa có tác vụ xưởng Python.</p>');
        }
        agCt.innerHTML = '<div class="vlx-o-dau"><h3>Trang làm việc của agent</h3>' + nhanNguon('suc_khoe_agent.json + GitHub Actions', DL.runsLuc || null, false) + '</div><div class="vlx-chon-ag">' + nut + '</div><div class="vlx-ag-than">' + ct + '</div>';
    }
    agCt.addEventListener('click', e => {
        const b = e.target.closest('button'); if (!b) return;
        if (b.dataset.ag) { agentChon = agentChon === b.dataset.ag ? '' : b.dataset.ag; veAgent(); return; }
        const a = AGENT.find(x => x.ma === agentChon); if (!a) return;
        const goc = $$('.vlx-the').find(t => t.querySelector('img.vlx-anh') && t.querySelector('img.vlx-anh').src.indexOf('/' + a.ma + '.webp') >= 0);
        if (b.hasAttribute('data-mo-agent') && goc) goc.querySelector('a').click();
        if (b.hasAttribute('data-phim') && goc) { const g = goc.querySelector('.vlx-gt button'); if (g) g.click(); }
    });

    // ============================ VẼ: BỘ NÃO AI ============================
    function veBoNao() {
        const pv = DL.tep['phan_vai.json'], orc = DL.tep['openrouter_cau_hinh.json'], cf = DL.tep['cf_su_dung.json'];
        const nhomTen = { tinh: 'Model giỏi, ít lượt', nhieu: 'Model nhanh, nhiều lượt' };
        let bang = '<p class="vlx-trong">Chưa đọc được phan_vai.json.</p>';
        if (pv && pv.viec) {
            const dong = Object.keys(pv.viec).map(v => { const x = pv.viec[v], ms = (pv.nhom || {})[x.nhom] || []; return '<tr><td>' + esc(tenWf(v)) + '<small>' + esc(v) + '</small></td><td><span class="vlx-chip ' + (x.nhom === 'tinh' ? 'ai' : 'cho') + '">' + esc(nhomTen[x.nhom] || x.nhom) + '</span></td><td>' + ms.map(esc).join(', ') + '</td><td>' + (x.tran ? x.tran + ' lượt/lượt chạy' : 'không giới hạn') + '</td><td>' + esc(x.suy_nghi || '–') + '</td></tr>'; }).join('');
            const cfDong = '<tr><td>Chỉ mục ngữ nghĩa<small>chi_muc_ngu_nghia</small></td><td><span class="vlx-chip xong">Cloudflare · nhúng véc-tơ</span></td><td>@cf/baai/bge-m3</td><td>phần neuron còn lại trong ngày</td><td>–</td></tr>' +
                '<tr><td>Tự giải: trọng tài thứ ba<small>tu_giai</small></td><td><span class="vlx-chip xong">Cloudflare · giải độc lập</span></td><td>gpt-oss-120b, glm-4.7-flash, gemma-4-26b (khác họ với nguồn kia)</td><td>' + (cf ? so(cf.tran_giai) : '3.500') + ' neuron/ngày</td><td>–</td></tr>';
            bang = '<div class="vlx-cuon"><table class="vlx-bang"><thead><tr><th>Việc</th><th>Nhóm model</th><th>Model (dùng trước → sau)</th><th>Trần model giỏi</th><th>Mức suy nghĩ</th></tr></thead><tbody>' + dong + cfDong + '</tbody></table></div>' +
                '<p class="vlx-chu-thich">Phân vai ' + (pv.bat ? 'đang BẬT' : 'đang TẮT') + '. Đổi ở tệp phan_vai.json trong kho (một nguồn sự thật), trang này chỉ đọc.</p>';
        }
        const cheDo = orc ? (orc.che_do === 'co_tra_phi' ? 'có trả phí (có trần USD)' : 'chỉ model miễn phí') : 'chưa đọc được cấu hình';
        bn.innerHTML = '<div class="vlx-o-dau"><h3>Phân vai model theo sở trường</h3>' + nhanNguon('phan_vai.json', null, !pv) + '</div>' + bang +
            '<div class="vlx-luoi-3 vlx-the-nguon">' +
            '<div><h4>Gemini (nguồn chính)</h4><p>Soạn đề, duyệt câu, tự giải, giáo án. Model giỏi cho việc cần suy luận; model nhanh cho đọc đề, gắn mô tả ảnh.</p></div>' +
            '<div><h4>Groq · OpenRouter (khác hãng)</h4><p>Lời giải độc lập để đối chiếu. OpenRouter: ' + esc(cheDo) + '. Chỉ dùng chủ động cho việc được bật trong openrouter_cau_hinh.json.</p></div>' +
            '<div><h4>Cloudflare Workers AI</h4><p>Đúng sở trường của khoá: <b>nhúng véc-tơ bge-m3</b> (rẻ, đọc tốt tiếng Việt) cho chỉ mục ngữ nghĩa, và <b>một ý kiến giải thứ ba</b> (gpt-oss, GLM, Gemma – khác họ với nguồn kia) khi hai nguồn lệch nhau. Trần ' +
            (cf ? so(cf.tran_xuong) + ' neuron/ngày, phần giải tối đa ' + so(cf.tran_giai) : '9.000 neuron/ngày') + '. Không dùng làm model chính.</p></div></div>' +
            '<h4 class="vlx-h4">Quy tắc kiểm định (không đổi)</h4><ol class="vlx-quy-tac"><li>Câu chỉ được ghi lời giải / duyệt khi có <b>hai bằng chứng độc lập khớp nhau</b> (đáp án gốc hoặc máy giải bằng code, cộng một nguồn khác hãng).</li>' +
            '<li>Trọng tài thứ ba chỉ được nhận khi <b>cùng ý với máy giải bằng code</b>; ba nguồn ba đáp án thì để thầy giải.</li><li>Câu cùng ý trong kho (chỉ mục ngữ nghĩa) chỉ được <b>ghi chú</b>, không tự loại.</li>' +
            '<li>Hết hạn mức thì lưu tiến độ và hoãn, không đổi sang model khác cho việc chấm/duyệt.</li></ol>';
    }

    // ============================ VẼ: KHO – CHỈ MỤC NGỮ NGHĨA ============================
    function veNguNghia() {
        const d = DL.tep['chi_muc_ngu_nghia/tuong_tu.json'];
        if (!d) { nn.innerHTML = '<div class="vlx-o-dau"><h3>Chỉ mục ngữ nghĩa (câu cùng ý)</h3>' + nhanNguon('chi_muc_ngu_nghia/tuong_tu.json', null, true) + '</div><p class="vlx-trong">Chưa có số liệu: workflow chi_muc_ngu_nghia chạy ngay sau Chỉ mục chống trùng (khoảng 23h00), cần secret CF_API_TOKEN và CF_ACCOUNT_ID.</p>'; return; }
        const td = d.tien_do || {}, ti = td.tong ? td.da_nhung / td.tong : 0, ds = Object.keys(d.cau || {}).map(m => ({ ma: m, g: d.cau[m] })).sort((a, b) => b.g[0].giong - a.g[0].giong);
        nn.innerHTML = '<div class="vlx-o-dau"><h3>Chỉ mục ngữ nghĩa (câu cùng ý)</h3>' + nhanNguon('Cloudflare bge-m3 · cập nhật ' + (d.cap_nhat || ''), null, false) + '</div>' +
            '<div class="vlx-tien-do"><div><span class="vlx-so">' + so(td.da_nhung) + '<small> / ' + so(td.tong) + '</small></span><span>câu đã nhúng véc-tơ' + (td.con ? ', còn ' + so(td.con) + ' câu (làm tiếp mỗi đêm)' : ', đủ cả ngân hàng') + '</span></div>' +
            '<div class="thanh" role="progressbar" aria-valuemin="0" aria-valuemax="100" aria-valuenow="' + Math.round(ti * 100) + '" aria-label="Tiến độ nhúng"><i style="width:' + (ti * 100).toFixed(1) + '%"></i></div></div>' +
            '<p class="vlx-chu-thich">' + ds.length + ' câu đang chờ duyệt có câu cùng ý trong kho (giống ý ≥ ' + (d.nguong || 82) + '%). Véc-tơ ngữ nghĩa không phân biệt số liệu: câu "cùng ý" có thể chỉ là đổi số. Thẻ câu ở khung Duyệt câu bên dưới cũng hiện các câu này.</p>' +
            (ds.length ? '<div class="vlx-cuon"><table class="vlx-bang"><thead><tr><th>Câu chờ duyệt</th><th>Câu cùng ý trong kho</th><th>Giống ý</th><th>Trạng thái câu kia</th></tr></thead><tbody>' +
                ds.slice(0, 25).map(x => '<tr><td>' + esc(x.ma) + '</td><td>' + esc(x.g[0].ma) + '<small>' + esc(x.g[0].trich || '') + '</small></td><td>' + x.g[0].giong + '%</td><td>' + esc(x.g[0].tt || '') + '</td></tr>').join('') + '</tbody></table></div>' : '');
    }
    // chip "câu cùng ý" trên thẻ duyệt câu (chỉ hiển thị, không đổi gì trên thẻ)
    function ganChipThe() {
        const d = DL.tep['chi_muc_ngu_nghia/tuong_tu.json']; if (!d || !d.cau) return;
        $$('.question-card[data-ma]').forEach(c => {
            if (c.querySelector('.vlx-cung-y')) return;
            const g = d.cau[c.dataset.ma]; if (!g) return;
            const e = tao('div', 'vlx-cung-y', '<b>Câu cùng ý trong kho:</b> ' + g.map(x => esc(x.ma) + ' (' + x.giong + '%, ' + esc(x.tt || 'chưa rõ') + ')').join(' · ') +
                '<span title="' + esc(g.map(x => x.ma + ': ' + (x.trich || '')).join('\n')) + '"> ⓘ</span>');
            c.prepend(e);
        });
    }
    const dsCau = $('#danh-sach-cau-hoi'); if (dsCau) new MutationObserver(() => ganChipThe()).observe(dsCau, { childList: true });

    // ============================ VẼ: PHÂN TÍCH ============================
    function vePhanTich() {
        const ds = DL.runs || [], g = {};
        ds.forEach(r => { const n = nhom(r); if (n === 'chay' || n === 'cho') return; const x = g[r.wf] = g[r.wf] || { ok: 0, loi: 0, huy: 0, tg: [] }; if (n === 'xong') { x.ok++; x.tg.push(new Date(r.cn) - new Date(r.bd)); } else if (n === 'huy') x.huy++; else x.loi++; });
        const dong = Object.keys(g).map(w => { const x = g[w], tong = x.ok + x.loi, tg = x.tg.sort((a, b) => a - b); return { w, x, ti: tong ? x.ok / tong : null, tv: tg.length ? tg[tg.length >> 1] : null }; })
            .sort((a, b) => (a.ti ?? 2) - (b.ti ?? 2) || b.x.ok + b.x.loi - a.x.ok - a.x.loi);
        pt.innerHTML = '<div class="vlx-o-dau"><h3>Hiệu suất tác vụ</h3>' + nhanNguon('GitHub Actions · 100 lượt gần nhất', DL.runsLuc || null, !!DL.runsLoi) + '</div>' +
            (dong.length ? '<div class="vlx-cuon"><table class="vlx-bang vlx-hieu-suat"><thead><tr><th>Tác vụ</th><th>Thành công</th><th>Lỗi</th><th>Huỷ</th><th>Tỉ lệ thành công</th><th>Thời gian (trung vị)</th></tr></thead><tbody>' +
                dong.map(d => '<tr><td>' + esc(tenWf(d.w)) + '<small>' + esc((agentCuaWf(d.w) || {}).ten || '') + '</small></td><td>' + d.x.ok + '</td><td>' + d.x.loi + '</td><td>' + d.x.huy + '</td><td>' +
                    (d.ti == null ? '–' : '<span class="vlx-ti" data-muc="' + (d.ti >= .9 ? 'tot' : d.ti >= .6 ? 'canh' : 'loi') + '"><i style="width:' + Math.round(d.ti * 100) + '%"></i></span>' + Math.round(d.ti * 100) + '%') + '</td><td>' + (d.tv == null ? '–' : thoiLuong(d.tv)) + '</td></tr>').join('') +
                '</tbody></table></div><p class="vlx-chu-thich">Số liệu thật từ GitHub; chỉ tính lượt đã kết thúc trong 100 lượt gần nhất của cả kho. Lượt huỷ không tính vào tỉ lệ.</p>' : '<p class="vlx-trong">' + esc(DL.runsLoi || 'Đang đọc GitHub…') + '</p>');
        const cf = DL.tep['cf_su_dung.json'];
        if (!cf) { cfO.innerHTML = '<div class="vlx-o-dau"><h3>Cloudflare Workers AI</h3>' + nhanNguon('cf_su_dung.json', null, true) + '</div><p class="vlx-trong">Chưa có số liệu: tệp cf_su_dung.json được ghi sau lượt chỉ mục ngữ nghĩa đầu tiên.</p>'; return; }
        const hn = cf.hom_nay === new Date().toISOString().slice(0, 10) ? cf.da_dung : 0, ti = Math.min(1, hn / (cf.tran_xuong || 1)), ngay = (cf.ngay || []).slice(0, 14).reverse(), max = Math.max(cf.goi_mien_phi || 10000, ...ngay.map(x => x.neuron));
        cfO.innerHTML = '<div class="vlx-o-dau"><h3>Cloudflare Workers AI · neuron</h3>' + nhanNguon('cf_su_dung.json (ước tính)', cf.cap_nhat, false) + '</div>' +
            '<div class="vlx-tien-do"><div><span class="vlx-so">' + so(hn) + '<small> / ' + so(cf.tran_xuong) + '</small></span><span>neuron hôm nay (trần xưởng; gói miễn phí ' + so(cf.goi_mien_phi) + '). Đặt lại lúc ' + esc(gio(cf.dat_lai_luc)) + '.</span></div>' +
            '<div class="thanh" data-muc="' + (ti >= 1 ? 'loi' : ti >= .8 ? 'canh' : 'tot') + '" role="progressbar" aria-valuemin="0" aria-valuemax="100" aria-valuenow="' + Math.round(ti * 100) + '" aria-label="Neuron hôm nay"><i style="width:' + (ti * 100).toFixed(1) + '%"></i></div></div>' +
            (ngay.length ? '<div class="vlx-cot-ngay" role="img" aria-label="Neuron 14 ngày gần nhất">' + ngay.map(x => '<div title="' + x.ngay + ': ' + so(x.neuron) + ' neuron (nhúng ' + so(x.nhung) + ', giải ' + so(x.giai) + ')"><i class="nhung" style="height:' + (x.nhung / max * 100) + '%"></i><i class="giai" style="height:' + (x.giai / max * 100) + '%"></i><span>' + x.ngay.slice(8) + '</span></div>').join('') + '</div>' +
                '<p class="vlx-chu-thich"><span class="vlx-mau nhung"></span> nhúng véc-tơ · <span class="vlx-mau giai"></span> giải độc lập. ' + esc(cf.ghi_chu || '') + '</p>' : '');
    }

    // ============================ VẼ: QUẢN TRỊ ============================
    function veQuanTri() {
        const t = thietLap();
        let nk = []; try { nk = JSON.parse(localStorage.getItem('vlx_nhat_ky_thao_tac') || '[]'); } catch (e) { }
        qtri.innerHTML = '<div class="vlx-o-dau"><h3>Nguồn số liệu và quyền thao tác</h3></div><dl class="vlx-dl">' +
            '<dt>Kho GitHub</dt><dd>' + (t.kho ? esc(t.kho) : '<span class="loi">chưa xác định</span>') + ' · đổi ở <a href="#quota-phut-section">Phân tích → Phút chạy → Thiết lập nguồn số liệu</a></dd>' +
            '<dt>Mã đọc</dt><dd>' + (t.maDoc ? 'đã nhập (60 → 5.000 lượt đọc/giờ)' : 'chưa nhập: GitHub cho 60 lượt đọc/giờ, trang tự giãn nhịp làm mới') + '</dd>' +
            '<dt>Mã ghi</dt><dd>' + (t.maGhi ? 'đã nhập trong phiên này: dùng được nút Huỷ / Chạy lại' : 'chưa nhập: nút Huỷ / Chạy lại bị khoá') + ' · nhập ở <a href="#lich-luot-section">Lịch tác vụ</a></dd>' +
            '<dt>Bí mật</dt><dd>Khoá API (Gemini, Groq, OpenRouter, Cloudflare) chỉ nằm trong GitHub Secrets / Script Properties. Trang này không đọc, không hiện khoá.</dd></dl>' +
            '<div class="vlx-o-dau"><h3>Nhật kí thao tác trên trang</h3><span class="vlx-nguon">lưu trong trình duyệt này, 50 mục gần nhất</span></div>' +
            (nk.length ? '<ul class="vlx-ds-nk">' + nk.slice(0, 12).map(x => '<li><time>' + esc(gio(x.luc)) + '</time>' + esc(x.viec) + '</li>').join('') + '</ul>' : '<p class="vlx-trong">Chưa có thao tác huỷ / chạy lại nào.</p>') +
            '<div class="vlx-o-dau"><h3>Phương án quay lui</h3></div><div class="vlx-hang"><button type="button" class="vlx-nut phu" data-cu-dai>Dùng bố cục cuộn dài (tắt 7 phân hệ)</button><button type="button" class="vlx-nut phu" data-cu>Dùng giao diện cũ hoàn toàn</button></div>' +
            '<p class="vlx-chu-thich">Hai nút trên chỉ đổi cách hiển thị trên trình duyệt này, không đụng dữ liệu hay workflow. Gỡ hẳn: bỏ 2 dòng có dấu [27/12/2026] trong index.html.</p>';
    }
    qtri.addEventListener('click', e => {
        const b = e.target.closest('button'); if (!b) return;
        if (b.hasAttribute('data-cu-dai')) { try { localStorage.setItem(KHOA_TAT, 'tat'); } catch (x) { } location.hash = ''; location.reload(); }
        if (b.hasAttribute('data-cu')) { try { localStorage.setItem('vlx_giao_dien', 'cu'); } catch (x) { } location.reload(); }
    });

    // ============================ QUY TRÌNH 3D (nạp khi cần) ============================
    let daNap3D = false;
    function napQuyTrinh() {
        if (window.VLX3D) { window.VLX3D.tamDung(false); window.VLX3D.capNhat(DL); return; }
        if (daNap3D) return; daNap3D = true;
        qt.innerHTML = '<p class="vlx-trong">Đang tải cảnh 3D…</p>';
        const s = document.createElement('script'); s.src = 'ui-assets/ui/quy-trinh-3d.js?v=7'; s.async = true;
        s.onload = () => { try { window.VLX3D.khoiTao(qt, { DL, nhom, tenWf, agentCuaWf, docRuns }); window.VLX3D.capNhat(DL); } catch (e) { qt.innerHTML = '<p class="vlx-bao canh">Không dựng được cảnh 3D: ' + esc(e.message) + '</p>'; } };
        s.onerror = () => { qt.innerHTML = '<p class="vlx-bao canh">Không tải được mô-đun quy trình 3D.</p>'; daNap3D = false; };
        document.body.appendChild(s);
    }

    // ============================ THANH GIÁM SÁT ============================
    const thanh = tao('div', 'vlx-giam-sat'); thanh.setAttribute('role', 'status'); thanh.setAttribute('aria-live', 'polite'); document.body.appendChild(thanh);
    function veThanh() {
        const p = DL.runs ? phanTich() : null, q = DL.tep['quota_gemini.json'], cf = DL.tep['cf_su_dung.json'];
        const khoa = q && Array.isArray(q.khoa) ? q.khoa : null, con = khoa ? khoa.filter(k => k.trang_thai !== 'het').length : null;
        const hn = cf ? (cf.hom_nay === new Date().toISOString().slice(0, 10) ? cf.da_dung : 0) : null;
        const o = (muc, chu, den) => '<a href="#/' + den + '" data-muc="' + muc + '">' + chu + '</a>';
        thanh.innerHTML = o(DL.runsLoi ? 'canh' : DL.runs ? 'tot' : '', 'GitHub: ' + (DL.runsLoi ? 'chưa đồng bộ' : DL.runs ? 'đồng bộ ' + truoc(DL.runsLuc) : 'đang đọc…'), 'quan-tri') +
            o(p && p.dem.chay ? 'chay' : '', 'Đang chạy ' + (p ? p.dem.chay : '–') + (p && p.dem.cho ? ' · chờ ' + p.dem.cho : ''), 'tac-vu') +
            o(p && p.loi24.length ? 'loi' : 'tot', 'Lỗi 24 giờ ' + (p ? p.loi24.length : '–'), 'tac-vu') +
            o(con == null ? '' : con === 0 ? 'loi' : con < khoa.length ? 'canh' : 'tot', 'Khoá còn hạn mức ' + (con == null ? '–' : con + '/' + khoa.length), 'phan-tich') +
            o(hn == null ? '' : hn >= cf.tran_xuong ? 'loi' : hn >= cf.tran_xuong * .8 ? 'canh' : 'tot', 'Cloudflare ' + (hn == null ? '–' : so(hn) + '/' + so(cf.tran_xuong)), 'phan-tich') +
            '<button type="button" data-k>Ctrl K · tìm nhanh</button>';
    }
    thanh.addEventListener('click', e => { if (e.target.closest('[data-k]')) moBangLenh(); });

    // ============================ BẢNG LỆNH CTRL+K ============================
    let hop = null, chonI = 0, kq = [];
    function dsLenh() {
        const ds = [];
        PH.forEach(p => ds.push({ loai: 'Phân hệ', ten: (p.so ? p.so + ' · ' : '') + p.ten, mo: p.mo, lam: () => { location.hash = '#/' + p.id; } }));
        AGENT.forEach(a => ds.push({ loai: 'Agent', ten: a.ten, mo: 'Trang làm việc, trạng thái, tác vụ xưởng', lam: () => { agentChon = a.ma; location.hash = '#/agent'; moPH('agent', 'vlx-agent-chi-tiet'); } }));
        Object.keys(TEN_WF).forEach(w => { if (w === 'pages_build_deployment') return; ds.push({ loai: 'Tác vụ', ten: TEN_WF[w], mo: w + '.yml · ' + ((agentCuaWf(w) || {}).ten || ''), lam: () => { locTv.wf = w; locTv.nhom = 'tat-ca'; location.hash = '#/tac-vu?wf=' + encodeURIComponent(w); } }); });
        [['quota-phut-section', 'Phút chạy xưởng Python'], ['han-muc-khoa-section', 'Hạn mức khoá API'], ['duyet-cau-section', 'Duyệt câu hỏi cần người xem'], ['cuu-cau-section', 'Cứu câu bị loại'], ['lich-luot-section', 'Lịch tác vụ (số lượt chạy)'], ['vlx-nhat-ky', 'Nhật kí hệ thống'], ['vlx-ngu-nghia', 'Chỉ mục ngữ nghĩa'], ['vlx-cloudflare', 'Neuron Cloudflare']]
            .forEach(([id, ten]) => { if (document.getElementById(id)) ds.push({ loai: 'Khung', ten, mo: 'Mở khung', lam: () => { location.hash = '#' + id; theoHash(); } }); });
        $$('button[onclick]').forEach(b => {
            const t = b.textContent.trim().replace(/\s+/g, ' '), oc = b.getAttribute('onclick') || '';
            if (!t || t.length > 40 || /xoa|xoá|huy|huỷ|loai|loại|xóa|luu|lưu|ghi|dung ma|dùng mã|xuLyDuyetCau/i.test(boDau(t) + ' ' + oc)) return;   // chỉ lệnh đọc/hiện, không lệnh ghi hay xoá
            const g = GAN.find(([e]) => e.contains(b)); if (!g) return;
            ds.push({ loai: 'Lệnh', ten: t, mo: 'Bấm nút ở ' + (PH.find(p => p.id === g[1]) || {}).ten, lam: () => { moPH(g[1]); b.scrollIntoView({ block: 'center' }); b.focus(); } });
        });
        return ds;
    }
    function moBangLenh() {
        if (!hop) {
            hop = tao('dialog', 'vlx-lenh', '<form method="dialog"><input type="search" placeholder="Tìm phân hệ, agent, tác vụ, lệnh…" aria-label="Tìm nhanh" autocomplete="off" spellcheck="false"><ul role="listbox" aria-label="Kết quả"></ul><p>↑↓ chọn · Enter mở · Esc đóng</p></form>');
            document.body.appendChild(hop);
            const o = $('input', hop), ul = $('ul', hop);
            const ve = () => {
                const k = boDau(o.value).trim().split(/\s+/).filter(Boolean), tat = dsLenh();
                kq = (k.length ? tat.filter(x => { const s = boDau(x.ten + ' ' + x.mo + ' ' + x.loai); return k.every(t => s.includes(t)); }) : tat.filter(x => x.loai === 'Phân hệ' || x.loai === 'Agent')).slice(0, 14);
                chonI = Math.min(chonI, Math.max(0, kq.length - 1));
                ul.innerHTML = kq.map((x, i) => '<li role="option" aria-selected="' + (i === chonI) + '" data-i="' + i + '"><span class="loai">' + x.loai + '</span><b>' + esc(x.ten) + '</b><small>' + esc(x.mo) + '</small></li>').join('') || '<li class="trong">Không thấy kết quả.</li>';
            };
            o.addEventListener('input', () => { chonI = 0; ve(); });
            o.addEventListener('keydown', e => {
                if (e.key === 'ArrowDown' || e.key === 'ArrowUp') { e.preventDefault(); chonI = (chonI + (e.key === 'ArrowDown' ? 1 : -1) + kq.length) % Math.max(1, kq.length); ve(); const s = $('[aria-selected=true]', ul); if (s) s.scrollIntoView({ block: 'nearest' }); }
                if (e.key === 'Enter') { e.preventDefault(); const x = kq[chonI]; if (x) { hop.close(); x.lam(); } }
            });
            ul.addEventListener('click', e => { const li = e.target.closest('[data-i]'); if (li) { const x = kq[+li.dataset.i]; hop.close(); x.lam(); } });
            hop.addEventListener('click', e => { if (e.target === hop) hop.close(); });
            hop._ve = ve;
        }
        $('input', hop).value = ''; chonI = 0; hop._ve(); hop.showModal(); $('input', hop).focus();
    }
    timNut.onclick = moBangLenh;
    addEventListener('keydown', e => {
        if ((e.ctrlKey || e.metaKey) && (e.key === 'k' || e.key === 'K')) { e.preventDefault(); if (hop && hop.open) hop.close(); else moBangLenh(); }
    });

    // ============================ VÒNG CẬP NHẬT ============================
    function veTheoPH() {
        veThanh(); veCanhBao();
        if (hien === 'tong-quan') { veKpi(); veTongQuanTv(); }
        if (hien === 'tac-vu') veTcc();
        if (hien === 'agent') veAgent();
        if (hien === 'bo-nao') veBoNao();
        if (hien === 'kho') { veNguNghia(); ganChipThe(); }
        if (hien === 'phan-tich') vePhanTich();
        if (hien === 'quan-tri') veQuanTri();
        if (hien === 'quy-trinh' && window.VLX3D) window.VLX3D.capNhat(DL);
    }
    ngheo(() => { const lm = $('[data-lam-moi]', tcc); if (lm) lm.disabled = false; veTheoPH(); });
    // Nhịp đọc: có mã đọc 45 giây, không mã 120 giây (GitHub cho 60 lượt/giờ). Chỉ khi tab đang hiện.
    function nhip() {
        const t = thietLap(), cho = t.maDoc ? 45000 : 120000;
        if (!document.hidden && ['tong-quan', 'tac-vu', 'quy-trinh', 'agent', 'phan-tich'].indexOf(hien) >= 0) docRuns(false);
        else bao();
        setTimeout(nhip, cho);
    }
    document.addEventListener('visibilitychange', () => { if (!document.hidden) { docRuns(false); if (window.VLX3D) window.VLX3D.tamDung(hien !== 'quy-trinh'); } else if (window.VLX3D) window.VLX3D.tamDung(true); });

    try {
        theoHash();
        TEP.forEach(t => docTep(t));
        setTimeout(nhip, 300);
        setInterval(() => TEP.forEach(t => docTep(t)), 600000);
    } catch (e) {
        console.warn('Lớp 7 phân hệ gặp lỗi, trở về bố cục cuộn dài:', e);
        document.documentElement.classList.remove('vlx-ph'); GAN.forEach(([el]) => el.classList.remove('vlx-an'));
    }
    // [27/12/2026] biểu tượng agent bằng khối 3D: nạp khi trang đã rảnh, không chặn lần hiện đầu tiên
    const napBt = () => { const s = document.createElement('script'); s.src = 'ui-assets/ui/bieu-tuong-3d.js?v=9'; s.async = true; document.body.appendChild(s); };
    if (document.readyState === 'complete') setTimeout(napBt, 400); else addEventListener('load', () => setTimeout(napBt, 400));
    window.VLXDH = { moPH, docRuns, DL, phanTich, canhBao };
})();
