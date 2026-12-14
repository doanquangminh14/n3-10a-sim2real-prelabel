"use strict";
// ---------- cấu hình ----------
const CROSS = 0.8, SURE = 0.5;
const NAMES = ["car", "truck"], VN = ["Ô tô", "Xe tải"], COL = ["#00b8d9", "#ff7a1a"];
const $ = id => document.getElementById(id);
const cv = $("cv"), ctx = cv.getContext("2d");
let items = [], cur = null, sel = -1, cls = 0, busy = false, measuring = false, view = { s: 1, x: 0, y: 0 }, drag = null, loadSeq = 0;
const fmt = (v, d = 1) => v.toFixed(d).replace(".", ",");
const say = (t, err) => { $("status").textContent = t; $("status").classList.toggle("err", !!err); };

// Lọc theo ngưỡng từng loại; một xe bị nhận là cả ô tô lẫn xe tải thì giữ khung chắc hơn
function filtered(preds) {
  const t = [+$("t0").value, +$("t1").value], keep = [];
  for (const p of preds) if (p.conf >= t[p.c] && !keep.some(k => iou(k, p) > CROSS)) keep.push({ ...p, ok: p.conf >= SURE, src: 1 });
  return keep;
}

// ---------- ảnh ----------
const key = it => "nhan:" + it.id;
function save(it) {
  const { boxes, preds, mode, seconds, stats, done, measured, touched } = it;
  try { localStorage.setItem(key(it), JSON.stringify({ boxes, preds, mode, seconds, stats, done, measured, touched })); }
  catch (e) { say("Bộ nhớ trình duyệt đầy, nhãn chưa được lưu tạm. Hãy tải nhãn về.", true); }
}
const loadImg = it => new Promise((ok, no) => { const i = new Image(); i.onload = () => ok(i); i.onerror = () => no(new Error("không đọc được ảnh " + it.name)); i.src = it.url; });
async function addFiles(fs) {
  if (measuring || busy) return say("Đang chạy, chưa thêm ảnh được.", true);
  let bad = 0, dup = 0;
  for (const f of fs) {
    if (!f.type.startsWith("image/")) { bad++; continue; }
    const id = f.name + "|" + f.size;
    // trùng tên (bỏ đuôi) sẽ đè nhãn nhau trong file zip
    if (items.some(i => i.stem === f.name.replace(/\.[^.]+$/, ""))) { dup++; continue; }
    const it = { id, name: f.name, stem: f.name.replace(/\.[^.]+$/, ""), url: URL.createObjectURL(f), w: 0, h: 0, boxes: [], preds: null, mode: "", seconds: 0, stats: { add: 0, del: 0, edit: 0 }, done: false, measured: false, touched: false, undo: [] };
    try { const i = await loadImg(it); it.w = i.naturalWidth; it.h = i.naturalHeight; } catch { bad++; URL.revokeObjectURL(it.url); continue; }
    try { Object.assign(it, JSON.parse(localStorage.getItem(key(it)) || "{}")); } catch { /* dữ liệu lưu tạm hỏng: bỏ qua */ }
    items.push(it);
  }
  say(`Có ${items.length} ảnh.` + (dup ? ` Bỏ ${dup} ảnh trùng tên.` : "") + (bad ? ` Bỏ ${bad} file không đọc được.` : ""));
  refresh();
  if (!cur && items.length) open(items[0]);
}
// đọc và giải mã ảnh, dùng lại nếu đã có sẵn
const ready = it => it.imgP ||= loadImg(it).then(async i => { await i.decode().catch(() => {}); return i; }).catch(e => { it.imgP = null; throw e; });
async function open(it) {
  tick(); if (cur) save(cur);
  const n = ++loadSeq, img = await ready(it);
  if (n !== loadSeq) return;
  cur = it; cur.img = img; sel = -1; drag = null;
  fit(); refresh(); draw(); last = performance.now(); cv.focus({ preventScroll: true });
  // giữ sẵn ảnh trước và 2 ảnh sau, bỏ các ảnh còn lại
  const k = items.indexOf(it);
  items.forEach((x, i) => { if (i < k - 1 || i > k + 2) x.img = x.imgP = null; else ready(x).catch(() => {}); });
}
async function predict(list) {
  busy = true; refresh();
  let k = 0, ms = 0; const t = [];
  try {
    await session();
    for (const it of list) {
      say(`Đang gán nhãn ảnh ${++k}/${list.length}…`);
      await new Promise(r => setTimeout(r, 20));
      const img = await loadImg(it), t0 = performance.now();
      it.preds = await infer(img); t.push(performance.now() - t0);
      if (!it.touched) it.boxes = filtered(it.preds);
      save(it); refresh(); draw();
    }
    t.sort((a, b) => a - b); ms = t[t.length >> 1] || 0;
    say(`Đã gán nhãn ${list.length} ảnh bằng ${device}, khoảng ${Math.round(ms)} ms mỗi ảnh.`);
    return true;
  } catch (e) { console.error(e); say("Không chạy được model: " + e.message, true); return false; }
  finally { busy = false; refresh(); }
}

