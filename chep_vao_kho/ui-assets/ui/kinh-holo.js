/* =====================================================================================
   ui-assets/ui/kinh-holo.js - VẬT LIỆU KÍNH PHÁT SÁNG (HOLOGRAPHIC) DÙNG CHUNG              [27/12/2026, bản 4]
   Dùng bởi bieu-tuong-3d.js (biểu tượng agent) và quy-trinh-3d.js (dây chuyền). Cần three.js r128 đã nạp.
   Tự tính ánh sáng trong shader (hộp đèn studio + mép fresnel) nên KHÔNG cần đèn, bản đồ môi trường hay tone mapping:
   màu giữ đúng độ tươi trên nền tối và nhẹ hơn vật liệu PBR. Màu truyền vào là mã hex sRGB.
     kinh(mau, {giua, mep, vien, bong})  thân kính màu trong suốt: giữa trong, mép tự sáng theo góc nhìn, ngả sang màu lân cận
     kim(mau, {vien, mauVien})           kim loại sáng bóng            sang(mau, {i})   điểm nhấn phát sáng (đổi được .emissive, .emissiveIntensity)
     chum(mau, i)                        chùm chiếu mờ dần lên trên    quang(mau, i)    quầng sáng (dùng cho Sprite)
     phu(mesh, vl)                       gắn vật liệu; kính thì thêm mặt sau để nhìn xuyên thấy bên trong
     canh(mesh, mau, mo)                 đường sáng dọc các cạnh gấp   phap(geo)        pháp tuyến mượt nhưng giữ cạnh sắc
   ===================================================================================== */
