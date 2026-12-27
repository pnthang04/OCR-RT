// Đọc chữ tiếng Việt trong trình duyệt: tìm dòng (DB) -> đọc dòng (CTC) -> đọc lại 4 lần để tìm chỗ nghi sai.
// Ảnh ở đây là { data: Uint8, width, height, channels }; phần tính toán không phụ thuộc DOM để kiểm thử được bằng Node.

export const DET = { maxSide: 1536, thresh: 0.2, boxThresh: 0.4, unclip: 1.4, minSize: 3 };
export const REC_HEIGHT = 48;
const DET_MEAN = [0.485, 0.456, 0.406];
const DET_STD = [0.229, 0.224, 0.225];

const clamp = (v, lo, hi) => (v < lo ? lo : v > hi ? hi : v);

/** Thu phóng song tuyến tính, cùng quy ước tâm điểm ảnh với cv2.INTER_LINEAR. */
export function resize(img, width, height) {
  const { data, width: w, height: h, channels: c } = img;
  const out = new Uint8ClampedArray(width * height * c);
  const xs = new Int32Array(width);
  const fx = new Float32Array(width);
  for (let x = 0; x < width; x++) {
    const s = clamp(((x + 0.5) * w) / width - 0.5, 0, w - 1);
    xs[x] = Math.min(Math.floor(s), Math.max(0, w - 2));
    fx[x] = s - xs[x];
  }
  for (let y = 0; y < height; y++) {
    const s = clamp(((y + 0.5) * h) / height - 0.5, 0, h - 1);
    const y0 = Math.min(Math.floor(s), Math.max(0, h - 2));
    const fy = s - y0;
    const row0 = y0 * w * c;
    const row1 = Math.min(y0 + 1, h - 1) * w * c;
    for (let x = 0; x < width; x++) {
      const a = xs[x] * c;
      const b = Math.min(xs[x] + 1, w - 1) * c;
      for (let k = 0; k < c; k++) {
        const top = data[row0 + a + k] * (1 - fx[x]) + data[row0 + b + k] * fx[x];
        const bottom = data[row1 + a + k] * (1 - fx[x]) + data[row1 + b + k] * fx[x];
        out[(y * width + x) * c + k] = top * (1 - fy) + bottom * fy;
      }
    }
  }
  return { data: out, width, height, channels: c };
}

/** Nới viền bằng cách lặp lại điểm ảnh ở mép. */
export function padReplicate(img, padX, padY) {
  const { data, width: w, height: h, channels: c } = img;
  const width = w + 2 * padX;
  const height = h + 2 * padY;
  const out = new Uint8ClampedArray(width * height * c);
  for (let y = 0; y < height; y++) {
    const sy = clamp(y - padY, 0, h - 1);
    for (let x = 0; x < width; x++) {
      const s = (sy * w + clamp(x - padX, 0, w - 1)) * c;
      for (let k = 0; k < c; k++) out[(y * width + x) * c + k] = data[s + k];
    }
  }
  return { data: out, width, height, channels: c };
}

export function blur(img, sigma) {
  const { data, width: w, height: h, channels: c } = img;
  const r = Math.max(1, Math.ceil(sigma * 3));
  const kernel = Array.from({ length: 2 * r + 1 }, (_, i) => Math.exp(-((i - r) ** 2) / (2 * sigma * sigma)));
  const sum = kernel.reduce((a, b) => a + b, 0);
  const pass = (src, dx, dy) => {
    const out = new Float32Array(src.length);
    for (let y = 0; y < h; y++)
      for (let x = 0; x < w; x++)
        for (let k = 0; k < c; k++) {
          let v = 0;
          for (let i = -r; i <= r; i++)
            v += kernel[i + r] * src[(clamp(y + i * dy, 0, h - 1) * w + clamp(x + i * dx, 0, w - 1)) * c + k];
          out[(y * w + x) * c + k] = v / sum;
        }
    return out;
  };
  return { data: Uint8ClampedArray.from(pass(pass(data, 1, 0), 0, 1)), width: w, height: h, channels: c };
}

/** Bốn cách nhìn cùng một dòng chữ, giống benchmarks/reread_test.py. */
export function lineViews(line) {
  const { width: w, height: h } = line;
  return [
    line,
    resize(line, Math.max(8, Math.floor(w * 0.92)), h),
    padReplicate(line, Math.floor(h / 8), Math.max(1, Math.floor(h / 14))),
    blur(line, Math.max(0.5, h / 70)),
  ];
}

/** RGB(A) -> tensor BGR dạng CHW. */
function toTensor(img, normalize) {
  const { data, width, height, channels: c } = img;
  const n = width * height;
  const out = new Float32Array(3 * n);
  for (let i = 0; i < n; i++)
    for (let k = 0; k < 3; k++) out[k * n + i] = normalize(data[i * c + 2 - k] / 255, k);
  return out;
}