// ---------- đo giờ: ảnh lẻ vẽ từ đầu, ảnh chẵn sửa nhãn máy ----------
async function startMeasure() {
  if (measuring) { tick(); measuring = false; say("Đã dừng đo. Các ảnh đã xong vẫn được tính."); return refresh(); }
  if (items.length < 2) return say("Cần ít nhất 2 ảnh để đo.", true);
  if (!confirm("Nhãn và số giờ hiện có của các ảnh này sẽ bị xóa để đo lại từ đầu. Tiếp tục?")) return;
  loadSeq++; cur = null; sel = -1; refresh(); draw();
  items.forEach((it, i) => Object.assign(it, { mode: i % 2 ? "pre" : "manual", measured: true, boxes: [], preds: null, seconds: 0, done: false, touched: false, undo: [], stats: { add: 0, del: 0, edit: 0 } }));
  if (!await predict(items.filter(i => i.mode === "pre"))) { items.forEach(i => { i.measured = false; i.mode = ""; }); return refresh(); }
  items.forEach(save);
  measuring = true; say("Đang đo. Đồng hồ chạy khi ảnh đang mở, tự dừng khi bạn sang tab khác.");
  open(items[0]);
}
let last = performance.now();
function tick() {
  const now = performance.now();
  if (measuring && cur && cur.measured && !cur.done && !document.hidden) cur.seconds += (now - last) / 1000;
  last = now;
  if (cur) $("clock").textContent = fmt(cur.seconds) + " giây";
}
setInterval(tick, 100);
document.addEventListener("visibilitychange", () => { if (document.hidden) { const now = performance.now(); if (measuring && cur && cur.measured && !cur.done) cur.seconds += (now - last) / 1000; last = now; } else last = performance.now(); });
function summary() {
  const g = m => {
    const L = items.filter(i => i.measured && i.done && i.mode === m), s = L.reduce((a, i) => a + i.seconds, 0), b = L.reduce((a, i) => a + i.boxes.length, 0);
    return { n: L.length, b, per: b ? s / b : null };
  };
  return { m: g("manual"), p: g("pre") };
}
function showResult() {
  const { m, p } = summary(), R = $("result");
  $("csv").disabled = !(m.n || p.n);
  if (!m.n && !p.n) return;
  const row = (t, x) => `<tr><td>${t}</td><td>${x.n}</td><td>${x.b}</td><td>${x.per === null ? "–" : fmt(x.per, 2)}</td></tr>`;
  let h = `<table><tr><th></th><th>Ảnh</th><th>Khung</th><th>Giây/khung</th></tr>${row("Vẽ từ đầu", m)}${row("Sửa nhãn máy", p)}</table>`;
  if (m.per && p.per) {
    const k = (1 - p.per / m.per) * 100;
    h += `<strong>${k >= 0 ? "Nhanh hơn " : "Chậm hơn "}${fmt(Math.abs(k), 0)}%</strong>`;
    if (m.n < 10 || p.n < 10) h += `<p class="hint">Mới có ${m.n} + ${p.n} ảnh. Nên đo ít nhất 10 ảnh mỗi cách.</p>`;
  }
  R.innerHTML = h;
}

