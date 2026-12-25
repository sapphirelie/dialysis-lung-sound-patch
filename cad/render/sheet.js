// 工程圖版面：左邊爆炸圖、右上立體剖面、右下尺寸剖面。形狀全部來自 cad/patch.py。
import * as T from 'three';
import {RoomEnvironment} from 'three/examples/jsm/environments/RoomEnvironment.js';
import D from './meshes.json';
const W = 1100, H = 860, INK = '#1f2933', SUB = '#52606d';
const MAT = {
  adhesive_ring: [0xe6c9ad, .75, 0], coupling_pad: [0x7cc4d8, .25, 0], pvdf_film: [0xcfd4d8, .28, .85], support_frame: [0x8d99a6, .6, .1],
  flex_pcb: [0x1f7a4d, .5, 0], battery: [0xaeb6bd, .38, .7], shell: [0xf1f3f4, .45, 0], ic_passives: [0xc3a67d, .5, .1], ic_antenna: [0xd9b24a, .35, .8]};
const chip = [0x23282d, .45, 0];
function view(w, h, span, dir, target) {
  const r = new T.WebGLRenderer({antialias: true, alpha: true, preserveDrawingBuffer: true});
  r.setPixelRatio(2); r.setSize(w, h); r.toneMapping = T.ACESFilmicToneMapping; r.toneMappingExposure = 1.02;
  const s = new T.Scene(); s.environment = new T.PMREMGenerator(r).fromScene(new RoomEnvironment(), .04).texture; s.environmentIntensity = .72;
  const l = new T.DirectionalLight(0xffffff, 1.7); l.position.set(-40, 80, 60); s.add(l);
  const c = new T.OrthographicCamera(-span * w / h / 2, span * w / h / 2, span / 2, -span / 2, -500, 500);
  c.position.set(...dir).setLength(200).add(new T.Vector3(...target)); c.lookAt(...target); c.updateMatrixWorld(); c.updateProjectionMatrix();
  return {r, s, c, w, h, p(x, y, z) { const v = new T.Vector3(x, z, -y).project(c); return [(v.x + 1) * w / 2, (1 - v.y) * h / 2]; }};
}
function add(v, m, name, dz, alpha = 1) {
  const g = new T.BufferGeometry(); g.setAttribute('position', new T.Float32BufferAttribute(m.v, 3)); g.setIndex(m.t); g.rotateX(-Math.PI / 2);
  const flat = g.toNonIndexed(); flat.computeVertexNormals();
  const [color, roughness, metalness] = MAT[name] ?? chip;
  const M = new T.Mesh(flat, new T.MeshStandardMaterial({color, roughness, metalness, transparent: alpha < 1, opacity: alpha, depthWrite: alpha === 1, side: T.DoubleSide, polygonOffset: true, polygonOffsetFactor: 1, polygonOffsetUnits: 1}));
  const e = new T.LineSegments(new T.EdgesGeometry(g, 24), new T.LineBasicMaterial({color: 0x26323d}));
  M.position.y = e.position.y = dz; v.s.add(M, e);
}
const text = (x, y, s, z = 17, w = 400, an = 'start', c = INK) => `<text x=${x} y=${y} font-size=${z} font-weight=${w} text-anchor=${an} fill="${c}">${s}</text>`;
const lead = (x1, y1, x2, y2) => `<path d="M${x1} ${y1}L${x2} ${y2}" stroke="${INK}" stroke-width=1.1 fill=none /><circle cx=${x1} cy=${y1} r=2.8 fill="${INK}"/>`;
const ball = (x, y, n) => `<circle cx=${x} cy=${y} r=14 fill="#fff" stroke="${INK}" stroke-width=1.3 />` + text(x, y + 5.5, n, 15, 700, 'middle');
let o = '';
const put = (v, x, y) => { v.r.render(v.s, v.c); v.r.domElement.style.cssText += `position:absolute;left:${x}px;top:${y}px`; document.getElementById('c').append(v.r.domElement); };

// 爆炸圖
const ex = view(400, 770, 119, [70, 60, 110], [0, 0, 0]);
const DZ = {adhesive_ring: -50, coupling_pad: -38, pvdf_film: -26, support_frame: -16, flex_pcb: -2, battery: 15, shell: 34};
for (const [n, m] of Object.entries(D.full)) add(ex, m, n, DZ[n] ?? DZ.flex_pcb, n === 'shell' ? .72 : n === 'coupling_pad' ? .85 : 1);
{ const g = new T.BufferGeometry().setFromPoints([new T.Vector3(0, -55, 0), new T.Vector3(0, 50, 0)]);
  const l = new T.Line(g, new T.LineDashedMaterial({color: 0x7b8794, dashSize: 2, gapSize: 1.2})); l.computeLineDistances(); ex.s.add(l); }