export function recInput(line) {
  const width = clamp(Math.round((line.width * REC_HEIGHT) / line.height), 16, 3200);
  const img = resize(line, width, REC_HEIGHT);
  return { data: toTensor(img, (v) => (v - 0.5) / 0.5), dims: [1, 3, REC_HEIGHT, width] };
}

export function detInput(img, maxSide = DET.maxSide) {
  const scale = Math.min(1, maxSide / Math.max(img.width, img.height));
  const round32 = (v) => Math.max(32, Math.round((v * scale) / 32) * 32);
  const width = round32(img.width);
  const height = round32(img.height);
  const small = resize(img, width, height);
  return { data: toTensor(small, (v, k) => (v - DET_MEAN[k]) / DET_STD[k]), dims: [1, 3, height, width] };
}

/** Giải mã CTC: bỏ ký tự lặp và ô trống. Lớp cuối cùng là dấu cách. */
export function ctcDecode(probs, steps, classes, chars) {
  let text = "";
  let last = 0;
  let sum = 0;
  let count = 0;
  for (let t = 0; t < steps; t++) {
    let best = 0;
    for (let k = 1; k < classes; k++) if (probs[t * classes + k] > probs[t * classes + best]) best = k;
    if (best && best !== last) {
      text += best - 1 < chars.length ? chars[best - 1] : " ";
      sum += probs[t * classes + best];
      count++;
    }
    last = best;
  }
  return { text: text.normalize("NFC").replace(/\s+/g, " ").trim(), confidence: count ? sum / count : 0 };
}

function convexHull(points) {
  points.sort((a, b) => a[0] - b[0] || a[1] - b[1]);
  const cross = (o, a, b) => (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0]);
  const half = (list) => {
    const out = [];
    for (const p of list) {
      while (out.length > 1 && cross(out[out.length - 2], out[out.length - 1], p) <= 0) out.pop();
      out.push(p);
    }
    out.pop();
    return out;
  };
  return points.length < 3 ? points : [...half(points), ...half([...points].reverse())];
}

/** Hình chữ nhật nhỏ nhất bao các điểm: tâm, rộng, cao, góc nghiêng trong khoảng ±45 độ. */
export function minAreaRect(points) {
  const hull = convexHull(points);
  let best = null;
  for (let i = 0; i < hull.length; i++) {
    const [p, q] = [hull[i], hull[(i + 1) % hull.length]];
    const angle = Math.atan2(q[1] - p[1], q[0] - p[0]);
    const [cos, sin] = [Math.cos(angle), Math.sin(angle)];
    let [x0, x1, y0, y1] = [Infinity, -Infinity, Infinity, -Infinity];
    for (const [x, y] of hull) {
      const u = x * cos + y * sin;
      const v = -x * sin + y * cos;
      x0 = Math.min(x0, u);
      x1 = Math.max(x1, u);
      y0 = Math.min(y0, v);
      y1 = Math.max(y1, v);
    }
    const area = (x1 - x0) * (y1 - y0);
    if (!best || area < best.area) {
      const [u, v] = [(x0 + x1) / 2, (y0 + y1) / 2];
      best = { area, cx: u * cos - v * sin, cy: u * sin + v * cos, w: x1 - x0, h: y1 - y0, angle };
    }
  }
  if (!best) return null;
  while (best.angle > Math.PI / 4) {
    best.angle -= Math.PI / 2;
    [best.w, best.h] = [best.h, best.w];
  }
  while (best.angle <= -Math.PI / 4) {
    best.angle += Math.PI / 2;
    [best.w, best.h] = [best.h, best.w];
  }
  return best;
}

