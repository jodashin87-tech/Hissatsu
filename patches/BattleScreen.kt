package com.hissatsu.perps.ui.screens

import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.PaddingValues
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.material3.AlertDialog
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.saveable.rememberSaveable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.lifecycle.compose.collectAsStateWithLifecycle
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import com.hissatsu.perps.core.ClosedTrade
import com.hissatsu.perps.core.EngineSnapshot
import com.hissatsu.perps.core.Fmt
import com.hissatsu.perps.core.Position
import com.hissatsu.perps.core.journal.Analysis
import com.hissatsu.perps.ui.components.Caption
import com.hissatsu.perps.ui.components.HSpace
import com.hissatsu.perps.ui.components.WaifuOnBar
import com.hissatsu.perps.ui.components.ChibiPortrait
import com.hissatsu.perps.ui.components.ChibiRoster
import com.hissatsu.perps.ui.components.Mood
import com.hissatsu.perps.ui.components.InkButton
import com.hissatsu.perps.ui.components.MangaPanel
import com.hissatsu.perps.ui.components.Shout
import com.hissatsu.perps.ui.components.Stamp
import com.hissatsu.perps.ui.components.VSpace
import com.hissatsu.perps.ui.components.WarriorShowcase
import com.hissatsu.perps.ui.components.WarriorPortrait
import com.hissatsu.perps.ui.components.sideColor
import com.hissatsu.perps.ui.theme.Ink

@Composable
fun BattleScreen(s: EngineSnapshot, a: UiActions) {
    var toClose by remember { mutableStateOf<String?>(null) }
    var closeAll by remember { mutableStateOf(false) }
    val now = System.currentTimeMillis()

    LazyColumn(
        Modifier.fillMaxSize(),
        contentPadding = PaddingValues(14.dp),
        verticalArrangement = Arrangement.spacedBy(12.dp)
    ) {
        item {
            Row(verticalAlignment = Alignment.CenterVertically) {
                Caption("IN COMBATTIMENTO · ${s.positions.size}")
                HSpace(8.dp)
                if (s.managedCount > 0) {
                    InkButton("RITIRATA GENERALE", onClick = { closeAll = true }, fill = Ink.Red, textColor = Ink.White)
                }
            }
        }
        if (s.positions.isEmpty()) {
            item {
                Text("Nessuna posizione aperta.", color = Ink.Paper, fontSize = 13.sp)
            }
        }
        items(s.positions) { p ->
            PositionCard(p, now) { toClose = p.coin }
        }
        item {
            VSpace(4.dp)
            JournalPanel(s, a)
        }
        item {
            VSpace(4.dp)
            Caption("STORIA DELLE BATTAGLIE · ${s.stats.trades}")
        }
        if (s.history.isEmpty()) {
            item { Text("Ancora nessuna battaglia conclusa.", color = Ink.Paper, fontSize = 13.sp) }
        }
        items(s.history.take(80)) { t -> TradeRow(t) }
        item {
            VSpace(4.dp)
            Caption("REGISTRO COMPLETO")
        }
        items(s.logs) { LogRow(it) }
    }

    toClose?.let { coin ->
        AlertDialog(
            onDismissRequest = { toClose = null },
            title = { Text("Ritirata da $coin?", fontWeight = FontWeight.Black) },
            text = { Text("Chiudo subito la posizione a mercato e annullo TP e SL.") },
            confirmButton = {
                TextButton(onClick = {
                    a.engine.closePosition(coin)
                    toClose = null
                }) { Text("CHIUDI", color = Ink.Red, fontWeight = FontWeight.Black) }
            },
            dismissButton = { TextButton(onClick = { toClose = null }) { Text("Annulla") } }
        )
    }
    if (closeAll) {
        AlertDialog(
            onDismissRequest = { closeAll = false },
            title = { Text("Ritirata generale?", fontWeight = FontWeight.Black) },
            text = { Text("Chiudo a mercato tutte le ${s.managedCount} posizioni gestite dal bot.") },
            confirmButton = {
                TextButton(onClick = {
                    a.engine.closeAllManaged()
                    closeAll = false
                }) { Text("CHIUDI TUTTO", color = Ink.Red, fontWeight = FontWeight.Black) }
            },
            dismissButton = { TextButton(onClick = { closeAll = false }) { Text("Annulla") } }
        )
    }
}