put(ex, 10, 14);
const KEY = {adhesive_ring: 'ring', coupling_pad: 'pad', pvdf_film: 'film', support_frame: 'frame', flex_pcb: 'pcb'};
const items = [
  ['shell', '矽膠外殼', '⌀40，圓角', 19.9, 4], ['battery', '可充電鋰聚合物電池', '20 × 15 × 3', 0, 1.5], ['flex_pcb', '柔性電路板', 'ADC、藍牙、IMU', 17.4, .2],
  ['support_frame', '支撐環', '固定薄膜邊緣', 16.9, .8], ['pvdf_film', 'PVDF 壓電薄膜', '⌀19，胸壁震動轉電壓', 9.4, .05], ['coupling_pad', '聲學耦合墊', '矽膠，凸出 1 mm 壓住皮膚', 8.1, .9], ['adhesive_ring', '矽膠黏貼環', '⌀46，附撕除耳片', 21, .4]];
items.forEach(([n, a, b, R, h], i) => {
  const t = -.12, z = D.z[KEY[n] ?? n] + h + DZ[n];
  const q = n === 'battery' ? ex.p(10, -6, z) : ex.p(R * Math.cos(t), R * Math.sin(t), z);
  const y = 76 + i * 103; o += lead(q[0] + 10, q[1] + 14, 412, y) + ball(427, y, i + 1) + text(450, y - 1, a, 17.5, 700) + text(450, y + 20, b, 15, 400, 'start', SUB);
});
o += `<path d="M648 26V788" stroke="#cbd2d9"/>`;

// 立體剖面
const cv = view(430, 290, 39, [38, 34, 100], [0, 4, 0]);
for (const [n, m] of Object.entries(D.cut)) add(cv, m, n, 0);
put(cv, 660, 66); o += text(666, 50, '貼合狀態的立體剖面', 18, 700);
[['1', -19, 0, D.z.shell + 6, 690, 150], ['2', 4, 0, D.z.battery + 1.6, 960, 92], ['6', 0, 0, .1, 868, 340], ['7', 21.5, 0, .4, 1066, 318]].forEach(([n, x, y, z, bx, by]) => { const q = cv.p(x, y, z); o += lead(q[0] + 660, q[1] + 66, bx, by) + ball(bx, by, n); });

