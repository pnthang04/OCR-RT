package io.github.pnthang04.ocrrt

import java.text.Normalizer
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
data class TextLine(val box: Box, val text: String, val ink: Double = 0.0)

fun toPlainText(lines: List<TextLine>): String = buildString {
    lines.forEachIndexed { i, line ->
        if (i > 0) append(if (lines[i - 1].box.row == line.box.row) '\t' else '\n')
        append(line.text)
    }
}

private val BULLET = Regex("^[-–—•+*]\\s*")
private val CHAPTER = Regex("""^(?:(?:PHẦN|CHƯƠNG|MỤC|Phần|Chương|Mục|Điều)\s+[\dIVXLC]+|[IVXLC]+[.)])\s*\S""")
private val NUMBERED = Regex("""^(\d+(?:\.\d+)*)[.)]\s*[^\d\s]|^(\d+(?:\.\d+)+)\s+\p{L}""")
private val MARKS = Regex("""\p{M}""")

/** Quốc hiệu, tiêu ngữ: in đậm và căn giữa nhưng không phải tiêu đề của văn bản. */
private fun isMotto(text: String): Boolean {
    val plain = Normalizer.normalize(text, Normalizer.Form.NFD).replace(MARKS, "").uppercase(Locale.ROOT).replace('Đ', 'D')
        .filter { it in 'A'..'Z' }
    return plain.startsWith("CONGHOAXAHOICHUNGHIA") || plain.startsWith("DOCLAPTUDOHANHPHUC")
}

private class TextRow(val id: Int, val left: Double, var right: Double, val height: Double, val ink: Double, var text: String, index: Int) {
    val lines = arrayListOf(index)
    var columns = false
    var upper = false
    var centered = false
    var bolder = 0.0
    var big = false
    var short = false
    var level = 0
    val single get() = lines.size == 1
    val bold get() = bolder > 1.18
}

private class Rows(val rows: List<TextRow>, val pageLeft: Double, val pageRight: Double)

/** Gom các dòng cùng hàng và đoán cấp tiêu đề (0 là chữ thường) từ vị trí, cỡ chữ, nét đậm và cách đánh số. Cùng luật với web/ocr.js. */
private fun readRows(lines: List<TextLine>): Rows {
    val rows = ArrayList<TextRow>()
    lines.forEachIndexed { index, (box, raw, ink) ->
        val text = raw.trim()
        if (text.isEmpty()) return@forEachIndexed
        val half = box.w * cos(box.angle) / 2
        val last = rows.lastOrNull()
        if (last != null && last.id == box.row) {
            if (box.cx - half - last.right > 1.5 * box.h) last.columns = true
            last.right = box.cx + half
            last.text += " $text"
            last.lines.add(index)
        } else {
            rows.add(TextRow(box.row, box.cx - half, box.cx + half, box.h, ink, text, index))
        }
    }
    if (rows.isEmpty()) return Rows(rows, 0.0, 0.0)
    val pageLeft = rows.minOf { it.left }
    val pageRight = rows.maxOf { it.right }
    val pageWidth = pageRight - pageLeft
    val typical = rows.map { it.height }.sorted()[rows.size / 2]
    val typicalInk = rows.map { it.ink }.sorted()[rows.size / 2]
    fun atLeft(row: TextRow) = row.single && row.left - pageLeft < 0.1 * pageWidth
    for (row in rows) {
        val letters = row.text.filter { it.isLetter() }
        val indent = row.left - pageLeft
        row.upper = letters.length > 2 && letters == letters.uppercase(Locale.ROOT)
        row.centered = row.single && indent > 0.1 * pageWidth && abs(indent - (pageRight - row.right)) < 0.12 * pageWidth
        row.bolder = if (typicalInk > 0) row.ink / typicalInk else 0.0
        row.big = row.single && row.height > 1.35 * typical
        row.short = letters.length > 2 && row.text.length <= 80 && row.text.last() !in ";,."
    }
    // Trang có tiêu đề in đậm ở lề trái thì mục "1." chữ thường là danh sách, không phải tiêu đề.
    val boldHeadings = rows.any { it.bold && it.short && !it.centered && atLeft(it) && !isMotto(it.text) }
    var hasTitle = false
    var hasChapter = false
    rows.forEachIndexed { i, row ->
        if (!row.short || isMotto(row.text)) return@forEachIndexed
        val full = row.right > pageRight - 0.08 * pageWidth
        if (full && rows.getOrNull(i + 1)?.text?.first()?.isLowerCase() == true) return@forEachIndexed // câu còn chạy tiếp xuống dòng dưới
        val letters = row.text.count { it.isLetter() }
        val number = NUMBERED.find(row.text)
        if (CHAPTER.containsMatchIn(row.text) && !row.centered) {
            row.level = 2
            hasChapter = true
        } else if (number != null && !row.centered && !row.big) {
            val depth = number.groupValues[1].ifEmpty { number.groupValues[2] }.split(".").size
            if (depth == 1 && boldHeadings && row.bolder < 1.1) return@forEachIndexed
            row.level = min(4, max(depth + 1, if (hasChapter) 3 else 2))
        } else if (BULLET.containsMatchIn(row.text)) {
            return@forEachIndexed
        } else if ((row.centered && (row.upper || row.bold)) || row.big) {
            row.level = if (hasTitle) 2 else 1
            hasTitle = true
        } else if (atLeft(row) && !full && (row.bold || (hasTitle && row.upper && letters > 5 && letters > 0.6 * row.text.length))) {
            row.level = if (!hasTitle && row.height > 1.15 * typical) 1 else 2
            if (row.level == 1) hasTitle = true
        }
    }
    return Rows(rows, pageLeft, pageRight)
}

