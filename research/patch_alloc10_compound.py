#!/usr/bin/env python3
"""Regenerate immutable 2026-12-03 frozen-universe Hissatsu comparison at 10% margin per trade.
Start from the exact previous 8% deterministic replay, leave all other parameters untouched.
"""
from pathlib import Path
src=Path('research/hissatsu_stop_sweep_fixed.py')
s=src.read_text()
needle='FEE=.00045; SLIPPAGE=.00050; MIN_NOTIONAL=10.5; ALLOC=.08; MAX_LEV=20'
assert s.count(needle)==1, 'Expected one previous 8% margin constant'
s=s.replace(needle,'FEE=.00045; SLIPPAGE=.00050; MIN_NOTIONAL=10.5; ALLOC=.10; MAX_LEV=20')
s=s.replace("OUT=Path('backtest_sl_fixed')","OUT=Path('backtest_alloc10_fixed')")
# Eliminate changing 2026-12-03 live HL response for same sample reproducibility.
a=s.index("s=requests.Session()")
b=s.index("(OUT/'hyperliquid_top100_snapshot.json')",a)
s=s[:a]+"""top=json.loads(Path('research/hissatsu_100_fixed_20261203.json').read_text())
assert len(top)==100 and len({r['coin'] for r in top})==100
top.sort(key=lambda m:m['coin'])
print('UNIVERSE_PINNED',len(top),flush=True)
"""+s[b:]
# Capture actual allocation used, along with market coverage, in each report.
before="return dict(variant=stop_variant['name'],strategy=tag,coin_coverage=ns,initial_usd=100"
after="return dict(variant=stop_variant['name'],margin_pct=int(ALLOC*100),strategy=tag,coin_coverage=ns,initial_usd=100"
assert s.count(before)==1
s=s.replace(before,after)
a=s.index('reports=[];trades=[];curves=[]')
b=s.index("(OUT/'summary.json').write_text",a)
s=s[:a]+"""reports=[];trades=[];curves=[]
# Re-run exact 8% baseline control to verify pinned market data yields prior answer.
ALLOC=.08
ctrl=dict(name='Originale_8pct_controllo',atr_mult=None,max_roe_loss_pct=None,max_hours=0,be_trigger_pct=None)
report,ev,mo=replay('15m','4h',ctrl)
reports.append(report);trades.extend(ev)
curves.extend(dict(strategy=report['strategy'],month=key,equity=round(value,5)) for key,value in mo.items())
print('RESULT',json.dumps(report,default=float),flush=True)
# Now EACH new margin is 10% of mark-to-market current total wallet EQUITY:
# equity = uncommitted cash + sum(isolated margin+open unrealized PnL).
# No static $10, no 10% of only free cash. Five slots enforced independently.
ALLOC=.10
for v in VARIANTS:
    report,ev,mo=replay('15m','4h',v)
    reports.append(report);trades.extend(ev)
    curves.extend(dict(strategy=report['strategy'],month=key,equity=round(value,5)) for key,value in mo.items())
    print('RESULT',json.dumps(report,default=float),flush=True)
# Supplemental checks on the two alternative timeframe choices, with original and BE7 stops.
for entry_tf,trend_tf in [('15m','1h'),('1h','4h')]:
    for v in [VARIANTS[0],next(x for x in VARIANTS if x['name']=='BE_7')]:
        report,ev,mo=replay(entry_tf,trend_tf,v)
        reports.append(report);trades.extend(ev)
        curves.extend(dict(strategy=report['strategy'],month=key,equity=round(value,5)) for key,value in mo.items())
        print('RESULT',json.dumps(report,default=float),flush=True)
print('TRAIN_RANKING_15M_4H',[(r['variant'],r['train_pnl_usd']) for r in sorted([r for r in reports if r['margin_pct']==10 and r['strategy'].startswith('15m/4h')],key=lambda x:x['train_pnl_usd'],reverse=True)],flush=True)
"""+s[b:]
a=s.index("(OUT/'methodology.md').write_text(")
b=s.index("print('DONE'",a)
s=s[:a]+"""(OUT/'methodology.md').write_text('''# Hissatsu portfolio rerun: margin 10% of CURRENT compounded total wallet equity, at most 5 positions

Date range 2025-12-03 to 2026-12-02 UTC; prior 8% source kept identical except ALLOC=.10 and static list of the same top 100 Hyperliquid high-volume perp names from the prior experiment. 97/100 names mapped to Binance USD-M futures 15m available histories. Top100 snapshot pinned to prevent universe drift. Hunter selects top liquid movers from this frozen set each 15m; see attached trades.csv and coverage.json.

Position sizing: margin = 0.10 * (free cash + current isolated margin in all open positions + unrealized P&L on these positions) at the next candle open, then isolated margin and entry fee deducted from free cash. Thus it COMPOUNDS as wallet equity grows or shrinks, and never opens position number 6. Min order notional and available margin guards are respected. Initial equity $100 => $10 initial margin if sufficient free cash; with $120 equity => $12 margin; $80 equity => $8 margin. Leverage is chosen automatically, subject to each asset's 2026-12-03 cap and global 20x maximum. Max five simultaneous positions with one per coin.

Strategy cross-check on 15m/4h: Originale, TIME168 (168-hour expiry), BE_7, BE_8, BE_9 (raise stop to fee/slippage-adjusted break-even when a CLOSED 15-minute candle confirms gross ROE >=7, 8, 9; stop active from following candle). Also test Originale and BE7 for 15m/1h and 1h/4h. An 8% control of previous configuration is included in this replay to check repeatability. Take profit at target +10% ROE net, other risk logic unchanged. Entry on next 15m open from signal, stop filled conservatively first if TP and SL touched same candle. Fee 0.045% and adverse slippage 0.05% per side assumed. Top100 current as-of-date names (survivorship bias) are NOT exact dynamic historic top100. No accurate historic Hyperliquid funding, books, exchange fills, intrabar 5-second logic, liquidations. Results are exploratory and do not warrant automatic deployment.

Important distinction: 10% MARGIN per trade is NOT a fixed percentage of allowed wallet loss or trade notional: notional = margin * automatic leverage. No claim that all available cash is invested at five concurrent slots; the other 50% remains uncommitted except P&L and fees. End-of-data missing prices write off outstanding isolated margin, not exact exchange liquidation. No backtest can prove future returns.
''')
"""+s[b:]
s=s.replace('Portfolio: 100 USD equity, isolated 8% margin/trade','Portfolio: 100 USD equity, isolated 10% dynamic wallet margin/trade')
out=Path('research/hissatsu_alloc10_compound.py')
out.write_text(s)
compile(s,str(out),'exec')
print('CREATED_ALLOC10_SCRIPT',len(s),flush=True)
