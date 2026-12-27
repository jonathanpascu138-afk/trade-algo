import numpy as np, pandas as pd, itertools, json
COST=2.0   # Punkte je Hin- und Rückweg (Spanne, Gebühr, Rutschen)
def read(f):
    d=pd.read_csv(f,parse_dates=["t"]); d=d[d.t<"2026-12-01"]; return d
def sessions(f, first, last, minbars):
    d=read(f); ny=d.t.dt.tz_localize("UTC").dt.tz_convert("America/New_York")
    d["day"]=ny.dt.date; d["min"]=ny.dt.hour*60+ny.dt.minute
    d=d[(d["min"]>=first)&(d["min"]<=last)&(ny.dt.dayofweek<5)]
    out=[]
    for day,g in d.groupby("day"):
        if len(g)<minbars: continue
        o,h,l,c,v=(g[k].to_numpy(float) for k in "ohlcv")
        out.append(dict(day=pd.Timestamp(day),o=o,h=h,l=l,c=c,v=v,m=g["min"].to_numpy()))
    # Vortageswerte und ATR
    rng=[]
    for i,s in enumerate(out):
        s["pc"]=out[i-1]["c"][-1] if i else None
        if i>=20:
            p=out[i-1]; s["ph"]=p["h"].max(); s["pl"]=p["l"].min(); s["po"]=p["o"][0]
            s["atr"]=float(np.mean([max(x["h"].max(),out[j-1]["c"][-1])-min(x["l"].min(),out[j-1]["c"][-1]) for j,x in ((j,out[j]) for j in range(i-14,i))]))
            s["nr"]=rng[-1]==min(rng[-7:]); s["prng"]=rng[-1]
            s["prev_c"]=np.concatenate([x["c"] for x in out[i-19:i]])
            s["sig"]=np.mean([np.abs(x["c"][:len(s["c"])]/x["o"][0]-1) if len(x["c"])>=len(s["c"]) else np.pad(np.abs(x["c"]/x["o"][0]-1),(0,len(s["c"])-len(x["c"])),"edge") for x in out[i-14:i]],axis=0)
        rng.append(s["h"].max()-s["l"].min())
    return out[20:]
def trade(s, e, d, stop, tgt):
    """Einstieg zur Eröffnung der Kerze e, Stop und Ziel in ATR, sonst Schluss."""
    o,h,l,c=s["o"],s["h"],s["l"],s["c"]; px=o[e]; risk=stop*s["atr"]
    sl=px-d*risk; tp=px+d*tgt*risk if tgt else None
    for k in range(e,len(c)):
        if (d>0 and l[k]<=sl) or (d<0 and h[k]>=sl):
            fill=min(sl,o[k]) if d>0 else max(sl,o[k]); return (d*(fill-px)-COST)/risk
        if tp is not None and ((d>0 and h[k]>=tp) or (d<0 and l[k]<=tp)): return (d*(tp-px)-COST)/risk
    return (d*(c[-1]-px)-COST)/risk
# ---- Signale: je Tag (Einstiegskerze, Richtung) oder None. Nur Kerzen vor e verwenden.
def first(mask_up, mask_dn, start=0, stop=None):
    up=np.flatnonzero(mask_up[start:stop]); dn=np.flatnonzero(mask_dn[start:stop])
    a=up[0] if len(up) else 10**9; b=dn[0] if len(dn) else 10**9
    if a==b: return None
    i=min(a,b)+start
    return (i+1, 1 if a<b else -1) if i+1<len(mask_up) else None
def ema(x,n):
    a=2/(n+1); y=np.empty_like(x); y[0]=x[0]
    for i in range(1,len(x)): y[i]=a*x[i]+(1-a)*y[i-1]
    return y
def rolling(s,n):
    x=np.concatenate([s["prev_c"][-n:],s["c"]]); w=np.lib.stride_tricks.sliding_window_view(x,n)[-len(s["c"]):]
    return w.mean(1), w.std(1)