// ---------- sửa khung ----------
const snap = () => { cur.undo.push(JSON.stringify({ boxes: cur.boxes, stats: cur.stats })); if (cur.undo.length > 100) cur.undo.shift(); };
function changed() { cur.touched = true; save(cur); refresh(); draw(); }
const editable = () => cur && !busy && !cur.done;
function del() { if (!editable() || sel < 0) return; snap(); cur.boxes.splice(sel, 1); cur.stats.del++; sel = -1; changed(); }
function setCls(c) {
  cls = c; $("c0").classList.toggle("on", !c); $("c1").classList.toggle("on", !!c);
  if (editable() && sel >= 0) { const b = cur.boxes[sel]; if (b.c !== c || !b.ok) { snap(); if (b.c !== c) cur.stats.edit++; b.c = c; b.ok = true; changed(); } }
}
function undo() { if (!editable() || !cur.undo.length) return; Object.assign(cur, JSON.parse(cur.undo.pop())); sel = -1; changed(); }
function nextUnsure() { if (!cur) return; const n = cur.boxes.length; for (let i = 1; i <= n; i++) { const j = (sel + i + n) % n; if (!cur.boxes[j].ok) { sel = j; return draw(); } } say("Không còn khung cần kiểm tra."); }
function confirmBox() { if (!editable() || sel < 0) return; if (!cur.boxes[sel].ok) { snap(); cur.boxes[sel].ok = true; changed(); } nextUnsure(); }
function finish() {
  if (!cur || busy) return;
  tick();
  if (cur.done) { cur.done = false; last = performance.now(); save(cur); refresh(); return draw(); }
  cur.done = true; sel = -1; save(cur); refresh(); draw();
  const nx = items.find(i => !i.done && (!measuring || i.measured));
  if (nx) open(nx);
  else if (measuring) { measuring = false; say("Đã đo xong tất cả ảnh. Kết quả ở cột bên phải."); refresh(); }
}
function step(d) { if (busy || !items.length) return; const i = items.indexOf(cur) + d; if (items[i]) open(items[i]); }

