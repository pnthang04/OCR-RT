// Chạy đúng phần tìm dòng và đọc dòng của app (web/ocr.js) trên ảnh nguyên tấm.
// Cách dùng: node page_read.mjs <cấu hình.json> <phần> <số phần>
// Cấu hình: { ocr, ort, pages, out, det: {tên: [onnx, tuỳ chọn, [tên bộ đọc]?]}, rec: {tên: [onnx, bộ chữ]} }.
// `pages`: [{ name, ppm, lines: [{ points: [[x, y], ...], text }] }], ảnh ở dạng PPM (P6). Không có `lines` thì đọc mọi khung và dựng thêm Markdown.
import { readFileSync, writeFileSync } from "node:fs";
import { createRequire } from "node:module";
import { pathToFileURL } from "node:url";

const config = JSON.parse(readFileSync(process.argv[2], "utf8"));
const [part, parts] = process.argv.slice(3).map(Number);
const ort = createRequire(import.meta.url)(config.ort);
const { DET, Reader, cropLine, detInput, findBoxes, inkDensity, minAreaRect, toMarkdown } = await import(pathToFileURL(config.ocr).href);

function readPpm(path) {
  const file = readFileSync(path);
  const [header, width, height] = /^P6\s+(\d+)\s+(\d+)\s+255\s/.exec(file.subarray(0, 40).toString("latin1"));
  return { data: file.subarray(header.length), width: +width, height: +height, channels: 3 };
}

const options = { intraOpNumThreads: 1, logSeverityLevel: 3 };
const open = (path) => ort.InferenceSession.create(path, options);
const finders = {};
for (const [name, [path, changes]] of Object.entries(config.det)) {
  const reader = new Reader(ort, await open(path));
  finders[name] = async (image) => {
    const out = await reader.run(reader.det, detInput(image));
    return findBoxes(out.data, out.dims[3], out.dims[2], image.width, image.height, { ...DET, ...changes });
  };
}
const readers = {};
for (const [name, [path, dict]] of Object.entries(config.rec)) {
  const chars = readFileSync(dict, "utf8").replace(/\r/g, "").replace(/\n$/, "").split("\n");
  readers[name] = new Reader(ort, null, await open(path), chars);
}

async function readAll(image, box, names = Object.keys(readers)) {
  const line = cropLine(image, box);
  const texts = {};
  for (const name of names) texts[name] = await readers[name].read(line);
  box.ink = inkDensity(line);
  return texts;
}

/** Khung có chạm vào vùng quanh một dòng có nhãn không; khung ở xa thì khỏi đọc cho nhanh. */
function near(box, lines) {
  const reach = (box.w + box.h) / 2;
  return lines.some(({ points }) => {
    const [xs, ys] = [points.map((p) => p[0]), points.map((p) => p[1])];
    return box.cx + reach > Math.min(...xs) && box.cx - reach < Math.max(...xs) && box.cy + reach > Math.min(...ys) && box.cy - reach < Math.max(...ys);
  });
}

const pages = [];
for (const [index, page] of JSON.parse(readFileSync(config.pages, "utf8")).entries()) {
  if (index % parts !== part) continue;
  const image = readPpm(page.ppm);
  const found = {};
  for (const [name, finder] of Object.entries(finders)) {
    const started = performance.now();
    const boxes = await finder(image);
    const ms = performance.now() - started;
    const names = config.det[name][2] ?? Object.keys(readers);
    for (const box of boxes) if (!page.lines || near(box, page.lines)) box.texts = await readAll(image, box, names);
    found[name] = { ms, totalMs: performance.now() - started, boxes };
    if (!page.lines) found[name].markdown = Object.fromEntries(names.map((n) => [n, toMarkdown(boxes.map((box) => ({ box, text: box.texts[n], ink: box.ink })))]));
  }
  // Đọc trên khung do người khoanh, để tách lỗi tìm dòng khỏi lỗi đọc chữ.
  const lines = [];
  for (const line of page.lines ?? []) lines.push({ ...line, texts: await readAll(image, minAreaRect(line.points.map((p) => [...p]))) });
  pages.push({ name: page.name, width: image.width, height: image.height, lines, found });
}
writeFileSync(`${config.out}.${part}.json`, JSON.stringify(pages));
