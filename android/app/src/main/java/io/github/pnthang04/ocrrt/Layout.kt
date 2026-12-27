package io.github.pnthang04.ocrrt

import java.util.Locale
import kotlin.math.PI
import kotlin.math.abs
import kotlin.math.atan2
import kotlin.math.cos
import kotlin.math.max
import kotlin.math.min
import kotlin.math.sin

/** Khung một dòng chữ theo tọa độ ảnh gốc. `row` là số hàng, các khung cùng hàng có cùng số. */
data class Box(val cx: Double, val cy: Double, val w: Double, val h: Double, val angle: Double = 0.0, val row: Int = 0)

private class Point(val x: Double, val y: Double)

private fun convexHull(points: List<Point>): List<Point> {
    if (points.size < 3) return points
    val sorted = points.sortedWith(compareBy({ it.x }, { it.y }))
    fun half(list: List<Point>): List<Point> {
        val out = ArrayList<Point>()
        for (p in list) {
            while (out.size > 1) {
                val o = out[out.size - 2]
                val a = out[out.size - 1]
                if ((a.x - o.x) * (p.y - o.y) - (a.y - o.y) * (p.x - o.x) > 0) break
                out.removeAt(out.size - 1)
            }
            out.add(p)
        }
        out.removeAt(out.size - 1)
        return out
    }
    return half(sorted) + half(sorted.reversed())
}

/** Hình chữ nhật nhỏ nhất bao các điểm (x, y xen kẽ), góc nghiêng trong khoảng ±45 độ. */
fun minAreaRect(xy: List<Double>): Box? {
    val hull = convexHull(List(xy.size / 2) { Point(xy[2 * it], xy[2 * it + 1]) })
    var best: Box? = null
    for (i in hull.indices) {
        val p = hull[i]
        val q = hull[(i + 1) % hull.size]
        val angle = atan2(q.y - p.y, q.x - p.x)
        val c = cos(angle)
        val s = sin(angle)
        val u0 = hull.minOf { it.x * c + it.y * s }
        val u1 = hull.maxOf { it.x * c + it.y * s }
        val v0 = hull.minOf { -it.x * s + it.y * c }
        val v1 = hull.maxOf { -it.x * s + it.y * c }
        if (best == null || (u1 - u0) * (v1 - v0) < best.w * best.h) {
            val u = (u0 + u1) / 2
            val v = (v0 + v1) / 2
            best = Box(u * c - v * s, u * s + v * c, u1 - u0, v1 - v0, angle)
        }
    }
    var box = best ?: return null
    while (box.angle > PI / 4) box = box.copy(w = box.h, h = box.w, angle = box.angle - PI / 2)
    while (box.angle <= -PI / 4) box = box.copy(w = box.h, h = box.w, angle = box.angle + PI / 2)
    return box
}

private const val THRESH = 0.2f
private const val BOX_THRESH = 0.4
private const val UNCLIP = 1.4
private const val MIN_SIZE = 3

/** Bản đồ xác suất của bộ tìm dòng -> các khung chữ theo tọa độ ảnh gốc. */
fun findBoxes(prob: FloatArray, width: Int, height: Int, imgWidth: Int, imgHeight: Int): List<Box> {
    val seen = BooleanArray(width * height)
    val sx = imgWidth.toDouble() / width
    val sy = imgHeight.toDouble() / height
    val boxes = ArrayList<Box>()
    val stack = IntArray(width * height)
    for (start in 0 until width * height) {
        if (seen[start] || prob[start] <= THRESH) continue
        var top = 0
        stack[top++] = start
        seen[start] = true
        val edge = ArrayList<Double>()
        var sum = 0.0
        var count = 0
        while (top > 0) {
            val i = stack[--top]
            val x = i % width
            val y = i / width
            sum += prob[i]
            count++
            var border = x == 0 || y == 0 || x == width - 1 || y == height - 1
            for (ny in max(0, y - 1)..min(height - 1, y + 1)) for (nx in max(0, x - 1)..min(width - 1, x + 1)) {
                val j = ny * width + nx
                if (prob[j] <= THRESH) {
                    border = true
                } else if (!seen[j]) {
                    seen[j] = true
                    stack[top++] = j
                }
            }
            if (border) for (dy in 0..1) for (dx in 0..1) {
                edge.add((x + dx) * sx)
                edge.add((y + dy) * sy)
            }
        }
        if (sum / count < BOX_THRESH) continue
        val rect = minAreaRect(edge) ?: continue
        if (min(rect.w / sx, rect.h / sy) < MIN_SIZE) continue
        val grow = rect.w * rect.h * UNCLIP / (2 * (rect.w + rect.h))
        boxes.add(rect.copy(w = rect.w + 2 * grow, h = rect.h + 2 * grow))
    }
    return sortBoxes(boxes)
}

