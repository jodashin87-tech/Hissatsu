#!/usr/bin/env python3
"""Independent reproducibility check with fixed coin tie-breaking and missing-price write-off."""
from pathlib import Path
src=Path("research/hissatsu_stop_sweep_wide.py")
s=src.read_text()
a=s.index("VARIANTS=[")
b=s.index("\nreports=[]",a)
s=s[:a]+"""VARIANTS=[
  dict(name='Originale',atr_mult=None,max_roe_loss_pct=None,max_hours=0,be_trigger_pct=None),
  dict(name='TIME168',atr_mult=None,max_roe_loss_pct=None,max_hours=168,be_trigger_pct=None),
  dict(name='BE_7',atr_mult=None,max_roe_loss_pct=None,max_hours=0,be_trigger_pct=7),
  dict(name='BE_8',atr_mult=None,max_roe_loss_pct=None,max_hours=0,be_trigger_pct=8),
  dict(name='BE_9',atr_mult=None,max_roe_loss_pct=None,max_hours=0,be_trigger_pct=9),
]"""+s[b:]
old="top=allcoins[:100]"
if s.count(old)!=1:raise RuntimeError('No unique top100 assignment')
s=s.replace(old,"top=sorted(allcoins[:100],key=lambda m:m['coin']) # stable tie-break by asset symbol")
old="""    winners=sum(e['pnl_usd']>0 for e in events)"""
if s.count(old)!=1:raise RuntimeError('No unique winners summary')
insert="""    # Some coins have incomplete last-date candles. To avoid silently treating
    # reserved margin as free wallet capital, write off any remaining position
    # at full isolated-margin loss (conservative; NOT verified liquidation).
    for k,p in list(positions.items()):
        events.append(dict(strategy=tag,coin=use[k]['coin'],direction='LONG' if p['side']==1 else 'SHORT',
          leverage=p['leverage'],entry=str(GRID[p['enter']]),exit=str(GRID[last]),
          margin=round(p['margin'],4),pnl_usd=round(-p['margin']-p['fee'],5),
          exit_reason='NO_PRICE_WRITE_OFF',prob=p['prob'],holding_hours=(last-p['enter'])/4))
        del positions[k]
        counts['closed']+=1
    winners=sum(e['pnl_usd']>0 for e in events)"""
s=s.replace(old,insert)
s=s.replace("OUT=Path('backtest_sl_wide')","OUT=Path('backtest_sl_fixed')")
s=s.replace("('TP','SL','TIME','END')","('TP','SL','TIME','END','NO_PRICE_WRITE_OFF')")
start=s.index("(OUT/'methodology.md').write_text(")
end=s.index("print('DONE'",start)
s=s[:start]+"""(OUT/'methodology.md').write_text('''# Hissatsu 15m/4h 100-coin stop replay, reproducibility correction

Same 100 current Hyperliquid high-volume perp names as previous runs; 97 historical Binance USD-M futures 15-minute symbol histories matched. Wallet 100 USD, five positions, 8% isolated margin, same signal scoring and automatic leverage + 10% net ROE TP. Compare original liquidation-distance stop with 7-day time stop and BE ratchet activated after 15m candle closes with 7%, 8%, 9% gross ROE. Ratchet becomes active on *next* candle and moves SL to approximate fee/slip-adjusted breakeven. Stable alphabetically sorted universe fixes arbitrary tie-breaking from hour-to-hour turnover rank changes. Values at sample end written off at full margin if last candle unavailable, conservatively, and this is NOT verified liquidation. Fee 0.045% and assumed adverse slippage 0.05% per side, no funding. Current-time universe causes survivorship bias; this is NOT exact Hissatsu or Hyperliquid execution. Candles close in 15m and can conceal intrabar paths. Backtesting one historical year is insufficient to validate profitability.
''')
"""+s[end:]
out=Path('research/hissatsu_stop_sweep_fixed.py')
out.write_text(s)
compile(s,str(out),'exec')
print('CREATED_FIXED_STOP_COMPARISON',out,len(s),flush=True)
