#!/usr/bin/env python3
"""Second independent stop sweep: preserve wide original stop until timed exit or profit-protection.
Run AFTER patch_stop_sweep.py generated research/hissatsu_stop_sweep.py.
"""
from pathlib import Path
p=Path("research/hissatsu_stop_sweep.py")
s=p.read_text()
a=s.index("VARIANTS=[")
b=s.index("\nreports=[]",a)
s=s[:a]+"""VARIANTS=[
  dict(name='Originale',atr_mult=None,max_roe_loss_pct=None,max_hours=0,be_trigger_pct=None),
  dict(name='TIME24',atr_mult=None,max_roe_loss_pct=None,max_hours=24,be_trigger_pct=None),
  dict(name='TIME72',atr_mult=None,max_roe_loss_pct=None,max_hours=72,be_trigger_pct=None),
  dict(name='TIME168',atr_mult=None,max_roe_loss_pct=None,max_hours=168,be_trigger_pct=None),
  dict(name='ATR6_CAP40',atr_mult=6,max_roe_loss_pct=40,max_hours=0,be_trigger_pct=None),
  dict(name='ATR10_CAP60',atr_mult=10,max_roe_loss_pct=60,max_hours=0,be_trigger_pct=None),
  dict(name='BE_6',atr_mult=None,max_roe_loss_pct=None,max_hours=0,be_trigger_pct=6),
  dict(name='BE_8',atr_mult=None,max_roe_loss_pct=None,max_hours=0,be_trigger_pct=8),
  dict(name='BE_6_TIME72',atr_mult=None,max_roe_loss_pct=None,max_hours=72,be_trigger_pct=6)
]"""+s[b:]
old="""            if t==last and out is None:out=float(cl[k,t]);why='END'
            if out is not None:"""
new="""            if t==last and out is None:out=float(cl[k,t]);why='END'
            # Profit protection activates AFTER close of the observed bar;
            # it only changes the stop for the NEXT 15-min bar (no same-bar lookahead).
            if out is None and stop_variant.get('be_trigger_pct') is not None and np.isfinite(cl[k,t]):
                gross_roe=100*side*(float(cl[k,t])-p['price'])/p['price']*p['leverage']
                if gross_roe>=stop_variant['be_trigger_pct']:
                    # Approximate break-even including both-side fees and adverse slippage.
                    beprice=p['price']*(1+side*2*(FEE+SLIPPAGE))
                    if side==1:p['stop']=max(p['stop'],beprice)
                    else:p['stop']=min(p['stop'],beprice)
            if out is not None:"""
if s.count(old)!=1:raise RuntimeError('Could not locate stop management insertion point')
s=s.replace(old,new)
old="""# Use *training interval only* to choose one candidate (no use of Aug-Dec results).
train_pool=[r for r in reports if r['variant']!='Originale']
best_train=max(train_pool,key=lambda r:(r['train_pnl_usd'],r['max_dd_pct']))
print('BEST_SELECTED_ON_TRAIN_ONLY',best_train['variant'],flush=True)
for ent,trd in [('15m','1h'),('1h','4h')]:
    v=next(x for x in VARIANTS if x['name']==best_train['variant'])
    report,ev,mo=replay(ent,trd,v)
    reports.append(report);trades.extend(ev)
    curves.extend(dict(strategy=report['strategy'],month=key,equity=round(value,5)) for key,value in mo.items())
    print('RESULT',json.dumps(report,default=float),flush=True)
"""
if s.count(old)!=1:raise RuntimeError('Could not locate train-selected cross-TF replay')
s=s.replace(old,"""# For fair selection, compare 15m/4h variants only, identical baseline and data.
print('TRAIN_RANKING',[(x['variant'],x['train_pnl_usd']) for x in sorted(reports,key=lambda x:x['train_pnl_usd'],reverse=True)],flush=True)
""")
s=s.replace("OUT=Path('backtest_sl_sweep')","OUT=Path('backtest_sl_wide')")
start=s.index("(OUT/'methodology.md').write_text(")
end=s.index("print('DONE'",start)
s=s[:start]+"""(OUT/'methodology.md').write_text('''# Hissatsu 15m/4h stop variation: wide stops vs time stops vs profit protection

Same current-day Hyperliquid top100 snapshot/Binance historical USD-M 15m OHLC, 97 covered of 100, wallet $100, 8% margin, 5 max concurrent positions, MACD/Signal/Hunter/Filter/Hissatsu-like entry and 10% ROE take-profit as baseline. Stop tests only change the following: TIME24, TIME72, TIME168 close the position at the bar close after 24/72/168 h; ATR6_CAP40 caps the stop by 6x ATR and 40% ROE net, ATR10_CAP60 by 10x ATR and 60% ROE net; BE_6/BE_8 promote original wide stop to approximately net break-even after the candle CLOSE confirms >=6% / >=8% gross ROE, effective next bar. BE_6_TIME72 combines two protective measures.

Stops evaluated before takes when both touched on one 15min candle. No intrabar data, gaps possible. Fees and slippage assumed 0.045% and 0.05% each side. Not exact live Hissatsu/Hyperliquid; no historic funding, exchange depth, time-varying venue coins, possible early liquidation, exchange prices, and current-coin selection survivor bias. Signal future leak prevented by acting after candle close; all variants share data and 15m/4h configuration. Comparison is exploratory and subject to overfitting. NEVER deploy on production without separate validation.
''')
"""+s[end:]
out=Path('research/hissatsu_stop_sweep_wide.py')
out.write_text(s)
compile(s,str(out),'exec')
print('CREATED_WIDE_STOP_COMPARISON',out,len(s),flush=True)
