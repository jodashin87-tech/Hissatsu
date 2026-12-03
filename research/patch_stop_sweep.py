#!/usr/bin/env python3
"""Build a controlled stop-only experiment from the archived Hissatsu-like replay.
Do not modify the original APK or baseline strategy.
"""
from pathlib import Path
src=Path("research/hissatsu_multi100_replay.py")
s=src.read_text()
def repl(before,after):
    global s
    if s.count(before)!=1: raise RuntimeError(f"Expected exactly one occurrence {before[:80]!r}; actual {s.count(before)}")
    s=s.replace(before,after)

repl("OUT=Path('backtest_multi100')","OUT=Path('backtest_sl_sweep')")
repl("def replay(entry_tf,trend_tf):\n    tag=f'{entry_tf}/{trend_tf}'",
     """def replay(entry_tf,trend_tf, stop_variant):
    tag=f"{entry_tf}/{trend_tf} [{stop_variant['name']}]"
""".rstrip())
repl("""                lev,stop,take,margin=planned
                size=margin*lev/price""",
     """                lev,stop,take,margin=planned
                if stop_variant['atr_mult'] is not None:
                    # Changed ONLY the stop: same leverage, same TP, same entry signal and margin.
                    # Stop price distance is the tightest of original liq stop, ATR, ROE loss cap.
                    # Subtract both ways cost (fees + expected slippage) from the margin loss cap.
                    cap_net=stop_variant['max_roe_loss_pct']/100.
                    cap_dist=(cap_net/max(lev,1)-2*(FEE+SLIPPAGE))*price
                    atr_dist=stop_variant['atr_mult']*current_atr
                    original_dist=sd*(price-stop)
                    dist=min(original_dist,cap_dist,atr_dist)
                    if dist/price < .0025:
                        counts['rejected_risk']+=1
                        continue
                    stop=price-sd*dist
                size=margin*lev/price""")
repl("""            if t==last and out is None:out=float(cl[k,t]);why='END'""",
     """            if out is None and stop_variant['max_hours'] and t-p['enter']>=4*stop_variant['max_hours']:
                out=float(cl[k,t]);why='TIME'
            if t==last and out is None:out=float(cl[k,t]);why='END'""")
repl("""    return dict(strategy=tag,coin_coverage=ns,initial_usd=100,final_usd=round(cash,4),""",
     """    pospnl=[float(e['pnl_usd']) for e in events if e['pnl_usd']>0]
    negpnl=[float(e['pnl_usd']) for e in events if e['pnl_usd']<0]
    train=[e for e in events if e['entry']<'2026-08-01']
    exits={key:sum(e['exit_reason']==key for e in events) for key in ('TP','SL','TIME','END')}
    return dict(variant=stop_variant['name'],strategy=tag,coin_coverage=ns,initial_usd=100,final_usd=round(cash,4),""")
repl("""       max_concurrent=max_concurrent,holdout_trades=len(hold),""",
     """       max_concurrent=max_concurrent,holdout_trades=len(hold),train_trades=len(train),
       avg_win_usd=round(sum(pospnl)/len(pospnl),4) if pospnl else 0,
       avg_loss_usd=round(sum(negpnl)/len(negpnl),4) if negpnl else 0,
       train_pnl_usd=round(sum(float(e['pnl_usd']) for e in train),4),
       profit_factor=round(sum(pospnl)/abs(sum(negpnl)),3) if negpnl else None,
       exit_reasons=exits,""")
