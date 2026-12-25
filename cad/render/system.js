// 系統架構圖：貼片位置 → 訊號處理 → 和透析機資料對齊 → 警報
const INK = '#1f2933', SUB = '#52606d', B = ['#eef3f8', '#5b7a99'], G = ['#e3f1ea', '#4b8b6b'], O = ['#fdeee6', '#c8643c'];
const W = 1100, H = 610;
const text = (x, y, s, z = 17, w = 400, an = 'start', c = INK) => `<text x=${x} y=${y} font-size=${z} font-weight=${w} text-anchor=${an} fill="${c}">${s}</text>`;
const box = (x, y, w, h, t, u, [f, c]) => `<rect x=${x} y=${y} width=${w} height=${h} rx=6 fill="${f}" stroke="${c}" stroke-width=1.4 />` + text(x + w / 2, y + h / 2 + (u ? -4 : 6), t, 16.5, 700, 'middle') + (u ? text(x + w / 2, y + h / 2 + 18, u, 14.5, 400, 'middle', '#3e4c59') : '');
const arrow = (d, dash = '') => `<path d="${d}" stroke="${INK}" stroke-width=1.6 fill=none marker-end="url(#a)" ${dash && 'stroke-dasharray="5 4"'}/>`;
// 軀幹輪廓：寬 200、以 (0,0) 為頭頂中心
const torso = 'M-20 58C-20 74 -26 82 -44 88C-74 96 -92 104 -97 130L-104 236L-80 238L-74 168C-70 196 -66 216 -68 250L68 250C66 216 70 196 74 168L80 238L104 236L97 130C92 104 74 96 44 88C26 82 20 74 20 58z';
const lung = s => `M${s * 9} 112C${s * 26} 100 ${s * 50} 116 ${s * 56} 158C${s * 60} 186 ${s * 58} 204 ${s * 50} 208C${s * 34} 200 ${s * 22} 198 ${s * 12} 200C${s * 9} 170 ${s * 8} 140 ${s * 9} 112z`;
const body = (x, y, k, back) => `<g transform="translate(${x} ${y}) scale(${k})"><path d="${torso}" fill="#f6ece4" stroke="#8a6f5c" stroke-width=1.5 /><ellipse cx=0 cy=32 rx=25 ry=32 fill="#f6ece4" stroke="#8a6f5c" stroke-width=1.5 /><path d="${lung(1)}${lung(-1)}" fill="#dbe8f3" stroke="#7f9db9" stroke-width=1.1 />${back
  ? '<path d="M0 90V246" stroke="#c9b3a2" stroke-width=1.4 stroke-dasharray="3 4"/>'
  : '<path d="M-4 150C-6 136 14 132 20 142C34 140 38 160 26 176C20 186 10 190 6 188C-4 178 -6 164 -4 150z" fill="#eab7a8" stroke="#b5654a" stroke-width=1.1 />'}</g>`;
const patch = (x, y, n) => `<circle cx=${x} cy=${y} r=15 fill="#fff" stroke="${INK}" stroke-width=1.6 /><circle cx=${x} cy=${y} r=10.5 fill="#2370cd"/>` + text(x, y + 5, n, 14, 700, 'middle', '#fff');
let o = `<defs><marker id=a viewBox="0 0 10 10" refX=9 refY=5 markerWidth=7 markerHeight=7 orient=auto-start-reverse><path d="M0 1.5L10 5L0 8.5z" fill="${INK}"/></marker></defs>`;
o += text(26, 46, '感測', 18, 700) + body(130, 66, .84) + body(130, 322, .84, true);
o += patch(143, 204, '1') + patch(170, 480, '2');
o += text(230, 112, '前胸', 15, 400, 'start', SUB) + text(230, 368, '背部', 15, 400, 'start', SUB);
// 訊號處理
o += text(330, 46, '訊號處理', 18, 700);
const X = 330, bw = 300;
o += box(X, 176, 140, 58, '心音參考', '貼片 1', B) + box(X, 452, 140, 58, '肺音＋心音', '貼片 2', B);
o += arrow('M160 204H328') + arrow('M187 480H328');
o += box(X, 304, 140, 72, '高通 100 Hz', '兩個通道都做', B) + arrow('M400 234V302') + arrow('M400 452V378');
const cx = 520, cw = 190, ys = [70, 162, 254, 346, 438];
[['NLMS 自適應濾波', '抵銷心音', B], ['匹配濾波', '比對濕囉音波形', B], ['心音閘控', '排除心音殘留', G], ['動作閘控（IMU）', '排除晃動時段', G], ['濕囉音次數', '每分鐘 1 筆', B]].forEach(([t, u, c], i) => { o += box(cx, ys[i], cw, 62, t, u, c); if (i) o += arrow(`M${cx + cw / 2} ${ys[i - 1] + 62}V${ys[i] - 2}`); });
o += arrow('M470 340H495V101H518') + arrow('M470 205H482V285H518', 1);
// 決策
const dx = 800, dw = 272;
o += text(dx, 46, '決策', 18, 700);
o += box(dx, 70, dw, 76, '透析機參數', '超過濾率、血壓、血流速', B) + box(dx, 190, dw, 62, '時間對齊', '兩種資料都是每分鐘 1 筆', B) + box(dx, 296, dw, 62, '心衰竭風險模型', '朱原嘉博士團隊的架構', B) + box(dx, 402, dw, 62, '警報規則', '5 分鐘內有 3 次異常才響', G) + box(dx, 508, dw, 62, '護理師到床邊確認', '肺部超音波、調整脫水', O);
o += arrow(`M${dx + dw / 2} 146V188`) + arrow(`M${dx + dw / 2} 252V294`) + arrow(`M${dx + dw / 2} 358V400`) + arrow(`M${dx + dw / 2} 464V506`) + arrow('M710 469H756V221H798');
o += `<path d="M296 26V584M775 26V584" stroke="#d7dde3"/>`;
o += `<rect x=330 y=548 width=18 height=14 fill="${G[0]}" stroke="${G[1]}"/>` + text(356, 561, '本專題新增、用來減少假警報的步驟', 15, 400, 'start', SUB);
const svg = document.getElementById('s'); svg.setAttribute('width', W); svg.setAttribute('height', H); svg.innerHTML = o; document.title = 'ok';