window.VLXKINH = function (T) {
    'use strict';
    const DINH = 'varying vec3 vN; varying vec3 vV; varying vec3 vP; void main(){ vec4 mv = modelViewMatrix * vec4(position, 1.0); vN = normalMatrix * normal; vV = -mv.xyz; vP = position; gl_Position = projectionMatrix * mv; }';
    // hộp đèn studio: một tấm lớn phía trên trái, một dải đứng bên phải, một đốm đèn chính
    const DEN = 'float hopDen(vec3 R){ float a = smoothstep(.42,.60,R.y) * smoothstep(.98,.86,R.y) * smoothstep(.62,.42,abs(R.x+.22));' +
        ' float b = smoothstep(.50,.62,R.x) * smoothstep(.92,.80,R.x) * smoothstep(.62,.30,abs(R.y-.05)); return a + .55*b; }' +
        ' float dom(vec3 R){ return pow(max(dot(R, normalize(vec3(-.45,.62,.64))), 0.), 70.); }';
    const DAU = 'varying vec3 vN; varying vec3 vV; varying vec3 vP;' + DEN;
    const mauVec = h => { const c = new T.Color(h); return new T.Vector3(c.r, c.g, c.b); };       // giữ nguyên giá trị sRGB: shader ghi thẳng ra màn hình
    function lech(h, do_, sang) { const c = new T.Color(h); c.offsetHSL(do_, 0.08, sang || 0); return new T.Vector3(c.r, c.g, c.b); }
    // sáng cộng: cộng màu, không làm đục khung trong suốt phủ trên trang
    const CONG = { transparent: true, depthWrite: false, blending: T.CustomBlending, blendEquation: T.AddEquation, blendSrc: T.OneFactor, blendDst: T.OneFactor, blendSrcAlpha: T.ZeroFactor, blendDstAlpha: T.OneFactor };

    function kinh(mau, o) {
        o = Object.assign({ giua: 0.16, mep: 0.72, vien: 1.25, bong: 0.75, mu: 2.1, lechMau: 0.09 }, o);
        const m = new T.ShaderMaterial({
            transparent: true, depthWrite: false, premultipliedAlpha: true, side: T.FrontSide,
            uniforms: { uC: { value: mauVec(mau) }, uC2: { value: lech(mau, o.lechMau, 0.12) }, uG: { value: o.giua }, uM: { value: o.mep }, uV: { value: o.vien }, uB: { value: o.bong }, uP: { value: o.mu }, uS: { value: 1 } },
            vertexShader: DINH,
            fragmentShader: DAU + 'uniform vec3 uC; uniform vec3 uC2; uniform float uG; uniform float uM; uniform float uV; uniform float uB; uniform float uP; uniform float uS;' +
                'void main(){ vec3 V = normalize(vV); vec3 N = normalize(vN); if(!gl_FrontFacing) N = -N; float nv = clamp(dot(N,V),0.,1.); float f = pow(1.-nv, uP); vec3 R = reflect(-V,N);' +
                ' vec3 ngh = mix(uC, uC2, smoothstep(.15,.95,f)); float a = mix(uG, uM, f);' +
                ' vec3 than = uC * (.62 + .30*N.y); float den = hopDen(R)*uB*.55 + dom(R)*uB;' +
                ' vec3 rgb = than*a + ngh*f*uV*.62 + mix(vec3(1.), uC, .25)*den; gl_FragColor = vec4(rgb*uS, clamp(a + den*.35, 0., 1.)*uS); }'
        });
        m.userData.kinh = true; return m;
    }
    function kim(mau, o) {
        o = Object.assign({ vien: 0.55, mauVien: '#7fdcff' }, o);
        return new T.ShaderMaterial({
            uniforms: { uC: { value: mauVec(mau) }, uC2: { value: mauVec(o.mauVien) }, uV: { value: o.vien } }, vertexShader: DINH,
            fragmentShader: DAU + 'uniform vec3 uC; uniform vec3 uC2; uniform float uV; void main(){ vec3 V = normalize(vV); vec3 N = normalize(vN); float nv = clamp(dot(N,V),0.,1.); vec3 R = reflect(-V,N);' +
                ' float troi = smoothstep(-.15,.75,R.y); float dat = smoothstep(-.05,-.8,R.y);' +
                ' vec3 rgb = uC*(.20 + .72*troi + .30*dat) - uC*.22*smoothstep(.16,.0,abs(R.y+.04)); rgb += mix(vec3(1.), uC, .45)*(hopDen(R)*.75 + dom(R)*1.1) + uC2*pow(1.-nv,2.6)*uV;' +
                ' gl_FragColor = vec4(rgb, 1.); }'
        });
    }
    function sang(mau, o) {
        o = Object.assign({ i: 1, trang: 0.5 }, o);
        const c = new T.Color(mau).convertSRGBToLinear();                                                  // .color/.emissive tuyến tính như MeshStandardMaterial để dùng lẫn được
        const m = new T.ShaderMaterial({
            uniforms: { uE: { value: c }, uI: { value: o.i }, uT: { value: o.trang } }, vertexShader: DINH,
            fragmentShader: DAU + 'uniform vec3 uE; uniform float uI; uniform float uT; void main(){ float nv = clamp(dot(normalize(vN), normalize(vV)),0.,1.); vec3 c = pow(max(uE,0.), vec3(1./2.2));' +
                ' float k = clamp(uI,0.,1.6); vec3 rgb = c*(.38 + .62*min(k,1.)) ; rgb = mix(rgb, vec3(1.), uT*min(k,1.2)*pow(nv,2.2)*.8); rgb += c*(1.-nv)*.35*k; gl_FragColor = vec4(rgb, 1.); }'
        });
        m.emissive = c; m.color = new T.Color();
        Object.defineProperty(m, 'emissiveIntensity', { get: () => m.uniforms.uI.value, set: v => { m.uniforms.uI.value = v; } });
        return m;
    }
    function chum(mau, i) {
        const m = new T.ShaderMaterial(Object.assign({
            side: T.DoubleSide, uniforms: { uE: { value: mauVec(mau) }, uI: { value: i == null ? 0.3 : i } },
            vertexShader: 'varying vec2 vU; varying vec3 vN; varying vec3 vV; void main(){ vU = uv; vec4 mv = modelViewMatrix*vec4(position,1.); vN = normalMatrix*normal; vV = -mv.xyz; gl_Position = projectionMatrix*mv; }',
            fragmentShader: 'varying vec2 vU; varying vec3 vN; varying vec3 vV; uniform vec3 uE; uniform float uI; void main(){ float g = abs(dot(normalize(vN),normalize(vV))); float a = pow(1.-vU.y,1.7)*smoothstep(0.,.55,g)*uI; gl_FragColor = vec4(uE*a, 0.); }'
        }, CONG));
        return m;
    }
    let _q = null;
    function anhQuang() {
        if (_q) return _q;
        const c = document.createElement('canvas'); c.width = c.height = 128; const g = c.getContext('2d'), r = g.createRadialGradient(64, 64, 0, 64, 64, 64);
        [[0, 1], [0.25, 0.55], [0.5, 0.2], [0.75, 0.05], [1, 0]].forEach(x => r.addColorStop(x[0], 'rgba(255,255,255,' + x[1] + ')'));
        g.fillStyle = r; g.fillRect(0, 0, 128, 128); _q = new T.CanvasTexture(c); return _q;
    }
    function quang(mau, i, mp) {                    // mp = true: mặt phẳng nằm (quầng dưới bệ); không có: Sprite luôn quay về máy ảnh
        const o = new T.Mesh(new T.PlaneGeometry(1, 1), new T.ShaderMaterial(Object.assign({
            uniforms: { uE: { value: mauVec(mau) }, uI: { value: i }, uA: { value: anhQuang() } },
            vertexShader: mp ? 'varying vec2 vU; void main(){ vU = uv; gl_Position = projectionMatrix*modelViewMatrix*vec4(position,1.); }'
                : 'varying vec2 vU; void main(){ vU = uv; vec4 mv = modelViewMatrix*vec4(0.,0.,0.,1.); float s = length(vec3(modelMatrix[0].x,modelMatrix[0].y,modelMatrix[0].z)); mv.xy += position.xy*s; gl_Position = projectionMatrix*mv; }',
            fragmentShader: 'varying vec2 vU; uniform vec3 uE; uniform float uI; uniform sampler2D uA; void main(){ gl_FragColor = vec4(uE*texture2D(uA,vU).a*uI, 0.); }'
        }, CONG)));
        o.renderOrder = -2; o.userData.phu = true; return o;
    }
    function phu(mesh, vl) {
        mesh.material = vl;
        if (vl.userData.kinh) {                    // mặt sau vẽ trước, mặt trước vẽ sau: thấy cả thành bình phía trong
            const s = vl.clone(); s.side = T.BackSide; s.uniforms.uS.value = 0.5; s.userData = {};
            const b = new T.Mesh(mesh.geometry, s); b.renderOrder = 1; b.userData = Object.assign({}, mesh.userData, { phu: true }); mesh.add(b); mesh.renderOrder = 2;
        }
        return mesh;
    }
    function hinhThuc(g) {                          // GLB nén meshopt lưu số nguyên chuẩn hoá: đổi về số thực trước khi tìm cạnh
        const p = g.attributes.position; if (!p.normalized && !p.isInterleavedBufferAttribute) return g;
        const k = { Int16Array: 32767, Uint16Array: 65535, Int8Array: 127, Uint8Array: 255 }[(p.array || p.data.array).constructor.name], c = p.normalized && k ? 1 / k : 1, a = new Float32Array(p.count * 3);
        for (let i = 0; i < p.count; i++) { a[3 * i] = p.getX(i) * c; a[3 * i + 1] = p.getY(i) * c; a[3 * i + 2] = p.getZ(i) * c; }
        const n = new T.BufferGeometry(); n.setAttribute('position', new T.BufferAttribute(a, 3)); if (g.index) n.setIndex(g.index); return n;
    }
    function canh(mesh, mau, mo, goc) {
        const e = new T.LineSegments(new T.EdgesGeometry(hinhThuc(mesh.geometry), goc || 34), new T.ShaderMaterial(Object.assign({
            uniforms: { uE: { value: lech(mau, 0, 0.12) }, uI: { value: mo == null ? 0.6 : mo } }, vertexShader: 'void main(){ gl_Position = projectionMatrix*modelViewMatrix*vec4(position,1.); }',
            fragmentShader: 'uniform vec3 uE; uniform float uI; void main(){ gl_FragColor = vec4(uE*uI, 0.); }' }, CONG)));
        e.renderOrder = 3; e.userData.phu = true; mesh.add(e); return e;
    }
    function phap(g, gocDo) {
        g = g.index ? g.toNonIndexed() : g;
        const p = g.attributes.position, n = p.count, F = new Float32Array(n), cos = Math.cos((gocDo || 35) * Math.PI / 180), mat = [], o = {}, a = new T.Vector3(), b = new T.Vector3(), c = new T.Vector3();
        for (let i = 0; i < n; i += 3) { a.fromBufferAttribute(p, i); b.fromBufferAttribute(p, i + 1); c.fromBufferAttribute(p, i + 2); mat.push(c.sub(b).cross(a.sub(b)).clone()); }   // dài theo diện tích
        const khoa = i => Math.round(p.getX(i) * 2e3) + ',' + Math.round(p.getY(i) * 2e3) + ',' + Math.round(p.getZ(i) * 2e3), dv = mat.map(v => v.clone().normalize());
        for (let i = 0; i < n; i++) (o[khoa(i)] = o[khoa(i)] || []).push((i / 3) | 0);
        const ra = new Float32Array(n * 3), t = new T.Vector3();
        for (let i = 0; i < n; i++) { const m = (i / 3) | 0; t.set(0, 0, 0); o[khoa(i)].forEach(k => { if (dv[k].dot(dv[m]) > cos) t.add(mat[k]); }); if (t.lengthSq() < 1e-16) t.copy(dv[m]); t.normalize().toArray(ra, 3 * i); }
        g.setAttribute('normal', new T.BufferAttribute(ra, 3)); return g;
    }
    return { kinh, kim, sang, chum, quang, phu, canh, phap };
};
