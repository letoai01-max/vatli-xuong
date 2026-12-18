/* player.js – BỘ CHẠY BÀI GIẢNG E-LEARNING (HTML5 / SCORM 1.2 / xem trước trong Studio)
 * Dùng chung cho: gói xuất bản (el_xuat_ban.py) và khung xem trước của Studio (Apps Script).
 * - Không dùng eval; biểu thức mô phỏng qua ELPlayer.BieuThuc (cùng ngữ pháp el_bieu_thuc.py).
 * - Luật chấm ELPlayer.cham GIỐNG HỆT el_storyboard.cham (kiểm định test theo luật này).
 * - Bàn phím: mọi điều khiển là button/input/select; kéo thả có nút lên/xuống thay thế.
 * - Theo dõi: 'none' | 'local' (localStorage, bọc try/catch) | 'scorm12'.
 * [18/12/2026] Tạo mới.
 */
(function (goc) {
  'use strict';

  // ------------------------------------------------------------ tiện ích
  function el(tag, thuocTinh, con) {
    var e = document.createElement(tag);
    if (thuocTinh) Object.keys(thuocTinh).forEach(function (k) {
      var v = thuocTinh[k];
      if (v === null || v === undefined || v === false) return;
      if (k === 'text') e.textContent = v;
      else if (k === 'html') e.innerHTML = v;
      else if (k.slice(0, 2) === 'on') e.addEventListener(k.slice(2), v);
      else e.setAttribute(k, v === true ? '' : v);
    });
    (con || []).forEach(function (c) { if (c) e.appendChild(typeof c === 'string' ? document.createTextNode(c) : c); });
    return e;
  }
  function thoat(s) {
    return String(s == null ? '' : s).replace(/[&<>"']/g, function (c) {
      return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c];
    });
  }
  function chuanChu(s) { return String(s == null ? '' : s).trim().toLowerCase().replace(/\s+/g, ' ').replace(/,/g, '.'); }
  function tron(mang, hat) { // xáo trộn ổn định theo hạt (cùng người học thấy cùng thứ tự khi học tiếp)
    var a = mang.slice(), s = 0, i;
    for (i = 0; i < hat.length; i++) s = (s * 31 + hat.charCodeAt(i)) >>> 0;
    for (i = a.length - 1; i > 0; i--) { s = (s * 1103515245 + 12345) >>> 0; var j = s % (i + 1); var t = a[i]; a[i] = a[j]; a[j] = t; }
    return a;
  }

  // ------------------------------------------------------------ văn bản: markdown rút gọn + công thức
  function dinhDangDong(s) {
    var phan = String(s).split(/(\$[^$]+\$)/g);
    return phan.map(function (p) {
      if (/^\$[^$]+\$$/.test(p)) {
        var tex = p.slice(1, -1);
        if (goc.katex) {
          try { return goc.katex.renderToString(tex, { throwOnError: false }); } catch (e) { /* rơi xuống dạng chữ */ }
        }
        return '<span class="el-ct">' + thoat(tex) + '</span>';
      }
      return thoat(p).replace(/\*\*([^*]+)\*\*/g, '<strong>$1</strong>').replace(/\*([^*]+)\*/g, '<em>$1</em>');
    }).join('');
  }
  function vanBan(s) {
    var khoi = [], ds = null;
    String(s || '').split(/\n/).forEach(function (d) {
      var m = /^\s*[-•]\s+(.*)$/.exec(d);
      if (m) { if (!ds) { ds = []; khoi.push(ds); } ds.push(m[1]); }
      else { ds = null; if (d.trim()) khoi.push(d); }
    });
    return khoi.map(function (k) {
      return Array.isArray(k) ? '<ul>' + k.map(function (x) { return '<li>' + dinhDangDong(x) + '</li>'; }).join('') + '</ul>'
        : '<p>' + dinhDangDong(k) + '</p>';
    }).join('');
  }

  // ------------------------------------------------------------ biểu thức an toàn
  var BieuThuc = (function () {
    var HAM = { sin: Math.sin, cos: Math.cos, tan: Math.tan, asin: Math.asin, acos: Math.acos, atan: Math.atan,
      sqrt: Math.sqrt, abs: Math.abs, ln: Math.log, log: function (x) { return Math.log(x) / Math.LN10; }, exp: Math.exp };
    var HANG = { pi: Math.PI, e: Math.E };
    function tach(s) {
      var re = /\s*(?:(\d+(?:\.\d*)?(?:[eE][+-]?\d+)?|\.\d+)|([A-Za-z_][A-Za-z0-9_]*)|(\S))/g, m, ds = [];
      while ((m = re.exec(s)) !== null) {
        if (m[0] === '') break;
        if (m[1] !== undefined) ds.push(['so', parseFloat(m[1])]);
        else if (m[2] !== undefined) ds.push(['ten', m[2]]);
        else if (m[3] !== undefined) {
          if ('+-*/^(),'.indexOf(m[3]) < 0) throw new Error("Kí tự không hợp lệ '" + m[3] + "'");
          ds.push(['kt', m[3]]);
        }
      }
      return ds;
    }
    function phanTich(s) {
      var t = tach(String(s || '')), i = 0;
      function xem() { return t[i] || [null, null]; }
      function la(k) { var x = xem(); return x[0] === 'kt' && x[1] === k; }
      function lay(k) { if (k && !la(k)) throw new Error("Thiếu '" + k + "'"); return t[i++]; }
      function bt() { var n = ht(); while (la('+') || la('-')) { var op = lay()[1]; n = ['op', op, n, ht()]; } return n; }
      function ht() { var n = mn(); while (la('*') || la('/')) { var op = lay()[1]; n = ['op', op, n, mn()]; } return n; }
      function mn() { if (la('-')) { lay(); return ['am', mn()]; } if (la('+')) { lay(); return mn(); } return mu(); } // -2^2 = -4
      function mu() { var n = nt(); if (la('^')) { lay(); n = ['op', '^', n, mn()]; } return n; }
      function nt() {
        var x = xem();
        if (x[0] === 'so') { lay(); return ['so', x[1]]; }
        if (x[0] === 'ten') {
          lay();
          if (la('(')) { if (!HAM[x[1]]) throw new Error("Hàm không hỗ trợ '" + x[1] + "'"); lay('('); var a = bt(); lay(')'); return ['ham', x[1], a]; }
          return ['bien', x[1]];
        }
        if (la('(')) { lay(); var n = bt(); lay(')'); return n; }
        throw new Error('Biểu thức không hợp lệ');
      }
      var cay = bt();
      if (i !== t.length) throw new Error("Thừa '" + t[i][1] + "'");
      return cay;
    }
    function tinh(c, b) {
      switch (c[0]) {
        case 'so': return c[1];
        case 'bien':
          if (Object.prototype.hasOwnProperty.call(b, c[1])) return +b[c[1]];
          if (HANG[c[1]] !== undefined) return HANG[c[1]];
          throw new Error("Biến chưa định nghĩa '" + c[1] + "'");
        case 'am': return -tinh(c[1], b);
        case 'ham': return HAM[c[1]](tinh(c[2], b));
        default:
          var x = tinh(c[2], b), y = tinh(c[3], b);
          if (c[1] === '+') return x + y;
          if (c[1] === '-') return x - y;
          if (c[1] === '*') return x * y;
          if (c[1] === '/') return y === 0 ? (x === 0 ? NaN : (x > 0 ? Infinity : -Infinity)) : x / y;
          return Math.pow(x, y);
      }
    }
    return { phanTich: phanTich, tinh: tinh, tinhChuoi: function (s, b) { return tinh(phanTich(s), b); } };
  })();

  // ------------------------------------------------------------ chấm điểm (cùng luật el_storyboard.cham)
  function cham(tt, tl) {
    var l = tt.loai, dung, so, i;
    if (l === 'phan_nhanh' || l === 'mo_phong' || l === 'phong_thi_nghiem') return { dung: true, tiLe: 1 };
    if (tl === null || tl === undefined) return { dung: false, tiLe: 0 };
    if (l === 'mcq_mot' || l === 'mcq_nhieu') {
      dung = (tt.phuongAn || []).filter(function (p) { return p.dung; }).map(function (p) { return p.id; }).sort();
      var chon = (Array.isArray(tl) ? tl : [tl]).filter(function (v, k, a) { return a.indexOf(v) === k; }).sort();
      var ok = chon.length === dung.length && chon.every(function (v, k) { return v === dung[k]; });
      return { dung: ok, tiLe: ok ? 1 : 0 };
    }
    if (l === 'dung_sai') {
      var md = tt.menhDe || [];
      so = md.filter(function (m) { return tl[m.id] === !!m.dung; }).length;
      return { dung: so === md.length, tiLe: md.length ? so / md.length : 0 };
    }
    if (l === 'dien_so') {
      var x = parseFloat(String(tl).replace(',', '.')), d = parseFloat(tt.dapAn);
      if (isNaN(x) || isNaN(d)) return { dung: false, tiLe: 0 };
      var ss = parseFloat(tt.saiSo || 0) || 0, ng = tt.saiSoTuongDoi ? Math.abs(d) * ss / 100 : ss;
      var ok2 = Math.abs(x - d) <= ng + 1e-9;
      return { dung: ok2, tiLe: ok2 ? 1 : 0 };
    }
    if (l === 'dien_khuyet') {
      var o = tt.oTrong || {}, k = Object.keys(o);
      so = k.filter(function (key) {
        return o[key].map(chuanChu).indexOf(chuanChu(tl[key])) >= 0;
      }).length;
      return { dung: so === k.length, tiLe: k.length ? so / k.length : 0 };
    }
    if (l === 'noi_cap') {
      var c = tt.cap || [];
      so = c.filter(function (p) { return tl[p.id] === p.id; }).length;
      return { dung: so === c.length, tiLe: c.length ? so / c.length : 0 };
    }
    if (l === 'sap_xep') {
      var b = (tt.buoc || []).map(function (x) { return x.id; });
      var ok3 = tl.length === b.length && tl.every(function (v, k2) { return v === b[k2]; });
      return { dung: ok3, tiLe: ok3 ? 1 : 0 };
    }
    if (l === 'phan_loai') {
      var tong = 0; so = 0;
      (tt.nhom || []).forEach(function (n) { (n.muc || []).forEach(function (m) { tong++; if (tl[m.id] === n.id) so++; }); });
      return { dung: so === tong, tiLe: tong ? so / tong : 0 };
    }
    return { dung: false, tiLe: 0 };
  }

  // ------------------------------------------------------------ theo dõi: none / local / SCORM 1.2
  function timApiScorm() {
    var w = goc, n = 0;
    while (w && n < 12) {
      if (w.API) return w.API;
      if (w.parent && w.parent !== w) { w = w.parent; n++; continue; }
      break;
    }
    if (goc.opener) { w = goc.opener; n = 0; while (w && n < 12) { if (w.API) return w.API; if (w.parent === w) break; w = w.parent; n++; } }
    return null;
  }
  // [18/12/2026] v2.0: mã người học (LMS nếu có; ngoài LMS: mã ngẫu nhiên giữ trong trình duyệt – không thu tên thật)
  function idCucBo() {
    try { var k = localStorage.getItem('el_hs'); if (!k) { k = 'hs-' + Math.random().toString(36).slice(2, 10); localStorage.setItem('el_hs', k); } return k; }
    catch (e) { return 'hs-tam-' + Math.random().toString(36).slice(2, 8); }
  }
  function bam32(s) { var h = 2166136261; for (var i = 0; i < s.length; i++) { h ^= s.charCodeAt(i); h = Math.imul(h, 16777619); } return h >>> 0; }
  function ngauNhien(seed) { return function () { seed |= 0; seed = seed + 0x6D2B79F5 | 0; var t = Math.imul(seed ^ seed >>> 15, 1 | seed); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; }; }
  function tronR(ds, r) { ds = ds.slice(); for (var i = ds.length - 1; i > 0; i--) { var j = Math.floor(r() * (i + 1)), x = ds[i]; ds[i] = ds[j]; ds[j] = x; } return ds; }
  /** Phần kiểm tra (màn nhom = 'kiem_tra'): mỗi người học nhận một MÃ ĐỀ; cùng mã đề = cùng thứ tự câu và phương án. */
  function xaoTronKiemTra(mh, cfg, idHs, maBai) {
    var vt = [], kt = [];
    mh.forEach(function (m, i) { if (m.nhom === 'kiem_tra') { vt.push(i); kt.push(m); } });
    if (kt.length < 2 && !(kt.length && cfg.xaoPhuongAn !== false)) return { mh: mh, maDe: '' };
    var soDe = Math.max(1, Math.min(24, +cfg.soMaDe || 4)), maDe = 101 + bam32(idHs + '|' + maBai) % soDe, r = ngauNhien(bam32(maBai + '#' + maDe));
    var moi = tronR(kt, r).map(function (m) {
      m = JSON.parse(JSON.stringify(m));
      var tt = m.tuongTac;
      if (tt && cfg.xaoPhuongAn !== false) {
        if (tt.loai === 'mcq_mot' || tt.loai === 'mcq_nhieu') tt.phuongAn = tronR(tt.phuongAn || [], r);
        if (tt.loai === 'dung_sai') tt.menhDe = tronR(tt.menhDe || [], r);
      }
      return m;
    });
    var ra = mh.slice(); vt.forEach(function (i, k) { ra[i] = moi[k]; });
    return { mh: ra, maDe: String(maDe) };
  }
  // ------------------------------------------------------------ cổng học tập [18/12/2026] (AI Tutor + Learning Analytics)
  var HT_HIEN = { ht: null, man: '' };
  function taoCongHocTap(cfg, nguoiHoc, maPh, xemTruoc) {
    var rong = { gui: function () {}, xa: function () {}, hoi: null };
    if (!cfg || !cfg.url || xemTruoc || typeof fetch === 'undefined') return rong;
    var hang = [], hen = null;
    function goiCong(obj, beacon) {
      var than = JSON.stringify(Object.assign({ khoa: cfg.khoa, maPhatHanh: maPh, hs: nguoiHoc }, obj));
      if (beacon && goc.navigator && navigator.sendBeacon) { try { if (navigator.sendBeacon(cfg.url, new Blob([than], { type: 'text/plain' }))) return Promise.resolve({ ok: true }); } catch (e) { /* rơi xuống fetch */ } }
      return fetch(cfg.url, { method: 'POST', body: than, headers: { 'Content-Type': 'text/plain;charset=utf-8' }, redirect: 'follow' })
        .then(function (r) { return r.json(); });
    }
    function xa(beacon) { if (!cfg.thuThap || !hang.length) return; var ds = hang.splice(0, 50); goiCong({ a: 'sukien', ds: ds }, beacon).catch(function () { hang = ds.concat(hang).slice(-200); }); }
    return {
      gui: function (e) { if (!cfg.thuThap) return; hang.push(e); if (hang.length >= 20) xa(); if (!hen) hen = setInterval(xa, 15000); },
      xa: xa,
      hoi: cfg.tutor ? function (cauHoi, man, lichSu) { return goiCong({ a: 'tutor', cauHoi: cauHoi, man: man, lichSu: lichSu }); } : null
    };
  }
  /** Không có LMS: hỏi tên/lớp một lần (tuỳ chọn, có thể bỏ qua) để giáo viên đọc báo cáo. */
  function hoiTenNeuCan(cfg, nguoiHoc, hop, xong) {
    var daCo = null; try { daCo = JSON.parse(localStorage.getItem('el_hs_ten') || 'null'); } catch (e) { daCo = null; }
    if (daCo) { nguoiHoc.ten = nguoiHoc.ten || daCo.ten; nguoiHoc.lop = daCo.lop; }
    if (!cfg || !cfg.hoiTen || nguoiHoc.ten || daCo) return xong();
    var ten = el('input', { type: 'text', placeholder: 'Họ và tên', 'aria-label': 'Họ và tên' }), lop = el('input', { type: 'text', placeholder: 'Lớp (vd 10A1)', 'aria-label': 'Lớp' });
    var f = el('form', { 'class': 'el-hoi-ten' }, [el('h2', { text: 'Bắt đầu bài học' }), el('p', { text: 'Nhập tên và lớp để thầy/cô theo dõi tiến độ của em (có thể bỏ qua).' }), ten, lop,
      el('div', { 'class': 'el-hang-nut' }, [el('button', { type: 'submit', 'class': 'el-nut' }, ['Vào học']), el('button', { type: 'button', 'class': 'el-nut el-nut-phu', onclick: function () { luu(''); } }, ['Bỏ qua'])])]);
    function luu(t) { nguoiHoc.ten = t ? ten.value.trim().slice(0, 80) : ''; nguoiHoc.lop = t ? lop.value.trim().slice(0, 20) : ''; try { localStorage.setItem('el_hs_ten', JSON.stringify({ ten: nguoiHoc.ten, lop: nguoiHoc.lop })); } catch (e) { /* bỏ qua */ } xong(); }
    f.addEventListener('submit', function (e) { e.preventDefault(); luu(1); });
    hop.innerHTML = ''; hop.appendChild(f);
  }
  function oTutor(ht, layMan) {
    var lich = [], mo = false;
    var nut = el('button', { type: 'button', 'class': 'el-tutor-nut', 'aria-expanded': 'false' }, ['🤖 Hỏi trợ lý']);
    var ds = el('div', { 'class': 'el-tutor-ds', role: 'log', 'aria-live': 'polite' }, [el('p', { 'class': 'el-tutor-ai', text: 'Chào em! Trợ lý chỉ trả lời dựa trên nội dung bài học này và sẽ gợi ý từng bước thay vì giải hộ.' })]);
    var o = el('textarea', { rows: 2, placeholder: 'Em chưa hiểu chỗ nào?', 'aria-label': 'Câu hỏi cho trợ lý' });
    var gui = el('button', { type: 'button', 'class': 'el-nut' }, ['Gửi']);
    var bang = el('div', { 'class': 'el-tutor', role: 'dialog', 'aria-label': 'Trợ lý học tập', hidden: true }, [el('div', { 'class': 'el-tutor-dau' }, [el('strong', { text: 'Trợ lý học tập' }),
      el('button', { type: 'button', 'class': 'el-nut el-nut-phu', 'aria-label': 'Đóng', onclick: function () { bat(false); } }, ['✕'])]), ds, el('div', { 'class': 'el-tutor-nhap' }, [o, gui])]);
    function bat(v) { mo = v; bang.hidden = !v; nut.setAttribute('aria-expanded', String(v)); if (v) o.focus(); }
    nut.addEventListener('click', function () { bat(!mo); });
    function hoi() {
      var c = o.value.trim(); if (!c) return;
      o.value = ''; gui.disabled = true;
      ds.appendChild(el('p', { 'class': 'el-tutor-hs', text: c }));
      var cho = el('p', { 'class': 'el-tutor-ai', text: '…' }); ds.appendChild(cho); ds.scrollTop = ds.scrollHeight;
      ht.hoi(c, layMan(), lich.slice(-4)).then(function (r) {
        cho.innerHTML = r && r.ok ? vanBan(r.traLoi) : 'Chưa trả lời được: ' + ((r && r.loi) || 'lỗi kết nối');
        lich.push({ chu: c }, { ai: 1, chu: r && r.traLoi || '' });
      }).catch(function () { cho.textContent = 'Không kết nối được trợ lý (cần Internet).'; }).then(function () { gui.disabled = false; ds.scrollTop = ds.scrollHeight; });
    }
    gui.addEventListener('click', hoi);
    o.addEventListener('keydown', function (e) { if (e.key === 'Enter' && !e.shiftKey) { e.preventDefault(); hoi(); } });
    return el('div', { 'class': 'el-tutor-goc' }, [bang, nut]);
  }
  function taoTheoDoi(cheDo, maBai) {
    var khoa = 'el_' + maBai;
    if (cheDo === 'scorm12') {
      var api = timApiScorm(), daMo = false;
      if (api) { try { daMo = String(api.LMSInitialize('')) === 'true'; } catch (e) { daMo = false; } }
      function g(k, v) { if (daMo) try { api.LMSSetValue(k, String(v)); } catch (e) { /* LMS từ chối – bỏ qua */ } }
      function d(k) { if (!daMo) return ''; try { return api.LMSGetValue(k) || ''; } catch (e) { return ''; } }
      return {
        coLms: daMo,
        nguoiHoc: function () { return { id: d('cmi.core.student_id') || idCucBo(), ten: d('cmi.core.student_name') }; },
        doc: function () {
          var s = d('cmi.suspend_data'); var vt = d('cmi.core.lesson_location');
          try { var o = s ? JSON.parse(s) : {}; o.viTri = vt ? parseInt(vt, 10) : o.viTri; return o; } catch (e) { return { viTri: vt ? parseInt(vt, 10) : 0 }; }
        },
        ghi: function (tt) {
          g('cmi.core.lesson_location', tt.viTri);
          var s = JSON.stringify(tt.luu);
          if (s.length > 4000) s = JSON.stringify({ tl: {}, da: tt.luu.da }); // SCORM 1.2: suspend_data ≤ 4096
          g('cmi.suspend_data', s);
          if (tt.coDiem) { g('cmi.core.score.min', 0); g('cmi.core.score.max', 100); g('cmi.core.score.raw', Math.round(tt.diem)); }
          g('cmi.core.lesson_status', tt.trangThai);
          if (daMo) try { api.LMSCommit(''); } catch (e) { /* bỏ qua */ }
        },
        dong: function () { if (daMo) { try { api.LMSSetValue('cmi.core.exit', 'suspend'); api.LMSCommit(''); api.LMSFinish(''); } catch (e) { /* bỏ qua */ } daMo = false; } }
      };
    }
    if (cheDo === 'local') {
      return {
        coLms: false,
        doc: function () { try { return JSON.parse(goc.localStorage.getItem(khoa) || '{}'); } catch (e) { return {}; } },
        ghi: function (tt) { try { goc.localStorage.setItem(khoa, JSON.stringify(Object.assign({ viTri: tt.viTri }, tt.luu))); } catch (e) { /* trình duyệt chặn lưu */ } },
        dong: function () {}
      };
    }
    return { coLms: false, doc: function () { return {}; }, ghi: function () {}, dong: function () {} };
  }

  // ------------------------------------------------------------ dựng tương tác
  var NHAN = { kiemTra: 'Kiểm tra', thuLai: 'Thử lại', goiY: 'Gợi ý', dung: 'Chính xác!', sai: 'Chưa đúng.', motPhan: 'Đúng một phần.' };

  function dungTuongTac(tt, maMh, trangThai, khiXong, opts) {
    var hop = el('section', { 'class': 'el-tt', 'aria-label': 'Hoạt động tương tác' });
    var st = trangThai[maMh] || (trangThai[maMh] = { tl: null, lan: 0, xong: false, tiLe: 0 });
    var phanHoi = el('div', { 'class': 'el-phanhoi', role: 'status', 'aria-live': 'polite' });
    var layTraLoi = function () { return null; };
    var khoaHet = function () {};
    if (tt.cauHoi && tt.loai !== 'dien_khuyet') hop.appendChild(el('div', { 'class': 'el-cauhoi', html: vanBan(tt.cauHoi) }));
    var l = tt.loai, ten = 'tt_' + maMh;

    if (l === 'mcq_mot' || l === 'mcq_nhieu') {
      var fs = el('fieldset', { 'class': 'el-pa' }, [el('legend', { 'class': 'el-an', text: l === 'mcq_mot' ? 'Chọn một đáp án' : 'Chọn mọi đáp án đúng' })]);
      var chu = 'ABCDEFGH';
      tron(tt.phuongAn || [], maMh).forEach(function (p, i) {
        var o = el('input', { type: l === 'mcq_mot' ? 'radio' : 'checkbox', name: ten, value: p.id, id: ten + '_' + p.id });
        if (st.tl && st.tl.indexOf(p.id) >= 0) o.checked = true;
        fs.appendChild(el('label', { 'class': 'el-lc', 'for': ten + '_' + p.id }, [o, el('span', { 'class': 'el-chu', text: chu[i] }), el('span', { html: dinhDangDong(p.noiDung) })]));
      });
      hop.appendChild(fs);
      layTraLoi = function () { return Array.prototype.filter.call(fs.querySelectorAll('input'), function (x) { return x.checked; }).map(function (x) { return x.value; }); };
      khoaHet = function () { fs.disabled = true; };
    } else if (l === 'dung_sai') {
      var bang = el('div', { 'class': 'el-ds' });
      (tt.menhDe || []).forEach(function (m) {
        var hang = el('div', { 'class': 'el-ds-hang', role: 'group', 'aria-label': m.noiDung }, [el('div', { 'class': 'el-ds-md', html: dinhDangDong(m.noiDung) })]);
        [['Đúng', true], ['Sai', false]].forEach(function (x) {
          var o = el('input', { type: 'radio', name: ten + '_' + m.id, value: String(x[1]), id: ten + m.id + x[0] });
          if (st.tl && st.tl[m.id] === x[1]) o.checked = true;
          hang.appendChild(el('label', { 'class': 'el-nut-nho', 'for': ten + m.id + x[0] }, [o, ' ' + x[0]]));
        });
        bang.appendChild(hang);
      });
      hop.appendChild(bang);
      layTraLoi = function () {
        var r = {}; (tt.menhDe || []).forEach(function (m) {
          var c = bang.querySelector('input[name="' + ten + '_' + m.id + '"]:checked'); if (c) r[m.id] = c.value === 'true';
        }); return r;
      };
      khoaHet = function () { Array.prototype.forEach.call(bang.querySelectorAll('input'), function (x) { x.disabled = true; }); };
    } else if (l === 'dien_so') {
      var o2 = el('input', { type: 'text', inputmode: 'decimal', 'class': 'el-o', id: ten, 'aria-label': 'Nhập kết quả' });
      if (st.tl !== null) o2.value = st.tl;
      hop.appendChild(el('div', { 'class': 'el-dienso' }, [o2, tt.donVi ? el('span', { 'class': 'el-donvi', text: tt.donVi }) : null]));
      layTraLoi = function () { return o2.value.trim(); };
      khoaHet = function () { o2.disabled = true; };
    } else if (l === 'dien_khuyet') {
      var dv = el('div', { 'class': 'el-dk' });
      var html = thoat(tt.doanVan || '').replace(/\[\[(\w+)\]\]/g, function (_, k) {
        return '<input type="text" class="el-o el-o-nho" data-o="' + k + '" aria-label="Chỗ trống ' + k + '">';
      });
      dv.innerHTML = (tt.cauHoi ? vanBan(tt.cauHoi) : '') + '<p>' + html + '</p>';
      Array.prototype.forEach.call(dv.querySelectorAll('input'), function (x) { if (st.tl && st.tl[x.getAttribute('data-o')]) x.value = st.tl[x.getAttribute('data-o')]; });
      hop.appendChild(dv);
      layTraLoi = function () { var r = {}; Array.prototype.forEach.call(dv.querySelectorAll('input'), function (x) { r[x.getAttribute('data-o')] = x.value; }); return r; };
      khoaHet = function () { Array.prototype.forEach.call(dv.querySelectorAll('input'), function (x) { x.disabled = true; }); };
    } else if (l === 'noi_cap') {
      var nc = el('div', { 'class': 'el-nc' });
      var phai = tron(tt.cap || [], maMh + 'p');
      (tt.cap || []).forEach(function (c) {
        var s = el('select', { 'class': 'el-chon', 'data-id': c.id, id: ten + c.id }, [el('option', { value: '', text: '— chọn —' })].concat(
          phai.map(function (p) { return el('option', { value: p.id, text: p.phai }); })));
        if (st.tl && st.tl[c.id]) s.value = st.tl[c.id];
        nc.appendChild(el('div', { 'class': 'el-nc-hang' }, [el('label', { 'for': ten + c.id, html: dinhDangDong(c.trai) }), s]));
      });
      hop.appendChild(nc);
      layTraLoi = function () { var r = {}; Array.prototype.forEach.call(nc.querySelectorAll('select'), function (s) { if (s.value) r[s.getAttribute('data-id')] = s.value; }); return r; };
      khoaHet = function () { Array.prototype.forEach.call(nc.querySelectorAll('select'), function (s) { s.disabled = true; }); };
    } else if (l === 'sap_xep') {
      var thuTu = st.tl ? st.tl.slice() : tron((tt.buoc || []).map(function (b) { return b.id; }), maMh);
      var tra = {}; (tt.buoc || []).forEach(function (b) { tra[b.id] = b; });
      var ol = el('ol', { 'class': 'el-sx' });
      var khoa = false;
      var ve = function () {
        ol.innerHTML = '';
        thuTu.forEach(function (id, i) {
          var li = el('li', { 'class': 'el-sx-muc', draggable: khoa ? null : 'true', 'data-id': id }, [
            el('span', { 'class': 'el-sx-chu', html: dinhDangDong(tra[id] ? tra[id].noiDung : id) }),
            el('span', { 'class': 'el-sx-nut' }, [
              el('button', { type: 'button', 'class': 'el-nut-nho', 'aria-label': 'Đưa lên', disabled: khoa || i === 0, onclick: function () { doi(i, i - 1); } }, ['▲']),
              el('button', { type: 'button', 'class': 'el-nut-nho', 'aria-label': 'Đưa xuống', disabled: khoa || i === thuTu.length - 1, onclick: function () { doi(i, i + 1); } }, ['▼'])])]);
          li.addEventListener('dragstart', function (e) { e.dataTransfer.setData('text/plain', String(i)); });
          li.addEventListener('dragover', function (e) { e.preventDefault(); });
          li.addEventListener('drop', function (e) { e.preventDefault(); var tu = parseInt(e.dataTransfer.getData('text/plain'), 10); if (!isNaN(tu)) { var x = thuTu.splice(tu, 1)[0]; thuTu.splice(i, 0, x); ve(); } });
          ol.appendChild(li);
        });
      };
      var doi = function (a, b) { var t = thuTu[a]; thuTu[a] = thuTu[b]; thuTu[b] = t; ve(); var nut = ol.children[b] && ol.children[b].querySelector('button:not([disabled])'); if (nut) nut.focus(); };
      ve();
      hop.appendChild(ol);
      layTraLoi = function () { return thuTu.slice(); };
      khoaHet = function () { khoa = true; ve(); };
    } else if (l === 'phan_loai') {
      var pl = el('div', { 'class': 'el-nc' });
      var muc = [];
      (tt.nhom || []).forEach(function (n) { (n.muc || []).forEach(function (m) { muc.push(m); }); });
      tron(muc, maMh).forEach(function (m) {
        var s = el('select', { 'class': 'el-chon', 'data-id': m.id, id: ten + m.id }, [el('option', { value: '', text: '— nhóm —' })].concat(
          (tt.nhom || []).map(function (n) { return el('option', { value: n.id, text: n.ten }); })));
        if (st.tl && st.tl[m.id]) s.value = st.tl[m.id];
        pl.appendChild(el('div', { 'class': 'el-nc-hang' }, [el('label', { 'for': ten + m.id, html: dinhDangDong(m.noiDung) }), s]));
      });
      hop.appendChild(pl);
      layTraLoi = function () { var r = {}; Array.prototype.forEach.call(pl.querySelectorAll('select'), function (s) { if (s.value) r[s.getAttribute('data-id')] = s.value; }); return r; };
      khoaHet = function () { Array.prototype.forEach.call(pl.querySelectorAll('select'), function (s) { s.disabled = true; }); };
    } else if (l === 'phan_nhanh') {
      var pn = el('div', { 'class': 'el-pn' });
      (tt.luaChon || []).forEach(function (c) {
        pn.appendChild(el('button', { type: 'button', 'class': 'el-nut el-nut-phu', onclick: function () {
          st.tl = c.id; st.xong = true; st.tiLe = 1;
          phanHoi.className = 'el-phanhoi el-ph-tt';
          phanHoi.innerHTML = vanBan(c.phanHoi || '');
          if (c.denManHinh && opts.diToi) phanHoi.appendChild(el('button', { type: 'button', 'class': 'el-nut', onclick: function () { opts.diToi(c.denManHinh); } }, ['Đi tiếp theo lựa chọn này →']));
          khiXong();
        } }, [c.noiDung]));
      });
      hop.appendChild(pn);
      hop.appendChild(phanHoi);
      return hop;
    } else if (l === 'mo_phong') {
      hop.appendChild(dungMoPhong(tt, maMh, st, khiXong));
      return hop;
    } else if (l === 'phong_thi_nghiem') {
      hop.appendChild(dungPhongThiNghiem(tt, maMh, st, khiXong));
      return hop;
    }

    // nút kiểm tra / gợi ý / thử lại
    var nutKt = el('button', { type: 'button', 'class': 'el-nut' }, [NHAN.kiemTra]);
    var nutGy = tt.goiY ? el('button', { type: 'button', 'class': 'el-nut el-nut-phu', onclick: function () {
      phanHoi.className = 'el-phanhoi el-ph-gy'; phanHoi.innerHTML = '<strong>' + NHAN.goiY + ':</strong> ' + vanBan(tt.goiY);
    } }, [NHAN.goiY]) : null;
    var hienKetQua = function (kq, het) {
      phanHoi.className = 'el-phanhoi ' + (kq.dung ? 'el-ph-dung' : 'el-ph-sai');
      var s = '<strong>' + (kq.dung ? '✔ ' + NHAN.dung : (kq.tiLe > 0 ? '◐ ' + NHAN.motPhan : '✘ ' + NHAN.sai)) + '</strong>';
      if ((l === 'mcq_mot' || l === 'mcq_nhieu') && st.tl) {
        (tt.phuongAn || []).forEach(function (p) { if (st.tl.indexOf(p.id) >= 0 && p.phanHoi) s += vanBan(p.phanHoi); });
      }
      if (l === 'dung_sai' && (kq.dung || het)) (tt.menhDe || []).forEach(function (m) { if (m.giaiThich) s += '<p>• ' + dinhDangDong(m.noiDung) + ' — <em>' + (m.dung ? 'Đúng' : 'Sai') + '</em>: ' + dinhDangDong(m.giaiThich) + '</p>'; });
      if (kq.dung || het) {
        if (!kq.dung) s += '<p><strong>Đáp án:</strong> ' + moTaDapAn(tt) + '</p>';
        if (tt.giaiThich) s += vanBan(tt.giaiThich);
      } else {
        s += '<p>Còn ' + (tt.soLanThu - st.lan) + ' lượt thử.' + (tt.goiY ? ' Hãy xem gợi ý.' : '') + '</p>';
      }
      phanHoi.innerHTML = s;
    };
    nutKt.addEventListener('click', function () {
      var tl = layTraLoi();
      st.tl = tl; st.lan++;
      var kq = cham(tt, tl);
      st.tiLe = Math.max(st.tiLe || 0, kq.dung ? 1 : 0); // điểm: chỉ tính đúng hoàn toàn
      var het = kq.dung || st.lan >= (tt.soLanThu || 2);
      if (het) { st.xong = true; khoaHet(); nutKt.disabled = true; }
      hienKetQua(kq, het);
      khiXong();
    });
    hop.appendChild(el('div', { 'class': 'el-hang-nut' }, [nutKt, nutGy]));
    hop.appendChild(phanHoi);
    if (st.xong) { khoaHet(); nutKt.disabled = true; hienKetQua(cham(tt, st.tl), true); }
    return hop;
  }

  function moTaDapAn(tt) {
    var l = tt.loai;
    if (l === 'mcq_mot' || l === 'mcq_nhieu') return (tt.phuongAn || []).filter(function (p) { return p.dung; }).map(function (p) { return dinhDangDong(p.noiDung); }).join('; ');
    if (l === 'dien_so') return thoat(tt.dapAn) + ' ' + thoat(tt.donVi || '');
    if (l === 'dien_khuyet') return Object.keys(tt.oTrong || {}).map(function (k) { return '(' + k + ') ' + thoat(tt.oTrong[k][0]); }).join('; ');
    if (l === 'noi_cap') return (tt.cap || []).map(function (c) { return dinhDangDong(c.trai) + ' → ' + dinhDangDong(c.phai); }).join('; ');
    if (l === 'sap_xep') return (tt.buoc || []).map(function (b, i) { return (i + 1) + '. ' + dinhDangDong(b.noiDung); }).join(' ');
    if (l === 'phan_loai') return (tt.nhom || []).map(function (n) { return '<strong>' + thoat(n.ten) + '</strong>: ' + (n.muc || []).map(function (m) { return dinhDangDong(m.noiDung); }).join(', '); }).join('; ');
    return '';
  }

  // ------------------------------------------------------------ mô phỏng tham số
  // ------------------------------------------------------------ phòng thí nghiệm ảo [18/12/2026] (Quy hoạch module 04)
  /** Dự đoán → chạy thí nghiệm (thanh trượt tham số, hoạt hình theo công thức) → bảng số liệu → đồ thị so lí thuyết → giải thích. */
  function dungPhongThiNghiem(tt, maMh, st, khiXong) {
    var hop = el('div', { 'class': 'el-ptn' });
    var ts = tt.thamSo || [], hs = tt.hangSo || {}, gt = {}, loi = null;
    function bt(s) { return BieuThuc.phanTich(String(s)); }
    var vat = [], doDac = [], nen = [];
    try {
      vat = (tt.vat || []).map(function (v) { return { v: v, x: bt(v.x), y: bt(v.y), tk: bt(v.tKetThuc || '1'),
        vt: (v.vecto || []).map(function (a) { return { a: a, dx: bt(a.dx), dy: bt(a.dy) }; }) }; });
      doDac = (tt.doDac || []).map(function (d) { return { d: d, c: bt(d.bieuThuc) }; });
      nen = (tt.nen || []).map(function (n) { return { n: n, x: bt(n.x || '0'), y: bt(n.y || '0'), cao: bt(n.cao || '0'), rong: bt(n.rong || '0') }; });
    } catch (e) { loi = e.message; }
    if (loi || !vat.length) { hop.appendChild(el('p', { 'class': 'el-loi', text: 'Phòng thí nghiệm lỗi cấu hình: ' + (loi || 'chưa có vật') })); return hop; }
    var gtChay = null;   // tham số chụp lúc bấm Chạy (kéo thanh trượt giữa chừng không làm sai lần đo)
    function bien(extra) { var b = {}, g = gtChay || gt; Object.keys(hs).forEach(function (k) { b[k] = +hs[k]; }); Object.keys(g).forEach(function (k) { b[k] = g[k]; }); Object.keys(extra || {}).forEach(function (k) { b[k] = extra[k]; }); return b; }
    function tinh(c, b) { try { var v = BieuThuc.tinh(c, b); return isFinite(v) ? v : NaN; } catch (e) { return NaN; } }
    ts.forEach(function (p) { gt[p.kyHieu] = +p.macDinh; });
    // khung thế giới cố định: lấy mẫu mọi tổ hợp min/max tham số
    var xMin = 0, xMax = 1, yMin = 0, yMax = 1;
    (function () {
      var to = [{}];
      ts.slice(0, 4).forEach(function (p) { var moi = []; to.forEach(function (o) { [p.min, p.max, p.macDinh].forEach(function (v) { var c = Object.assign({}, o); c[p.kyHieu] = +v; moi.push(c); }); }); to = moi; });
      to.forEach(function (o) {
        var b = bien(o);
        vat.forEach(function (v) {
          var tk = tinh(v.tk, b); if (!(tk > 0)) tk = 1;
          for (var k = 0; k <= 30; k++) { b.t = tk * k / 30; var x = tinh(v.x, b), y = tinh(v.y, b); if (isFinite(x)) { xMin = Math.min(xMin, x); xMax = Math.max(xMax, x); } if (isFinite(y)) { yMin = Math.min(yMin, y); yMax = Math.max(yMax, y); } }
        });
        nen.forEach(function (n) { b.t = 0; var x = tinh(n.x, b), y = tinh(n.y, b) + tinh(n.cao, b); if (isFinite(x)) xMax = Math.max(xMax, x); if (isFinite(y)) yMax = Math.max(yMax, y); });
      });
      var dx = xMax - xMin || 1, dy = yMax - yMin || 1;
      xMin -= dx * 0.06; xMax += dx * 0.08; yMin -= dy * 0.06; yMax += dy * 0.12;
    })();
    var W = 720, H = 340, cv = el('canvas', { 'class': 'el-ptn-cv', width: W, height: H, role: 'img', 'aria-label': 'Hoạt hình thí nghiệm' });
    var tl = Math.min((W - 20) / (xMax - xMin), (H - 20) / (yMax - yMin));
    function X(x) { return 10 + (x - xMin) * tl; } function Y(y) { return H - 10 - (y - yMin) * tl; }
    var ctx = cv.getContext && cv.getContext('2d');
    function veNen(b) {
      if (!ctx) return;
      ctx.clearRect(0, 0, W, H); ctx.fillStyle = '#fff'; ctx.fillRect(0, 0, W, H);
      nen.forEach(function (n) {
        var x = tinh(n.x, b), y = tinh(n.y, b);
        if (n.n.kieu === 'mat_dat') { ctx.strokeStyle = '#1f2937'; ctx.lineWidth = 2; ctx.beginPath(); ctx.moveTo(0, Y(0)); ctx.lineTo(W, Y(0)); ctx.stroke(); ctx.strokeStyle = '#9ca3af'; ctx.lineWidth = 1; for (var k = 0; k < W; k += 14) { ctx.beginPath(); ctx.moveTo(k, Y(0)); ctx.lineTo(k - 7, Y(0) + 8); ctx.stroke(); } }
        else if (n.n.kieu === 'cot') { var c = tinh(n.cao, b), r = tinh(n.rong, b) || (xMax - xMin) * 0.05; ctx.fillStyle = '#e5e7eb'; ctx.strokeStyle = '#374151'; ctx.lineWidth = 1.5; ctx.fillRect(X(x - r), Y(y + c), r * tl, c * tl); ctx.strokeRect(X(x - r), Y(y + c), r * tl, c * tl); }
        else if (n.n.kieu === 'nhan') { ctx.fillStyle = '#374151'; ctx.font = '14px sans-serif'; ctx.fillText(String(n.n.noiDung || ''), X(x), Y(y)); }
      });
    }
    function muiTen(x1, y1, x2, y2, mau, nhan) {
      ctx.strokeStyle = ctx.fillStyle = mau; ctx.lineWidth = 2.5; ctx.beginPath(); ctx.moveTo(x1, y1); ctx.lineTo(x2, y2); ctx.stroke();
      var g = Math.atan2(y2 - y1, x2 - x1); ctx.beginPath(); ctx.moveTo(x2, y2); ctx.lineTo(x2 - 10 * Math.cos(g - 0.4), y2 - 10 * Math.sin(g - 0.4)); ctx.lineTo(x2 - 10 * Math.cos(g + 0.4), y2 - 10 * Math.sin(g + 0.4)); ctx.fill();
      if (nhan) { ctx.font = 'bold 14px sans-serif'; ctx.fillText(nhan, x2 + 4, y2 - 4); }
    }
    var MAU = { do: '#dc2626', xanh: '#2563eb', luc: '#16a34a', cam: '#ea580c', tim: '#7c3aed', den: '#1f2937' };
    function veKhung(t, vet) {
      var b = bien(); veNen(b);
      if (!ctx) return;
      vat.forEach(function (v, i) {
        var tk = tinh(v.tk, b), tv = Math.min(t, tk > 0 ? tk : t); b.t = tv;
        var x = tinh(v.x, b), y = tinh(v.y, b), mau = MAU[v.v.mau] || v.v.mau || '#ea580c';
        if (!isFinite(x) || !isFinite(y)) return;
        if (vet && v.v.vet !== false) { ctx.strokeStyle = mau; ctx.setLineDash([5, 4]); ctx.lineWidth = 1.6; ctx.beginPath(); for (var k = 0; k <= 60; k++) { b.t = tv * k / 60; var xx = tinh(v.x, b), yy = tinh(v.y, b); if (k) ctx.lineTo(X(xx), Y(yy)); else ctx.moveTo(X(xx), Y(yy)); } ctx.stroke(); ctx.setLineDash([]); b.t = tv; }
        ctx.fillStyle = mau; ctx.strokeStyle = '#1f2937'; ctx.lineWidth = 1.2; ctx.beginPath(); ctx.arc(X(x), Y(y), 8, 0, 7); ctx.fill(); ctx.stroke();
        if (t < tk) v.vt.forEach(function (a) { var s = +(a.a.tiLe || 0.3); muiTen(X(x), Y(y), X(x + tinh(a.dx, b) * s), Y(y + tinh(a.dy, b) * s), MAU[a.a.mau] || '#dc2626', a.a.nhan); });
        if (v.v.ten) { ctx.fillStyle = '#111827'; ctx.font = '13px sans-serif'; ctx.fillText(v.v.ten, X(x) + 10, Y(y) - 10); }
      });
      ctx.fillStyle = '#374151'; ctx.font = '13px monospace'; ctx.fillText('t = ' + t.toFixed(2) + ' s', W - 110, 20);
    }
    // điều khiển
    var dk = el('div', { 'class': 'el-mp-dk' });
    ts.forEach(function (p) {
      var id = 'ptn_' + maMh + '_' + p.kyHieu;
      var hien = el('output', { 'for': id, 'class': 'el-mp-gt' }, [gt[p.kyHieu] + ' ' + (p.donVi || '')]);
      var r = el('input', { type: 'range', id: id, min: p.min, max: p.max, step: p.buoc || 1, value: p.macDinh });
      r.addEventListener('input', function () { gt[p.kyHieu] = +r.value; hien.textContent = r.value + ' ' + (p.donVi || ''); if (!dangChay) veKhung(0, false); });
      r.addEventListener('change', function () { if (!dangChay) veKhung(0, false); });
      dk.appendChild(el('div', { 'class': 'el-mp-hang' }, [el('label', { 'for': id }, [p.ten + ' (' + p.kyHieu + ')']), r, hien]));
    });
    var nv = tt.nhiemVu || {}, dd = nv.duDoan, duDoan = st.duDoan;
    var oDD = null;
    if (dd && dd.luaChon && dd.luaChon.length) {
      oDD = el('fieldset', { 'class': 'el-ptn-dd' }, [el('legend', null, [el('strong', { text: '① Dự đoán: ' }), el('span', { html: dinhDangDong(dd.cauHoi || '') })])]);
      dd.luaChon.forEach(function (c, i) {
        var r = el('input', { type: 'radio', name: 'dd_' + maMh, value: i }); if (duDoan === i) r.checked = true;
        r.addEventListener('change', function () { duDoan = st.duDoan = i; nutChay.disabled = false; });
        oDD.appendChild(el('label', { 'class': 'el-ptn-lc' }, [r, ' ', el('span', { html: dinhDangDong(c.noiDung) })]));
      });
    }
    var nutChay = el('button', { type: 'button', 'class': 'el-nut' }, ['▶ Chạy thí nghiệm']);
    var nutDat = el('button', { type: 'button', 'class': 'el-nut el-nut-phu' }, ['↺ Đặt lại']);
    if (oDD && duDoan === undefined) nutChay.disabled = true;
    var bangSL = el('table', { 'class': 'el-ptn-bang' }), doThi = el('canvas', { 'class': 'el-ptn-dt', width: 420, height: 220, role: 'img', 'aria-label': 'Đồ thị số liệu và lí thuyết' });
    var ketLuan = el('div', { 'class': 'el-ptn-kl', role: 'status', 'aria-live': 'polite' });
    var lan = st.lan2 || (st.lan2 = []);
    function veBang() {
      bangSL.innerHTML = '';
      var dau = ['Lần'].concat(ts.map(function (p) { return p.kyHieu + (p.donVi ? ' (' + p.donVi + ')' : ''); })).concat(doDac.map(function (d) { return d.d.ten + (d.d.donVi ? ' (' + d.d.donVi + ')' : ''); }));
      bangSL.appendChild(el('thead', null, [el('tr', null, dau.map(function (c) { return el('th', { text: c }); }))]));
      bangSL.appendChild(el('tbody', null, lan.map(function (r, i) { return el('tr', null, [el('td', { text: String(i + 1) })].concat(r.ts.concat(r.dd).map(function (v) { return el('td', { text: isFinite(v) ? (Math.round(v * 1000) / 1000).toString() : '—' }); }))); })));
      veDoThi();
    }
    function veDoThi() {
      var c = doThi.getContext && doThi.getContext('2d'), cfg = tt.doThi || {};
      if (!c || !lan.length) return;
      var ip = Math.max(0, ts.map(function (p) { return p.kyHieu; }).indexOf(cfg.thamSo)), id = Math.min(doDac.length - 1, +cfg.doDac || 0);
      if (id < 0) return;
      var p = ts[ip], w = doThi.width, hh = doThi.height, P = 34;
      var ly = []; for (var k = 0; k <= 40; k++) { var o = {}; o[p.kyHieu] = +p.min + (p.max - p.min) * k / 40; ly.push([o[p.kyHieu], tinh(doDac[id].c, bien(o))]); }
      var ys = ly.map(function (q) { return q[1]; }).concat(lan.map(function (r) { return r.dd[id]; })).filter(isFinite);
      var y0 = Math.min.apply(null, ys.concat([0])), y1 = Math.max.apply(null, ys) || 1;
      function XX(v) { return P + (v - p.min) / (p.max - p.min) * (w - P - 10); } function YY(v) { return hh - P + 8 - (v - y0) / ((y1 - y0) || 1) * (hh - P - 10); }
      c.clearRect(0, 0, w, hh); c.fillStyle = '#fff'; c.fillRect(0, 0, w, hh);
      c.strokeStyle = '#9ca3af'; c.beginPath(); c.moveTo(P, 4); c.lineTo(P, hh - P + 8); c.lineTo(w - 4, hh - P + 8); c.stroke();
      c.fillStyle = '#374151'; c.font = '12px sans-serif'; c.fillText(p.ten + ' (' + p.kyHieu + ')', w / 2 - 40, hh - 6); c.fillText(doDac[id].d.ten, 4, 14);
      c.strokeStyle = '#2563eb'; c.setLineDash([5, 4]); c.beginPath(); ly.forEach(function (q, k) { if (k) c.lineTo(XX(q[0]), YY(q[1])); else c.moveTo(XX(q[0]), YY(q[1])); }); c.stroke(); c.setLineDash([]);
      c.fillStyle = '#dc2626'; lan.forEach(function (r) { c.beginPath(); c.arc(XX(r.ts[ip]), YY(r.dd[id]), 4.5, 0, 7); c.fill(); });
      c.fillStyle = '#374151'; c.fillText('• số liệu   - - lí thuyết (các tham số khác giữ nguyên)', P + 6, 16);
    }
    var dangChay = false, hen = null;
    function chay() {
      if (dangChay) return;
      dangChay = true; nutChay.disabled = true;
      gtChay = JSON.parse(JSON.stringify(gt));
      var b = bien(), tk = Math.max.apply(null, vat.map(function (v) { var x = tinh(v.tk, b); return x > 0 ? x : 1; }));
      var toc = +(tt.tocDo || 1), t0 = Date.now();
      var buoc = function () {
        var t = Math.min(tk, (Date.now() - t0) / 1000 * toc);
        veKhung(t, true);
        if (t < tk) { hen = (goc.requestAnimationFrame || function (f) { return setTimeout(f, 30); })(buoc); return; }
        dangChay = false; nutChay.disabled = false;
        var bb = bien(), chup = gtChay;
        gtChay = null;
        lan.push({ ts: ts.map(function (p) { return chup[p.kyHieu]; }), dd: doDac.map(function (d) { return tinh(d.c, bb); }) });
        if (lan.length > 12) lan.shift();
        veBang(); xet();
      };
      buoc();
    }
    function xet() {
      if (!dd || lan.length < 2 || duDoan === undefined) { if (!dd && lan.length && !st.xong) { st.xong = true; st.tiLe = 1; khiXong(); } return; }
      var c = dd.luaChon[duDoan] || {};
      ketLuan.innerHTML = '';
      ketLuan.className = 'el-ptn-kl ' + (c.dung ? 'el-dung' : 'el-sai');
      ketLuan.appendChild(el('p', null, [el('strong', { text: '③ Đối chiếu: ' }), c.dung ? 'Dự đoán của em khớp kết quả thí nghiệm. ' : 'Kết quả thí nghiệm khác dự đoán – hãy xem lại bảng số liệu và đồ thị. ']));
      if (dd.giaiThich) ketLuan.appendChild(el('p', { html: '💡 ' + dinhDangDong(dd.giaiThich) }));
      if (nv.ketLuan) ketLuan.appendChild(el('p', { html: '④ <strong>Kết luận:</strong> ' + dinhDangDong(nv.ketLuan) }));
      if (!st.xong) { st.xong = true; st.tiLe = 1; khiXong(); }
    }
    nutChay.addEventListener('click', chay);
    nutDat.addEventListener('click', function () { if (hen) { (goc.cancelAnimationFrame || clearTimeout)(hen); } dangChay = false; gtChay = null; nutChay.disabled = !!(oDD && duDoan === undefined); veKhung(0, false); });
    if (oDD) hop.appendChild(oDD);
    hop.appendChild(el('p', { 'class': 'el-ptn-buoc' }, [el('strong', { text: (oDD ? '② ' : '') + 'Thí nghiệm: ' }), 'chỉnh tham số, bấm Chạy; mỗi lần chạy được ghi vào bảng. Làm ít nhất 2 lần với giá trị khác nhau.']));
    hop.appendChild(dk); hop.appendChild(el('div', { 'class': 'el-hang-nut' }, [nutChay, nutDat])); hop.appendChild(cv);
    hop.appendChild(el('div', { 'class': 'el-ptn-sl' }, [el('div', { 'class': 'el-ptn-bang-o' }, [bangSL]), doThi]));
    hop.appendChild(ketLuan);
    if (tt.gioiHanMoHinh) hop.appendChild(el('p', { 'class': 'el-mp-gh' }, [el('strong', { text: 'Giới hạn mô hình: ' }), tt.gioiHanMoHinh]));
    setTimeout(function () { veKhung(0, false); if (lan.length) { veBang(); xet(); } }, 0);
    return hop;
  }

  function dungMoPhong(tt, maMh, st, khiXong) {
    var hop = el('div', { 'class': 'el-mp' });
    var gt = {};
    var cay = [];
    var loiMp = null;
    (tt.bien || []).forEach(function (b) { gt[b.kyHieu] = +b.macDinh; });
    try { cay = (tt.dauRa || []).map(function (d) { return BieuThuc.phanTich(d.bieuThuc); }); } catch (e) { loiMp = e.message; }
    if (loiMp) { hop.appendChild(el('p', { 'class': 'el-loi', text: 'Mô phỏng lỗi: ' + loiMp })); return hop; }
    var dk = el('div', { 'class': 'el-mp-dk' });
    var kq = el('div', { 'class': 'el-mp-kq', role: 'status', 'aria-live': 'polite' });
    var cv = el('canvas', { 'class': 'el-mp-cv', width: 640, height: 280, role: 'img', 'aria-label': 'Đồ thị mô phỏng' });
    (tt.bien || []).forEach(function (b) {
      var id = 'mp_' + maMh + '_' + b.kyHieu;
      var hien = el('output', { 'for': id, 'class': 'el-mp-gt' }, [String(gt[b.kyHieu]) + ' ' + (b.donVi || '')]);
      var r = el('input', { type: 'range', id: id, min: b.min, max: b.max, step: b.buoc || 1, value: b.macDinh });
      r.addEventListener('input', function () { gt[b.kyHieu] = +r.value; hien.textContent = r.value + ' ' + (b.donVi || ''); ve(); if (!st.xong) { st.xong = true; st.tiLe = 1; khiXong(); } });
      dk.appendChild(el('div', { 'class': 'el-mp-hang' }, [el('label', { 'for': id }, [b.ten + ' (' + b.kyHieu + ')']), r, hien]));
    });
    function soDep(x, le) { if (!isFinite(x)) return isNaN(x) ? 'không xác định' : '∞'; return (+x.toFixed(le === undefined ? 2 : le)).toLocaleString('vi-VN'); }
    function ve() {
      kq.innerHTML = (tt.dauRa || []).map(function (d, i) {
        var v; try { v = BieuThuc.tinh(cay[i], gt); } catch (e) { v = NaN; }
        return '<div><span>' + thoat(d.ten) + ' (' + thoat(d.kyHieu) + ')</span> <strong>' + soDep(v, d.soLe) + '</strong> ' + thoat(d.donVi || '') + '</div>';
      }).join('');
      if (!tt.doThi || !cv.getContext) return;
      var bx = (tt.bien || []).filter(function (b) { return b.kyHieu === tt.doThi.x; })[0];
      var iy = (tt.dauRa || []).map(function (d) { return d.kyHieu; }).indexOf(tt.doThi.y);
      if (!bx || iy < 0) return;
      var ctx = cv.getContext('2d'), W = cv.width, H = cv.height, P = 40, N = 120, xs = [], ys = [], i;
      for (i = 0; i <= N; i++) {
        var x = +bx.min + (bx.max - bx.min) * i / N, b2 = Object.assign({}, gt); b2[bx.kyHieu] = x;
        var y; try { y = BieuThuc.tinh(cay[iy], b2); } catch (e) { y = NaN; }
        xs.push(x); ys.push(isFinite(y) ? y : NaN);
      }
      var hop2 = ys.filter(isFinite), ymin = Math.min.apply(null, hop2.concat([0])), ymax = Math.max.apply(null, hop2.concat([1e-9]));
      if (ymax === ymin) ymax = ymin + 1;
      var X = function (x) { return P + (x - bx.min) / (bx.max - bx.min) * (W - 2 * P); };
      var Y = function (y) { return H - P - (y - ymin) / (ymax - ymin) * (H - 2 * P); };
      var mauChu = getComputedStyle(cv).color || '#222';
      ctx.clearRect(0, 0, W, H); ctx.strokeStyle = mauChu; ctx.fillStyle = mauChu; ctx.lineWidth = 1; ctx.font = '12px sans-serif';
      ctx.beginPath(); ctx.moveTo(P, P / 2); ctx.lineTo(P, H - P); ctx.lineTo(W - P / 2, H - P); ctx.stroke();
      ctx.fillText(tt.doThi.y + ' (' + ((tt.dauRa[iy] || {}).donVi || '') + ')', 4, 14);
      ctx.fillText(bx.kyHieu + ' (' + (bx.donVi || '') + ')', W - 90, H - 8);
      ctx.fillText(soDep(ymax, 1), 2, Y(ymax) + 4); ctx.fillText(soDep(ymin, 1), 2, Y(ymin));
      ctx.fillText(String(bx.min), P - 4, H - P + 14); ctx.fillText(String(bx.max), W - P - 10, H - P + 14);
      ctx.strokeStyle = '#2563eb'; ctx.lineWidth = 2; ctx.beginPath();
      var dangVe = false;
      for (i = 0; i <= N; i++) { if (!isFinite(ys[i])) { dangVe = false; continue; } if (!dangVe) { ctx.moveTo(X(xs[i]), Y(ys[i])); dangVe = true; } else ctx.lineTo(X(xs[i]), Y(ys[i])); }
      ctx.stroke();
      var yHien; try { yHien = BieuThuc.tinh(cay[iy], gt); } catch (e) { yHien = NaN; }
      if (isFinite(yHien)) { ctx.fillStyle = '#dc2626'; ctx.beginPath(); ctx.arc(X(gt[bx.kyHieu]), Y(yHien), 5, 0, 7); ctx.fill(); }
    }
    hop.appendChild(dk); hop.appendChild(kq);
    if (tt.doThi) hop.appendChild(cv);
    if (tt.gioiHanMoHinh) hop.appendChild(el('p', { 'class': 'el-mp-gh' }, [el('strong', { text: 'Giới hạn mô hình: ' }), tt.gioiHanMoHinh]));
    setTimeout(ve, 0);
    return hop;
  }

  // ------------------------------------------------------------ video tương tác [18/12/2026]
  /** Dừng ở giây t, hỏi trắc nghiệm. Đúng -> xem tiếp; sai -> phản hồi + xem lại đoạn trước điểm dừng rồi hỏi lại. */
  function videoTuongTac(v, ds) {
    var diem = ds.slice().sort(function (a, b) { return a.t - b.t; }), xong = {}, dangHoi = -1;
    var hop = el('div', { 'class': 'el-vd-hoi', role: 'region', 'aria-live': 'polite', hidden: true });
    var moc = el('div', { 'class': 'el-vd-moc', 'aria-hidden': 'true' });
    function veMoc() {
      moc.innerHTML = '';
      if (!v.duration || !isFinite(v.duration)) return;
      diem.forEach(function (d, i) { moc.appendChild(el('span', { 'class': 'el-vd-cham' + (xong[i] ? ' el-xong' : ''), style: 'left:' + (100 * d.t / v.duration) + '%', title: 'Câu hỏi ở giây ' + d.t })); });
    }
    function hoi(i) {
      var d = diem[i]; dangHoi = i; v.pause();
      hop.innerHTML = ''; hop.hidden = false;
      hop.appendChild(el('p', { 'class': 'el-vd-cau' }, [el('strong', { text: '⏸ Câu hỏi (giây ' + d.t + '): ' }), el('span', { html: dinhDangDong(d.cauHoi) })]));
      var ph = el('div', { 'class': 'el-vd-ph' });
      d.phuongAn.forEach(function (p, k) {
        ph.appendChild(el('button', { type: 'button', 'class': 'el-nut el-nut-phu', onclick: function () {
          $$all(ph, 'button').forEach(function (b) { b.disabled = true; });
          var tb = el('div', { 'class': 'el-vd-tb ' + (p.dung ? 'el-dung' : 'el-sai') }, [el('strong', { text: p.dung ? '✔ Chính xác! ' : '✘ Chưa đúng. ' }),
            el('span', { html: dinhDangDong(p.phanHoi || '') }), d.giaiThich && p.dung ? el('p', { html: dinhDangDong(d.giaiThich) }) : null]);
          hop.appendChild(tb);
          if (HT_HIEN.ht) HT_HIEN.ht.gui({ e: 'video_dung', m: HT_HIEN.man, c: 'dung' + (i + 1), d: !!p.dung, v: String(p.noiDung || '').slice(0, 100) });
          if (p.dung) {
            xong[i] = true; veMoc();
            hop.appendChild(el('button', { type: 'button', 'class': 'el-nut', onclick: function () { hop.hidden = true; dangHoi = -1; v.play(); }, text: '▶ Xem tiếp' }));
          } else {
            var lui = i > 0 ? diem[i - 1].t : 0;
            hop.appendChild(el('button', { type: 'button', 'class': 'el-nut', onclick: function () { hop.hidden = true; dangHoi = -1; v.currentTime = lui; v.play(); },
              text: '↺ Xem lại đoạn này rồi trả lời lại' }));
          }
        } }, [String.fromCharCode(65 + k) + '. ', el('span', { html: dinhDangDong(p.noiDung) })]));
      });
      hop.appendChild(ph);
    }
    v.addEventListener('loadedmetadata', veMoc);
    function kiem() {
      if (dangHoi >= 0) { if (!v.paused) v.pause(); return; }
      for (var i = 0; i < diem.length; i++) {
        if (xong[i] || v.currentTime < diem[i].t) continue;
        if (v.currentTime > diem[i].t + 1.5) v.currentTime = diem[i].t;   // tua qua câu chưa trả lời -> quay về điểm dừng
        hoi(i); return;
      }
    }
    v.addEventListener('timeupdate', kiem);
    v.addEventListener('seeked', kiem);
    v.addEventListener('play', kiem);
    return el('div', { 'class': 'el-vd' }, [moc, hop]);
  }
  function $$all(goc, sel) { return Array.prototype.slice.call(goc.querySelectorAll(sel)); }

  // ------------------------------------------------------------ học liệu
  function dungHocLieu(h, coSo) {
    var url = h.url || '';
    if (url.indexOf('drive:') === 0) url = (coSo.taiNguyen && coSo.taiNguyen[url]) || '';
    var khung = el('figure', { 'class': 'el-hl' });
    if (!url) {
      khung.appendChild(el('div', { 'class': 'el-hl-thieu', role: 'note' }, ['Học liệu cần bổ sung: ' + (h.moTa || h.loai)]));
    } else if (h.loai === 'anh' || h.loai === 'so_do') {
      khung.appendChild(el('img', { src: url, alt: h.alt || h.moTa || '', loading: 'lazy' }));
    } else if (h.loai === 'video') {
      var yt = /(?:youtube\.com\/watch\?v=|youtu\.be\/)([\w-]{6,})/.exec(url);
      if (yt) khung.appendChild(el('iframe', { src: 'https://www.youtube-nocookie.com/embed/' + yt[1], title: h.moTa || 'Video', allowfullscreen: true, loading: 'lazy' }));
      else {
        var v = el('video', { src: url, controls: true, preload: 'metadata', playsinline: true });
        if (h.phuDe && /\.vtt$/i.test(h.phuDe)) v.appendChild(el('track', { kind: 'subtitles', src: h.phuDe, srclang: 'vi', label: 'Tiếng Việt', 'default': true }));
        khung.appendChild(v);
        if (h.diemDung && h.diemDung.length) khung.appendChild(videoTuongTac(v, h.diemDung));
      }
    } else if (h.loai === 'am_thanh') {
      khung.appendChild(el('audio', { src: url, controls: true, preload: 'metadata' }));
    } else {
      khung.appendChild(el('a', { href: url, download: '', 'class': 'el-nut el-nut-phu' }, ['⬇ ' + (h.moTa || 'Tải tệp')]));
    }
    var chuThich = [h.moTa && h.loai !== 'tep' ? h.moTa : '', h.nguon ? 'Nguồn: ' + h.nguon : ''].filter(Boolean).join(' — ');
    if (chuThich) khung.appendChild(el('figcaption', { text: chuThich }));
    if (h.phuDe && !/\.vtt$/i.test(h.phuDe) && (h.loai === 'video' || h.loai === 'am_thanh')) {
      khung.appendChild(el('details', { 'class': 'el-bc' }, [el('summary', { text: 'Bản chữ' }), el('div', { html: vanBan(h.phuDe) })]));
    }
    return khung;
  }

  // ------------------------------------------------------------ trình phát
  function khoiDong(goc0, bai, opts) {
    opts = opts || {};
    var hop0 = typeof goc0 === 'string' ? document.querySelector(goc0) : goc0;
    if (bai.hocTap && !opts.xemTruoc && !opts.daHoiTen) {
      var nh0 = (taoTheoDoi(opts.cheDo || 'none', bai.maPhatHanh || 'bai').nguoiHoc || function () { return { id: idCucBo(), ten: '' }; })();
      var ketQua = null;
      hoiTenNeuCan(bai.hocTap, nh0, hop0, function () { ketQua = khoiDong(hop0, bai, Object.assign({}, opts, { daHoiTen: true, nguoiHoc: nh0 })); });
      return { di: function (i) { return ketQua && ketQua.di(i); } };
    }
    var hop = hop0;
    var mh = (bai.manHinh || []);
    var theoDoi = taoTheoDoi(opts.cheDo || 'none', bai.maPhatHanh || bai.maDuAn || 'bai');
    var nguoiHoc = opts.nguoiHoc || (theoDoi.nguoiHoc ? theoDoi.nguoiHoc() : { id: idCucBo(), ten: '' });
    var ht = taoCongHocTap(bai.hocTap, nguoiHoc, String(bai.maPhatHanh || ''), opts.xemTruoc);
    HT_HIEN.ht = ht;
    var daGuiTL = {}, daHoanThanh = false;
    var maDe = '';
    if (bai.kiemTra && bai.kiemTra.bat !== false && !opts.xemTruoc) {
      var xt = xaoTronKiemTra(mh, bai.kiemTra, nguoiHoc.id, String(bai.maPhatHanh || bai.maDuAn || 'bai'));
      mh = xt.mh; maDe = xt.maDe;
    }
    var luu = theoDoi.doc() || {};
    var tt = { viTri: Math.min(Math.max(0, luu.viTri || 0), Math.max(0, mh.length - 1)), tl: luu.tl || {}, da: luu.da || [] };
    if (opts.chiManHinh !== undefined) tt.viTri = opts.chiManHinh;
    var coDiem = mh.some(function (m) { return m.tuongTac && m.tuongTac.tinhDiem; });
    hop.innerHTML = '';
    hop.classList.add('el-goc');
    var dau = el('header', { 'class': 'el-dau' });
    var tien = el('div', { 'class': 'el-tien', role: 'progressbar', 'aria-valuemin': 0, 'aria-valuemax': mh.length });
    var thanh = el('div', { 'class': 'el-tien-thanh' });
    tien.appendChild(thanh);
    var nutMl = el('button', { type: 'button', 'class': 'el-nut el-nut-phu', 'aria-expanded': 'false', 'aria-controls': 'el-ml' }, ['☰ Mục lục']);
    dau.appendChild(el('div', { 'class': 'el-dau-hang' }, [nutMl, el('h1', { 'class': 'el-tieude-bai', text: bai.tieuDe || '' }), el('span', { 'class': 'el-dem' })]));
    dau.appendChild(tien);
    var ml = el('nav', { id: 'el-ml', 'class': 'el-ml', hidden: true, 'aria-label': 'Mục lục' });
    var than = el('main', { 'class': 'el-than', tabindex: '-1' });
    var nutLui = el('button', { type: 'button', 'class': 'el-nut el-nut-phu' }, ['← Quay lại']);
    var nutTiep = el('button', { type: 'button', 'class': 'el-nut' }, ['Tiếp tục →']);
    var chan = el('footer', { 'class': 'el-chan' }, [nutLui, nutTiep]);
    hop.appendChild(dau); hop.appendChild(ml); hop.appendChild(than); hop.appendChild(chan);

    function tinhDiem() {
      var tong = 0, dat = 0;
      mh.forEach(function (m) {
        if (!m.tuongTac || !m.tuongTac.tinhDiem) return;
        var d = +m.tuongTac.diem || 1; tong += d;
        var s = tt.tl[m.id]; if (s && s.xong) dat += d * (s.tiLe || 0);
      });
      return tong ? 100 * dat / tong : 0;
    }
    function trangThaiHoc() {
      var daXem = tt.da.length >= mh.length;
      if (!daXem) return 'incomplete';
      if (!coDiem) return 'completed';
      return tinhDiem() >= ((bai.cauHinh && bai.cauHinh.diemDat) || 70) ? 'passed' : 'failed';
    }
    function ghi() {
      if (opts.xemTruoc) return;
      theoDoi.ghi({ viTri: tt.viTri, luu: { tl: tt.tl, da: tt.da }, diem: tinhDiem(), coDiem: coDiem, trangThai: trangThaiHoc() });
    }
    function veMl() {
      ml.innerHTML = '';
      var ol = el('ol');
      mh.forEach(function (m, i) {
        var s = tt.tl[m.id];
        ol.appendChild(el('li', null, [el('button', { type: 'button', 'class': 'el-ml-muc' + (i === tt.viTri ? ' el-dang' : ''), 'aria-current': i === tt.viTri ? 'step' : null,
          onclick: function () { di(i); ml.hidden = true; nutMl.setAttribute('aria-expanded', 'false'); } },
          [(tt.da.indexOf(m.id) >= 0 ? '✓ ' : '○ ') + m.ten + (s && s.xong && m.tuongTac && m.tuongTac.tinhDiem ? (s.tiLe >= 1 ? ' ★' : '') : '')])]));
      });
      ml.appendChild(ol);
      if (coDiem) ml.appendChild(el('p', { 'class': 'el-diem', text: 'Điểm hiện tại: ' + Math.round(tinhDiem()) + '/100' }));
    }
    // [18/12/2026] lời giảng: tự phát khi mở màn (sau lần bấm đầu tiên của học sinh), có nút tắt tự đọc và bản chữ
    var amHien = null, tuDoc = true;
    function thanhGiong(m) {
      var g = m.giongDoc, url = g && g.url ? g.url : '';
      if (url.indexOf('drive:') === 0) url = (opts.taiNguyen && opts.taiNguyen[url]) || '';
      if (!url) return null;
      var am = el('audio', { src: url, controls: true, preload: 'auto', 'aria-label': 'Lời giảng của màn này' });
      amHien = am;
      var chon = el('input', { type: 'checkbox' }); chon.checked = tuDoc;
      chon.addEventListener('change', function () { tuDoc = chon.checked; if (!tuDoc) am.pause(); });
      if (tuDoc && !opts.xemTruoc) setTimeout(function () { var p = am.play(); if (p && p.catch) p.catch(function () {}); }, 250);
      return el('div', { 'class': 'el-giong', role: 'region', 'aria-label': 'Lời giảng' }, [
        el('span', { 'class': 'el-giong-nhan', text: '🔊 Lời giảng' }), am,
        el('label', { 'class': 'el-giong-tu' }, [chon, ' Tự đọc khi sang màn']),
        m.loiGiang ? el('details', { 'class': 'el-ld' }, [el('summary', { text: 'Bản chữ lời giảng' }), el('div', { html: vanBan(m.loiGiang) })]) : null]);
    }
    function veMan() {
      var m = mh[tt.viTri];
      if (amHien) { try { amHien.pause(); } catch (e) { /* trình duyệt cũ */ } amHien = null; }
      than.innerHTML = '';
      if (!m) { than.appendChild(el('p', { text: 'Bài giảng chưa có màn hình.' })); return; }
      if (tt.da.indexOf(m.id) < 0) tt.da.push(m.id);
      var bv = el('article', { 'class': 'el-man el-loai-' + m.loai, 'aria-labelledby': 'el-tde-' + m.id });
      bv.appendChild(el('h2', { id: 'el-tde-' + m.id, 'class': 'el-tde', html: dinhDangDong(m.tieuDe || m.ten) }));
      var tg = thanhGiong(m); if (tg) bv.appendChild(tg);
      if (m.nhom === 'kiem_tra') bv.appendChild(el('p', { 'class': 'el-kt-nhan' }, ['📝 Bài kiểm tra' + (maDe ? ' · Mã đề ' + maDe : '') +
        (bai.kiemTra && bai.kiemTra.thoiGianPhut ? ' · Thời gian gợi ý ' + bai.kiemTra.thoiGianPhut + ' phút' : '')]));
      if (m.noiDung) bv.appendChild(el('div', { 'class': 'el-nd', html: vanBan(m.noiDung) }));
      (m.hocLieu || []).forEach(function (h) { bv.appendChild(dungHocLieu(h, opts)); });
      Array.prototype.forEach.call(bv.querySelectorAll('video'), function (vd) { vd.addEventListener('play', function () { if (amHien) amHien.pause(); }); });
      HT_HIEN.man = m.id; ht.gui({ e: 'mo_man', m: m.id });
      if (m.tuongTac) bv.appendChild(dungTuongTac(m.tuongTac, m.id, tt.tl, function () {
        var s0 = tt.tl[m.id];
        if (s0 && daGuiTL[m.id] !== (s0.lan || 0) + '|' + s0.xong) {
          daGuiTL[m.id] = (s0.lan || 0) + '|' + s0.xong;
          ht.gui({ e: m.tuongTac.loai === 'phong_thi_nghiem' ? 'thi_nghiem' : 'tra_loi', m: m.id, c: m.maCau || '', d: (s0.tiLe || 0) >= 1,
            tl: s0.tiLe || 0, v: JSON.stringify({ n: s0.lan || 1, tl: s0.tl === undefined ? null : s0.tl, dd: s0.duDoan }).slice(0, 280) });
        }
        ghi(); veMl();
      }, { diToi: diToiMa }));
      if (m.loiDan) bv.appendChild(el('details', { 'class': 'el-ld' }, [el('summary', { text: 'Lời dẫn' }), el('div', { html: vanBan(m.loiDan) })]));
      if (tt.viTri === mh.length - 1 && !opts.xemTruoc) {
        var st = trangThaiHoc(), tb = { passed: 'Bạn đã hoàn thành và ĐẠT bài học.', failed: 'Bạn đã xem hết bài nhưng điểm chưa đạt – hãy ôn lại các màn chưa có ★.', completed: 'Bạn đã hoàn thành bài học.', incomplete: 'Còn màn chưa xem – mở Mục lục để xem tiếp.' }[st];
        bv.appendChild(el('div', { 'class': 'el-ket', role: 'status' }, [el('strong', { text: tb }), coDiem ? el('p', { text: 'Điểm: ' + Math.round(tinhDiem()) + '/100' }) : null]));
      }
      than.appendChild(bv);
      hop.querySelector('.el-dem').textContent = (tt.viTri + 1) + '/' + mh.length;
      var trTh = trangThaiHoc();
      if (!daHoanThanh && trTh !== 'incomplete') { daHoanThanh = true; ht.gui({ e: 'hoan_thanh', tl: coDiem ? Math.round(tinhDiem()) / 100 : 1, v: trTh }); ht.xa(); }
      thanh.style.width = (100 * tt.da.length / Math.max(1, mh.length)) + '%';
      tien.setAttribute('aria-valuenow', tt.da.length);
      nutLui.disabled = tt.viTri === 0;
      nutTiep.disabled = tt.viTri >= mh.length - 1;
      veMl(); ghi();
    }
    function di(i) { if (i < 0 || i >= mh.length) return; tt.viTri = i; veMan(); than.focus(); goc.scrollTo && goc.scrollTo(0, 0); }
    function diToiMa(ma) { for (var i = 0; i < mh.length; i++) if (mh[i].id === ma) return di(i); }
    nutLui.addEventListener('click', function () { di(tt.viTri - 1); });
    nutTiep.addEventListener('click', function () { di(tt.viTri + 1); });
    nutMl.addEventListener('click', function () { ml.hidden = !ml.hidden; nutMl.setAttribute('aria-expanded', String(!ml.hidden)); });
    hop.addEventListener('keydown', function (e) {
      var t = e.target.tagName; if (t === 'INPUT' || t === 'SELECT' || t === 'TEXTAREA') return;
      if (e.altKey && e.key === 'ArrowRight') { di(tt.viTri + 1); e.preventDefault(); }
      if (e.altKey && e.key === 'ArrowLeft') { di(tt.viTri - 1); e.preventDefault(); }
    });
    if (!opts.xemTruoc) {
      goc.addEventListener('beforeunload', function () { ghi(); theoDoi.dong(); ht.xa(true); });
      goc.addEventListener('pagehide', function () { ghi(); theoDoi.dong(); ht.xa(true); });
      if (ht.hoi) hop.appendChild(oTutor(ht, function () { return (mh[tt.viTri] || {}).id || ''; }));
    }
    veMan();
    return { di: di, diem: tinhDiem, trangThai: trangThaiHoc, coLms: theoDoi.coLms };
  }

  goc.ELPlayer = { khoiDong: khoiDong, cham: cham, BieuThuc: BieuThuc, vanBan: vanBan, xaoTronKiemTra: xaoTronKiemTra, phienBan: '2.0.0' };
})(typeof window !== 'undefined' ? window : this);
