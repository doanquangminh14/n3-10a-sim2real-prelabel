"use strict";
// Chạy model YOLO trên trình duyệt, dùng chung cho 2 trang. Trang nào dùng phải có hàm say(chữ, lỗi).
const MODEL = "models/v6.onnx", SIZE = 960, NMS = 0.7, MINCONF = 0.05;
const ORT_DIR = "https://cdn.jsdelivr.net/npm/onnxruntime-web@1.20.1/dist/";
// ---------- model ----------
const sess = {};
let device = "";
function session(path = MODEL) {
  return sess[path] ||= (async () => {
    say("Đang tải model (80 MB, chỉ lần đầu)…");
    const r = await fetch(path);
    if (!r.ok) throw new Error("không tìm thấy " + path);
    const buf = new Uint8Array(await r.arrayBuffer());
    ort.env.wasm.wasmPaths = ORT_DIR;
    ort.env.wasm.numThreads = self.crossOriginIsolated ? Math.min(4, navigator.hardwareConcurrency || 1) : 1;
    if (navigator.gpu) try {
      const s = await ort.InferenceSession.create(buf.slice(), { executionProviders: ["webgpu"] });
      const t = new ort.Tensor("float32", new Float32Array(3 * 64 * 64), [1, 3, 64, 64]);
      await s.run({ [s.inputNames[0]]: t });
      device = "card đồ họa"; return s;
    } catch (e) { console.warn("WebGPU không dùng được, chuyển sang CPU:", e); }
    device = "CPU";
    return ort.InferenceSession.create(buf, { executionProviders: ["wasm"] });
  })().catch(e => { sess[path] = null; throw e; });
}
const iou = (a, b) => {
  const w = Math.min(a.x2, b.x2) - Math.max(a.x1, b.x1), h = Math.min(a.y2, b.y2) - Math.max(a.y1, b.y1);
  if (w <= 0 || h <= 0) return 0;
  return w * h / ((a.x2 - a.x1) * (a.y2 - a.y1) + (b.x2 - b.x1) * (b.y2 - b.y1) - w * h);
};
// Đưa ảnh về cạnh dài 960, đệm xám tới bội số 32 (giống Ultralytics khi chấm điểm)
async function infer(img, path = MODEL) {
  const s = await session(path), w = img.naturalWidth, h = img.naturalHeight, r = SIZE / Math.max(w, h);
  const nw = Math.round(w * r), nh = Math.round(h * r), W = Math.ceil(nw / 32) * 32, H = Math.ceil(nh / 32) * 32;
  const px = Math.floor((W - nw) / 2), py = Math.floor((H - nh) / 2);
  const c = document.createElement("canvas"); c.width = W; c.height = H;
  const g = c.getContext("2d", { willReadFrequently: true });
  g.fillStyle = "rgb(114,114,114)"; g.fillRect(0, 0, W, H); g.drawImage(img, px, py, nw, nh);
  const d = g.getImageData(0, 0, W, H).data, N = W * H, f = new Float32Array(3 * N);
  for (let i = 0; i < N; i++) for (let k = 0; k < 3; k++) f[k * N + i] = d[4 * i + k] / 255;
  const out = (await s.run({ [s.inputNames[0]]: new ort.Tensor("float32", f, [1, 3, H, W]) }))[s.outputNames[0]];
  const a = out.data, n = out.dims[2], bx = [];
  for (let i = 0; i < n; i++) {
    const p0 = a[4 * n + i], p1 = a[5 * n + i], k = p1 > p0 ? 1 : 0, conf = Math.max(p0, p1);
    if (!(conf >= MINCONF)) continue;
    const X = a[i], Y = a[n + i], bw = a[2 * n + i] / 2, bh = a[3 * n + i] / 2, cl = (v, m) => Math.max(0, Math.min(m, v));
    const b = { c: k, conf, x1: cl((X - bw - px) / r, w), y1: cl((Y - bh - py) / r, h), x2: cl((X + bw - px) / r, w), y2: cl((Y + bh - py) / r, h) };
    if (b.x2 - b.x1 > 2 && b.y2 - b.y1 > 2) bx.push(b);
  }
  bx.sort((p, q) => q.conf - p.conf);
  const keep = [];
  for (const b of bx) if (!keep.some(k => k.c === b.c && iou(k, b) > NMS)) keep.push(b);
  return keep.slice(0, 300);
}