// ---------- vẽ ----------
function fit() { if (!cur || !cur.img) return; const W = cv.clientWidth, H = cv.clientHeight, s = Math.min(W / cur.w, H / cur.h); view = { s, x: (W - cur.w * s) / 2, y: (H - cur.h * s) / 2 }; }
function draw() {
  const q = devicePixelRatio || 1, W = cv.clientWidth, H = cv.clientHeight;
  cv.width = W * q; cv.height = H * q; ctx.setTransform(q, 0, 0, q, 0, 0); ctx.clearRect(0, 0, W, H);
  $("empty").hidden = !!items.length; $("empty").style.display = items.length ? "none" : "";
  if (!cur || !cur.img) return;
  ctx.drawImage(cur.img, view.x, view.y, cur.w * view.s, cur.h * view.s);
  const R = b => [view.x + b.x1 * view.s, view.y + b.y1 * view.s, (b.x2 - b.x1) * view.s, (b.y2 - b.y1) * view.s];
  cur.boxes.forEach((b, i) => {
    const r = R(b);
    ctx.lineWidth = i === sel ? 3 : 2; ctx.strokeStyle = COL[b.c]; ctx.setLineDash([]); ctx.strokeRect(...r);
    if (!b.ok) { ctx.strokeStyle = "#ffd60a"; ctx.setLineDash([5, 4]); ctx.strokeRect(...r); }
    ctx.setLineDash([]);
    if (i === sel) {
      ctx.fillStyle = COL[b.c] + "33"; ctx.fillRect(...r);
      ctx.font = "600 13px Segoe UI"; const t = VN[b.c] + (b.conf && !b.ok ? " " + Math.round(b.conf * 100) + "%" : ""), w = ctx.measureText(t).width + 8, y = Math.max(0, r[1] - 20);
      ctx.fillStyle = COL[b.c]; ctx.fillRect(r[0], y, w, 18); ctx.fillStyle = "#111"; ctx.fillText(t, r[0] + 4, y + 13);
      ctx.fillStyle = "#fff"; ctx.lineWidth = 1; ctx.strokeStyle = "#111";
      const z = small(b) ? 2.5 : 4;
      handles(b).forEach(([hx, hy], j) => { if (small(b) && j % 2) return; ctx.fillRect(hx - z, hy - z, 2 * z, 2 * z); ctx.strokeRect(hx - z, hy - z, 2 * z, 2 * z); });
    }
  });
  if (drag && drag.t === "new") { ctx.strokeStyle = COL[cls]; ctx.lineWidth = 2; ctx.strokeRect(...R(norm(drag.a, drag.b))); }
}
const handles = b => { const x = [b.x1, (b.x1 + b.x2) / 2, b.x2].map(v => view.x + v * view.s), y = [b.y1, (b.y1 + b.y2) / 2, b.y2].map(v => view.y + v * view.s); return [[x[0], y[0]], [x[1], y[0]], [x[2], y[0]], [x[2], y[1]], [x[2], y[2]], [x[1], y[2]], [x[0], y[2]], [x[0], y[1]]]; };
// khung nhỏ: chỉ hiện 4 góc, vùng bắt hẹp lại để còn chỗ dời khung
const small = b => Math.min(b.x2 - b.x1, b.y2 - b.y1) * view.s < 40;
const HS = ["x1y1", "y1", "x2y1", "x2", "x2y2", "y2", "x1y2", "x1"];
const norm = (a, b) => ({ x1: Math.min(a.x, b.x), y1: Math.min(a.y, b.y), x2: Math.max(a.x, b.x), y2: Math.max(a.y, b.y) });
const pt = e => { const r = cv.getBoundingClientRect(), sx = e.clientX - r.left, sy = e.clientY - r.top, c = (v, m) => Math.max(0, Math.min(m, v)); return { sx, sy, x: c((sx - view.x) / view.s, cur.w), y: c((sy - view.y) / view.s, cur.h) }; };
const inside = (b, p) => p.x >= b.x1 && p.x <= b.x2 && p.y >= b.y1 && p.y <= b.y2;
cv.addEventListener("pointerdown", e => {
  if (!cur || !cur.img) return;
  cv.focus({ preventScroll: true }); cv.setPointerCapture(e.pointerId);
  const p = pt(e);
  if (e.button === 2 || e.button === 1) { drag = { t: "pan", sx: p.sx, sy: p.sy, vx: view.x, vy: view.y }; return; }
  if (e.button || busy) return;
  if (editable() && sel >= 0) {
    const b = cur.boxes[sel], q = small(b) ? 5 : 8, h = handles(b).findIndex(([x, y], j) => !(small(b) && j % 2) && Math.abs(x - p.sx) < q && Math.abs(y - p.sy) < q);
    if (h >= 0) { drag = { t: "size", h: HS[h], o: { ...b }, a: p, moved: false }; return; }
    if (inside(b, p)) { drag = { t: "move", o: { ...b }, a: p, moved: false }; return; }
  }
  drag = { t: "new", a: p, b: p };
});
cv.addEventListener("pointermove", e => {
  if (!drag || !cur) return;
  const p = pt(e);
  if (drag.t === "pan") { view.x = drag.vx + p.sx - drag.sx; view.y = drag.vy + p.sy - drag.sy; return draw(); }
  if (drag.t === "new") { drag.b = p; return editable() && draw(); }
  if (!drag.moved) { if (Math.hypot(p.sx - drag.a.sx, p.sy - drag.a.sy) < 3) return; snap(); drag.moved = true; cur.stats.edit++; }
  const b = cur.boxes[sel], o = drag.o;
  if (drag.t === "move") {
    const dx = Math.max(-o.x1, Math.min(cur.w - o.x2, p.x - drag.a.x)), dy = Math.max(-o.y1, Math.min(cur.h - o.y2, p.y - drag.a.y));
    Object.assign(b, { x1: o.x1 + dx, x2: o.x2 + dx, y1: o.y1 + dy, y2: o.y2 + dy });
  } else {
    if (drag.h.includes("x1")) b.x1 = Math.min(p.x, o.x2 - 2); if (drag.h.includes("x2")) b.x2 = Math.max(p.x, o.x1 + 2);
    if (drag.h.includes("y1")) b.y1 = Math.min(p.y, o.y2 - 2); if (drag.h.includes("y2")) b.y2 = Math.max(p.y, o.y1 + 2);
  }
  b.ok = true; draw();
});
function endDrag(e) {
  if (!drag || !cur) return; const d = drag; drag = null;
  if (d.t === "new") {
    const p = pt(e);
    if (Math.hypot(p.sx - d.a.sx, p.sy - d.a.sy) < 4) pick(d.a);
    else if (editable()) { const n = norm(d.a, p); if (n.x2 - n.x1 >= 2 && n.y2 - n.y1 >= 2) { snap(); cur.boxes.push({ ...n, c: cls, ok: true, src: 0 }); cur.stats.add++; sel = cur.boxes.length - 1; return changed(); } }
  } else if (d.moved) return changed();
  else if (d.t === "move") pick(d.a);
  draw();
}
// bấm: chọn khung nhỏ nhất chứa điểm; bấm lại thì chuyển sang khung chồng bên dưới
function pick(p) {
  const L = cur.boxes.map((b, i) => [i, (b.x2 - b.x1) * (b.y2 - b.y1)]).filter(([i]) => inside(cur.boxes[i], p)).sort((a, b) => a[1] - b[1]).map(x => x[0]);
  const k = L.indexOf(sel); sel = L.length ? L[(k + 1) % L.length] : -1;
}
cv.addEventListener("pointerup", endDrag);
cv.addEventListener("pointercancel", () => { drag = null; draw(); });
cv.addEventListener("contextmenu", e => e.preventDefault());
cv.addEventListener("wheel", e => {
  if (!cur || !cur.img) return; e.preventDefault();
  const r = cv.getBoundingClientRect(), x = e.clientX - r.left, y = e.clientY - r.top, s = Math.max(.1, Math.min(20, view.s * Math.exp(-e.deltaY * .0015))), k = s / view.s;
  view = { s, x: x - (x - view.x) * k, y: y - (y - view.y) * k }; draw();
}, { passive: false });
document.addEventListener("keydown", e => {
  if (e.target.matches("input") && e.target.type !== "range" || e.altKey || e.metaKey) return;
  const k = e.key.toLowerCase();
  if (e.ctrlKey) { if (k === "z") { e.preventDefault(); undo(); } return; }
  // nút và thanh trượt giữ phím riêng của chúng
  if (e.target.matches("button,input") && ["enter", " ", "tab"].includes(k)) return;
  const f = { delete: del, backspace: del, "1": () => setCls(0), "2": () => setCls(1), tab: nextUnsure, c: confirmBox, a: () => step(-1), d: () => step(1), enter: finish, "0": () => { fit(); draw(); }, escape: () => { sel = -1; drag = null; draw(); } }[k];
  if (f && !(k === "tab" && document.activeElement !== cv) && !(k === "enter" && e.repeat)) { e.preventDefault(); f(); }
});

