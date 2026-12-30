package io.github.pnthang04.ocrrt

import android.content.ActivityNotFoundException
import android.content.ClipData
import android.content.ClipboardManager
import android.graphics.Bitmap
import android.graphics.Color
import android.graphics.ImageDecoder
import android.graphics.Typeface
import android.net.Uri
import android.os.Bundle
import android.os.SystemClock
import android.text.InputType
import android.view.Gravity
import android.view.View
import android.view.ViewGroup.LayoutParams.MATCH_PARENT
import android.view.ViewGroup.LayoutParams.WRAP_CONTENT
import android.widget.Button
import android.widget.EditText
import android.widget.LinearLayout
import android.widget.ProgressBar
import android.widget.ScrollView
import android.widget.TextView
import android.widget.Toast
import androidx.activity.ComponentActivity
import androidx.activity.addCallback
import androidx.activity.result.PickVisualMediaRequest
import androidx.activity.result.contract.ActivityResultContracts
import androidx.core.content.FileProvider
import androidx.core.view.ViewCompat
import androidx.core.view.WindowInsetsCompat
import java.io.File
import java.util.Locale
import java.util.concurrent.Executors
import java.util.concurrent.atomic.AtomicInteger
import kotlin.math.max
import kotlin.math.roundToInt

private const val MAX_SIDE = 3000

/** Chuyển ảnh Android thành ảnh RGB cho bộ đọc, đọc từng hàng để đỡ tốn bộ nhớ. */
fun Bitmap.toRaster(): Raster {
    val out = Raster(width, height)
    val row = IntArray(width)
    var i = 0
    for (y in 0 until height) {
        getPixels(row, 0, width, 0, y, width, 1)
        for (color in row) {
            out.data[i++] = (color shr 16).toByte()
            out.data[i++] = (color shr 8).toByte()
            out.data[i++] = color.toByte()
        }
    }
    return out
}

class MainActivity : ComponentActivity() {
    private val worker = Executors.newSingleThreadExecutor()
    private val job = AtomicInteger()
    private var reader: Reader? = null // chỉ dùng trong luồng worker
    private val fields = LinkedHashMap<Int, EditText>()
    private var boxes = listOf<Box>()
    private var inks = listOf<Double>()
    private var doubts = 0

    private lateinit var status: TextView
    private lateinit var progress: ProgressBar
    private lateinit var pageView: PageView
    private lateinit var scroll: ScrollView
    private lateinit var list: LinearLayout
    private lateinit var copies: LinearLayout