def families(bar):   # bar = Minuten je Kerze
    N=lambda mins: max(1,mins//bar)
    F={}
    def add(fam,name,fn): F[f"{fam}|{name}"]=fn
    for mins in ([15,30,60,90] if bar==5 else [60,120]):
        n=N(mins)
        add("Eröffnungsspanne",f"{mins} Min", lambda s,n=n: first(s["c"]>s["h"][:n].max(), s["c"]<s["l"][:n].min(), n))
        add("Erste Bewegung",f"{mins} Min", lambda s,n=n: (n, int(np.sign(s["c"][n-1]-s["o"][0])) ) if s["c"][n-1]!=s["o"][0] else None)
        add("Erste Bewegung mit Nacht",f"{mins} Min", lambda s,n=n: (n, int(np.sign(s["c"][n-1]-s["pc"])) ))
    for mins in ([120,210,300,330,360] if bar==5 else [120,180,240,300]):
        n=N(mins)
        add("Später Trend",f"ab {mins} Min", lambda s,n=n: (n,int(np.sign(s["c"][n-1]-s["o"][0]) or 1)) if n<len(s["c"]) else None)
    for mins in ([0,30,60,120,240,330] if bar==5 else [0,60,120,240]):
        n=N(mins) if mins else 0
        for d in (1,-1): add("Feste Uhrzeit",f"{'Long' if d>0 else 'Short'} ab {mins} Min", lambda s,n=n,d=d: (n,d) if n<len(s["c"]) else None)
    for k in (0.5,0.8,1.0,1.3,1.6):
        add("Rauschzone (im Einsatz)",f"{k}", lambda s,k=k: first(s["c"]>np.maximum(s["o"][0],s["pc"])*(1+k*s["sig"]), s["c"]<np.minimum(s["o"][0],s["pc"])*(1-k*s["sig"]), 0 if bar==60 else 5))
    for k in (0.25,0.4,0.6,0.8,1.0):
        add("Volatilitätsausbruch",f"{k} ATR", lambda s,k=k: first(s["c"]>s["o"][0]+k*s["atr"], s["c"]<s["o"][0]-k*s["atr"]))
    for n in (10,20,40):
        for k in (1.5,2.0,2.5):
            def boll(s,n=n,k=k):
                m,sd=rolling(s,n); return first(s["c"]>m+k*sd, s["c"]<m-k*sd, 1)
            add("Bollinger-Ausbruch",f"{n}/{k}",boll)
    for n in (2,5,14):
        for th in (5,10,20,30):
            def rsi(s,n=n,th=th):
                x=np.concatenate([s["prev_c"][-3*n-1:],s["c"]]); d=np.diff(x); u=ema(np.clip(d,0,None),2*n-1); w=ema(np.clip(-d,0,None),2*n-1); r=(100*u/(u+w+1e-9))[-len(s["c"]):]
                return first(r>100-th, r<th, 1)
            add("RSI-Trend",f"{n}/{th}",rsi)
    for f,sl in ((3,10),(5,20),(8,21),(12,48),(20,60)):
        def ma(s,f=f,sl=sl):
            x=np.concatenate([s["prev_c"][-2*sl:],s["c"]]); d=(ema(x,f)-ema(x,sl))[-len(s["c"])-1:]
            return first((d[1:]>0)&(d[:-1]<=0), (d[1:]<0)&(d[:-1]>=0), 1)
        add("Durchschnitte kreuzen",f"{f}/{sl}",ma)
    for n in (6,12,24,36):
        def don(s,n=n):
            h=np.concatenate([s["prev_c"][-n:],s["c"]]); w=np.lib.stride_tricks.sliding_window_view(h,n)[-len(s["c"])-1:-1]
            return first(s["c"]>w.max(1), s["c"]<w.min(1), 1)
        add("Kanal-Ausbruch",f"{n} Kerzen",don)
    add("Vortageshoch/-tief","Ausbruch", lambda s: first(s["c"]>s["ph"], s["c"]<s["pl"]))
    add("Vortageshoch/-tief","Ausbruch nach enger Spanne", lambda s: first(s["c"]>s["ph"], s["c"]<s["pl"]) if s["nr"] else None)
    for th in (0.0,0.15,0.3,0.5):
        add("Lücke zum Vortag",f"mitgehen ab {th} ATR", lambda s,th=th: (1 if bar==5 else 0, int(np.sign(s["o"][0]-s["pc"]))) if abs(s["o"][0]-s["pc"])>th*s["atr"] else None)
    for n in (3,6,12):
        for k in (1.0,1.5,2.0):
            def vw(s,n=n,k=k):
                v=np.maximum(s["v"],1); tp=(s["h"]+s["l"]+s["c"])/3; vw=np.cumsum(tp*v)/np.cumsum(v)
                z=(s["c"]-vw)/(s["atr"]/8); return first(z>k, z<-k, n)
            add("Abstand zum VWAP",f"ab Kerze {n}, {k}",vw)
    for th in (0.5,1.0):
        add("Nach großem Vortag",f"{th} ATR weiter", lambda s,th=th: (0,int(np.sign(s["pc"]-s["po"]))) if abs(s["pc"]-s["po"])>th*s["atr"] else None)
    return F
def intraday(days, bar, label):
    F=families(bar); names=[]; rows=[]
    for key,fn in F.items():
        sig=[fn(s) for s in days]
        for flip,stop,tgt in itertools.product((1,-1),(0.25,0.5,1.0),(0,2)):
            if key.startswith("Feste") and flip<0: continue
            r=np.zeros(len(days))
            for i,(s,g) in enumerate(zip(days,sig)):
                if g and g[1] and g[0]<len(s["c"]): r[i]=trade(s,g[0],g[1]*flip,stop,tgt)
            fam,p=key.split("|")
            names.append(dict(set=label,fam=fam,name=f"{p}, {'mit' if flip>0 else 'gegen'} das Signal, Stop {stop} ATR"+(", Ziel 2R" if tgt else "")))
            rows.append(r)
    return names, np.array(rows), pd.DatetimeIndex([s["day"] for s in days])
def daily():
    d=read("day.csv").reset_index(drop=True); d=d[pd.to_datetime(d.t).dt.dayofweek<5].reset_index(drop=True)
    o,h,l,c=(d[k].astype(float) for k in "ohlc"); day=pd.DatetimeIndex(d.t)
    ret=c.shift(-1)-c; tr=pd.concat([h-l,(h-c.shift()).abs(),(l-c.shift()).abs()],axis=1).max(axis=1); atr=tr.rolling(14).mean()
    sig={}
    def rsi(n):
        x=c.diff(); u=x.clip(lower=0).ewm(alpha=1/n,adjust=False).mean(); w=(-x).clip(lower=0).ewm(alpha=1/n,adjust=False).mean(); return 100*u/(u+w)
    for n,th in itertools.product((2,3,4,5),(10,20,30)):
        r=rsi(n); sig[("Rücksetzer RSI",f"{n}/{th} kaufen")]=(r<th)*1; sig[("Überkauft RSI",f"{n}/{th} verkaufen")]=-((r>100-th)*1)
    ibs=(c-l)/(h-l+1e-9)
    for th in (0.1,0.2,0.3): sig[("Schluss nahe Tief (IBS)",f"<{th} kaufen")]=(ibs<th)*1; sig[("Schluss nahe Hoch (IBS)",f">{1-th:.1f} verkaufen")]=-((ibs>1-th)*1)
    for n in (20,50,100,200):
        up=c>c.rolling(n).mean(); sig[("Trend über Durchschnitt",f"{n} Tage long")]=up*1; sig[("Trend über Durchschnitt",f"{n} Tage long/short")]=up*2-1
    for n in (5,10,20,60,120,250):
        m=np.sign(c-c.shift(n)).fillna(0); sig[("Momentum",f"{n} Tage")]=m; sig[("Gegen-Momentum",f"{n} Tage")]=-m
    for n in (10,20,55):
        hi=h.rolling(n).max().shift(); lo=l.rolling(n).min().shift()
        pos=pd.Series(np.where(c>hi,1,np.where(c<lo,-1,np.nan))).ffill().fillna(0); sig[("Kanal-Ausbruch Tage",f"{n}")]=pos
    for k in (2,3,4):
        down=(c.diff()<0).rolling(k).sum()==k; sig[("Verlustserie kaufen",f"{k} Tage")]=down*1; sig[("Gewinnserie verkaufen",f"{k} Tage")]=-(((c.diff()>0).rolling(k).sum()==k)*1)
    for n,k in itertools.product((10,20),(1.0,1.5,2.0)):
        m=c.rolling(n).mean(); sd=c.rolling(n).std(); sig[("Bollinger Tage",f"{n}/{k} Rücklauf")]=(c<m-k*sd)*1
    nxt=day.to_series().shift(-1).dt.dayofweek.to_numpy()
    for wd,nm in enumerate(["Montag","Dienstag","Mittwoch","Donnerstag","Freitag"]): sig[("Wochentag",nm)]=pd.Series((nxt==wd)*1)
    pos_m=d.groupby([day.year,day.month]).cumcount(); left=d.groupby([day.year,day.month]).cumcount(ascending=False)
    for a,b in itertools.product((1,2,4),(2,3,4)): sig[("Monatswechsel",f"letzte {a} und erste {b} Tage")]=((left.shift(-1)<a)|(pos_m.shift(-1)<b))*1
    names=[]; rows=[]; bench=(ret/atr).fillna(0).to_numpy()[250:]
    for (fam,p),s in sig.items():
        for filt in ("ohne Filter","nur über 200-Tage-Linie"):
            x=pd.Series(np.asarray(s,float))
            if filt!="ohne Filter": x=x*(c>c.rolling(200).mean())
            pnl=((x*ret - x.diff().abs().fillna(0)*COST/2)/atr).fillna(0).to_numpy()[250:]
            names.append(dict(set="Tageskerzen",fam=fam,name=f"{p}, {filt}",long=float((x[250:]>0).mean()),short=float((x[250:]<0).mean()),expo=float(x[250:].mean()))); rows.append(pnl)
    return names, np.array(rows), day[250:], bench
def tstat(x):
    s=x.std(axis=-1,ddof=1); return np.where(s>0, x.mean(axis=-1)/np.where(s>0,s,1)*np.sqrt(x.shape[-1]), 0)
def evaluate(names, M, days, split, label, rng):
    tr=days<split; A=M[:,tr]; B=M[:,~tr]
    ta=tstat(A)
    # Zufallsprobe: Vorzeichen je Woche würfeln, für alle Varianten gleich; höchstes t je Durchgang
    X=A-A.mean(1,keepdims=True); wk=(days[tr].isocalendar().year*100+days[tr].isocalendar().week).to_numpy(); _,wi=np.unique(wk,return_inverse=True)
    sd=X.std(1,ddof=1); sd[sd==0]=1
    W=np.zeros((len(X),wi.max()+1))
    for j in range(wi.max()+1): W[:,j]=X[:,wi==j].sum(1)
    best=[((W@rng.choice([-1.,1.],wi.max()+1))/sd/np.sqrt(X.shape[1])).max() for _ in range(1000)]
    bar=float(np.quantile(best,0.95))
    tb=tstat(B)
    out=[]
    for i,n in enumerate(names):
        out.append({**n,"t_alt":float(ta[i]),"t_neu":float(tb[i]),"R_alt":float(A[i].sum()),"R_neu":float(B[i].sum()),"n":int((M[i]!=0).sum()),"huerde":bar,"i":i})
    print(f"{label}: {len(names)} Varianten, {tr.sum()} Tage Suche, {(~tr).sum()} Tage Kontrolle, Zufalls-Hürde t={bar:.2f}, darüber: {(ta>bar).sum()}")
    return out
if __name__=="__main__":
    rng=np.random.default_rng(1); res=[]; keep={}
    for f,first_,last,mb,bar_,label,split in (("m5.csv",570,955,70,5,"5-Minuten","2026-01-01"),("hour.csv",600,900,6,60,"Stunden","2025-01-01")):
        days=sessions(f,first_,last,mb); names,M,idx=intraday(days,bar_,label)
        print(label,"Handelstage",len(days),idx[0].date(),idx[-1].date())
        res+=evaluate(names,M,idx,pd.Timestamp(split),label,rng); keep[label]=(M,idx)
    names,M,idx,bench=daily()
    # Tagesstrategien: nur was über "einfach halten" hinausgeht
    tr=idx<pd.Timestamp("2025-01-01"); beta=np.array([np.cov(m[tr],bench[tr])[0,1]/bench[tr].var(ddof=1) for m in M]); A=M-beta[:,None]*bench
    print("Einfach halten: t alt",round(float(tstat(bench[tr])),2),"t neu",round(float(tstat(bench[~tr])),2))
    r2=evaluate(names,A,idx,pd.Timestamp("2025-01-01"),"Tageskerzen (ohne Marktanstieg)",rng)
    for r in r2:
        r["roh_alt"]=float(M[r["i"]][tr].sum()); r["roh_neu"]=float(M[r["i"]][~tr].sum()); r["n"]=int((M[r["i"]]!=0).sum())
    res+=r2
    json.dump(res,open("ergebnis.json","w"))
    import pickle; pickle.dump((keep,(M,A,idx,bench)),open("reihen.pkl","wb"))