// ---------- giao diện ----------
function refresh() {
  $("count").textContent = items.length ? `(${items.filter(i => i.done).length}/${items.length} xong)` : "";
  $("list").replaceChildren(...items.map(it => {
    const li = document.createElement("li"), b = document.createElement("button"), n = document.createElement("b"), s = document.createElement("small");
    n.textContent = it.name; n.title = it.name;
    s.textContent = (it.done ? "Xong, " : "") + (it.boxes.length || it.preds || it.done ? it.boxes.length + " khung" : "Chưa gán") + (it.measured ? it.mode === "manual" ? ", vẽ từ đầu" : ", sửa nhãn máy" : "");
    b.className = it === cur ? "on" : ""; b.disabled = busy; b.append(n, s); b.onclick = () => open(it); li.append(b); return li;
  }));
  const has = items.length > 0, B = cur ? cur.boxes : [];
  $("run").disabled = busy || measuring || !has; $("measure").disabled = busy || !has;
  $("measure").textContent = measuring ? "Dừng đo" : "Bắt đầu đo giờ";
  $("cvat").disabled = $("ls").disabled = busy || measuring || !items.some(i => i.preds || i.boxes.length || i.done);
  $("done").disabled = busy || !cur; $("done").textContent = cur && cur.done ? "Sửa lại" : "Xong ảnh này";
  $("prev").disabled = busy || !cur || items.indexOf(cur) < 1; $("next").disabled = busy || !cur || items.indexOf(cur) >= items.length - 1;
  $("mode").textContent = cur && cur.measured ? cur.mode === "manual" ? "Vẽ từ đầu" : "Sửa nhãn máy" : "";
  $("clock").style.display = cur && cur.measured ? "" : "none";
  $("nc").textContent = B.filter(b => b.c === 0).length; $("nt").textContent = B.filter(b => b.c === 1).length; $("nu").textContent = B.filter(b => !b.ok).length;
  $("t0").disabled = $("t1").disabled = busy || measuring;
  showResult();
}
for (const i of [0, 1]) {
  const s = $("t" + i), up = () => $("t" + i + "o").textContent = fmt(+s.value, 2); up();
  s.oninput = () => { up(); items.forEach(it => { if (it.preds && !it.touched && !it.done && !it.measured) { it.boxes = filtered(it.preds); save(it); } }); sel = -1; refresh(); draw(); };
  $("c" + i).onclick = () => setCls(i);
}
$("files").onchange = e => { addFiles([...e.target.files]); e.target.value = ""; };
$("run").onclick = () => { const L = items.filter(i => !i.touched && !i.done && !i.measured); L.length ? predict(L) : say("Mọi ảnh đều đã sửa tay hoặc đã xong."); };
$("measure").onclick = startMeasure; $("done").onclick = finish; $("prev").onclick = () => step(-1); $("next").onclick = () => step(1);
const wrap = $("wrap");
wrap.ondragover = e => { e.preventDefault(); wrap.classList.add("drag"); };
wrap.ondragleave = () => wrap.classList.remove("drag");
wrap.ondrop = e => { e.preventDefault(); wrap.classList.remove("drag"); addFiles([...e.dataTransfer.files]); };
new ResizeObserver(() => { fit(); draw(); }).observe(wrap);