    private val photo by lazy { File(cacheDir, "photo/photo.jpg") }
    private val pick = registerForActivityResult(ActivityResultContracts.PickVisualMedia()) { uri ->
        if (uri != null) read { ImageDecoder.createSource(contentResolver, uri) }
    }
    private val camera = registerForActivityResult(ActivityResultContracts.TakePicture()) { taken ->
        if (taken) read(cleanUp = { photo.delete() }) { ImageDecoder.createSource(photo) } else photo.delete()
    }

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        buildScreen()
        onBackPressedDispatcher.addCallback(this) {
            if (currentFocus is EditText) clearChoice() else finish()
        }
        status.text = "Đang nạp model…"
        val current = job.get()
        worker.execute {
            val message = try {
                engine()
                "Sẵn sàng. Ảnh không rời khỏi máy bạn."
            } catch (error: Exception) {
                "Không nạp được model: ${error.message}"
            }
            post(current) { status.text = message }
        }
    }

    override fun onDestroy() {
        job.incrementAndGet()
        worker.execute { reader?.close() }
        worker.shutdown()
        super.onDestroy()
    }

    private fun engine(): Reader = reader ?: run {
        fun bytes(name: String) = assets.open("models/$name").use { it.readBytes() }
        Reader(bytes("det.onnx"), bytes("rec.onnx"), String(bytes("dict.txt"), Charsets.UTF_8)).also { reader = it }
    }

    /** Chạy trên luồng giao diện, bỏ qua nếu người dùng đã chọn ảnh khác. */
    private fun post(current: Int, action: () -> Unit) = runOnUiThread { if (current == job.get()) action() }

    private fun read(cleanUp: () -> Unit = {}, source: () -> ImageDecoder.Source) {
        val current = job.incrementAndGet()
        boxes = emptyList()
        inks = emptyList()
        fields.clear()
        doubts = 0
        list.removeAllViews()
        copies.visibility = View.GONE
        progress.isIndeterminate = true
        progress.visibility = View.VISIBLE
        status.text = "Đang mở ảnh…"
        worker.execute {
            try {
                val bitmap = ImageDecoder.decodeBitmap(source()) { decoder, info, _ ->
                    decoder.allocator = ImageDecoder.ALLOCATOR_SOFTWARE
                    val scale = MAX_SIDE.toFloat() / max(info.size.width, info.size.height)
                    if (scale < 1) {
                        decoder.setTargetSize(
                            (info.size.width * scale).roundToInt().coerceAtLeast(1),
                            (info.size.height * scale).roundToInt().coerceAtLeast(1),
                        )
                    }
                }
                post(current) {
                    pageView.visibility = View.VISIBLE
                    pageView.show(bitmap)
                    status.text = "Đang tìm các dòng chữ…"
                }
                val started = SystemClock.elapsedRealtime()
                val page = bitmap.toRaster()
                val found = engine().detect(page)
                post(current) {
                    boxes = found
                    pageView.setBoxes(found)
                    progress.isIndeterminate = false
                    progress.max = found.size
                }
                // Lượt một hiện chữ sớm nhất có thể, lượt hai mới đọc lại để tìm dòng đáng ngờ.
                val lines = found.map(page::cropLine)
                val texts = lines.mapIndexed { index, line ->
                    if (current != job.get()) return@execute
                    engine().read(line).also { text ->
                        post(current) {
                            if (text.isNotEmpty()) addLine(index, text)
                            progress.progress = index + 1
                            status.text = "Đang đọc dòng ${index + 1}/${found.size}…"
                        }
                    }
                }
                val density = lines.map { it.inkDensity() }
                post(current) {
                    inks = density
                    showHeadings()
                    if (fields.isNotEmpty()) copies.visibility = View.VISIBLE
                }
                for ((index, line) in lines.withIndex()) {
                    if (current != job.get()) return@execute
                    val others = if (texts[index].isEmpty()) emptyList() else engine().recheck(line, texts[index])
                    post(current) {
                        if (others.isNotEmpty()) markDoubtful(index, others)
                        progress.progress = index + 1
                        status.text = "Đã đọc xong. Đang kiểm tra lại dòng ${index + 1}/${found.size}…"
                    }
                }
                val seconds = (SystemClock.elapsedRealtime() - started) / 1000.0
                post(current) { finished(seconds) }
            } catch (error: Exception) {
                post(current) { failed("Không đọc được ảnh này: ${error.message}") }
            } catch (error: OutOfMemoryError) {
                post(current) { failed("Ảnh quá lớn so với bộ nhớ máy.") }
            } finally {
                cleanUp()
            }
        }
    }

    private fun failed(message: String) {
        progress.visibility = View.GONE
        status.text = message
    }

    private fun finished(seconds: Double) {
        progress.visibility = View.GONE
        if (fields.isEmpty()) {
            status.text = "Không tìm thấy chữ. Hãy thử ảnh rõ và gần hơn."
            return
        }
        val review = if (doubts > 0) "$doubts dòng nên xem lại" else "không có dòng nào bị nghi ngờ"
        status.text = String.format(Locale("vi"), "%d dòng, %s. Xong trong %.1f giây.", fields.size, review, seconds)
    }

    private fun addLine(index: Int, text: String) {
        val row = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            setPadding(dp(12), dp(2), dp(12), dp(4))
        }
        val field = EditText(this).apply {
            setText(text)
            textSize = 16f
            background = null
            setPadding(0, dp(6), 0, dp(4))
            inputType = InputType.TYPE_CLASS_TEXT or InputType.TYPE_TEXT_FLAG_MULTI_LINE or InputType.TYPE_TEXT_FLAG_NO_SUGGESTIONS
            setOnFocusChangeListener { _, focused -> if (focused) pageView.activate(index) }
        }
        row.addView(field)
        fields[index] = field
        list.addView(row, LinearLayout.LayoutParams(MATCH_PARENT, WRAP_CONTENT).apply { bottomMargin = dp(2) })
    }

    /** Hiện tiêu đề to và đậm ngay trên màn hình, cùng cách đoán với bản Markdown. */
    private fun showHeadings() {
        val levels = headingLevels(currentLines())
        fields.values.forEachIndexed { i, field ->
            if (levels[i] == 0) return@forEachIndexed
            field.typeface = Typeface.DEFAULT_BOLD
            field.textSize = when (levels[i]) { 1 -> 22f; 2 -> 18f; else -> 16f }
            ViewCompat.setAccessibilityHeading(field, true)
        }
    }

    private fun markDoubtful(index: Int, others: List<String>) {
        val row = fields[index]?.parent as? LinearLayout ?: return
        doubts++
        row.setBackgroundColor(DOUBT)
        pageView.markDoubtful(index)
        row.addView(
            TextView(this).apply {
                text = "Nên xem lại. Cũng có thể là: " + others.joinToString(" · ") { it.ifEmpty { "(trống)" } }
                textSize = 13f
                setTextColor(DOUBT_TEXT)
            },
        )
    }

    private fun clearChoice() {
        currentFocus?.let {
            it.clearFocus()
            ViewCompat.getWindowInsetsController(it)?.hide(WindowInsetsCompat.Type.ime())
        }
        pageView.activate(-1)
    }

    private fun choose(index: Int) {
        val field = fields[index] ?: return clearChoice()
        field.requestFocus()
        scroll.smoothScrollTo(0, (field.parent as View).top)
    }

    private fun currentLines() = fields.map { (index, field) -> TextLine(boxes[index], field.text.toString(), inks.getOrElse(index) { 0.0 }) }

    private fun copy(text: String) {
        getSystemService(ClipboardManager::class.java).setPrimaryClip(ClipData.newPlainText("ViLiteOCR", text))
        Toast.makeText(this, "Đã sao chép", Toast.LENGTH_SHORT).show()
    }

    private fun takePhoto() {
        photo.parentFile?.mkdirs()
        val target: Uri = FileProvider.getUriForFile(this, "$packageName.files", photo)
        try {
            camera.launch(target)
        } catch (_: ActivityNotFoundException) {
            status.text = "Máy này không có ứng dụng chụp ảnh. Hãy chọn ảnh có sẵn."
        }
    }

    private fun buildScreen() {
        val root = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            isFocusableInTouchMode = true // để ô chữ đầu tiên không tự bật bàn phím
        }
        root.addView(
            TextView(this).apply {
                text = "Đọc giấy tờ tiếng Việt"
                textSize = 20f
                typeface = Typeface.DEFAULT_BOLD
                setTextColor(Color.BLACK)
                setPadding(dp(16), dp(12), dp(16), dp(4))
            },
        )
        root.addView(
            buttons(
                "Chụp ảnh" to ::takePhoto,
                "Chọn ảnh" to { pick.launch(PickVisualMediaRequest(ActivityResultContracts.PickVisualMedia.ImageOnly)) },
                "Trang mẫu" to { read { ImageDecoder.createSource(assets, "sample.jpg") } },
            ),
        )
        status = TextView(this).apply {
            textSize = 14f
            setPadding(dp(16), dp(4), dp(16), dp(6))
            accessibilityLiveRegion = View.ACCESSIBILITY_LIVE_REGION_POLITE
        }
        root.addView(status)
        progress = ProgressBar(this, null, android.R.attr.progressBarStyleHorizontal).apply { visibility = View.GONE }
        root.addView(progress, LinearLayout.LayoutParams(MATCH_PARENT, WRAP_CONTENT))
        pageView = PageView(this).apply {
            visibility = View.GONE
            setBackgroundColor(PAGE_BACKGROUND)
            contentDescription = "Ảnh gốc"
            onPick = ::choose
        }
        root.addView(pageView, LinearLayout.LayoutParams(MATCH_PARENT, 0, 2f))
        list = LinearLayout(this).apply { orientation = LinearLayout.VERTICAL }
        scroll = ScrollView(this).apply { addView(list) }
        root.addView(scroll, LinearLayout.LayoutParams(MATCH_PARENT, 0, 3f))
        copies = buttons(
            "Sao chép chữ" to { copy(toPlainText(currentLines())) },
            "Sao chép Markdown" to { copy(toMarkdown(currentLines())) },
        ).apply { visibility = View.GONE }
        root.addView(copies)
        ViewCompat.setOnApplyWindowInsetsListener(root) { view, insets ->
            val bars = insets.getInsets(
                WindowInsetsCompat.Type.systemBars() or WindowInsetsCompat.Type.displayCutout() or WindowInsetsCompat.Type.ime(),
            )
            view.setPadding(bars.left, bars.top, bars.right, bars.bottom)
            WindowInsetsCompat.CONSUMED
        }
        setContentView(root)
    }

    private fun buttons(vararg items: Pair<String, () -> Unit>) = LinearLayout(this).apply {
        gravity = Gravity.CENTER
        setPadding(dp(10), 0, dp(10), 0)
        for ((label, action) in items) {
            addView(
                Button(this@MainActivity).apply {
                    text = label
                    isAllCaps = false
                    setOnClickListener { action() }
                },
                LinearLayout.LayoutParams(0, WRAP_CONTENT, 1f),
            )
        }
    }

    private fun dp(value: Int) = (value * resources.displayMetrics.density).roundToInt()

    private companion object {
        val DOUBT = Color.rgb(255, 243, 200)
        val DOUBT_TEXT = Color.rgb(110, 70, 0)
        val PAGE_BACKGROUND = Color.rgb(236, 239, 238)
    }
}