/** Xếp theo thứ tự đọc: gom các khung cùng hàng, rồi trái sang phải. */
fun sortBoxes(boxes: List<Box>): List<Box> {
    class Row(var cy: Double, val h: Double, val items: MutableList<Box>)

    val rows = ArrayList<Row>()
    for (box in boxes.sortedBy { it.cy }) {
        val row = rows.firstOrNull { abs(it.cy - box.cy) < 0.5 * min(it.h, box.h) }
        if (row == null) {
            rows.add(Row(box.cy, box.h, mutableListOf(box)))
        } else {
            row.items.add(box)
            row.cy = row.items.sumOf { it.cy } / row.items.size
        }
    }
    return rows.sortedBy { it.cy }.flatMapIndexed { index, row -> row.items.sortedBy { it.cx }.map { it.copy(row = index) } }
}

/** Một dòng đã đọc, dùng khi xuất chữ. */
data class TextLine(val box: Box, val text: String)

fun toPlainText(lines: List<TextLine>): String = buildString {
    lines.forEachIndexed { i, line ->
        if (i > 0) append(if (lines[i - 1].box.row == line.box.row) '\t' else '\n')
        append(line.text)
    }
}

private val BULLET = Regex("^[-–—•+*]\\s*")
private val SECTION =
    Regex("^(?:(?:PHẦN|CHƯƠNG|MỤC|Phần|Chương|Mục|Điều)\\s+[\\dIVXLC]+|[IVXLC]+[.)]|\\d+(?:\\.\\d+)*[.)])\\s*\\S")

private class TextRow(val id: Int, val left: Double, var right: Double, val height: Double, var text: String, var parts: Int = 1)

/** Dựng Markdown từ vị trí, cỡ chữ và cách đánh số, cùng luật với web/ocr.js. Đây là phỏng đoán, chưa dựng lại bảng. */
fun toMarkdown(lines: List<TextLine>): String {
    val rows = ArrayList<TextRow>()
    for ((box, raw) in lines) {
        val text = raw.trim()
        if (text.isEmpty()) continue
        val half = box.w * cos(box.angle) / 2
        val last = rows.lastOrNull()
        if (last != null && last.id == box.row) {
            last.right = box.cx + half
            last.text += " $text"
            last.parts++
        } else {
            rows.add(TextRow(box.row, box.cx - half, box.cx + half, box.h, text))
        }
    }
    if (rows.isEmpty()) return ""
    val pageLeft = rows.minOf { it.left }
    val pageRight = rows.maxOf { it.right }
    val pageWidth = pageRight - pageLeft
    val typical = rows.map { it.height }.sorted()[rows.size / 2]
    val blocks = ArrayList<String>()
    var open: TextRow? = null // dòng trước, nếu đoạn hoặc mục của nó có thể còn tiếp
    var hasTitle = false
    for (row in rows) {
        val letters = row.text.filter { it.isLetter() }
        val upper = letters.length > 2 && letters == letters.uppercase(Locale.ROOT)
        val short = row.text.length <= 80 && row.text.last() !in ";,."
        val indent = row.left - pageLeft
        val centered = row.parts == 1 && indent > 0.1 * pageWidth && abs(indent - (pageRight - row.right)) < 0.12 * pageWidth
        val big = row.parts == 1 && row.height > 1.35 * typical && letters.length > 2 && short
        val before = open
        val continues = before != null && !centered &&
            indent < 0.3 * pageWidth && // khối chữ ký bên phải giữ từng dòng
            abs(row.left - before.left) < 0.08 * pageWidth &&
            (before.right > pageRight - 0.12 * pageWidth ||
                (row.text.first().isLowerCase() && before.right > pageRight - 0.35 * pageWidth && before.text.last() !in ".!?"))
        if ((centered && upper) || big) {
            blocks.add((if (hasTitle) "## " else "# ") + row.text)
            hasTitle = true
            open = null
        } else if (SECTION.containsMatchIn(row.text) && short) {
            blocks.add((if (hasTitle) "### " else "## ") + row.text)
            open = null
        } else if (BULLET.containsMatchIn(row.text)) {
            val item = "- " + row.text.replace(BULLET, "")
            if (blocks.lastOrNull()?.startsWith("- ") == true) blocks[blocks.size - 1] += "\n$item" else blocks.add(item)
            open = row
        } else {
            if (continues) blocks[blocks.size - 1] += " ${row.text}" else blocks.add(row.text)
            open = if (centered) null else row
        }
        if (row.text.last() in ";:") open = null
    }
    return blocks.joinToString("\n\n") + "\n"
}
