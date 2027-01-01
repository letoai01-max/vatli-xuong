/* =====================================================================================
   ui-assets/ui/commander.js - LỚP GIAO DIỆN "Premium AI Hybrid"                 [26/12/2026]
   CHỈ trình bày: thêm biểu tượng, điều hướng, phim giới thiệu và bảng tóm tắt.
   - Không gọi API, không ghi Sheet/GitHub, không đổi href / ID / onclick / hàm sẵn có.
   - Bảng tóm tắt chỉ ĐỌC lại số liệu trang đã có (qpTtCuoi, llDs, các thẻ khoá); chưa có thì hiện "Chưa có".
   - Lỗi ở đây không ảnh hưởng mã nghiệp vụ: script này chạy sau và được bọc try/catch.
   Tắt hẳn: bỏ 3 dòng [26/12/2026] trong index.html, hoặc bấm "Dùng giao diện cũ".
   ===================================================================================== */
(function () {
    'use strict';
    const KHOA = 'vlx_giao_dien', GOC = 'ui-assets/', PB = '4';
    const doiGiaoDien = v => { try { localStorage.setItem(KHOA, v); } catch (e) { } location.reload(); };
    const tao = (the, lop, html) => { const e = document.createElement(the); if (lop) e.className = lop; if (html != null) e.innerHTML = html; return e; };

    if (!document.documentElement.classList.contains('vlx')) {
        const n = tao('button', 'vlx-doi', 'Dùng giao diện mới'); n.type = 'button';
        n.onclick = () => doiGiaoDien('moi'); document.body.appendChild(n);
        return;
    }

    // so: số hiệu agent; bt: lớp biểu tượng Font Awesome đang có trên thẻ, dùng để nhận đúng thẻ
    const AGENT = [
        { so: 0, ma: 'kho-chung', bt: 'fa-database', mau: '#A78BFA', ngan: 'Kho chung' },
        { so: 1, ma: 'khao-thi', bt: 'fa-file-pen', mau: '#38BDF8', ngan: 'Khảo thí' },
        { so: 2, ma: 'giao-an', bt: 'fa-book-open', mau: '#34D399', ngan: 'Giáo án' },
        { so: 3, ma: 'hsg', bt: 'fa-trophy', mau: '#FBBF24', ngan: 'Ôn thi HSG' },
        { so: 4, ma: 'thu-thap', bt: 'fa-cloud-arrow-down', mau: '#22D3EE', ngan: 'Thu thập' },
        { so: 5, ma: 'stem', bt: 'fa-flask', mau: '#2DD4BF', ngan: 'STEM' },
        { so: 6, ma: 'bao-ve', bt: 'fa-shield-halved', mau: '#818CF8', ngan: 'Bảo vệ' },
        { so: 7, ma: 'meta', bt: 'fa-brain', mau: '#FB923C', ngan: 'Meta-Agent' },
        { so: 8, ma: 'nghien-cuu', bt: 'fa-lightbulb', mau: '#F472B6', ngan: 'Nghiên cứu' },
        { so: 9, ma: 'video', bt: 'fa-video', mau: '#F87171', ngan: 'Video' },
        { so: 10, ma: 'e-learning', bt: 'fa-graduation-cap', mau: '#A3E635', ngan: 'E-learning' }      // [28/12/2026]
    ];
    const anh = (ma, lop) => { const i = tao('img', lop); i.src = GOC + 'icons-3d/' + ma + '.webp?v=' + PB; i.alt = ''; i.width = i.height = 480; i.decoding = 'async'; return i; };
    const $ = id => document.getElementById(id);

    // ---------- PHIM GIỚI THIỆU: chỉ tải khi bấm, tắt tiếng sẵn ----------
    // [31/12/2026] Lời thuyết minh cho phim hệ sinh thái. Đặt false là phát y như bản cũ.
    const THUYET_MINH = true;
    const DUOI_TM = '-thuyet-minh';
    let hop = null;
    // Đổi giữa "có thuyết minh" và "chỉ nhạc nền", giữ nguyên vị trí đang xem
    function napTiengPhim(v, ma, coLoi) {
        const luc = v.currentTime || 0, dangDung = luc > 0 && v.paused;
        v.querySelectorAll('track').forEach(x => x.remove());
        v.src = GOC + 'videos/' + ma + (coLoi ? DUOI_TM : '') + '.mp4?v=' + PB;
        if (coLoi) {
            const tr = tao('track'); tr.kind = 'captions'; tr.srclang = 'vi'; tr.label = 'Phụ đề tiếng Việt';
            tr.src = GOC + 'videos/' + ma + DUOI_TM + '.vtt?v=' + PB; v.appendChild(tr);
        }
        if (luc) v.addEventListener('loadedmetadata', () => { v.currentTime = luc; }, { once: true });
        if (!dangDung) { const p = v.play(); if (p) p.catch(() => { }); }
    }
    function moPhim(ma, ten, moTa, lienKet) {
        if (!hop) {
            hop = tao('dialog', 'vlx-phim', '<video controls playsinline muted preload="none"></video><div class="than"><div><h3></h3><p></p></div><div class="vlx-hang"><button type="button" class="vlx-nut phu">Đóng</button></div></div><div class="loi-phim" role="status" hidden>Chưa tải được video này. Các nút mở agent vẫn dùng bình thường.</div>');
            hop.querySelector('button').onclick = () => hop.close();
            hop.addEventListener('click', e => { if (e.target === hop) hop.close(); });
            hop.addEventListener('close', () => { const v = hop.querySelector('video'); v.pause(); v.removeAttribute('src'); v.load(); });
            hop.querySelector('video').addEventListener('error', e => {
                const v = e.target, src = v.getAttribute('src');
                if (!src) return;
                if (src.indexOf(DUOI_TM) >= 0) {   // [31/12/2026] bản thuyết minh chưa có hoặc lỗi: về bản gốc, tắt tiếng như cũ
                    hop.querySelectorAll('.tm').forEach(x => x.remove()); v.muted = true; napTiengPhim(v, v.dataset.ma, false); return;
                }
                hop.querySelector('.loi-phim').hidden = false;
            });
            document.body.appendChild(hop);
        }
        const v = hop.querySelector('video');
        hop.querySelector('.loi-phim').hidden = true;
        hop.querySelector('h3').textContent = ten; hop.querySelector('p').textContent = moTa;
        hop.setAttribute('aria-label', 'Phim giới thiệu: ' + ten);
        const hang = hop.querySelector('.vlx-hang'); hang.querySelectorAll('.mo,.tm').forEach(x => x.remove());
        if (lienKet) {   // bấm thay vào đúng thẻ gốc, nên giữ nguyên href và onclick của thẻ
            const b = tao('button', 'vlx-nut mo', 'Mở agent'); b.type = 'button'; b.onclick = () => lienKet.click(); hang.prepend(b);
        }
        v.poster = GOC + 'posters/' + ma + '.webp?v=' + PB; v.querySelectorAll('track').forEach(x => x.remove());
        hop.showModal();
        if (THUYET_MINH) {   // người dùng vừa bấm xem nên được phát tiếng
            let coLoi = true;
            const tat = ma === 'e-learning' ? 'Tắt thuyết minh' : 'Chỉ nhạc nền';   // phim E-learning không có nhạc
            const b = tao('button', 'vlx-nut phu tm', tat); b.type = 'button';
            b.onclick = () => { coLoi = !coLoi; b.textContent = coLoi ? tat : 'Có thuyết minh'; napTiengPhim(v, ma, coLoi); };
            hang.prepend(b);
            v.dataset.ma = ma; v.removeAttribute('src'); v.load(); v.muted = false; napTiengPhim(v, ma, true);
            return;
        }
        v.muted = true; v.src = GOC + 'videos/' + ma + '.mp4?v=' + PB;
        const p = v.play(); if (p) p.catch(() => { });
    }

    function dung() {
        const khung = document.querySelector('body > .max-w-7xl'), dau = khung.querySelector('header');
        dau.classList.add('vlx-dau'); dau.id = dau.id || 'vlx-tong-quan';

        // ---------- TRUNG TÂM AGENT: bọc từng thẻ <a> gốc, xếp theo số hiệu 0-10 ----------
        const mucAgent = dau.nextElementSibling, luoi = mucAgent.querySelector('.grid');
        mucAgent.classList.add('vlx-agents'); luoi.classList.add('vlx-luoi');
        const theSucKhoe = Array.from(document.querySelectorAll('.agent-card'));
        AGENT.forEach(a => {
            const bt = luoi.querySelector('a > i.' + a.bt); if (!bt) return;
            a.the = bt.parentElement;
            const ten = a.the.querySelectorAll('span'); a.ten = ten[0].textContent.trim(); a.moTa = ten[1].textContent.trim();
            const boc = tao('div', 'vlx-the'); boc.style.setProperty('--m', a.mau);
            boc.appendChild(a.the); a.the.prepend(anh(a.ma, 'vlx-anh')); luoi.appendChild(boc);
            const hang = tao('div', 'vlx-gt', '<span class="tt-ban"></span><button type="button"><i class="vlx-tam"></i>Phim</button>');
            hang.querySelector('button').setAttribute('aria-label', 'Xem phim giới thiệu ' + a.ten);
            hang.querySelector('button').title = 'Xem phim giới thiệu'; ten[1].title = a.moTa;
            hang.querySelector('button').onclick = () => moPhim(a.ma, a.ten, a.moTa, a.the);
            boc.appendChild(hang); a.nhan = hang.firstChild;
        });

        // ---------- SỨC KHOẺ ----------
        const luoiSk = theSucKhoe[0] && theSucKhoe[0].parentElement, khungSk = luoiSk && luoiSk.closest('.glass-panel');
        if (luoiSk) luoiSk.classList.add('vlx-suckhoe');
        if (khungSk) khungSk.id = khungSk.id || 'vlx-suc-khoe';
        theSucKhoe.forEach(t => {
            const so = parseInt(t.title, 10), a = AGENT.find(x => x.so === so); if (!a) return;
            a.sk = t; t.prepend(anh(a.ma, 'vlx-anh-nho'));
        });

        // ---------- KHU MỞ ĐẦU ----------
        const hero = tao('section', 'vlx-hero', '<div class="loi"><div class="vlx-tua">Mười một agent, một xưởng Vật lí</div><p>Từ thu thập tài liệu, soạn giáo án, ra đề đến dựng video và bài giảng E-learning, tất cả cùng dùng Kho chung và được Meta-Agent kiểm định.</p><div class="vlx-hang"><button type="button" class="vlx-nut"><i class="vlx-tam"></i>Xem phim giới thiệu</button><a class="vlx-nut phu" href="#vlx-agent">Chọn agent</a></div></div><div class="vlx-vong"></div>' +
            '<div class="vlx-dongho"><a href="#vlx-suc-khoe" data-o="sk"></a><a href="#quota-phut-section" data-o="phut"></a><a href="#lich-luot-section" data-o="lich"></a><a href="#han-muc-khoa-section" data-o="khoa"></a></div>');
        hero.setAttribute('aria-label', 'Tổng quan hệ sinh thái');
        hero.querySelector('.vlx-nut').onclick = () => moPhim('he-sinh-thai', 'Hệ sinh thái Vật lí Xưởng', 'Mười một agent phối hợp quanh Kho chung và Meta-Agent.', null);
        dau.after(hero);
        const vong = hero.querySelector('.vlx-vong'), nho = matchMedia('(max-width:640px)');
        const NS = 'http://www.w3.org/2000/svg';
        const logo = anh('logo', ''); logo.width = logo.height = 640;
        function veVong() {
            vong.textContent = '';
            const svg = document.createElementNS(NS, 'svg'); svg.setAttribute('viewBox', '0 0 100 100'); svg.setAttribute('preserveAspectRatio', 'none'); svg.setAttribute('aria-hidden', 'true');
            vong.append(svg, logo);
            AGENT.forEach((a, k) => {
                if (!a.the) return;
                const g = (-90 + 360 / AGENT.length * k) * Math.PI / 180, x = 50 + 41 * Math.cos(g), y = 48 + 40 * Math.sin(g), sau = (Math.sin(g) + 1) / 2;
                const l = document.createElementNS(NS, 'line');
                const dat = (n, v) => l.setAttribute(n, v);
                dat('x1', 50 + (x - 50) * .36); dat('y1', 46 + (y - 46) * .36); dat('x2', 50 + (x - 50) * .8); dat('y2', 46 + (y - 46) * .8); dat('vector-effect', 'non-scaling-stroke');
                l.style.setProperty('--m', a.mau); svg.appendChild(l);
                const b = tao('button'); b.type = 'button'; b.title = 'Xem giới thiệu ' + a.ten;
                b.style.cssText = 'left:' + x + '%;top:' + y + '%;width:' + ((nho.matches ? 16 : 12) + 2.5 * sau) + '%';
                b.append(anh(a.ma, ''), tao('span', '', a.ngan));
                const bat = v => () => l.classList.toggle('bat', v);
                b.onpointerenter = b.onfocus = bat(true); b.onpointerleave = b.onblur = bat(false);
                b.onclick = () => moPhim(a.ma, a.ten, a.moTa, a.the);
                vong.appendChild(b);
            });
        }
        veVong(); nho.addEventListener('change', veVong);

        // ---------- TÊN PHÂN KHU ----------
        const vung = (truoc, chu, id) => { if (!truoc) return; const d = tao('div', 'vlx-vung', chu); d.setAttribute('role', 'heading'); d.setAttribute('aria-level', '2'); if (id) d.id = id; truoc.before(d); };
        vung(mucAgent, 'Trung tâm agent', 'vlx-agent');
        vung($('quota-phut-section'), 'Tài nguyên xưởng Python');
        vung($('han-muc-khoa-section'), 'Tài nguyên AI, câu hỏi và nhật ký');
        const nk = $('terminal-log') && $('terminal-log').closest('.glass-panel');
        if (nk) { nk.classList.add('vlx-nhatky'); nk.id = nk.id || 'vlx-nhat-ky'; }

        // ---------- ĐIỀU HƯỚNG ----------
        const nav = tao('nav', 'vlx-nav'); nav.setAttribute('aria-label', 'Các khu điều hành');
        const h = tao('a', 'vlx-hieu', '<span>Physics Agent Commander</span>'); h.href = '#vlx-tong-quan'; h.prepend(anh('logo', '')); nav.append(h);
        const MUC = [['Điều hành'], ['vlx-tong-quan', 'Tổng quan'], ['vlx-agent', 'Agent'], ['vlx-suc-khoe', 'Sức khoẻ'], ['Xưởng Python'], ['quota-phut-section', 'Phút chạy'], ['lich-luot-section', 'Lịch tác vụ'],
            ['Tài nguyên AI'], ['han-muc-khoa-section', 'Hạn mức API'], ['duyet-cau-section', 'Duyệt câu hỏi'], ['cuu-cau-section', 'Cứu câu bị loại'], ['vlx-nhat-ky', 'Nhật ký']];
        const lk = [];
        MUC.forEach(m => {
            if (m.length === 1) { nav.append(tao('div', 'nhom', m[0])); return; }
            const d = $(m[0]); if (!d || d.classList.contains('hidden')) return;
            const a = tao('a', 'muc', m[1]); a.href = '#' + m[0]; nav.append(a); lk.push([d, a]);
        });
        const duoi = tao('div', 'duoi', '<button type="button">Dùng giao diện cũ</button>'); duoi.firstChild.onclick = () => doiGiaoDien('cu'); nav.append(duoi);
        document.body.prepend(nav);
        let cho = false;
        const danhDau = () => {
            cho = false; let chon = lk[0];
            const cuoi = innerHeight + scrollY >= document.documentElement.scrollHeight - 4;
            lk.forEach(x => { if (x[0].getBoundingClientRect().top < innerHeight * .35) chon = x; }); if (cuoi) chon = lk[lk.length - 1];
            lk.forEach(x => { if (x === chon) { if (!x[1].hasAttribute('aria-current')) { x[1].setAttribute('aria-current', 'true'); if (innerWidth <= 1180) nav.scrollTo({ left: x[1].offsetLeft - 80 }); } } else x[1].removeAttribute('aria-current'); });
        };
        addEventListener('scroll', () => { if (!cho) { cho = true; requestAnimationFrame(danhDau); } }, { passive: true }); danhDau();

        // ---------- BẢNG TÓM TẮT: chỉ đọc lại số liệu thật đang có trên trang ----------
        const so = n => Math.round(n).toLocaleString('vi-VN');
        const o = {}; hero.querySelectorAll('[data-o]').forEach(e => { o[e.dataset.o] = e; });
        const dat = (k, chu, nhan, muc) => {
            const html = '<span class="vlx-so">' + chu + '</span>' + nhan;
            if (o[k].innerHTML !== html) o[k].innerHTML = html;
            if (muc) o[k].dataset.muc = muc; else delete o[k].dataset.muc;
        };
        const CHUA = '<small>Chưa có số liệu</small>';
        function tomTat() {
            try {
                const dem = l => theSucKhoe.filter(t => t.querySelector(l)).length, tot = dem('.tt-tot'), xau = dem('.tt-chua-tot'), tong = theSucKhoe.length;
                if (!tot && !xau) dat('sk', CHUA, 'Trạng thái agent');
                else dat('sk', tot + '<small> / ' + tong + '</small>', 'Agent chạy tốt' + (xau ? ', ' + xau + ' chưa tốt' : tot < tong ? ', ' + (tong - tot) + ' chưa rõ' : ''), xau ? 'loi' : tot < tong ? 'canh' : 'tot');
                AGENT.forEach(a => {
                    if (!a.nhan || !a.sk) return;
                    const o = a.sk.querySelector('.tt'), l = o && o.classList.contains('tt-tot') ? '' : o && o.classList.contains('tt-chua-tot') ? 'xau' : 'ro';
                    a.nhan.textContent = o ? o.textContent.trim() : 'Chưa rõ'; a.nhan.className = 'tt-ban ' + l;
                });
                const tt = typeof qpTtCuoi !== 'undefined' && $('qp-bieu-do') && $('qp-bieu-do').childElementCount ? qpTtCuoi : null;
                dat('phut', tt ? so(tt.uocRepoThang) + '<small> phút</small>' : CHUA, 'Actions tháng này' + (tt ? ', hôm nay ' + so(tt.daDungHomNay) : ''));
                const ds = typeof llDs !== 'undefined' && llDs.length ? llDs : null;
                dat('lich', ds ? so(ds.reduce((s, t) => s + t.goc.length, 0)) + '<small> lượt</small>' : CHUA, ds ? 'chạy tự động mỗi ngày, ' + ds.length + ' tác vụ' : 'Lịch chạy tự động mỗi ngày');
                const the = Array.from(document.querySelectorAll('#hk-noi-dung .grid > div')), con = the.filter(t => /Còn hạn mức/.test(t.textContent)).length;
                dat('khoa', the.length ? con + '<small> / ' + the.length + '</small>' : CHUA, 'Khoá API còn hạn mức', !the.length ? '' : con === 0 ? 'loi' : con < the.length ? 'canh' : 'tot');
            } catch (e) { console.warn('Bảng tóm tắt giao diện:', e); }
        }
        // Màn hẹp: cuộn bản đồ nhiệt tới cột hôm nay thay vì dừng ở ngày 1
        const cuonBanDo = () => { const b = document.querySelector('#qp-ban-do .overflow-x-auto'), c = b && b.querySelectorAll('thead th:not(.nhan):not(.phu)'); if (c && c.length && b.clientWidth < 700) b.scrollLeft = c[c.length - 1].offsetLeft + c[c.length - 1].offsetWidth - b.clientWidth + 8; };
        if ($('qp-ban-do')) new MutationObserver(cuonBanDo).observe($('qp-ban-do'), { childList: true });
        const mo = new MutationObserver(tomTat);
        ['qp-bieu-do', 'll-bang', 'hk-noi-dung'].forEach(id => { if ($(id)) mo.observe($(id), { childList: true }); });
        if (luoiSk) mo.observe(luoiSk, { subtree: true, attributes: true, attributeFilter: ['class'], childList: true });
        tomTat();
    }
    try { dung(); } catch (e) { console.warn('Lớp giao diện mới gặp lỗi, trở về giao diện cũ:', e); document.documentElement.classList.remove('vlx'); }
})();