@Composable
private fun PositionCard(p: Position, now: Long, onClose: () -> Unit) {
    val pnl = p.upnl - p.fundingPaid
    val warrior = ChibiRoster.index(p.id)
    val mood = ChibiRoster.mood(p)
    MangaPanel(padding = 10.dp) {
        Row(Modifier.fillMaxWidth(), verticalAlignment = Alignment.CenterVertically) {
            Column(Modifier.weight(1f)) {
                Row(verticalAlignment = Alignment.CenterVertically) {
                    Text(p.coin, color = Ink.Paper, fontSize = 20.sp, fontWeight = FontWeight.Black)
                    HSpace(8.dp)
                    Stamp(p.side.label, sideColor(p.side), rotation = 0f, size = 10.sp)
                }
                Text("Leva ${p.leverage}x  ·  ${if (p.managed) "GESTITA" else "ESTERNA"}",
                    color = Ink.Gray, fontSize = 11.sp)
            }
            Column(horizontalAlignment = Alignment.End) {
                Text(Fmt.signedUsd(pnl), color = if (pnl >= 0) Ink.Green else Ink.Red,
                    fontSize = 20.sp, fontWeight = FontWeight.Black)
                Text(Fmt.pct(p.roePct, 1), color = if (pnl >= 0) Ink.Green else Ink.Red, fontSize = 12.sp)
            }
        }
        VSpace(9.dp)
        if (p.managed && p.tpPx > 0 && p.slPx > 0) {
            WaifuOnBar(p, warrior)
        } else {
            Text("Posizione esterna: nessun livello protettivo gestito dalla squadra.",
                color = Ink.Gray, fontSize = 11.sp)
        }
        VSpace(7.dp)
        Row(Modifier.fillMaxWidth(), verticalAlignment = Alignment.CenterVertically) {
            Text("Margine ${Fmt.usd(p.margin)} · Liq ${if (p.liqPx > 0) Fmt.price(p.liqPx) else "—"}" +
                    (if (p.openedAt > 0) " · ${Fmt.duration(now - p.openedAt)}" else ""),
                color = Ink.Gray, fontSize = 10.sp, modifier = Modifier.weight(1f), maxLines = 2)
            if (p.managed && p.tpPx > 0 && p.slPx > 0) {
                InkButton("RITIRATA", onClick = onClose, fill = Ink.Red, textColor = Ink.White)
            }
        }
    }
}

@Composable
private fun TradeRow(t: ClosedTrade) {
    val win = t.pnl > 0
    Row(
        Modifier
            .fillMaxWidth()
            .background(Ink.Paper)
            .padding(horizontal = 10.dp, vertical = 8.dp),
        verticalAlignment = Alignment.CenterVertically
    ) {
        ChibiPortrait(ChibiRoster.index(t.id), if(win) Mood.WIN else Mood.CRY, 52.dp)
        HSpace(5.dp)
        Stamp(if (win) "WIN" else "K.O.", if (win) Ink.Green else Ink.Red, rotation = -6f, size = 11.sp)
        HSpace(10.dp)
        Column(Modifier.weight(1f)) {
            Text(
                "${t.coin} ${t.side.label} ${t.leverage}x · ${reasonLabel(t.reason)}",
                color = Ink.Black, fontSize = 13.sp, fontWeight = FontWeight.Black
            )
            Text(
                "${Fmt.price(t.entry)} → ${Fmt.price(t.exit)} · ${Fmt.dateTime(t.closedAt)}" + if (t.live) " · reale" else "",
                color = Ink.Gray, fontSize = 11.sp
            )
        }
        Column(horizontalAlignment = Alignment.End) {
            Text(Fmt.signedUsd(t.pnl), color = if (win) Ink.Green else Ink.Red, fontSize = 15.sp, fontWeight = FontWeight.Black)
            Text(Fmt.pct(t.roePct, 1), color = if (win) Ink.Green else Ink.Red, fontSize = 11.sp)
        }
    }
}

private fun reasonLabel(r: String): String = when (r) {
    "TP" -> "take profit"
    "SL" -> "stop loss"
    "LIQ" -> "liquidata"
    "MANUALE" -> "manuale"
    "EST" -> "chiusa fuori dal bot"
    else -> r.lowercase()
}

