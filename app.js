import { headingLevels, toMarkdown } from "./ocr.js";

const $ = (id) => document.getElementById(id);
const MAX_SIDE = 3000;
const worker = new Worker("worker.js", { type: "module" });
let ready = false;
let job = 0;
let results = [];

function status(text, progress) {
  $("status").textContent = text;
  $("progress").hidden = progress === undefined;
  if (progress !== undefined) $("progress").value = progress;
}

function corners({ cx, cy, w, h, angle }) {
  const [cos, sin] = [Math.cos(angle), Math.sin(angle)];
  return [[-1, -1], [1, -1], [1, 1], [-1, 1]]
    .map(([a, b]) => [cx + (a * w * cos - b * h * sin) / 2, cy + (a * w * sin + b * h * cos) / 2].map((v) => v.toFixed(1)).join())
    .join(" ");
}

function activate(index) {
  document.querySelectorAll(".active").forEach((node) => node.classList.remove("active"));
  results[index]?.item?.classList.add("active");
  results[index]?.shape.classList.add("active");
}

function addLine(index, read) {
  const item = document.createElement("li");
  const text = document.createElement("span");
  text.className = "text";
  text.textContent = read;
  text.contentEditable = "plaintext-only";
  text.spellcheck = false;
  text.addEventListener("focus", () => activate(index));
  item.append(text);
  results[index].item = item;
  $("lines").append(item);
}

/** Hiện tiêu đề to và đậm ngay trên trang, cùng cách đoán với bản Markdown. */
function showHeadings() {
  const shown = results.filter((r) => r.item);
  headingLevels(currentLines()).forEach((level, i) => {
    const text = shown[i].item.querySelector(".text");
    if (!level) return;
    text.setAttribute("role", "heading");
    text.setAttribute("aria-level", level + 1);
    text.classList.add(`level-${level}`);
  });
}

function markDoubtful(index, others) {
  const { item, shape } = results[index];
  results[index].doubtful = true;
  item.classList.add("doubt");
  shape.classList.add("doubt");
  const note = document.createElement("small");
  note.textContent = `Nên xem lại. Cũng có thể là: ${others.map((other) => other || "(trống)").join(" · ")}`;
  item.append(note);
}

async function process(source) {
  const current = ++job;
  document.body.classList.add("busy");
  status("Đang chuẩn bị…", 0);
  try {
    const bitmap = await createImageBitmap(source, { imageOrientation: "from-image" });
    if (current !== job) return;
    const scale = Math.min(1, MAX_SIDE / Math.max(bitmap.width, bitmap.height));
    const canvas = $("page");
    canvas.width = Math.round(bitmap.width * scale);
    canvas.height = Math.round(bitmap.height * scale);
    const context = canvas.getContext("2d", { willReadFrequently: true });
    context.fillStyle = "white";
    context.fillRect(0, 0, canvas.width, canvas.height);
    context.drawImage(bitmap, 0, 0, canvas.width, canvas.height);
    const { data, width, height } = context.getImageData(0, 0, canvas.width, canvas.height);
    results = [];
    $("result").hidden = false;
    $("lines").replaceChildren();
    $("summary").textContent = "";
    $("overlay").setAttribute("viewBox", `0 0 ${width} ${height}`);
    $("overlay").replaceChildren();
    status(ready ? "Đang tìm các dòng chữ…" : "Đang tải model, xong sẽ đọc ngay…", 0);
    worker.postMessage({ job: current, img: { data, width, height, channels: 4 } }, [data.buffer]);
  } catch (error) {
    if (current === job) finish(`Không mở được ảnh này: ${error.message}`);
  }
}

function finish(text) {
  status(text);
  document.body.classList.remove("busy");
}

function showBoxes(boxes) {
  results = boxes.map((box, index) => {
    const shape = document.createElementNS("http://www.w3.org/2000/svg", "polygon");
    shape.setAttribute("points", corners(box));
    shape.addEventListener("click", () => results[index].item?.querySelector(".text").focus());
    $("overlay").append(shape);
    return { box, shape };
  });
}

function showSummary(ms) {
  finish(`Xong trong ${(ms / 1000).toFixed(1).replace(".", ",")} giây.`);
  const shown = results.filter((r) => r.item);
  const doubts = shown.filter((r) => r.doubtful).length;
  $("summary").textContent = shown.length
    ? `${shown.length} dòng, ${doubts ? `${doubts} dòng nên xem lại` : "không có dòng nào bị nghi ngờ"}.`
    : "Không tìm thấy chữ. Hãy thử ảnh rõ và gần hơn.";
}

worker.addEventListener("message", ({ data }) => {
  if (data.type === "ready") {
    ready = true;
    console.info(`Nạp model: ${Math.round(data.ms)} ms`);
    status(job ? "Đang tìm các dòng chữ…" : "Sẵn sàng. Model đã nằm trên máy bạn.", job ? 0 : undefined);
  } else if (data.type === "failed") finish(`Không tải được model: ${data.message}. Hãy tải lại trang.`);
  if (data.job !== job) return;
  if (data.type === "boxes") showBoxes(data.boxes);
  else if (data.type === "line") {
    results[data.index].ink = data.ink;
    if (data.text) addLine(data.index, data.text);
    status(`Đang đọc dòng ${data.index + 1}/${results.length}…`, (data.index + 1) / results.length);
  } else if (data.type === "read") {
    showHeadings();
    console.info(`Hiện hết chữ: ${Math.round(data.ms)} ms`);
  }
  else if (data.type === "checked") {
    if (data.others.length) markDoubtful(data.index, data.others);
    status(`Đã đọc xong. Đang kiểm tra lại dòng ${data.index + 1}/${results.length}…`, (data.index + 1) / results.length);
  } else if (data.type === "done") showSummary(data.ms);
  else if (data.type === "error") finish(`Không đọc được ảnh này: ${data.message}`);
});
worker.addEventListener("error", () => finish("Trình duyệt này không chạy được model. Hãy thử Chrome hoặc Edge bản mới."));

$("file").addEventListener("change", (event) => {
  if (event.target.files[0]) process(event.target.files[0]);
  event.target.value = "";
});
$("sample").addEventListener("click", async () => process(await (await fetch("sample.jpg")).blob()));
document.addEventListener("dragover", (event) => event.preventDefault());
document.addEventListener("drop", (event) => {
  event.preventDefault();
  const file = [...event.dataTransfer.files].find((f) => f.type.startsWith("image/"));
  if (file) process(file);
});
const currentLines = () => results.filter((r) => r.item).map(({ box, ink, item }) => ({ box, ink, text: item.querySelector(".text").textContent }));

function plainText(lines) {
  return lines.map(({ box, text }, i) => (i === 0 ? "" : lines[i - 1].box.row === box.row ? "\t" : "\n") + text).join("");
}

function copyButton(id, format) {
  const button = $(id);
  const label = button.textContent;
  button.addEventListener("click", async () => {
    try {
      await navigator.clipboard.writeText(format(currentLines()));
      button.textContent = "Đã sao chép";
    } catch {
      button.textContent = "Không sao chép được";
    }
    setTimeout(() => (button.textContent = label), 1500);
  });
}
copyButton("copy", plainText);
copyButton("copy-md", toMarkdown);
