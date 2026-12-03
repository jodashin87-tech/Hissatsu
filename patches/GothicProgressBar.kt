package com.hissatsu.perps.ui.components

import androidx.compose.animation.core.animateFloatAsState
import androidx.compose.animation.core.tween
import androidx.compose.foundation.Canvas
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.ui.Modifier
import androidx.compose.ui.geometry.CornerRadius
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.geometry.Size
import androidx.compose.ui.graphics.Brush
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.drawscope.Stroke
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import com.hissatsu.perps.core.Position
import com.hissatsu.perps.core.Fmt
import com.hissatsu.perps.ui.theme.Ink
import kotlin.math.abs
import kotlin.math.roundToInt

/**
 * 0 = STOP, 1 = TAKE PROFIT, indipendente dal verso LONG/SHORT.
 * La posizione d'ingresso e il prezzo corrente sono due indicatori distinti.
 */
fun tradeProgress(p: Position): Float {
    val span = p.tpPx - p.slPx
    if (!span.isFinite() || abs(span) < 1e-10 || !p.mark.isFinite()) return 0.5f
    return ((p.mark - p.slPx) / span).coerceIn(0.0, 1.0).toFloat()
}

@Composable
fun GothicProgressBar(p: Position, modifier: Modifier = Modifier) {
    val target = tradeProgress(p)
    val progress by animateFloatAsState(targetValue = target, animationSpec = tween(500), label = "progressToTarget")
    val span = p.tpPx - p.slPx
    val entry = if (p.entry.isFinite() && span.isFinite() && abs(span) > 1e-10) {
        ((p.entry - p.slPx) / span).coerceIn(0.0, 1.0).toFloat()
    } else 0.5f
    Column(modifier) {
        Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.SpaceBetween) {
            Text("STOP ${Fmt.price(p.slPx)}", color = Ink.Red, fontWeight = FontWeight.Bold, fontSize = 11.sp)
            Text("TP ${Fmt.price(p.tpPx)}", color = Ink.Green, fontWeight = FontWeight.Bold, fontSize = 11.sp)
        }
        Canvas(Modifier.fillMaxWidth().height(31.dp)) {
            val inset = 11.dp.toPx()
            val top = 7.dp.toPx()
            val w = size.width - 2 * inset
            val h = 16.dp.toPx()
            if (w <= 0f) return@Canvas
            val start = Offset(inset, top)
            val dim = Size(w, h)
            val corner = CornerRadius(h / 2f)
            drawRoundRect(Color(0xFF14091D), topLeft = Offset(inset - 2.dp.toPx(), top - 2.dp.toPx()),
                size = Size(w + 4.dp.toPx(), h + 4.dp.toPx()), cornerRadius = CornerRadius(h / 2f))
            drawRoundRect(Brush.horizontalGradient(listOf(Color(0xFFB63D69), Color(0xFF8452C0), Color(0xFF2DB87E))),
                topLeft = start, size = dim, cornerRadius = corner)
            drawRoundRect(Color(0xA3180B20), topLeft = Offset(inset + w * progress, top),
                size = Size(w * (1f - progress), h), cornerRadius = corner)
            drawRoundRect(Color(0xFFFFDA92), topLeft = start, size = dim,
                cornerRadius = corner, style = Stroke(width = 1.5.dp.toPx()))
            val entryX = inset + w * entry
            drawLine(Color.White.copy(alpha = 0.90f), Offset(entryX, top - 4.dp.toPx()),
                Offset(entryX, top + h + 4.dp.toPx()), strokeWidth = 2.dp.toPx())
            val cursorX = inset + w * progress
            drawCircle(Color(0xFF23102D), radius = 9.dp.toPx(), center = Offset(cursorX, top + h / 2f))
            drawCircle(Color(0xFFFFD88A), radius = 6.5.dp.toPx(), center = Offset(cursorX, top + h / 2f))
            drawCircle(Color.White, radius = 2.7.dp.toPx(), center = Offset(cursorX, top + h / 2f))
        }
        Text("${(target * 100).roundToInt()}% del percorso da SL a TP  ·  linea bianca = ingresso",
            color = Ink.Gray, fontSize = 10.sp, maxLines = 1)
    }
}