// 尺寸剖面
const P = D.P, Z = D.z, s = 7.4, X = 874, Y = 606, k = 1.5;
o += text(666, 404, '尺寸剖面（mm）', 18, 700) + text(1082, 404, '厚度方向放大 1.5 倍', 15, 400, 'end', SUB);
const rect = (x0, x1, z0, z1, f) => `<rect x=${X + x0 * s} y=${Y - z1 * s * k} width=${(x1 - x0) * s} height=${(z1 - z0) * s * k} fill="${f}" stroke="${INK}" stroke-width=1.1 />`;
const pair = (r1, r0, z0, z1, f) => rect(-r1, -r0, z0, z1, f) + rect(r0, r1, z0, z1, f);
const top = Z.shell + P.shell_h, R = P.shell_od / 2, t = P.shell_t;
o += `<defs><pattern id=h width=8 height=8 patternUnits=userSpaceOnUse patternTransform="rotate(45)"><rect width=8 height=8 fill="#f1f3f4"/><path d="M0 0V8" stroke="#8a97a3"/></pattern><marker id=a viewBox="0 0 10 10" refX=9 refY=5 markerWidth=7 markerHeight=7 orient=auto-start-reverse><path d="M0 1.5L10 5L0 8.5z" fill="${INK}"/></marker></defs>`;
const px = x => X + x * s, py = z => Y - z * s * k;
o += `<path fill="url(#h)" fill-rule=evenodd stroke="${INK}" stroke-width=1.2 d="M${px(-R)} ${py(Z.shell)}V${py(top - 2.6)}Q${px(-R)} ${py(top)} ${px(-R + 2.6)} ${py(top)}H${px(R - 2.6)}Q${px(R)} ${py(top)} ${px(R)} ${py(top - 2.6)}V${py(Z.shell)}H${px(R - t)}V${py(top - t - 1.6)}Q${px(R - t)} ${py(top - t)} ${px(R - t - 1.6)} ${py(top - t)}H${px(-R + t + 1.6)}Q${px(-R + t)} ${py(top - t)} ${px(-R + t)} ${py(top - t - 1.6)}V${py(Z.shell)}z"/>`;
o += rect(-23, -P.ring_id / 2, 0, P.ring_t, '#e6c9ad') + rect(P.ring_id / 2, 27.5, 0, P.ring_t, '#e6c9ad') + rect(-P.pad_d / 2, P.pad_d / 2, Z.pad, P.ring_t, '#7cc4d8') + pair(P.frame_od / 2, P.frame_id / 2, Z.frame, Z.pcb, '#9aa5b1') + rect(-P.film_d / 2, P.film_d / 2, Z.film, Z.film + .22, '#dfe3e6');
o += rect(-P.pcb_d / 2, P.pcb_d / 2, Z.pcb, Z.pcb + P.pcb_t, '#1f7a4d') + rect(-10, 10, Z.battery, Z.battery + 3, '#b9c0c6') + rect(-14, -11, Z.pcb + .4, Z.pcb + 1.3, '#23282d') + rect(10.4, 13, Z.pcb + .4, Z.pcb + 1.3, '#23282d');
o += `<path d="M660 ${Y}H${px(-8.6)}Q${px(-8.5)} ${py(Z.pad)} ${px(-7.6)} ${py(Z.pad)}H${px(7.6)}Q${px(8.5)} ${py(Z.pad)} ${px(8.6)} ${Y}H1088" stroke="#b5654a" stroke-width=2.4 fill=none />` + text(664, Y + 22, '皮膚', 15, 400, 'start', '#b5654a');
const hd = (x0, x1, y, z0, l) => `<path d="M${px(x0)} ${py(z0)}V${y + 6}M${px(x1)} ${py(z0)}V${y + 6}" stroke="#7b8794" stroke-width=.8 /><path d="M${px(x0)} ${y}H${px(x1)}" stroke="${INK}" marker-start="url(#a)" marker-end="url(#a)"/><rect x=${X - 30} y=${y - 11} width=60 height=22 fill="#fff"/>` + text(X, y + 6, l, 16, 400, 'middle');
o += hd(-P.pad_d / 2, P.pad_d / 2, Y + 46, Z.pad - .3, '⌀16.4') + hd(-23, 23, Y + 78, -.3, '⌀46');
{ const y = py(top) - 24; o += `<path d="M${px(-R)} ${py(top) - 4}V${y - 6}M${px(R)} ${py(top) - 4}V${y - 6}" stroke="#7b8794" stroke-width=.8 /><path d="M${px(-R)} ${y}H${px(R)}" stroke="${INK}" marker-start="url(#a)" marker-end="url(#a)"/><rect x=${X - 30} y=${y - 11} width=60 height=22 fill="#fff"/>` + text(X, y + 6, '⌀40', 16, 400, 'middle');
  const x = px(-R) - 26; o += `<path d="M${px(-R) - 4} ${py(top)}H${x - 6}" stroke="#7b8794" stroke-width=.8 /><path d="M${x} ${py(top)}V${Y}" stroke="${INK}" marker-start="url(#a)" marker-end="url(#a)"/>` + text(x - 8, (py(top) + Y) / 2 + 6, '9', 16, 400, 'end'); }
o += text(666, 728, '模型估算重量約 8 g，零件干涉檢查 0 mm³。', 15.5, 400, 'start', SUB) + text(666, 752, '前胸、背部各貼一片，結構相同。', 15.5, 400, 'start', SUB);

o += `<rect x=8 y=8 width=${W - 16} height=${H - 16} fill=none stroke="${INK}" stroke-width=1.6 /><path d="M8 ${H - 52}H${W - 8}" stroke="${INK}" stroke-width=1.2 />` + text(26, H - 23, '透析中連續肺音監測貼片', 18, 700) + text(W - 26, H - 23, '概念設計，尚未製作實體，STEP 檔可用 Creo 開啟', 15, 400, 'end', SUB);
const svg = document.getElementById('s'); svg.setAttribute('width', W); svg.setAttribute('height', H); svg.innerHTML = o; document.title = 'ok';
