package com.hissatsu.perps.ui.components

import androidx.compose.foundation.Image
import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.BoxWithConstraints
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.Brush
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.layout.ContentScale
import androidx.compose.ui.res.painterResource
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import com.hissatsu.perps.core.Fmt
import com.hissatsu.perps.core.Position
import com.hissatsu.perps.ui.theme.Ink

/**
 * Layout compatto per Hissatsu 1.4.1.
 * UNA sola illustrazione, racchiusa in una cornice intenzionale (mai un PNG
 * rettangolare sovrapposto alla barra). SL, TP, ingresso e mark rimangono
 * leggibili anche sui telefoni stretti. La barra e' disegnata separatamente,
 * usando il prezzo reale; le immagini sono puramente decorative.
 */
@Composable
fun WaifuOnBar(p: Position, warrior: Int, modifier: Modifier = Modifier) {
    val mood = ChibiRoster.mood(p)
    val frame = RoundedCornerShape(13.dp)
    Column(modifier.fillMaxWidth()) {
        BoxWithConstraints(Modifier.fillMaxWidth()) {
            val portraitWidth = (maxWidth * 0.38f).coerceIn(100.dp, 136.dp)
            val labelWidth = (maxWidth - portraitWidth - 12.dp).coerceAtLeast(110.dp)
            Row(
                Modifier.fillMaxWidth(),
                horizontalArrangement = Arrangement.spacedBy(12.dp),
                verticalAlignment = Alignment.CenterVertically
            ) {
                Box(
                    Modifier.width(portraitWidth).height(94.dp)
                        .clip(frame)
                        .background(Color(0xFF2C1539))
                        .border(1.5.dp, Ink.Yellow.copy(alpha = 0.84f), frame)
                ) {
                    Image(
                        painter = painterResource(WaifuBarSprites.image(warrior, mood)),
                        contentDescription = "${ChibiRoster.names[warrior]} - ${ChibiRoster.label(mood)}",
                        modifier = Modifier.fillMaxSize(),
                        contentScale = ContentScale.Crop
                    )
                    Box(
                        Modifier.align(Alignment.BottomCenter).fillMaxWidth().height(18.dp)
                            .background(Brush.verticalGradient(listOf(Color.Transparent, Color(0xD51A0B26))))
                    )
                }
                Column(Modifier.width(labelWidth), verticalArrangement = Arrangement.spacedBy(5.dp)) {
                    Text(
                        ChibiRoster.names[warrior].uppercase(),
                        fontSize = 12.sp, color = Ink.Yellow,
                        fontWeight = FontWeight.Black, maxLines = 1,
                        overflow = TextOverflow.Ellipsis
                    )
                    Text(
                        ChibiRoster.label(mood),
                        fontSize = 10.sp, color = ChibiRoster.color(mood),
                        fontWeight = FontWeight.SemiBold, maxLines = 1,
                        overflow = TextOverflow.Ellipsis
                    )
                    Text("INGRESSO  ${Fmt.price(p.entry)}", color = Ink.Paper, fontSize = 11.sp, maxLines = 1)
                    Text("ATTUALE   ${Fmt.price(p.mark)}", color = Ink.Paper, fontSize = 11.sp, maxLines = 1)
                }
            }
        }
        GothicProgressBar(p, Modifier.fillMaxWidth().padding(top = 8.dp))
    }
}