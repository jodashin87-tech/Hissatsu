#!/usr/bin/env python3
"""Exploratory 1-minute BTC spot feed backtest comparing MACD signal/trend timeframe pairs.
NOT an exact replay of Hissatsu APK; constant risk assumptions across configurations.
No future data in signals: completed higher-timeframe bars and next-minute execution.
"""
import io, json, zipfile
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor, as_completed
import numpy as np
import pandas as pd
import requests

OUT=Path("backtest_timeframes"); OUT.mkdir(exist_ok=True)
FROM=pd.Timestamp("2025-12-03T00:00:00Z")
TO=pd.Timestamp("2026-12-03T00:00:00Z")
WARM=pd.Timestamp("2025-11-01T00:00:00Z")
FEE=.00045
SLIP=.00050
LEVERAGE=4
MARGIN_PCT=.08
HOLD_MINUTES=24*60
COOLDOWN=60

MONTHS=list(pd.period_range("2025-11","2026-10",freq="M"))
URLS=[(str(m),f"https://data.binance.vision/data/spot/monthly/klines/BTCUSDT/1m/BTCUSDT-1m-{m}.zip") for m in MONTHS]
URLS += [(f"2026-11-{d:02d}",f"https://data.binance.vision/data/spot/daily/klines/BTCUSDT/1m/BTCUSDT-1m-2026-11-{d:02d}.zip") for d in range(1,31)]
URLS += [(f"2026-12-{d:02d}",f"https://data.binance.vision/data/spot/daily/klines/BTCUSDT/1m/BTCUSDT-1m-2026-12-{d:02d}.zip") for d in (1,2)]

def download(item):
    label,url=item
    r=requests.get(url,timeout=45); r.raise_for_status()
    with zipfile.ZipFile(io.BytesIO(r.content)) as z:
        with z.open(z.namelist()[0]) as f:
            a=pd.read_csv(f,header=None,usecols=[0,1,2,3,4,5],names=["t","o","h","l","c","v"],low_memory=False)
    for k in ["t","o","h","l","c","v"]: a[k]=pd.to_numeric(a[k],errors="coerce")
    a=a.dropna(subset=["t","o","h","l","c","v"])
    unit="us" if a["t"].median()>1e14 else "ms"
    a["time"]=pd.to_datetime(a["t"],unit=unit,utc=True)
    a=a.drop(columns=["t"]).set_index("time")
    print("SOURCE",label,len(a),flush=True)
    return a

with ThreadPoolExecutor(max_workers=5) as pool:
    chunks=list(pool.map(download,URLS))
df=pd.concat(chunks).sort_index()
df=df[~df.index.duplicated(keep="last")]
df=df.loc[(df.index>=WARM)&(df.index<TO)]
expected=pd.date_range(df.index.min(),df.index.max(),freq="min",tz="UTC")
missing=len(expected.difference(df.index))
print("DATA",len(df),str(df.index.min()),str(df.index.max()),"missing",missing,flush=True)
if missing or df.index.min()>WARM or df.index.max()<TO-pd.Timedelta("1min"):
    raise RuntimeError("Historical 1-minute data is incomplete")