// ---------- xuất ----------
function down(blob, name) { const a = document.createElement("a"); a.href = URL.createObjectURL(blob); a.download = name; a.click(); setTimeout(() => URL.revokeObjectURL(a.href), 5000); }
const labeled = () => items.filter(i => i.preds || i.boxes.length || i.done);
const yolo = it => it.boxes.map(b => [b.c, (b.x1 + b.x2) / 2 / it.w, (b.y1 + b.y2) / 2 / it.h, (b.x2 - b.x1) / it.w, (b.y2 - b.y1) / it.h].map((v, i) => i ? v.toFixed(6) : v).join(" ")).join("\n");
$("cvat").onclick = async () => {
  const z = new JSZip(), L = labeled();
  z.file("obj.names", NAMES.join("\n") + "\n"); z.file("obj.data", "classes = 2\ntrain = data/train.txt\nnames = data/obj.names\nbackup = backup/\n");
  z.file("train.txt", L.map(i => "data/obj_train_data/" + i.name).join("\n") + "\n");
  L.forEach(i => z.file(`obj_train_data/${i.stem}.txt`, yolo(i)));
  down(await z.generateAsync({ type: "blob" }), "nhan_cvat.zip"); say(`Đã tạo nhan_cvat.zip cho ${L.length} ảnh.`);
};
$("ls").onclick = () => {
  const L = labeled().map(i => ({ data: { image: i.name }, predictions: [{ model_version: "v5", result: i.boxes.map(b => ({ from_name: "label", to_name: "image", type: "rectanglelabels", original_width: i.w, original_height: i.h, value: { x: b.x1 / i.w * 100, y: b.y1 / i.h * 100, width: (b.x2 - b.x1) / i.w * 100, height: (b.y2 - b.y1) / i.h * 100, rotation: 0, rectanglelabels: [NAMES[b.c]] } })) }] }));
  down(new Blob([JSON.stringify(L, null, 1)], { type: "application/json" }), "nhan_label_studio.json"); say(`Đã tạo nhan_label_studio.json cho ${L.length} ảnh.`);
};
$("csv").onclick = () => {
  const L = items.filter(i => i.measured && i.done), q = s => '"' + s.replace(/"/g, '""') + '"';
  down(new Blob(["\ufeff" + ["anh,cach,giay,so_khung,them,xoa,sua", ...L.map(i => [q(i.name), i.mode === "manual" ? "ve_tu_dau" : "sua_nhan_may", i.seconds.toFixed(1), i.boxes.length, i.stats.add, i.stats.del, i.stats.edit].join(","))].join("\n")], { type: "text/csv" }), "bang_gio.csv");
};
refresh(); draw();