before="""reports=[];trades=[];curves=[]
for ent,trd in [('15m','4h'),('15m','1h'),('1h','4h')]:
    report,ev,mo=replay(ent,trd)
    reports.append(report);trades.extend(ev)
    curves.extend(dict(strategy=report['strategy'],month=key,equity=round(value,5)) for key,value in mo.items())
    print('RESULT',json.dumps(report),flush=True)
(OUT/'summary.json').write_text(json.dumps(reports,indent=2))
pd.DataFrame(trades).to_csv(OUT/'trades.csv',index=False)
pd.DataFrame(curves).to_csv(OUT/'monthly_equity.csv',index=False)
"""
after="""VARIANTS=[
  dict(name='Originale',atr_mult=None,max_roe_loss_pct=None,max_hours=0),
  dict(name='ATR1.2_CAP10',atr_mult=1.2,max_roe_loss_pct=10,max_hours=0),
  dict(name='ATR1.8_CAP12',atr_mult=1.8,max_roe_loss_pct=12,max_hours=0),
  dict(name='ATR2.2_CAP15',atr_mult=2.2,max_roe_loss_pct=15,max_hours=0),
  dict(name='ATR2.8_CAP20',atr_mult=2.8,max_roe_loss_pct=20,max_hours=0),
  dict(name='ATR2.2_CAP15_TIME72',atr_mult=2.2,max_roe_loss_pct=15,max_hours=72),
]
reports=[];trades=[];curves=[]
for variant in VARIANTS:
    report,ev,mo=replay('15m','4h',variant)
    reports.append(report);trades.extend(ev)
    curves.extend(dict(strategy=report['strategy'],month=key,equity=round(value,5)) for key,value in mo.items())
    print('RESULT',json.dumps(report,default=float),flush=True)
# Use *training interval only* to choose one candidate (no use of Aug-Dec results).
train_pool=[r for r in reports if r['variant']!='Originale']
best_train=max(train_pool,key=lambda r:(r['train_pnl_usd'],r['max_dd_pct']))
print('BEST_SELECTED_ON_TRAIN_ONLY',best_train['variant'],flush=True)
for ent,trd in [('15m','1h'),('1h','4h')]:
    v=next(x for x in VARIANTS if x['name']==best_train['variant'])
    report,ev,mo=replay(ent,trd,v)
    reports.append(report);trades.extend(ev)
    curves.extend(dict(strategy=report['strategy'],month=key,equity=round(value,5)) for key,value in mo.items())
    print('RESULT',json.dumps(report,default=float),flush=True)
(OUT/'summary.json').write_text(json.dumps(reports,indent=2,default=float))
pd.DataFrame(trades).to_csv(OUT/'trades.csv',index=False)
pd.DataFrame(curves).to_csv(OUT/'monthly_equity.csv',index=False)
(OUT/'variants.json').write_text(json.dumps(VARIANTS,indent=2))
"""
repl(before,after)
# Old static documentation is replaced so there's no ambiguity about the variants.
start=s.index("(OUT/'methodology.md').write_text(")
end=s.index("print('DONE'",start)
s=s[:start]+"""(OUT/'methodology.md').write_text('''# Hissatsu 100 market, five concurrent positions — STOP ONLY comparison

Dates: 2025-12-03 through 2026-12-02 UTC. BTC and altcoin Binance USD-M futures 15-minute history, not Hyperliquid execution. Same entry and Hunter/Filter/Analyst/Executor proxy logic as December 3 baseline; top 100 names at study date (survivorship bias) with documented coverage.

Originale is the baseline stop set ~6% of price beyond estimated liquidation and TP 10% net ROE. Variants change stop only, taking the closer of original SL, ATR multipliers, and a net per-position ROE-loss cap including assumed two-way costs. The 72-hour variant adds a time stop and can change exposure significantly. Entry signals, entry price, leverage selection, TP level, 8% margin and five concurrent slots remain equal. All orders fill at next 15m open; 15m OHLC exits stop-first conservatively. Fee 0.045% and adverse slippage 0.05% per side. ATR uses entry timeframe (15m for the sweep).

TRAIN vs HOLDOUT: training entries 2025-12-03 through 2026-07-31; holdout entries 2026-08-01 through 2026-12-02. One candidate is selected on training PnL only, then tested on 15m/1h and 1h/4h. Train/holdout PnL is attributed to entry date, not independent mark-to-market sub-portfolio equity. This is exploratory model selection, not an unbiased evaluation of the final parameters without additional unseen data.

Limitations: 15m close sampling approximates Hissatsu 5s polling; live top 100 in past unknown; Binance historical symbols not exact HL prices; historical funding, realistic order book and liquidation rules not simulated; 3 missing markets excluded. No claim of live/APK profit or exact reproduction.
''')
"""+s[end:]
s=s.replace("print('DONE',json.dumps(reports,indent=2),flush=True)","print('DONE',json.dumps(reports,indent=2,default=float),flush=True)")
out=Path("research/hissatsu_stop_sweep.py")
out.write_text(s)
compile(s,str(out),'exec')
print("Generated",out,len(s),"bytes")
