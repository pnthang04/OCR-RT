// Chạy model ở luồng riêng để trang không bị đứng khi nạp model hay đọc ảnh.
import * as ort from "https://cdn.jsdelivr.net/npm/onnxruntime-web@1.31.1/dist/ort.wasm.min.mjs";
import { cropLine, Reader } from "./ocr.js";

ort.env.wasm.wasmPaths = "https://cdn.jsdelivr.net/npm/onnxruntime-web@1.31.1/dist/";
ort.env.wasm.numThreads = 1; // GitHub Pages không bật được chế độ nhiều luồng

const started = performance.now();
const loading = Reader.load(ort, "models");
loading.then(
  () => postMessage({ type: "ready", ms: performance.now() - started }),
  (error) => postMessage({ type: "failed", message: error.message }),
);

let latest = 0;
const breathe = () => new Promise((resolve) => setTimeout(resolve));

addEventListener("message", async ({ data: { job, img } }) => {
  latest = job;
  try {
    const reader = await loading;
    if (job !== latest) return;
    const begin = performance.now();
    const boxes = await reader.detect(img);
    postMessage({ type: "boxes", job, boxes });
    for (let index = 0; index < boxes.length; index++) {
      await breathe(); // nhường chỗ để nhận ảnh mới
      if (job !== latest) return;
      postMessage({ type: "line", job, index, read: await reader.readLine(cropLine(img, boxes[index])) });
    }
    postMessage({ type: "done", job, ms: performance.now() - begin });
  } catch (error) {
    postMessage({ type: "error", job, message: error.message });
  }
});