/** Bản đồ xác suất của bộ tìm dòng -> các khung chữ theo tọa độ ảnh gốc. */
export function findBoxes(prob, width, height, imgWidth, imgHeight, options = DET) {
  const seen = new Uint8Array(width * height);
  const sx = imgWidth / width;
  const sy = imgHeight / height;
  const boxes = [];
  const stack = [];
  for (let start = 0; start < prob.length; start++) {
    if (seen[start] || prob[start] <= options.thresh) continue;
    stack.push(start);
    seen[start] = 1;
    const edge = [];
    let sum = 0;
    let count = 0;
    while (stack.length) {
      const i = stack.pop();
      const x = i % width;
      const y = (i - x) / width;
      sum += prob[i];
      count++;
      let border = x === 0 || y === 0 || x === width - 1 || y === height - 1;
      for (let dy = -1; dy <= 1; dy++)
        for (let dx = -1; dx <= 1; dx++) {
          const nx = x + dx;
          const ny = y + dy;
          if (nx < 0 || ny < 0 || nx >= width || ny >= height) continue;
          const j = ny * width + nx;
          if (prob[j] <= options.thresh) border = true;
          else if (!seen[j]) {
            seen[j] = 1;
            stack.push(j);
          }
        }
      if (border) edge.push([x * sx, y * sy], [(x + 1) * sx, y * sy], [x * sx, (y + 1) * sy], [(x + 1) * sx, (y + 1) * sy]);
    }
    if (sum / count < options.boxThresh) continue;
    const rect = minAreaRect(edge);
    if (!rect || Math.min(rect.w / sx, rect.h / sy) < options.minSize) continue;
    const grow = (rect.w * rect.h * options.unclip) / (2 * (rect.w + rect.h));
    boxes.push({ cx: rect.cx, cy: rect.cy, w: rect.w + 2 * grow, h: rect.h + 2 * grow, angle: rect.angle, score: sum / count });
  }
  return sortBoxes(boxes);
}

/** Xếp theo thứ tự đọc: gom các khung cùng hàng, rồi trái sang phải. Mỗi khung có thêm số hàng. */
export function sortBoxes(boxes) {
  const rows = [];
  for (const box of [...boxes].sort((a, b) => a.cy - b.cy)) {
    const row = rows.find((r) => Math.abs(r.cy - box.cy) < 0.5 * Math.min(r.h, box.h));
    if (row) {
      row.items.push(box);
      row.cy = row.items.reduce((s, b) => s + b.cy, 0) / row.items.length;
    } else rows.push({ cy: box.cy, h: box.h, items: [box] });
  }
  rows.sort((a, b) => a.cy - b.cy);
  return rows.flatMap((row, index) => row.items.sort((a, b) => a.cx - b.cx).map((box) => ({ ...box, row: index })));
}

/** Cắt một khung nghiêng ra thành ảnh dòng chữ nằm ngang. */
export function cropLine(img, box) {
  const vertical = box.h > 2.5 * box.w;
  const w = Math.max(4, Math.round(vertical ? box.h : box.w));
  const h = Math.max(4, Math.round(vertical ? box.w : box.h));
  const angle = box.angle + (vertical ? -Math.PI / 2 : 0);
  const [cos, sin] = [Math.cos(angle), Math.sin(angle)];
  const { data, width, height, channels: c } = img;
  const out = new Uint8ClampedArray(w * h * 3);
  for (let y = 0; y < h; y++)
    for (let x = 0; x < w; x++) {
      const u = x + 0.5 - w / 2;
      const v = y + 0.5 - h / 2;
      const px = clamp(box.cx + u * cos - v * sin - 0.5, 0, width - 1);
      const py = clamp(box.cy + u * sin + v * cos - 0.5, 0, height - 1);
      const [x0, y0] = [Math.floor(px), Math.floor(py)];
      const [x1, y1] = [Math.min(x0 + 1, width - 1), Math.min(y0 + 1, height - 1)];
      const [fx, fy] = [px - x0, py - y0];
      for (let k = 0; k < 3; k++)
        out[(y * w + x) * 3 + k] =
          (data[(y0 * width + x0) * c + k] * (1 - fx) + data[(y0 * width + x1) * c + k] * fx) * (1 - fy) +
          (data[(y1 * width + x0) * c + k] * (1 - fx) + data[(y1 * width + x1) * c + k] * fx) * fy;
    }
  return { data: out, width: w, height: h, channels: 3 };
}

/** Bỏ dấu câu cuối dòng khi so các lần đọc, giống lúc đánh giá. */
export const trimEnd = (text) => text.replace(/[\s.,;:!?…]+$/u, "");

export class Reader {
  constructor(ort, det, rec, chars) {
    Object.assign(this, { ort, det, rec, chars });
  }

  static async load(ort, base) {
    const get = async (name) => {
      const response = await fetch(`${base}/${name}`);
      if (!response.ok) throw new Error(`Không tải được ${name} (${response.status})`);
      return response;
    };
    const [det, rec, dict] = await Promise.all([
      get("det.onnx").then((r) => r.arrayBuffer()),
      get("rec.onnx").then((r) => r.arrayBuffer()),
      get("dict.txt").then((r) => r.text()),
    ]);
    const options = { executionProviders: ["wasm"], graphOptimizationLevel: "all", logSeverityLevel: 3 };
    const chars = dict.replace(/\r/g, "").replace(/\n$/, "").split("\n");
    return new Reader(ort, await ort.InferenceSession.create(det, options), await ort.InferenceSession.create(rec, options), chars);
  }