# A 1m candle at 10:14 is observable at 10:15, not at 10:14.
event_times=df.index+pd.Timedelta("1min")
a_fast=2/13
a_slow=2/27
a_sig=2/10
features={}
for freq in ("15min","1h","4h"):
    c=df.resample(freq,label="right",closed="left").agg(
        o=("o","first"),h=("h","max"),l=("l","min"),c=("c","last"))
    c=c.dropna()
    c["ef"]=c["c"].ewm(span=12,adjust=False).mean()
    c["es"]=c["c"].ewm(span=26,adjust=False).mean()
    c["dif"]=c["ef"]-c["es"]
    c["dea"]=c["dif"].ewm(span=9,adjust=False).mean()
    c["hist"]=c["dif"]-c["dea"]
    prevc=c["c"].shift(1)
    tr=pd.concat([c["h"]-c["l"],(c["h"]-prevc).abs(),(c["l"]-prevc).abs()],axis=1).max(axis=1)
    c["atr"]=tr.ewm(alpha=1/14,adjust=False).mean()
    diff=c["c"].diff()
    gain=diff.clip(lower=0).ewm(alpha=1/14,adjust=False).mean()
    loss=(-diff.clip(upper=0)).ewm(alpha=1/14,adjust=False).mean()
    c["rsi"]=100-100/(1+gain/loss.replace(0,np.nan))
    c["rsi"]=c["rsi"].fillna(50)
    # Completed candles only: trend as known at minute close.
    completed=c.reindex(event_times,method="ffill")
    # Previous completed feature, for partial-candle ("live") MACD.
    prev=c.reindex(event_times-pd.Timedelta("1ns"),method="ffill")
    current=df.c.to_numpy()
    dif=(a_fast*current+(1-a_fast)*prev.ef.to_numpy())-(a_slow*current+(1-a_slow)*prev.es.to_numpy())
    livehist=(1-a_sig)*(dif-prev.dea.to_numpy())
    prevlive=np.roll(livehist,1)
    live_direction=np.where((livehist>0)&(prevlive<=0),1,
                    np.where((livehist<0)&(prevlive>=0),-1,0)).astype(np.int8)
    live_direction[0]=0
    # A fully closed signal is visible only after its candle closes.
    closed_dir=pd.Series(np.where((c['hist']>0)&(c['hist'].shift(1)<=0),1,
                         np.where((c['hist']<0)&(c['hist'].shift(1)>=0),-1,0)),index=c.index)
    closed_dir=closed_dir.reindex(event_times).fillna(0).to_numpy(dtype=np.int8)
    features[freq]=dict(
        hist=completed['hist'].to_numpy(),
        live=live_direction,
        confirmed=closed_dir,
        atr=completed.atr.to_numpy(),
        rsi=completed.rsi.to_numpy(),
        liveatr=prev.atr.to_numpy(),
        lendersi=prev.rsi.to_numpy())
    print("INDICATORS",freq,len(c),flush=True)

times=df.index.tz_localize(None).to_numpy()
month_keys=df.index.to_period("M").astype(str).to_numpy()
opens=df.o.to_numpy()
highs=df.h.to_numpy()
lows=df.l.to_numpy()
closes=df.c.to_numpy()
valid=(event_times>=FROM)&(event_times<TO)
lastrow=len(df)-1
initial=int(np.searchsorted(times,FROM.tz_localize(None).to_datetime64()))
strategies=[("15m/4h","15min","4h"),("15m/1h","15min","1h"),("1h/4h","1h","4h")]
summary=[]
all_trades=[]
all_months=[]

