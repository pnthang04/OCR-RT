package io.github.pnthang04.ocrrt

import android.graphics.Bitmap
import android.graphics.ImageDecoder
import android.os.SystemClock
import android.util.Log
import android.view.View
import android.view.ViewGroup
import android.widget.Button
import android.widget.TextView
import androidx.test.core.app.ActivityScenario
import androidx.test.ext.junit.runners.AndroidJUnit4
import androidx.test.platform.app.InstrumentationRegistry
import java.io.File
import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Test
import org.junit.runner.RunWith

/** Chạy model thật trên trang mẫu, không có mạng. */
@RunWith(AndroidJUnit4::class)
class SamplePageTest {
    private val instrumentation = InstrumentationRegistry.getInstrumentation()
    private val context = instrumentation.targetContext

    @Test
    fun readsSamplePage() {
        fun bytes(name: String) = context.assets.open(name).use { it.readBytes() }
        Reader(bytes("models/det.onnx"), bytes("models/rec.onnx"), String(bytes("models/dict.txt"))).use { reader ->
            val bitmap = ImageDecoder.decodeBitmap(ImageDecoder.createSource(context.assets, "sample.jpg")) { decoder, _, _ ->
                decoder.allocator = ImageDecoder.ALLOCATOR_SOFTWARE
            }
            val page = bitmap.toRaster()
            val started = SystemClock.elapsedRealtime()
            val boxes = reader.detect(page)
            val found = SystemClock.elapsedRealtime()
            val crops = boxes.map(page::cropLine)
            val lines = boxes.zip(crops) { box, crop -> TextLine(box, reader.read(crop), crop.inkDensity()) }
            val read = SystemClock.elapsedRealtime()
            val doubtful = lines.zip(crops) { line, crop -> reader.recheck(crop, line.text) }.count { it.isNotEmpty() }
            val checked = SystemClock.elapsedRealtime()
            Log.i("OCR-RT", "tìm dòng ${found - started} ms, đọc ${boxes.size} dòng ${read - found} ms, đọc lại ${checked - read} ms")
            assertTrue("quá nhiều dòng bị nghi ngờ: $doubtful", doubtful <= 4)
            val markdown = toMarkdown(lines)
            Log.i("OCR-RT", markdown)
            assertEquals(18, boxes.size)
            for (expected in listOf(
                "# THƯ VIỆN PHƯỜNG HOA SỮA\n",
                "## THÔNG BÁO\n",
                "Kính gửi: Quý phụ huynh và các em học sinh",
                "## 1. Thời gian và địa điểm",
                "- Mua sách mới: 12.500.000 đồng;",
                "Ngày 20 tháng 02 năm 2027",
            )) assertTrue("thiếu: $expected\n$markdown", expected in markdown)
        }
    }

    @Test
    fun screenReadsSamplePage() {
        fun views(view: View): List<View> =
            listOf(view) + if (view is ViewGroup) (0 until view.childCount).flatMap { views(view.getChildAt(it)) } else emptyList()
        ActivityScenario.launch(MainActivity::class.java).use { scenario ->
            fun texts(): List<String> {
                var all = emptyList<String>()
                scenario.onActivity { all = views(it.window.decorView).filterIsInstance<TextView>().map { view -> view.text.toString() } }
                return all
            }
            fun waitFor(part: String) {
                val end = SystemClock.elapsedRealtime() + 90_000
                while (texts().none { part in it }) {
                    assertTrue("chờ mãi không thấy \"$part\": ${texts()}", SystemClock.elapsedRealtime() < end)
                    SystemClock.sleep(200)
                }
            }
            waitFor("Sẵn sàng")
            scenario.onActivity { activity ->
                views(activity.window.decorView).filterIsInstance<Button>().first { it.text == "Trang mẫu" }.performClick()
            }
            waitFor("Xong trong")
            assertTrue("THÔNG BÁO" in texts())
            instrumentation.waitForIdleSync()
            SystemClock.sleep(700)
            val folder = File(context.getExternalFilesDir(null), "shots").apply { mkdirs() }
            File(folder, "app.png").outputStream().use {
                instrumentation.uiAutomation.takeScreenshot().compress(Bitmap.CompressFormat.PNG, 100, it)
            }
        }
    }
}
