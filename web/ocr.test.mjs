import assert from "node:assert/strict";
import { test } from "node:test";
import { cropLine, ctcDecode, findBoxes, lineViews, minAreaRect, resize, sortBoxes, toMarkdown, trimEnd } from "./ocr.js";

test("ctcDecode bỏ ô trống, ký tự lặp và hiểu dấu cách", () => {
  const path = [1, 1, 0, 1, 2, 3, 3, 0];
  const probs = new Float32Array(path.length * 4).fill(0.1);
  path.forEach((k, t) => (probs[t * 4 + k] = 0.9));
  const { text, confidence } = ctcDecode(probs, path.length, 4, ["ế", "b"]);
  assert.equal(text, "ếếb");
  assert.ok(Math.abs(confidence - 0.9) < 1e-6);
});

test("findBoxes trả về một khung cho mỗi dòng, theo thứ tự đọc", () => {
  const [w, h] = [200, 100];
  const prob = new Float32Array(w * h);
  const fill = (x0, y0, x1, y1) => {
    for (let y = y0; y < y1; y++) for (let x = x0; x < x1; x++) prob[y * w + x] = 0.9;
  };
  fill(20, 60, 180, 70);
  fill(110, 20, 190, 30);
  fill(10, 21, 90, 31);
  const boxes = findBoxes(prob, w, h, 400, 200);
  assert.equal(boxes.length, 3);
  assert.deepEqual(boxes.map((b) => b.row), [0, 0, 1]);
  assert.ok(boxes[0].cx < boxes[1].cx);
  assert.ok(Math.abs(boxes[2].cx - 200) < 2 && Math.abs(boxes[2].cy - 130) < 2);
  assert.ok(boxes[2].w > 320 && boxes[2].h > 20);
});

test("minAreaRect tìm đúng góc nghiêng", () => {
  const angle = 0.2;
  const corner = (u, v) => [100 + u * Math.cos(angle) - v * Math.sin(angle), 50 + u * Math.sin(angle) + v * Math.cos(angle)];
  const rect = minAreaRect([corner(-40, -5), corner(40, -5), corner(40, 5), corner(-40, 5)]);
  assert.ok(Math.abs(rect.angle - angle) < 1e-6);
  assert.ok(Math.abs(rect.w - 80) < 1e-6 && Math.abs(rect.h - 10) < 1e-6);
});

test("cropLine lấy đúng vùng ảnh, resize giữ màu đồng nhất", () => {
  const img = { data: new Uint8ClampedArray(60 * 40 * 4).fill(255), width: 60, height: 40, channels: 4 };
  for (let y = 10; y < 20; y++) for (let x = 5; x < 45; x++) img.data[(y * 60 + x) * 4] = 7;
  const line = cropLine(img, { cx: 25, cy: 15, w: 40, h: 10, angle: 0 });
  assert.deepEqual([line.width, line.height], [40, 10]);
  assert.ok(line.data.every((v, i) => v === (i % 3 ? 255 : 7)));
  assert.ok(resize(line, 13, 48).data.every((v, i) => v === (i % 3 ? 255 : 7)));
  assert.equal(lineViews(line).length, 4);
});

test("sortBoxes không gộp hai hàng gần nhau, trimEnd bỏ dấu câu cuối", () => {
  const rows = sortBoxes([{ cx: 5, cy: 30, h: 20, w: 9 }, { cx: 5, cy: 10, h: 20, w: 9 }]).map((b) => b.row);
  assert.deepEqual(rows, [0, 1]);
  assert.equal(trimEnd("thuộc. ;"), "thuộc");
});

test("toMarkdown nhận ra tiêu đề, mục, gạch đầu dòng và nối đoạn", () => {
  const line = (row, left, right, text) => ({ text, box: { row, cx: (left + right) / 2, w: right - left, h: 30, angle: 0 } });
  const lines = [
    line(0, 300, 700, "THÔNG BÁO"),
    line(1, 100, 890, "Thư viện tổ chức ngày hội đọc"),
    line(2, 100, 400, "sách năm nay."),
    line(3, 100, 400, "1. Thời gian"),
    line(4, 100, 900, "- Từ 8 giờ;"),
    line(5, 100, 500, "- Tại sân."),
    line(6, 100, 780, "Mỗi gia đình"),
    line(7, 102, 500, "được mượn 6 quyển."),
    line(8, 550, 900, "Ngày 20 tháng 02"),
    line(9, 600, 850, "Ban tổ chức"),
  ];
  assert.equal(
    toMarkdown(lines),
    "# THÔNG BÁO\n\nThư viện tổ chức ngày hội đọc sách năm nay.\n\n### 1. Thời gian\n\n- Từ 8 giờ;\n- Tại sân.\n\nMỗi gia đình được mượn 6 quyển.\n\nNgày 20 tháng 02\n\nBan tổ chức\n",
  );
  assert.equal(toMarkdown([]), "");
  const big = line(0, 100, 600, "Hướng dẫn sử dụng");
  big.box.h = 48;
  assert.equal(toMarkdown([big, line(1, 100, 900, "Đọc kỹ trước khi dùng."), line(2, 100, 400, "Xin cảm ơn.")]).split("\n")[0], "# Hướng dẫn sử dụng");
});