def simulate(label,signal_tf,trend_tf,mode):
    sig=features[signal_tf]
    trend=features[trend_tf]["hist"]
    raw=sig["live"] if mode=="intrabar" else sig["confirmed"]
    atr=sig["liveatr"] if mode=="intrabar" else sig["atr"]
    rsi=sig["lendersi"] if mode=="intrabar" else sig["rsi"]
    wallet=100.0
    peak=100.0
    dd=0.0
    trades=[]
    position=None
    pending=None
    last_exit=-1000000
    n_signals=0
    reject_trend=0
    reject_rsi=0
    monthly={}
    equity_at_cut=None
    cut=pd.Timestamp("2026-08-01T00:00:00Z").to_datetime64()
    for i in range(initial,lastrow+1):
        t=times[i]
        # Execute at next 1-minute open (never at observed signal close).
        if pending is not None:
            side,stopped_at,latr=pending
            pending=None
            if wallet>0 and np.isfinite(latr) and latr>0:
                entry=opens[i]*(1+side*SLIP)
                dist=max(1.8*latr,entry*.006)
                stop=entry-side*dist
                take=entry+side*2*dist
                notional=wallet*MARGIN_PCT*LEVERAGE
                size=notional/entry
                wallet-=notional*FEE
                position=dict(side=side,entry=entry,stop=stop,take=take,size=size,
                              entry_idx=i,entry_ts=str(t),source_ts=str(stopped_at))
        if position is not None:
            p=position
            side=p["side"]
            out=None
            why=None
            if side==1:
                if lows[i]<=p["stop"]:
                    out=min(p["stop"],opens[i]);why="SL"
                elif highs[i]>=p["take"]:
                    out=p["take"];why="TP"
            else:
                if highs[i]>=p["stop"]:
                    out=max(p["stop"],opens[i]);why="SL"
                elif lows[i]<=p["take"]:
                    out=p["take"];why="TP"
            if out is None and (i-p["entry_idx"]>=HOLD_MINUTES or i==lastrow):
                out=closes[i];why="TIME" if i<lastrow else "END"
            if out is not None:
                executed=out*(1-side*SLIP)
                gross=side*(executed-p["entry"])*p["size"]
                fee=executed*p["size"]*FEE
                pnl=gross-fee-p["entry"]*p["size"]*FEE
                wallet+=gross-fee
                trades.append(dict(strategy=label,mode=mode,entry_time=p["entry_ts"],exit_time=str(t),
                                   side="LONG" if side==1 else "SHORT",entry=p["entry"],exit=executed,
                                   pnl=round(pnl,6),reason=why,holding_minutes=i-p["entry_idx"]))
                position=None
                last_exit=i
        if position is None and pending is None and valid[i] and i<lastrow and wallet>0 and i-last_exit>=COOLDOWN:
            side=int(raw[i])
            if side:
                n_signals+=1
                if not np.isfinite(trend[i]) or side*trend[i]<=0:
                    reject_trend+=1
                elif (side==1 and rsi[i]>72) or (side==-1 and rsi[i]<28):
                    reject_rsi+=1
                else:
                    pending=(side,event_times[i],atr[i])
        marked=wallet
        if position is not None:
            marked+=position["side"]*(closes[i]-position["entry"])*position["size"]
        peak=max(peak,marked)
        dd=min(dd,(marked/peak-1)*100)
        key=month_keys[i]
        monthly[key]=marked
        if equity_at_cut is None and t>=cut:
            equity_at_cut=marked
    wins=sum(x["pnl"]>0 for x in trades)
    train=[x for x in trades if x["entry_time"]<"2026-08-01"]
    hold=[x for x in trades if x["entry_time"]>="2026-08-01"]
    tag=f"{label} {mode}"
    print("RESULT",tag,"end",round(wallet,4),"n",len(trades),"win",round(wins/max(1,len(trades))*100,2),"dd",round(dd,2),flush=True)
    all_trades.extend(trades)
    all_months.extend(dict(strategy=label,mode=mode,month=k,equity=v) for k,v in monthly.items())
    return dict(strategy=label, mode=mode, wallet_start=100, wallet_end=round(wallet,4),
                return_pct=round((wallet/100-1)*100,3), trades=len(trades), wins=wins,
                win_rate_pct=round(100*wins/max(1,len(trades)),2),max_drawdown_pct=round(dd,2),
                signals=n_signals,rejected_trend=reject_trend,rejected_rsi=reject_rsi,
                train_trades=len(train),holdout_trades=len(hold),
                train_pnl=round(sum(x["pnl"] for x in train),4),
                holdout_pnl=round(sum(x["pnl"] for x in hold),4))

for name,fast,slow in strategies:
    for mode in ("confirmed","intrabar"):
        summary.append(simulate(name,fast,slow,mode))
pd.DataFrame(summary).to_csv(OUT/"summary.csv",index=False)
pd.DataFrame(all_trades).to_csv(OUT/"trades.csv",index=False)
pd.DataFrame(all_months).to_csv(OUT/"monthly_equity.csv",index=False)
(OUT/"summary.json").write_text(json.dumps(summary,indent=2,default=lambda o: o.item() if hasattr(o,'item') else str(o)))
(OUT/"methodology.json").write_text(json.dumps(dict(
    symbol="BTCUSDT Binance spot public 1m; proxy for perpetual",
    dates=[str(FROM),str(TO)],source_rows=len(df),missing_minutes=missing,
    margin_pct=MARGIN_PCT,leverage=LEVERAGE,fee_per_side=FEE,slip_per_side=SLIP,
    stop="max(1.8 ATR,0.6% entry)",tp="2R",max_hold_minutes=HOLD_MINUTES,
    cooldown_minutes=COOLDOWN,position_limit=1,
    intrabar="1-minute close used to estimate in-progress signal-timeframe candle MACD; enter next minute",
    confirmed="MACD histogram zero-cross on completed signal candle; enter next minute",
    trend="MACD histogram sign on last fully closed trend timeframe candle",
    warning="NOT exact Hissatsu production signal, leverage, SL/TP or Hyperliquid execution; fees/slip are assumptions",
),indent=2))
print("SUMMARY_JSON_START",flush=True)
print(json.dumps(summary,indent=2,default=lambda o: o.item() if hasattr(o,'item') else str(o)),flush=True)
print("SUMMARY_JSON_END",flush=True)
