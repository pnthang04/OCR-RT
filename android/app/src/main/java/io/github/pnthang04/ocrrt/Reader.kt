package io.github.pnthang04.ocrrt

import ai.onnxruntime.OnnxTensor
import ai.onnxruntime.OrtEnvironment
import ai.onnxruntime.OrtSession
import java.nio.FloatBuffer
import java.text.Normalizer
import kotlin.math.max
import kotlin.math.min
import kotlin.math.roundToInt

/** Kết quả đọc một dòng. `others` là các cách đọc khác khi đọc lại; có cách đọc khác thì đáng xem lại. */
data class Reading(val text: String, val others: List<String>) {
    val doubtful get() = others.isNotEmpty()
}

/** Ảnh đã chuẩn hoá thành tensor BGR dạng CHW. */
class Input(val data: FloatArray, val width: Int, val height: Int)

private const val DET_MAX_SIDE = 1536
private const val REC_HEIGHT = 48
private val DET_MEAN = floatArrayOf(0.485f, 0.456f, 0.406f)
private val DET_STD = floatArrayOf(0.229f, 0.224f, 0.225f)
private val HALF = floatArrayOf(0.5f, 0.5f, 0.5f)

private fun Raster.toInput(mean: FloatArray, std: FloatArray): Input {
    val n = width * height
    val out = FloatArray(3 * n)
    for (k in 0 until 3) for (i in 0 until n) out[k * n + i] = (at(i * 3 + 2 - k) / 255f - mean[k]) / std[k]
    return Input(out, width, height)
}

fun recInput(line: Raster): Input {
    val width = (line.width.toDouble() * REC_HEIGHT / line.height).roundToInt().coerceIn(16, 3200)
    return line.resize(width, REC_HEIGHT).toInput(HALF, HALF)
}

fun detInput(img: Raster): Input {
    val scale = min(1.0, DET_MAX_SIDE.toDouble() / max(img.width, img.height))
    fun round32(v: Int) = max(32, (v * scale / 32).roundToInt() * 32)
    return img.resize(round32(img.width), round32(img.height)).toInput(DET_MEAN, DET_STD)
}

/** Giải mã CTC: bỏ ký tự lặp và ô trống. Lớp cuối cùng là dấu cách. */
fun ctcDecode(probs: FloatArray, steps: Int, classes: Int, chars: List<String>): String {
    val text = StringBuilder()
    var last = 0
    for (t in 0 until steps) {
        var best = 0
        for (k in 1 until classes) if (probs[t * classes + k] > probs[t * classes + best]) best = k
        if (best != 0 && best != last) text.append(chars.getOrElse(best - 1) { " " })
        last = best
    }
    return Normalizer.normalize(text, Normalizer.Form.NFC).replace(Regex("\\s+"), " ").trim()
}

/** Bỏ dấu câu cuối dòng khi so các lần đọc, giống lúc đánh giá. */
fun trimEnd(text: String): String = text.replace(Regex("[\\s.,;:!?…]+$"), "")

class Reader(det: ByteArray, rec: ByteArray, dictionary: String) : AutoCloseable {
    private val env = OrtEnvironment.getEnvironment()
    private val options = OrtSession.SessionOptions().apply {
        setIntraOpNumThreads(Runtime.getRuntime().availableProcessors().coerceIn(1, 4))
    }
    private val det = env.createSession(det, options)
    private val rec = env.createSession(rec, options)
    private val chars = dictionary.replace("\r", "").removeSuffix("\n").split("\n")

    private fun <T> run(session: OrtSession, input: Input, use: (FloatArray, LongArray) -> T): T {
        val shape = longArrayOf(1, 3, input.height.toLong(), input.width.toLong())
        OnnxTensor.createTensor(env, FloatBuffer.wrap(input.data), shape).use { tensor ->
            session.run(mapOf(session.inputNames.first() to tensor)).use { result ->
                val out = result[0] as OnnxTensor
                val values = FloatArray(out.info.shape.fold(1L, Long::times).toInt())
                out.floatBuffer.get(values)
                return use(values, out.info.shape)
            }
        }
    }

    fun detect(img: Raster): List<Box> = run(det, detInput(img)) { prob, shape ->
        findBoxes(prob, shape[3].toInt(), shape[2].toInt(), img.width, img.height)
    }

    private fun readOnce(line: Raster): String = run(rec, recInput(line)) { probs, shape ->
        ctcDecode(probs, shape[1].toInt(), shape[2].toInt(), chars)
    }

    fun readLine(line: Raster): Reading {
        val texts = line.lineViews().map(::readOnce)
        val main = texts.first()
        return Reading(main, texts.drop(1).filter { trimEnd(it) != trimEnd(main) }.distinct())
    }

    override fun close() {
        det.close()
        rec.close()
        options.close()
    }
}