@Composable
private fun JournalPanel(s: EngineSnapshot, a: UiActions) {
    val preview by a.engine.report.collectAsStateWithLifecycle()
    var days by rememberSaveable { mutableStateOf<Int?>(7) }
    LaunchedEffect(days, s.stats.trades) { a.engine.refreshReport(days) }

    MangaPanel {
        Row(verticalAlignment = Alignment.CenterVertically) {
            Shout("DIARIO", size = 24.sp, color = Ink.Black, shadow = Ink.Yellow)
            HSpace(8.dp)
            Text("日誌", color = Ink.Red, fontSize = 20.sp, fontWeight = FontWeight.Black)
        }
        Text(
            "Statistiche, errori ricorrenti e cosa cambiare, calcolati sui dati della squadra.",
            color = Ink.Gray, fontSize = 12.sp
        )
        VSpace(10.dp)
        Row(horizontalArrangement = Arrangement.spacedBy(6.dp)) {
            for ((label, value) in listOf("24H" to 1, "7 GIORNI" to 7, "30 GIORNI" to 30, "TUTTO" to null)) {
                PeriodChip(label, days == value) { days = value }
            }
        }
        VSpace(10.dp)
        val an = preview?.takeIf { it.days == days }?.analysis
        if (an == null) {
            Text("Analisi in corso…", color = Ink.Gray, fontSize = 12.sp)
        } else {
            JournalStats(an)
            VSpace(10.dp)
            Text("COSA CAMBIARE", color = Ink.Black, fontSize = 12.sp, fontWeight = FontWeight.Black, letterSpacing = 1.sp)
            VSpace(4.dp)
            an.suggestions.take(5).forEach { tip ->
                Row(Modifier.padding(vertical = 3.dp)) {
                    Text("▸ ", color = Ink.Red, fontSize = 13.sp, fontWeight = FontWeight.Black)
                    Text(tip, color = Ink.Black, fontSize = 12.sp)
                }
            }
            if (an.suggestions.size > 5) {
                Text("+${an.suggestions.size - 5} altre indicazioni nel file del diario.", color = Ink.Gray, fontSize = 11.sp)
            }
        }
        VSpace(12.dp)
        InkButton("SCARICA DIARIO (.ZIP)", onClick = { a.saveJournal(days) }, modifier = Modifier.fillMaxWidth())
        VSpace(6.dp)
        Row(horizontalArrangement = Arrangement.spacedBy(6.dp)) {
            InkButton("CONDIVIDI ZIP", onClick = { a.shareJournal(days) }, fill = Ink.White, modifier = Modifier.weight(1f))
            InkButton("INVIA REPORT", onClick = { a.shareReport(days) }, fill = Ink.White, modifier = Modifier.weight(1f))
        }
        VSpace(6.dp)
        Text(
            "Lo zip contiene diario.md (report e consigli), operazioni.csv e segnali.csv (apribili con Excel o Fogli) " +
                "e registro.txt (log completo). INVIA REPORT condivide solo diario.md, comodo da mandare a Claude per un'analisi.",
            color = Ink.Gray, fontSize = 11.sp
        )
    }
}

@Composable
private fun PeriodChip(label: String, selected: Boolean, onClick: () -> Unit) {
    Box(
        Modifier
            .background(if (selected) Ink.Black else Ink.Paper)
            .border(2.dp, Ink.Black)
            .clickable(onClick = onClick)
            .padding(horizontal = 8.dp, vertical = 5.dp)
    ) {
        Text(label, color = if (selected) Ink.Yellow else Ink.Black, fontSize = 11.sp, fontWeight = FontWeight.Black)
    }
}

@Composable
private fun JournalStats(an: Analysis) {
    val be = an.breakevenWinRate
    val wrColor = when {
        an.trades == 0 || be == null -> Ink.Black
        an.winRate >= be -> Ink.Green
        else -> Ink.Red
    }
    Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.spacedBy(6.dp)) {
        MiniStat("OPERAZIONI", "${an.trades}", Ink.Black, Modifier.weight(1f))
        MiniStat("WIN RATE", "${Fmt.num(an.winRate, 0)}%", wrColor, Modifier.weight(1f))
        MiniStat("PAREGGIO", be?.let { "${Fmt.num(it, 0)}%" } ?: "—", Ink.Black, Modifier.weight(1f))
    }
    VSpace(6.dp)
    Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.spacedBy(6.dp)) {
        MiniStat("PROFIT F.", an.profitFactor?.let { Fmt.num(it, 2) } ?: "—",
            if ((an.profitFactor ?: 1.0) >= 1.0) Ink.Green else Ink.Red, Modifier.weight(1f))
        MiniStat("PER COLPO", Fmt.signedUsd(an.expectancy), if (an.expectancy >= 0) Ink.Green else Ink.Red, Modifier.weight(1f))
        MiniStat("MAX DD", "-${Fmt.num(an.maxDrawdownPct, 1)}%", Ink.Red, Modifier.weight(1f))
    }
}

@Composable
private fun MiniStat(label: String, value: String, color: Color, modifier: Modifier) {
    Column(
        modifier
            .background(Ink.PaperDark)
            .border(2.dp, Ink.Black)
            .padding(horizontal = 6.dp, vertical = 5.dp)
    ) {
        Text(label, color = Ink.Gray, fontSize = 9.sp, fontWeight = FontWeight.Black, maxLines = 1)
        Text(value, color = color, fontSize = 15.sp, fontWeight = FontWeight.Black, maxLines = 1)
    }
}