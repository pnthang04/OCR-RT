package io.github.pnthang04.ocrrt

import kotlin.math.PI
import kotlin.math.ceil
import kotlin.math.cos
import kotlin.math.exp
import kotlin.math.floor
import kotlin.math.max
import kotlin.math.min
import kotlin.math.roundToInt
import kotlin.math.sin

/** Ảnh RGB, mỗi điểm 3 byte. Không phụ thuộc Android để kiểm thử được trên máy tính. */
class Raster(val data: ByteArray, val width: Int, val height: Int) {
    constructor(width: Int, height: Int) : this(ByteArray(width * height * 3), width, height)

    /** Giá trị 0..255 tại chỉ số byte `i`. */
    fun at(i: Int): Int = data[i].toInt() and 0xFF

    fun put(i: Int, value: Float) {
        data[i] = (value + 0.5f).toInt().coerceIn(0, 255).toByte()
    }
}

/** Thu phóng song tuyến tính, cùng quy ước tâm điểm ảnh với cv2.INTER_LINEAR và web/ocr.js. */
fun Raster.resize(newWidth: Int, newHeight: Int): Raster {
    val out = Raster(newWidth, newHeight)
    val xs = IntArray(newWidth)
    val fx = FloatArray(newWidth)
    for (x in 0 until newWidth) {
        val s = ((x + 0.5) * width / newWidth - 0.5).coerceIn(0.0, width - 1.0)
        xs[x] = min(floor(s).toInt(), max(0, width - 2))
        fx[x] = (s - xs[x]).toFloat()
    }
    for (y in 0 until newHeight) {
        val s = ((y + 0.5) * height / newHeight - 0.5).coerceIn(0.0, height - 1.0)
        val y0 = min(floor(s).toInt(), max(0, height - 2))
        val fy = (s - y0).toFloat()
        val row0 = y0 * width * 3
        val row1 = min(y0 + 1, height - 1) * width * 3
        for (x in 0 until newWidth) {
            val a = xs[x] * 3
            val b = min(xs[x] + 1, width - 1) * 3
            for (k in 0 until 3) {
                val top = at(row0 + a + k) * (1 - fx[x]) + at(row0 + b + k) * fx[x]
                val bottom = at(row1 + a + k) * (1 - fx[x]) + at(row1 + b + k) * fx[x]
                out.put((y * newWidth + x) * 3 + k, top * (1 - fy) + bottom * fy)
            }
        }
    }
    return out
}

/** Nới viền bằng cách lặp lại điểm ảnh ở mép. */
fun Raster.padReplicate(padX: Int, padY: Int): Raster {
    val out = Raster(width + 2 * padX, height + 2 * padY)
    for (y in 0 until out.height) {
        val sy = (y - padY).coerceIn(0, height - 1)
        for (x in 0 until out.width) {
            val from = (sy * width + (x - padX).coerceIn(0, width - 1)) * 3
            data.copyInto(out.data, (y * out.width + x) * 3, from, from + 3)
        }
    }
    return out
}

fun Raster.blur(sigma: Double): Raster {
    val r = max(1, ceil(sigma * 3).toInt())
    val raw = DoubleArray(2 * r + 1) { exp(-((it - r) * (it - r)) / (2 * sigma * sigma)) }
    val kernel = FloatArray(raw.size) { (raw[it] / raw.sum()).toFloat() }
    val middle = FloatArray(data.size)
    for (y in 0 until height) for (x in 0 until width) for (k in 0 until 3) {
        var v = 0f
        for (i in -r..r) v += kernel[i + r] * at((y * width + (x + i).coerceIn(0, width - 1)) * 3 + k)
        middle[(y * width + x) * 3 + k] = v
    }
    val out = Raster(width, height)
    for (y in 0 until height) for (x in 0 until width) for (k in 0 until 3) {
        var v = 0f
        for (i in -r..r) v += kernel[i + r] * middle[((y + i).coerceIn(0, height - 1) * width + x) * 3 + k]
        out.put((y * width + x) * 3 + k, v)
    }
    return out
}

/** Bốn cách nhìn cùng một dòng chữ, giống benchmarks/reread_test.py. */
fun Raster.lineViews(): List<Raster> = listOf(
    this,
    resize(max(8, floor(width * 0.92).toInt()), height),
    padReplicate(height / 8, max(1, height / 14)),
    blur(max(0.5, height / 70.0)),
)

/** Lượng mực trên mỗi điểm ảnh chiều dài dòng, cùng cách tính với web/ocr.js. Chữ in đậm tốn nhiều mực hơn chữ thường cùng cỡ. */
fun Raster.inkDensity(): Double {
    val counts = IntArray(256)
    val gray = IntArray(width * height) { i -> ((at(i * 3) + at(i * 3 + 1) + at(i * 3 + 2)) / 3).also { counts[it]++ } }
    var paper = 255 // nền giấy: mức sáng mà 20% điểm ảnh đạt tới
    var above = counts[255]
    while (above < 0.2 * gray.size) above += counts[--paper]
    var ink = 0.0
    for (value in gray) ink += max(0, paper - value)
    return if (paper > 0) ink / paper / width else 0.0
}

/** Cắt một khung nghiêng ra thành ảnh dòng chữ nằm ngang. */
fun Raster.cropLine(box: Box): Raster {
    val vertical = box.h > 2.5 * box.w
    val w = max(4, (if (vertical) box.h else box.w).roundToInt())
    val h = max(4, (if (vertical) box.w else box.h).roundToInt())
    val angle = box.angle + if (vertical) -PI / 2 else 0.0
    val cos = cos(angle)
    val sin = sin(angle)
    val out = Raster(w, h)
    for (y in 0 until h) for (x in 0 until w) {
        val u = x + 0.5 - w / 2.0
        val v = y + 0.5 - h / 2.0
        val px = (box.cx + u * cos - v * sin - 0.5).coerceIn(0.0, width - 1.0)
        val py = (box.cy + u * sin + v * cos - 0.5).coerceIn(0.0, height - 1.0)
        val x0 = px.toInt()
        val y0 = py.toInt()
        val x1 = min(x0 + 1, width - 1)
        val y1 = min(y0 + 1, height - 1)
        val fx = (px - x0).toFloat()
        val fy = (py - y0).toFloat()
        for (k in 0 until 3) {
            val top = at((y0 * width + x0) * 3 + k) * (1 - fx) + at((y0 * width + x1) * 3 + k) * fx
            val bottom = at((y1 * width + x0) * 3 + k) * (1 - fx) + at((y1 * width + x1) * 3 + k) * fx
            out.put((y * w + x) * 3 + k, top * (1 - fy) + bottom * fy)
        }
    }
    return out
}
