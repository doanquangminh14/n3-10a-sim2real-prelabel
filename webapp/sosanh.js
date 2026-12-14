"use strict";
const $ = id => document.getElementById(id), NS = "http://www.w3.org/2000/svg";
const PATHS = ["models/model1.onnx", "models/v5.onnx"], T = [0.25, 0.3], VN = ["Ô tô", "Xe tải"];
let items = [], k = 0, vb = [0, 0, 1280, 720], busy = false;
const say = (t, err) => { $("status").textContent = t; $("status").classList.toggle("err", !!err); };
// ghép từng cặp khung cùng loại xe, trùng ít nhất một nửa, cặp trùng nhiều nhất trước
function match(A, B) {
  const L = [], a = new Set(), b = new Set();
  A.forEach((p, i) => B.forEach((q, j) => { const v = p.c === q.c ? iou(p, q) : 0; if (v >= .5) L.push([v, i, j]); }));
  L.sort((x, y) => y[0] - x[0]).forEach(([, i, j]) => { if (!a.has(i) && !b.has(j)) { a.add(i); b.add(j); } });
  return { a: A.map((_, i) => a.has(i)), b: B.map((_, j) => b.has(j)) };
}
const setView = () => { for (const i of [0, 1]) $("s" + i).setAttribute("viewBox", vb.join(" ")); };
const TEN = { dung: "đúng", sot: "bị sót", thua: "khung thừa", chung: "cả hai model đều thấy", rieng: "chỉ model này thấy" };
const lg = (c, t) => `<i style="border:3px ${c}"></i>${t}`;
function show(keep) {
  const d = items[k];
  $("pos").textContent = d ? `Ảnh ${k + 1}/${items.length}: ${d.name}` : "";
  $("prev").disabled = k <= 0; $("next").disabled = k >= items.length - 1;
  if (!d) return;
  if (!keep) { vb = [0, 0, d.w, d.h]; for (const i of [0, 1]) $("s" + i).style.aspectRatio = d.w + "/" + d.h; }
  setView();
  const full = d.pr[0] && d.pr[1], pair = full && !d.gt && match(d.pr[0], d.pr[1]);
  for (const i of [0, 1]) {
    const s = $("s" + i), im = document.createElementNS(NS, "image"), P = d.pr[i];
    im.setAttribute("href", d.url); im.setAttribute("width", d.w); im.setAttribute("height", d.h); s.replaceChildren(im);
    if (!P) { $("n" + i).textContent = d.err ? "Không chạy được" : "Đang chạy…"; continue; }
    const out = [];
    if (d.gt) {
      const m = match(d.gt, P); P.forEach((b, j) => out.push([b, m.b[j] ? "dung" : "thua"])); d.gt.forEach((b, j) => m.a[j] || out.push([b, "sot"]));
      const n = t => out.filter(o => o[1] === t).length;
      $("n" + i).innerHTML = `Đúng <b>${n("dung")}</b>/${d.gt.length} xe, sót <b>${n("sot")}</b>, thừa <b>${n("thua")}</b>`;
    } else {
      P.forEach((b, j) => out.push([b, !pair || (i ? pair.b : pair.a)[j] ? "chung" : "rieng"]));
      const r = out.filter(o => o[1] === "rieng").length;
      $("n" + i).innerHTML = `<b>${P.length}</b> xe: ${P.filter(b => !b.c).length} ô tô, ${P.filter(b => b.c).length} xe tải` + (pair ? `. Chỉ model này thấy <b>${r}</b>` : "");
    }
    for (const [b, t] of out) {
      const r = document.createElementNS(NS, "rect"), h = document.createElementNS(NS, "title"); r.setAttribute("class", t);
      r.setAttribute("x", b.x1); r.setAttribute("y", b.y1); r.setAttribute("width", b.x2 - b.x1); r.setAttribute("height", b.y2 - b.y1);
      h.textContent = VN[b.c] + (b.conf ? " " + Math.round(b.conf * 100) + "%" : "") + ", " + TEN[t]; r.append(h); s.append(r);
    }
  }
  $("lg").innerHTML = d.gt ? lg("solid #22e06b", "Đúng") + lg("solid #ff3b30", "Sót") + lg("dashed #a88c00", "Thừa") : lg("solid #22e06b", "Cả hai đều thấy") + lg("solid #e052ff", "Chỉ model này thấy");
  $("note").textContent = d.gt ? "Đúng là khi đúng loại xe và trùng ít nhất một nửa với nhãn thật." : "Ảnh này không có nhãn thật, nên khung tím chưa chắc đúng: có thể là xe model kia bỏ sót, cũng có thể là nhận nhầm. Bạn nhìn ảnh để quyết định.";
}
const loadImg = u => new Promise((ok, no) => { const i = new Image(); i.onload = () => ok(i); i.onerror = no; i.src = u; });
const stem = n => n.replace(/\.[^.]+$/, "");
function readGt(txt, w, h) {
  return txt.split(/\r?\n/).map(l => l.trim().split(/\s+/).map(Number)).filter(v => v.length >= 5 && v.every(Number.isFinite) && (v[0] === 0 || v[0] === 1))
    .map(([c, x, y, bw, bh]) => ({ c, x1: (x - bw / 2) * w, y1: (y - bh / 2) * h, x2: (x + bw / 2) * w, y2: (y + bh / 2) * h }));
}
const txts = {};
async function add(files) {
  const first = items.length; let bad = 0;
  for (const f of files.filter(f => /\.txt$/i.test(f.name))) txts[stem(f.name)] = await f.text();
  for (const f of files) {
    if (!f.type.startsWith("image/")) { if (!/\.txt$/i.test(f.name)) bad++; continue; }
    const url = URL.createObjectURL(f);
    try { const i = await loadImg(url); items.push({ name: f.name, url, w: i.naturalWidth, h: i.naturalHeight, pr: [null, null], gt: null }); } catch { URL.revokeObjectURL(url); bad++; }
  }
  for (const d of items) if (txts[stem(d.name)] !== undefined) d.gt = readGt(txts[stem(d.name)], d.w, d.h);
  if (items.length > first) { k = first; show(); } else show(true);
  if (bad) say(`Bỏ ${bad} file không đọc được.`, true);
  run();
}
async function run() {
  if (busy) return; busy = true; let d, ok = 0;
  try {
    // ảnh đang xem được chạy trước
    while (d = [items[k], ...items].find(x => x && !x.err && !(x.pr[0] && x.pr[1]))) {
      const left = items.filter(x => !x.err && !x.pr[1]).length;
      try {
        for (const i of [0, 1]) {
          await session(PATHS[i]); say(`Model ${i + 1} đang chạy. Còn ${left} ảnh…`); await new Promise(r => setTimeout(r, 20));
          d.pr[i] = (await infer(await loadImg(d.url), PATHS[i])).filter(b => b.conf >= T[b.c]);
          if (d === items[k]) show(true);
        }
        ok++;
      } catch (e) { console.error(e); d.err = true; d.msg = e.message; if (d === items[k]) show(true); }
    }
  } finally { busy = false; }
  const er = items.filter(x => x.err); if (er.length) say(`Không chạy được ${er.length} ảnh: ${er[0].msg}`, true); else if (ok) say(`Đã so sánh ${items.length} ảnh bằng ${device}.`);
}
for (const i of [0, 1]) {
  const s = $("s" + i); let p = null;
  const clamp = () => { const d = items[k]; vb[0] = Math.max(0, Math.min(d.w - vb[2], vb[0])); vb[1] = Math.max(0, Math.min(d.h - vb[3], vb[1])); setView(); };
  s.addEventListener("wheel", e => {
    const d = items[k]; if (!d) return; e.preventDefault();
    const r = s.getBoundingClientRect(), fx = (e.clientX - r.left) / r.width, fy = (e.clientY - r.top) / r.height, w = Math.max(d.w / 16, Math.min(d.w, vb[2] * Math.exp(e.deltaY * .0015))), h = w * d.h / d.w;
    vb = [vb[0] + fx * (vb[2] - w), vb[1] + fy * (vb[3] - h), w, h]; clamp();
  }, { passive: false });
  s.onpointerdown = e => { if (!items[k]) return; p = [e.clientX, e.clientY, vb[0], vb[1]]; s.setPointerCapture(e.pointerId); e.preventDefault(); };
  s.onpointermove = e => { if (!p) return; const q = vb[2] / s.clientWidth; vb[0] = p[2] - (e.clientX - p[0]) * q; vb[1] = p[3] - (e.clientY - p[1]) * q; clamp(); };
  s.onpointerup = s.onpointercancel = () => p = null;
  s.ondblclick = () => { const d = items[k]; if (d) { vb = [0, 0, d.w, d.h]; setView(); } };
}
const go = n => { if (items[k + n]) { k += n; show(); } };
$("prev").onclick = () => go(-1); $("next").onclick = () => go(1);
document.addEventListener("keydown", e => { if (e.key === "ArrowLeft") go(-1); if (e.key === "ArrowRight") go(1); });
$("files").onchange = e => { add([...e.target.files]); e.target.value = ""; };
document.ondragover = e => { e.preventDefault(); document.body.classList.add("drag"); };
document.ondragleave = () => document.body.classList.remove("drag");
document.ondrop = e => { e.preventDefault(); document.body.classList.remove("drag"); add([...e.dataTransfer.files]); };
(async () => {
  try {
    const q = await fetch("diem.json"); if (!q.ok) return;
    const S = await q.json(), f = v => (v * 100).toFixed(1).replace(".", ","), sg = v => (v >= 0 ? "+" : "−") + f(Math.abs(v));
    $("score").innerHTML = `<h2>Điểm mAP@0.5 trên ảnh BDD val</h2><table class="r"><tr><th></th><th>Số ảnh</th><th>Model 1</th><th>Model 2 (v5)</th><th>Chênh</th><th>Khoảng tin cậy 95%</th></tr>` +
      S.map(x => `<tr><td>${x.canh}</td><td>${x.n.toLocaleString("vi")}</td><td>${f(x.m1)}</td><td>${f(x.v5)}</td><td>${sg(x.d)}</td><td>${sg(x.lo)} đến ${sg(x.hi)}</td></tr>`).join("") +
      `</table><p class="hint">Đã bỏ ảnh ban ngày trời nắng và ít mây, vì nhiều khả năng một phần đã dùng để train cả hai model. Khoảng tin cậy chứa số 0 nghĩa là chưa chắc hai model khác nhau. Model 2 train tiếp từ Pilot 6 nên mức chênh không chỉ do ảnh mô phỏng.</p>`;
  } catch (e) { console.warn("Không tải được bảng điểm:", e); }
})();
