# Neue Strategien, Nasdaq und Gold. Position aus Kerzenschluss, Ertrag erst ab der nächsten Kerze, in Einheiten der üblichen Tagesschwankung.
import numpy as np,pandas as pd,itertools,sys
ZINS={2010:.1,2011:.1,2012:.1,2013:.1,2014:.1,2015:.1,2016:.4,2017:1.,2018:1.9,2019:2.2,2020:.4,2021:.05,2022:1.9,2023:5.1,2024:5.1,2025:4.2,2026:3.7}  # ungefährer Haltezins in %, 2026 geschätzt
K={"NQ":2.,"Gold":.4}; P=lambda f:pd.read_csv(f,parse_dates=["t"]).drop_duplicates("t")
D={"NQ":(P("day.csv"),P("hour.csv")),"Gold":(P("gold/day.csv"),P("gold/hour.csv"))}
def sg(x): return np.sign(np.nan_to_num(x))
def halte(ein,aus):
    p=np.zeros(len(ein));z=0
    for i in range(len(ein)):
        if ein[i]: z=ein[i]
        elif z and aus[i]*z>0: z=0
        p[i]=z
    return p
def regeln(d,h,std):
    c=d.c; out={}; u=1 if not std else 1
    for n in ((5,10,20,60,120,250) if not std else (3,6,12,24,48,120)):
        out["Trend",f"Schub {n}"]=sg(c-c.shift(n))
        hh,ll=d.h.rolling(n).max().shift(1),d.l.rolling(n).min().shift(1); m=(d.h.rolling(max(n//2,2)).max().shift(1),d.l.rolling(max(n//2,2)).min().shift(1))
        out["Trend",f"Ausbruch {n}"]=halte(np.where(c>hh,1,np.where(c<ll,-1,0)),np.where(c<m[1],1,np.where(c>m[0],-1,0)))
        z=(c-c.rolling(n).mean())/c.rolling(n).std()
        for x in (1.5,2.): out["Rückkehr",f"Abstand {n}/{x}"]=halte(np.where(z<-x,1,np.where(z>x,-1,0)),np.where(z>0,1,-1))
    for a,b in ((10,50),(20,100),(50,200)): out["Trend",f"Durchschnitte {a}/{b}"]=sg(c.ewm(span=a).mean()-c.ewm(span=b).mean())
    dc=c.diff()
    for n,x in ((2,10),(3,20),(5,25)):
        up=dc.clip(lower=0).ewm(alpha=1/n).mean(); r=100*up/(up+(-dc).clip(lower=0).ewm(alpha=1/n).mean())
        out["Rückkehr",f"RSI{n} unter {x} / über {100-x}"]=halte(np.where(r<x,1,np.where(r>100-x,-1,0)),np.where(r>50,1,-1))
        if not std: out["Rückkehr",f"RSI{n} nur Kauf über 200"]=halte(np.where((r<x)&(c>c.rolling(200).mean()),1,0),np.where(r>50,1,-1))
    if std:
        for a,b in itertools.combinations((18,20,22,0,2,3,4,6,8,9,10,11,12,13,14,15,16),2):
            o=lambda q:(q-18)%24
            if 1<=o(b)-o(a)<=8:
                on=((h-18)%24>=o(a)-1)&((h-18)%24<o(b)-1) if o(a)>0 else ((h==17)|((h-18)%24<o(b)-1))
                for s in (1,-1): out["Uhrzeit",f"{a}-{b} Uhr {'long' if s>0 else 'short'}"]=np.where(on,s,0)
        tag=((d.ny+pd.Timedelta(hours=6)).dt.normalize()); auf=d.o.groupby(tag).transform("first"); 
        for a,b in ((3,8),(8,12),(9,15),(10,15),(12,15),(14,15)):
            on=(h>=a)&(h<b); x=(c-auf).where(h==a).groupby(tag).transform("max")
            for s in (1,-1): out["Tagesrichtung",f"{a+1} bis {b+1} Uhr {'mit' if s>0 else 'gegen'}"]=np.where(on,s*sg(x),0)
    else:
        wt=d.t.dt.dayofweek; dom=d.t.dt.day; rest=d.t.dt.days_in_month-dom
        for k in range(5): out["Kalender",f"Tag nach Wochentag {k}"]=np.where(wt==k,1,0)
        out["Kalender","Monatswechsel"]=np.where((rest<=4)|(dom<=3),1,0); out["Dauerhaft","immer long"]=np.ones(len(d))
    return out
def lauf(markt,std,nacht):
    d=D[markt][1 if std else 0].reset_index(drop=True); d=d[(d.t<"2026-12-01")]; 
    if not std: d=d[d.t.dt.dayofweek<5].reset_index(drop=True)
    d["ny"]=d.t.dt.tz_localize("UTC").dt.tz_convert("America/New_York").dt.tz_localize(None) if std else d.t; h=d.ny.dt.hour.to_numpy()
    tag=(d.ny+pd.Timedelta(hours=6)).dt.normalize() if std else d.t; 
    tg=d.groupby(tag).agg(h=("h","max"),l=("l","min"),c=("c","last")); sw=(tg.h-tg.l).rolling(20).mean().shift(1); v=tag.map(sw).to_numpy() if std else sw.to_numpy()
    r=(d.o.shift(-2)-d.o.shift(-1)).to_numpy(); zg=np.r_[(tag.to_numpy()[1:]!=tag.to_numpy()[:-1]),False]   # neue Handelstage: Haltezins
    dt=np.r_[np.diff(tag.to_numpy()).astype("timedelta64[D]").astype(float),0]; zins=d.c.to_numpy()*tag.dt.year.map(ZINS).to_numpy()/100/365*dt
    R={}
    for k,p in regeln(d,h,std).items():
        p=np.asarray(p,float).copy()
        if std and not nacht: p[(h>=15)&(h<17)]=0        # flach von 16 bis 18 Uhr NY wie bei der Propfirm
        kost=np.abs(np.diff(p,prepend=0))*K[markt]/2
        e=(p*r-kost-p*(zins if (nacht or not std) else 0))/v
        x=pd.Series(e).groupby(tag.to_numpy()).sum(min_count=1); x[~np.isfinite(x)]=0; R[(markt,"Stunde" if std else "Tag","über Nacht" if nacht else "abends flach")+k]=x
    return pd.DataFrame(R)
tw=lambda X:X.mean()/X.std()*np.sqrt(len(X))
def hue(X,rng):
    B=(X-X.mean()).to_numpy(); sd=B.std(0); sd[sd==0]=1; w=pd.factorize(X.index.year*100+X.index.isocalendar().week.to_numpy())[0]; G=np.zeros((w.max()+1,B.shape[1])); np.add.at(G,w,B)
    return float(np.quantile((rng.choice([-1.,1.],(1000,len(G)))@G/sd/np.sqrt(len(X))).max(1),.95))
if __name__=="__main__":
    alle=[]
    for markt in D:
        for std,nacht in ((False,True),(True,True),(True,False)):
            X=lauf(markt,std,nacht); a,b,c=X[:"2021"],X["2022":"2023"],X["2024":]; H=hue(a,np.random.default_rng(2)); T=pd.DataFrame({"suche":tw(a),"pruef":tw(b),"ende":tw(c),"danach":tw(X["2022":]),"alles":tw(X),"R_Jahr":X.mean()*252}); X.to_pickle(f"neu_{markt}_{std}_{nacht}.pkl"); alle.append(T)
            print(f"\n=== {markt} {'Stunde' if std else 'Tag'} {'über Nacht' if nacht else 'abends flach'} | {len(T)} Regeln ab {X.index[0].date()} | Hürde {H:.2f} darüber {(T.suche>H).sum()} | Suche/danach Zusammenhang {T.suche.corr(T.danach):.2f}")
            print(T.sort_values("suche",ascending=False).head(8).round(2).to_string(header=True))
            for f,g in X.T.groupby(level=3): q=g.T.mean(axis=1); print(f"   Gruppe {f:14s} ({len(g)}): Suche {tw(q[:'2021']):+.2f} Prüf {tw(q['2022':'2023']):+.2f} Ende {tw(q['2024':]):+.2f}")
    Z=pd.concat(alle); print("\nIn allen drei Abschnitten t>1:"); print(Z[(Z.suche>1)&(Z.pruef>1)&(Z.ende>1)].sort_values("alles",ascending=False).head(25).round(2).to_string())