  async run(session, input) {
    const tensor = new this.ort.Tensor("float32", input.data, input.dims);
    const result = await session.run({ [session.inputNames[0]]: tensor });
    return result[session.outputNames[0]];
  }

  async detect(img) {
    const input = detInput(img);
    const out = await this.run(this.det, input);
    return findBoxes(out.data, out.dims[3], out.dims[2], img.width, img.height);
  }

  async readOnce(line) {
    const out = await this.run(this.rec, recInput(line));
    return ctcDecode(out.data, out.dims[1], out.dims[2], this.chars);
  }

  /** Đọc một dòng; `others` là các cách đọc khác nhau khi đọc lại. Có cách đọc khác thì đáng xem lại. */
  async readLine(line, check = true) {
    const [first, ...rest] = check ? lineViews(line) : [line];
    const main = await this.readOnce(first);
    const others = new Set();
    for (const view of rest) {
      const { text } = await this.readOnce(view);
      if (trimEnd(text) !== trimEnd(main.text)) others.add(text);
    }
    return { ...main, others: [...others], doubtful: others.size > 0 };
  }
}

const BULLET = /^[-–—•+*]\s*/u;
const SECTION = /^(?:(?:PHẦN|CHƯƠNG|MỤC|Phần|Chương|Mục|Điều)\s+[\dIVXLC]+|[IVXLC]+[.)]|\d+(?:\.\d+)*[.)])\s*\S/u;

/**
 * Dựng Markdown từ các dòng đã đọc, chỉ dựa vào vị trí, cỡ chữ và cách đánh số. Đây là phỏng đoán:
 * chưa dựng lại bảng, và dòng nhiều cột chỉ được nối bằng khoảng trắng.
 * `lines`: [{ box, text }] theo thứ tự đọc.
 */
export function toMarkdown(lines) {
  const rows = [];
  for (const { box, text } of lines) {
    if (!text.trim()) continue;
    const half = (box.w * Math.cos(box.angle)) / 2;
    const part = { left: box.cx - half, right: box.cx + half, height: box.h, text: text.trim() };
    const last = rows[rows.length - 1];
    if (last && last.id === box.row) {
      last.right = part.right;
      last.text += ` ${part.text}`;
      last.parts++;
    } else rows.push({ ...part, id: box.row, parts: 1 });
  }
  if (!rows.length) return "";
  const pageLeft = Math.min(...rows.map((r) => r.left));
  const pageRight = Math.max(...rows.map((r) => r.right));
  const pageWidth = pageRight - pageLeft;
  const typical = rows.map((r) => r.height).sort((a, b) => a - b)[Math.floor(rows.length / 2)];
  const blocks = [];
  let open = null; // dòng trước, nếu đoạn hoặc mục của nó có thể còn tiếp
  let hasTitle = false;
  for (const row of rows) {
    const letters = row.text.replace(/[^\p{L}]/gu, "");
    const upper = letters.length > 2 && letters === letters.toLocaleUpperCase("vi");
    const centered =
      row.parts === 1 && row.left - pageLeft > 0.1 * pageWidth && Math.abs(row.left - pageLeft - (pageRight - row.right)) < 0.12 * pageWidth;
    const section = SECTION.test(row.text) && row.text.length <= 80 && !/[;,.]$/.test(row.text);
    const lower = /^\p{Ll}/u.test(row.text);
    const continues =
      open &&
      !centered &&
      row.left - pageLeft < 0.3 * pageWidth && // khối chữ ký bên phải giữ từng dòng
      Math.abs(row.left - open.left) < 0.08 * pageWidth &&
      (open.right > pageRight - 0.12 * pageWidth || (lower && open.right > pageRight - 0.35 * pageWidth && !/[.!?]$/.test(open.text)));
    const big = row.parts === 1 && row.height > 1.35 * typical && letters.length > 2 && row.text.length <= 80 && !/[;,.]$/.test(row.text);
    if ((centered && upper) || big) {
      blocks.push(`${hasTitle ? "##" : "#"} ${row.text}`);
      hasTitle = true;
      open = null;
    } else if (section) {
      blocks.push(`${hasTitle ? "###" : "##"} ${row.text}`);
      open = null;
    } else if (BULLET.test(row.text)) {
      const item = `- ${row.text.replace(BULLET, "")}`;
      if (blocks.length && blocks[blocks.length - 1].startsWith("- ")) blocks[blocks.length - 1] += `\n${item}`;
      else blocks.push(item);
      open = row;
    } else {
      if (continues) blocks[blocks.length - 1] += ` ${row.text}`;
      else blocks.push(row.text);
      open = centered ? null : row;
    }
    if (/[;:]$/.test(row.text)) open = null;
  }
  return `${blocks.join("\n\n")}\n`;
}
