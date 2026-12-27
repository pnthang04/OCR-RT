package io.github.pnthang04.ocrrt

import kotlin.math.abs
import kotlin.math.cos
import kotlin.math.sin
import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Test

/** Cùng các tình huống với web/ocr.test.mjs, để bản Android và bản web không lệch nhau. */
class EngineTest {
    @Test
    fun ctcDecodeSkipsBlanksAndRepeats() {
        val path = intArrayOf(1, 1, 0, 1, 2, 3, 3, 0)
        val probs = FloatArray(path.size * 4) { 0.1f }
        path.forEachIndexed { t, k -> probs[t * 4 + k] = 0.9f }
        assertEquals("ếếb", ctcDecode(probs, path.size, 4, listOf("ế", "b")))
    }

    @Test
    fun findBoxesReturnsOneBoxPerLineInReadingOrder() {
        val prob = FloatArray(200 * 100)
        fun fill(x0: Int, y0: Int, x1: Int, y1: Int) {
            for (y in y0 until y1) for (x in x0 until x1) prob[y * 200 + x] = 0.9f
        }
        fill(20, 60, 180, 70)
        fill(110, 20, 190, 30)
        fill(10, 21, 90, 31)
        val boxes = findBoxes(prob, 200, 100, 400, 200)
        assertEquals(listOf(0, 0, 1), boxes.map { it.row })
        assertTrue(boxes[0].cx < boxes[1].cx)
        assertEquals(200.0, boxes[2].cx, 2.0)
        assertEquals(130.0, boxes[2].cy, 2.0)
        assertTrue(boxes[2].w > 320 && boxes[2].h > 20)
    }

    @Test
    fun minAreaRectFindsTilt() {
        val a = 0.2
        val corners = listOf(-40.0 to -5.0, 40.0 to -5.0, 40.0 to 5.0, -40.0 to 5.0)
        val rect = minAreaRect(corners.flatMap { (u, v) -> listOf(100 + u * cos(a) - v * sin(a), 50 + u * sin(a) + v * cos(a)) })!!
        assertEquals(a, rect.angle, 1e-6)
        assertEquals(80.0, rect.w, 1e-6)
        assertEquals(10.0, rect.h, 1e-6)
    }

    @Test
    fun cropResizeAndViewsKeepColours() {
        val img = Raster(ByteArray(60 * 40 * 3) { -1 }, 60, 40)
        for (y in 10 until 20) for (x in 5 until 45) img.data[(y * 60 + x) * 3] = 7
        val line = img.cropLine(Box(25.0, 15.0, 40.0, 10.0))
        assertEquals(40 to 10, line.width to line.height)
        for (view in line.lineViews() + line.resize(13, 48)) {
            for (i in view.data.indices) assertTrue(abs(view.at(i) - if (i % 3 == 0) 7 else 255) <= 1)
        }
        val input = recInput(line)
        assertEquals(192 to 48, input.width to input.height)
        assertEquals(1f, input.data.first(), 1e-6f) // kênh đầu là xanh lam
        assertTrue(input.data.last() < -0.9f) // kênh cuối là đỏ
    }

    @Test
    fun rowsAndTrailingPunctuation() {
        val rows = sortBoxes(listOf(Box(5.0, 30.0, 9.0, 20.0), Box(5.0, 10.0, 9.0, 20.0)))
        assertEquals(listOf(0, 1), rows.map { it.row })
        assertEquals("thuộc", trimEnd("thuộc. ;"))
    }

    private fun line(row: Int, left: Int, right: Int, text: String, height: Double = 30.0) =
        TextLine(Box((left + right) / 2.0, row * 40.0, (right - left).toDouble(), height, row = row), text)

    @Test
    fun markdownFindsHeadingsItemsAndParagraphs() {
        val lines = listOf(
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
        )
        assertEquals(
            "# THÔNG BÁO\n\nThư viện tổ chức ngày hội đọc sách năm nay.\n\n## 1. Thời gian\n\n- Từ 8 giờ;\n- Tại sân.\n\n" +
                "Mỗi gia đình được mượn 6 quyển.\n\nNgày 20 tháng 02\n\nBan tổ chức\n",
            toMarkdown(lines),
        )
        assertEquals("", toMarkdown(emptyList()))
        val big = listOf(line(0, 100, 600, "Hướng dẫn sử dụng", 48.0), line(1, 100, 900, "Đọc kỹ."), line(2, 100, 400, "Xin cảm ơn."))
        assertEquals("# Hướng dẫn sử dụng", toMarkdown(big).lines().first())
        assertEquals("a\tb\nc", toPlainText(listOf(line(0, 0, 9, "a"), line(0, 10, 19, "b"), line(1, 0, 9, "c"))))
    }

    @Test
    fun headingLevelsUseBoldTextAndSkipMottoAndLists() {
        fun line(row: Int, left: Int, right: Int, text: String, ink: Double = 10.0) =
            TextLine(Box((left + right) / 2.0, row * 40.0, (right - left).toDouble(), 30.0, row = row), text, ink)
        val lines = listOf(
            line(0, 250, 750, "CỘNG HÒA XÃ HỌI CHỦ NGHĨA VIỆT NAM", 13.0),
            line(1, 300, 700, "Độc lập - Tự do - Hạnh phúc", 13.0),
            line(2, 300, 700, "ĐƠN ĐỀ NGHỊ", 14.0),
            line(3, 300, 700, "Về việc mượn sách", 13.0),
            line(4, 100, 400, "Lịch trình dự kiến", 13.0),
            line(5, 100, 900, "Các em tập trung tại sân trường, nhận tài liệu và chia nhóm"),
            line(6, 100, 400, "để tham gia."),
            line(7, 100, 400, "1. Nước uống"),
            line(8, 100, 400, "1.1. Phạm vi"),
            line(9, 100, 400, "Chương 2. Kết quả", 13.0),
            line(10, 100, 900, "2. Giá thuê là 4.500.000 đồng mỗi tháng và được thanh toán"),
            line(11, 100, 400, "trước ngày 5."),
            line(12, 100, 400, "Tổng số 3 học sinh"),
        )
        assertEquals(listOf(0, 0, 1, 2, 2, 0, 0, 0, 3, 2, 0, 0, 0), headingLevels(lines).toList())
        val columns = listOf(line(0, 100, 300, "Nơi nhận"), line(0, 600, 900, "HIỆU TRƯỞNG"), line(1, 100, 300, "tổ chuyên môn"))
        assertEquals("Nơi nhận HIỆU TRƯỞNG\n\ntổ chuyên môn\n", toMarkdown(columns))
        val title = listOf(line(0, 220, 780, "THÓI QUEN ĐỌC SÁCH"), line(1, 300, 700, "CỦA HỌC SINH"), line(2, 100, 900, "Phần lớn các em thích đọc."))
        assertEquals("# THÓI QUEN ĐỌC SÁCH CỦA HỌC SINH", toMarkdown(title).lines().first())
    }

    @Test
    fun inkDensityIgnoresPaperBrightness() {
        fun draw(stroke: Int, paper: Int) = Raster(100, 20).also { r ->
            for (y in 0 until 20) for (x in 0 until 100) for (k in 0 until 3) {
                r.data[(y * 100 + x) * 3 + k] = if (y in 5..14 && x % 10 < stroke) 0 else paper.toByte()
            }
        }
        assertEquals(2.0, draw(2, 255).inkDensity(), 1e-6)
        assertEquals(3.0, draw(3, 180).inkDensity(), 1e-6)
    }
}
