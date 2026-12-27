package io.github.pnthang04.ocrrt

import android.annotation.SuppressLint
import android.content.Context
import android.graphics.Bitmap
import android.graphics.Canvas
import android.graphics.Color
import android.graphics.Matrix
import android.graphics.Paint
import android.graphics.Path
import android.view.MotionEvent
import android.view.View
import kotlin.math.abs
import kotlin.math.cos
import kotlin.math.min
import kotlin.math.sin

/** Ảnh trang giấy và khung từng dòng. Chọn một dòng thì ảnh phóng tới dòng đó để đối chiếu. */
class PageView(context: Context) : View(context) {
    var onPick: (Int) -> Unit = {}
    private var page: Bitmap? = null
    private var boxes = listOf<Box>()
    private val doubtful = HashSet<Int>()
    private var active = -1
    private val toView = Matrix()
    private val imagePaint = Paint(Paint.FILTER_BITMAP_FLAG)
    private val boxPaint = Paint(Paint.ANTI_ALIAS_FLAG)
    private val path = Path()

    fun show(bitmap: Bitmap) {
        page = bitmap
        boxes = emptyList()
        doubtful.clear()
        active = -1
        invalidate()
    }

    fun setBoxes(found: List<Box>) {
        boxes = found
        invalidate()
    }

    fun markDoubtful(index: Int) {
        doubtful.add(index)
        invalidate()
    }

    fun activate(index: Int) {
        active = index
        invalidate()
    }

    private fun updateMatrix(bitmap: Bitmap) {
        val fit = min(width.toFloat() / bitmap.width, height.toFloat() / bitmap.height)
        val box = boxes.getOrNull(active)
        toView.reset()
        if (box == null) {
            toView.setScale(fit, fit)
            toView.postTranslate((width - bitmap.width * fit) / 2, (height - bitmap.height * fit) / 2)
            return
        }
        val lineWidth = (box.w * abs(cos(box.angle)) + box.h * abs(sin(box.angle))).toFloat()
        val scale = (0.94f * width / lineWidth).coerceIn(fit, maxOf(fit, 0.3f * height / box.h.toFloat()))
        toView.setTranslate(-box.cx.toFloat(), -box.cy.toFloat())
        toView.postScale(scale, scale)
        toView.postTranslate(width / 2f, height / 2f)
    }

    override fun onDraw(canvas: Canvas) {
        val bitmap = page ?: return
        updateMatrix(bitmap)
        canvas.save()
        canvas.concat(toView)
        canvas.drawBitmap(bitmap, 0f, 0f, imagePaint)
        val scale = toView.mapRadius(1f)
        boxes.forEachIndexed { i, box ->
            canvas.save()
            canvas.translate(box.cx.toFloat(), box.cy.toFloat())
            canvas.rotate(Math.toDegrees(box.angle).toFloat())
            path.rewind()
            path.addRect(-box.w.toFloat() / 2, -box.h.toFloat() / 2, box.w.toFloat() / 2, box.h.toFloat() / 2, Path.Direction.CW)
            if (i in doubtful) {
                boxPaint.style = Paint.Style.FILL
                boxPaint.color = DOUBT_FILL
                canvas.drawPath(path, boxPaint)
            }
            boxPaint.style = Paint.Style.STROKE
            boxPaint.strokeWidth = resources.displayMetrics.density * (if (i == active) 2.5f else 1f) / scale
            boxPaint.color = if (i in doubtful) DOUBT_LINE else LINE
            canvas.drawPath(path, boxPaint)
            canvas.restore()
        }
        canvas.restore()
    }

    @SuppressLint("ClickableViewAccessibility") // danh sách dòng bên dưới là đường thay thế cho trình đọc màn hình
    override fun onTouchEvent(event: MotionEvent): Boolean {
        if (event.action != MotionEvent.ACTION_UP) return page != null
        val inverse = Matrix()
        if (!toView.invert(inverse)) return true
        val at = floatArrayOf(event.x, event.y)
        inverse.mapPoints(at)
        onPick(
            boxes.indexOfFirst { box ->
                val dx = at[0] - box.cx
                val dy = at[1] - box.cy
                abs(dx * cos(box.angle) + dy * sin(box.angle)) <= box.w / 2 &&
                    abs(-dx * sin(box.angle) + dy * cos(box.angle)) <= box.h / 2
            },
        )
        return true
    }

    private companion object {
        val LINE = Color.rgb(15, 92, 77)
        val DOUBT_LINE = Color.rgb(196, 127, 0)
        val DOUBT_FILL = Color.argb(70, 255, 200, 0)
    }
}
