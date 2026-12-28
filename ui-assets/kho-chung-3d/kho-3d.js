/* =============================================================================
 * ui-assets/kho-chung/kho-3d.js - BIỂU TƯỢNG 3D CHO TRANG KHO CHUNG [27/12/2026]
 * -----------------------------------------------------------------------------
 * CHỈ đổi hình biểu tượng. Không đọc/ghi dữ liệu, không gọi google.script.run,
 * không đọc mã truy cập, không gắn sự kiện bấm, không thêm/xoá phần tử của trang.
 * Cách làm: đánh dấu <svg> sẵn có rồi cho CSS vẽ ảnh 3D làm nền của chính nó.
 * Ảnh nào chưa tải xong hoặc lỗi thì biểu tượng cũ giữ nguyên.
 *
 * TẮT HẲN : xoá dòng <script ...kho-3d.js> trong trang, hoặc thêm data-bat="0".
 * Chỉ tắt quay: thêm data-quay="0" vào dòng <script> đó.
 * ========================================================================== */
(function () {
  'use strict';
  var the = document.currentScript;
  if (!the || !the.src || the.getAttribute('data-bat') === '0' || window.__KHO3D) return;
  window.__KHO3D = 1;
  var GOC = the.src.replace(/[^\/]*$/, '');
  var QUAY = the.getAttribute('data-quay') !== '0';

  // Nhận biểu tượng theo CHỮ trên giao diện -> tên ảnh
  var TAB = {
    'điều hành': 'dieuhanh', 'tổng quan': 'tongquan', 'kho câu hỏi': 'timkiem',
    'duyệt câu': 'duyetcau', 'duyệt mẫu': 'duyetmau', 'độ phủ': 'dophu',
    'kiểm trùng': 'trung', 'vận hành agent': 'vanhanh', 'hạn mức & nhật kí': 'hanmuc',
    'hạn mức & nhật ký': 'hanmuc',
    // [28/12/2026] nhãn của thanh điều hướng trái 4 nhóm (bản nâng cấp Kho chung 28/12)
    'ai command center': 'dieuhanh', 'không gian 3d': 'dieuhanh', 'các agent': 'vanhanh',
    'hạn mức': 'hanmuc', 'nhật ký': 'hanmuc', 'nhật kí': 'hanmuc'
  };
  var NUT = {
    'file đã tải': 'tai', 'chờ tách câu': 'tach', 'câu hợp lệ': 'db',
    'chờ ai duyệt': 'ai', 'chờ giáo viên': 'mat', 'sẵn dùng chung': 'xong'
  };
  var CO_QUAY = { logo: 1, tai: 1, tach: 1, db: 1, ai: 1, mat: 1, xong: 1 };

  var css = document.createElement('style');
  css.id = 'kho3d-css';
  css.textContent =
    'svg[data-k3d]{background-repeat:no-repeat!important;background-position:0 0;background-size:100% 100%;' +
    'scale:var(--k3d-ti,1.6);filter:drop-shadow(0 1px 1.5px rgba(0,0,0,.5))}' +
    'svg[data-k3d]>*{visibility:hidden!important}' +
    '[data-k3d-vong]{scale:1.25}' +
    'svg[data-k3d-quay]{background-size:3600% 100%;animation:k3dquay 6.5s steps(36,jump-none) infinite alternate}' +
    '@keyframes k3dquay{from{background-position:0 0}to{background-position:100% 0}}' +
    '@media (prefers-reduced-motion:reduce){svg[data-k3d-quay]{animation-play-state:paused;animation-delay:-3.3s}}' +
    '@media print{svg[data-k3d]{background:none!important;scale:none;filter:none}svg[data-k3d]>*{visibility:visible!important}}';
  document.head.appendChild(css);

  function chuan(s) {
    return String(s || '').normalize('NFC').toLowerCase().replace(/\s+/g, ' ').trim();
  }

  // Kho ảnh: chỉ dùng ảnh khi đã tải và giải mã xong
  var anh = {};
  function taiAnh(tep) {
    if (anh[tep]) return anh[tep];
    var o = anh[tep] = { ok: false };
    var im = new Image();
    im.onload = function () { o.ok = true; hen(); };
    im.src = o.url = GOC + tep + '.webp';
    o.im = im;                      // giữ tham chiếu để trình duyệt không bỏ ảnh
    return o;
  }

  function gan(svg, ten, ti) {
    var tinh = taiAnh(ten), dong = QUAY && CO_QUAY[ten] ? taiAnh(ten + '-quay') : null;
    var quay = !!(dong && dong.ok), dung = quay ? dong : tinh;
    if (!dung.ok) return false;
    var khoa = ten + (quay ? '+' : '');
    if (svg.getAttribute('data-k3d') !== khoa) {
      svg.setAttribute('data-k3d', khoa);
      svg.style.backgroundImage = 'url("' + dung.url + '")';
      if (quay) svg.setAttribute('data-k3d-quay', ''); else svg.removeAttribute('data-k3d-quay');
    }
    var t = String(ti);
    if (svg.style.getPropertyValue('--k3d-ti') !== t) svg.style.setProperty('--k3d-ti', t);
    return true;
  }

  function rong(svg) { return svg.clientWidth || parseFloat(getComputedStyle(svg).width) || 0; }

  // Vòng khoá đang đóng hay mở: đọc từ hình gốc (hai chân vòng cùng chạm thân = đóng)
  function ongKhoa(svg) {
    var p = svg.querySelectorAll('path');
    for (var i = 0; i < p.length; i++) {
      try {
        var L = p[i].getTotalLength(), a = p[i].getPointAtLength(0), b = p[i].getPointAtLength(L);
        if (/z\s*$/i.test(p[i].getAttribute('d') || '') || Math.abs(a.x - b.x) < 4) continue;
        return Math.abs(a.y - b.y) < 0.8 ? 'khoadong' : 'khoamo';
      } catch (e) { return null; }
    }
    return null;                    // không chắc thì giữ hình cũ, tránh báo sai trạng thái
  }

  function quetTab() {
    document.querySelectorAll('button,a,[role=tab],nav li,nav div').forEach(function (el) {
      var svg = el.querySelector('svg');
      if (!svg || el.querySelectorAll('svg').length > 1) return;
      var ten = TAB[chuan(el.textContent).replace(/\s*\d+\+?$/, '')];
      if (ten) gan(svg, ten, 1.62);
    });
  }

  function quetNut() {
    var w = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT), n;
    while ((n = w.nextNode())) {
      if (n.nodeValue.length > 40) continue;
      var ten = NUT[chuan(n.nodeValue)];
      if (!ten) continue;
      var el = n.parentElement, svg = null;
      for (var k = 0; el && k < 6 && !svg; k++, el = el.parentElement) {
        var s = el.querySelector('svg');
        // biểu tượng chính đứng TRƯỚC nhãn; dấu (i) đứng sau nhãn nên không bị nhận nhầm
        if (s) { if (n.compareDocumentPosition(s) & Node.DOCUMENT_POSITION_PRECEDING) svg = s; }
      }
      if (!svg || TAB_SVG(svg)) continue;
      var v = svg.parentElement, r = v.offsetWidth, rs = rong(svg);
      var tron = r >= 28 && r <= 90 && Math.abs(r - v.offsetHeight) < 4 && parseFloat(getComputedStyle(v).borderRadius) >= 12;
      if (!rs) continue;
      if (gan(svg, ten, tron ? (Math.round(r * 0.74 / rs * 100) / 100) : 1.9) && tron && !v.hasAttribute('data-k3d-vong')) v.setAttribute('data-k3d-vong', '');
    }
  }
  function TAB_SVG(svg) { return !!svg.closest('button,a,[role=tab],nav'); }

  function quetDau() {
    var all = Array.prototype.slice.call(document.querySelectorAll('svg'));
    // Logo: hình đứng ngay trước dòng tên trang
    var w = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT), n, ten = null;
    while ((n = w.nextNode())) if (chuan(n.nodeValue) === 'kho chung vật lí') { ten = n; break; }
    if (ten && all[0] && !TAB_SVG(all[0]) && (ten.compareDocumentPosition(all[0]) & Node.DOCUMENT_POSITION_PRECEDING)) gan(all[0], 'logo', 1.4);
    // Nút chỉ có hình: nhận theo tên gợi ý của nút; không có tên thì theo vị trí sau cụm A, A+, A++
    var sauA = false, thu = 0;
    document.querySelectorAll('button,a[role=button]').forEach(function (b) {
      var chu = chuan(b.textContent), svg = b.querySelector('svg');
      if (/^a(\+|⁺)*$/.test(chu)) { sauA = true; return; }
      if (!svg || chu) { if (chu) sauA = false; return; }
      var g = chuan((b.title || '') + ' ' + (b.getAttribute('aria-label') || ''));
      var loai = /làm mới|tải lại|cập nhật/.test(g) ? 'lammoi' : /kho[áa]|khóa/.test(g) ? 'khoa' : null;
      if (!loai && !g.trim() && sauA) loai = thu === 0 ? 'lammoi' : thu === 1 ? 'khoa' : null;
      if (sauA) thu++;
      if (loai === 'khoa') {
        loai = ongKhoa(svg);
        if (!loai && svg.hasAttribute('data-k3d')) { svg.removeAttribute('data-k3d'); svg.style.backgroundImage = ''; }
      }
      if (loai) gan(svg, loai, 1.5);
    });
  }

  function quet() {
    [quetTab, quetNut, quetDau].forEach(function (f) {
      try { f(); } catch (e) { /* lỗi phần trang trí: bỏ qua, trang vẫn chạy */ }
    });
  }
  var cho = 0;
  function hen() { if (!cho) cho = setTimeout(function () { cho = 0; quet(); }, 120); }

  function batDau() {
    quet();
    // Trang vẽ lại nội dung thì gắn lại; chỉ nghe thêm/bớt phần tử và đổi hình khoá
    new MutationObserver(hen).observe(document.body, { childList: true, subtree: true, attributes: true, attributeFilter: ['d', 'title', 'aria-label'] });
    window.addEventListener('resize', hen);
  }
  if (document.body) batDau(); else document.addEventListener('DOMContentLoaded', batDau);
})();