/** Cấp tiêu đề của từng dòng, theo thứ tự đầu vào; 0 là chữ thường. */
fun headingLevels(lines: List<TextLine>): IntArray {
    val levels = IntArray(lines.size)
    for (row in readRows(lines).rows) for (index in row.lines) levels[index] = row.level
    return levels
}

/** Dựng Markdown từ các dòng đã đọc, cùng luật với web/ocr.js. Đây là phỏng đoán, chưa dựng lại bảng. */
fun toMarkdown(lines: List<TextLine>): String {
    val page = readRows(lines)
    val pageWidth = page.pageRight - page.pageLeft
    val blocks = ArrayList<String>()
    var open: TextRow? = null // dòng trước, nếu đoạn hoặc mục của nó có thể còn tiếp
    var title: TextRow? = null // dòng trước, nếu nó là tiêu đề chữ hoa căn giữa và có thể còn tiếp
    for (row in page.rows) {
        val before = open
        val above = title
        val continues = before != null && !row.centered && !row.columns && !before.columns &&
            row.left - page.pageLeft < 0.3 * pageWidth && // khối chữ ký bên phải giữ từng dòng
            abs(row.left - before.left) < 0.08 * pageWidth &&
            (before.right > page.pageRight - 0.12 * pageWidth ||
                (row.text.first().isLowerCase() && before.right > page.pageRight - 0.35 * pageWidth && before.text.last() !in ".!?"))
        val heading = row.level > 0
        val bullet = BULLET.containsMatchIn(row.text)
        if (heading && above != null && row.centered && row.upper && abs(row.height - above.height) < 0.2 * above.height) {
            blocks[blocks.size - 1] += " ${row.text}"
        } else if (heading) {
            blocks.add("#".repeat(row.level) + " " + row.text)
        } else if (bullet) {
            val item = "- " + row.text.replace(BULLET, "")
            if (blocks.lastOrNull()?.startsWith("- ") == true) blocks[blocks.size - 1] += "\n$item" else blocks.add(item)
        } else if (continues) {
            blocks[blocks.size - 1] += " ${row.text}"
        } else {
            blocks.add(row.text)
        }
        val long = row.right - row.left > 0.55 * pageWidth // dòng ngắn là tên cơ quan hoặc tựa đã trọn vẹn
        title = if (heading && row.centered && row.upper && long && row.text.last() != ':') row else null
        open = if (heading || (row.centered && !bullet) || row.text.last() in ";:") null else row
    }
    return if (blocks.isEmpty()) "" else blocks.joinToString("\n\n") + "\n"
}
