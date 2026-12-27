/* =====================================================================================
   ui-assets/ui/nguyen-tu-worker.js - LUỒNG VẼ RIÊNG CHO NGUYÊN TỬ TRUNG TÂM VÀ LOGO            [27/12/2026]
   Chạy bằng Web Worker + OffscreenCanvas do bieu-tuong-3d.js mở. Trang chính có bận (đọc GitHub, vẽ lại bảng, gõ công thức…)
   thì hai nguyên tử vẫn quay đều. Tệp này chỉ vẽ: không đọc dữ liệu, không gọi mạng ngoài thư viện three.js và mô hình agents.glb.
   Nhận: {viec:'mo', tam, logo, cdn, glb, kinh, pxTam, pxLogo, giay, giam, NOI} · {viec:'co', pxTam, pxLogo} · {viec:'hien', tam, logo}
   Trả:  {viec:'san'} khi đã vẽ khung đầu · {viec:'loi', ly} khi hỏng (trang tự chuyển sang cách vẽ cũ)
   ===================================================================================== */
'use strict';
self.window = self;
self.document = { createElement: () => new OffscreenCanvas(1, 1), createElementNS: () => new OffscreenCanvas(1, 1) };
let T, sc, cam, g, quay, dt = [], tamC, R0, O, rdT, rdL, pT = 0, pL = 0, hT = true, hL = true, raf = 0, truoc = 0, net = 1, dem = 0, cham = 0, t0 = 0, soKhung = 0;
const loi = e => { cancelAnimationFrame(raf); raf = -1; postMessage({ viec: 'loi', ly: String(e && e.message || e) }); };

function dung(gltf, K) {
    const M = '#35B9E9';
    g = new T.Group(); quay = new T.Group(); g.add(quay); sc.add(g);
    gltf.scene.children.slice().forEach(o => {
        if (!/^nguyen-tu_mh/.test(o.name)) return;
        const ten = (o.material.name || '').replace(/[._]\d+$/, ''); quay.add(o);
        K.phu(o, ten === 'proton' ? K.kinh('#ff6a8b', { giua: 0.55, mep: 0.95, vien: 1.2, bong: 1, lechMau: 0.06 }) : ten === 'notron' ? K.kinh('#4fb9ff', { giua: 0.55, mep: 0.95, vien: 1.2, bong: 1 }) : K.sang(M, { i: 1.15, trang: 0.55 }));
    });
    const hop = new T.Box3().setFromObject(g), co = hop.getSize(new T.Vector3()); tamC = hop.getCenter(new T.Vector3());
    const nen = K.quang(M, 0.42); nen.position.copy(tamC); nen.scale.setScalar(Math.max(co.x, co.y) * 1.7); g.add(nen);
    const vl = K.sang('#8fe6ff', { i: 1.3, trang: 0.9 });
    [0, 1.047, -1.047].forEach((b, i) => {         // ba electron trên ba quỹ đạo nghiêng (khớp bieu-tuong-3d.js)
        const k = new T.Group(), truc = new T.Group(); k.position.set(0, 0.95, 0); k.rotation.set(0.35, 0, b, 'ZYX'); k.add(truc);
        const e = new T.Mesh(new T.SphereGeometry(0.075, 20, 14), vl), h = K.quang('#6fd8ff', 0.8); e.position.set(0.78, 0, 0); h.scale.setScalar(0.5); e.add(h); truc.add(e); quay.add(k); dt.push(truc);
    });
    R0 = Math.max(co.y * 0.5, Math.hypot(co.x, co.z) * 0.5) / Math.sin(T.MathUtils.degToRad(14)) * 1.02;
}
function mayVe(c) { const r = new T.WebGLRenderer({ canvas: c, antialias: true, alpha: true }); r.setPixelRatio(1); r.setClearColor(0x000000, 0); c.addEventListener('webglcontextlost', () => loi('mất ngữ cảnh WebGL')); return r; }
function ve1(rd, px, d) {
    if (px < 8) return; if (rd.domElement.width !== px) rd.setSize(px, px, false);
    cam.position.set(tamC.x, tamC.y + d * 0.3, tamC.z + d * 0.95); cam.lookAt(tamC); rd.render(sc, cam);
}
function ve(tg) {
    const s = O.giam ? 0 : Math.max(0, tg - t0) / 1000;
    quay.rotation.y = (s / O.giay % 1) * Math.PI * 2;
    dt.forEach((d, k) => { d.rotation.y = s * (0.08 + 0.015 * k) * Math.PI * 2 + k * 2.1; });
    if (hT && rdT) ve1(rdT, Math.round(pT * net), R0 * O.NOI);
    if (hL && rdL) ve1(rdL, pL, R0);
    soKhung++;
}
function buoc(tg) {
    if (raf < 0) return; raf = 0;
    const gian = tg - truoc; truoc = tg;
    if (hT && tg - t0 > 4000 && gian > 0 && gian < 250 && net > 0.6) {      // máy yếu: quá nửa số khung hụt nhịp thì giảm độ nét một nấc
        dem++; if (gian > 22) cham++;
        if (dem >= 90) { if (cham >= 45) net = net > 0.8 ? 0.75 : 0.6; dem = cham = 0; }
    }
    try { ve(tg); } catch (e) { return loi(e); }
    chay();
}
function chay() { if (!raf && T && g && !O.giam && (hT || hL)) raf = requestAnimationFrame(buoc); }

onmessage = async ev => {
    const m = ev.data;
    try {
        if (m.viec === 'mo') {
            O = m; pT = m.pxTam; pL = m.pxLogo;
            importScripts(m.cdn + 'build/three.min.js', m.cdn + 'examples/js/loaders/GLTFLoader.js', m.cdn + 'examples/js/libs/meshopt_decoder.js', m.kinh);
            T = self.THREE; sc = new T.Scene(); cam = new T.PerspectiveCamera(28, 1, 0.1, 50);
            const nap = new T.GLTFLoader(); nap.setMeshoptDecoder(self.MeshoptDecoder);
            const gl = await new Promise((ok, no) => nap.load(m.glb, ok, undefined, () => no(new Error('không tải được mô hình'))));
            dung(gl, self.VLXKINH(T)); rdT = mayVe(m.tam); if (m.logo) rdL = mayVe(m.logo);
            t0 = performance.now(); ve(t0); postMessage({ viec: 'san' }); chay();
        } else if (m.viec === 'co') { pT = m.pxTam; pL = m.pxLogo; if (g) { ve(performance.now()); chay(); } }
        else if (m.viec === 'hien') { hT = m.tam; hL = m.logo; if (g) { if (O.giam) ve(0); chay(); } }
        else if (m.viec === 'dem') postMessage({ viec: 'dem', so: soKhung, net });      // kiểm thử độ mượt
    } catch (e) { loi(e); }
};
