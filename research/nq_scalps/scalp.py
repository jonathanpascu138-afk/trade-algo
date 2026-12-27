# Quant-Büro: Scalps (höchstens 60 Minuten) auf Nasdaq-Minutenkursen, Handel 9:30-16:00 New York.
import numpy as np, pandas as pd, itertools, json, pickle
KOSTEN=1.5            # Punkte je Hin- und Rückweg
SUCHE_BIS=pd.Timestamp("2023-01-01"); PRUEF_BIS=pd.Timestamp("2025-01-01")
def laden():
    d=pd.read_csv("m1.csv",parse_dates=["t"]); d=d[d.t<"2026-12-01"]
    ny=d.t.dt.tz_localize("UTC").dt.tz_convert("America/New_York").dt.tz_localize(None)
    d["min"]=ny.dt.hour*60+ny.dt.minute-570; d["day"]=ny.dt.normalize()
    # Nacht: ab 18:00 Vortag (hier: gleiches Datum vor 9:30)
    nacht=d[d["min"]<0].groupby("day").agg(nh=("h","max"),nl=("l","min"))
    s=d[(d["min"]>=0)&(d["min"]<390)&(ny.dt.dayofweek<5)]
    days=[];O=[];H=[];L=[];C=[];V=[]
    for day,g in s.groupby("day"):
        if len(g)<330: continue
        g=g.set_index("min").reindex(range(390)); c=g.c.ffill().bfill()
        O.append(g.o.fillna(c).to_numpy()); H.append(g.h.fillna(c).to_numpy()); L.append(g.l.fillna(c).to_numpy()); C.append(c.to_numpy()); V.append(g.v.fillna(0).to_numpy()); days.append(day)
    O,H,L,C,V=map(np.array,(O,H,L,C,V)); days=pd.DatetimeIndex(days)
    n=nacht.reindex(days); return days,O,H,L,C,V,n.nh.to_numpy(),n.nl.to_numpy()
class Markt:
    def __init__(self):
        self.days,self.O,self.H,self.L,self.C,self.V,self.NH,self.NL=laden()
        D=len(self.days)
        f=lambda a,fn: fn(a.reshape(D,78,5),axis=2)
        self.o=self.O[:,::5]; self.h=f(self.H,np.max); self.l=f(self.L,np.min); self.c=self.C[:,4::5]; self.v=f(self.V,np.sum)
        pc=np.concatenate([self.o[:,:1],self.c[:,:-1]],1)
        tr=np.maximum(self.h,pc)-np.minimum(self.l,pc)
        self.atr=pd.Series(tr.mean(1)).rolling(5).mean().shift(1).to_numpy()   # nur Vergangenheit
        self.pc=np.r_[np.nan,self.c[:-1,-1]]; self.ph=np.r_[np.nan,self.h[:-1].max(1)]; self.pl=np.r_[np.nan,self.l[:-1].min(1)]
        tp=(self.h+self.l+self.c)/3; v=np.maximum(self.v,1e-9)
        self.vwap=np.cumsum(tp*v,1)/np.cumsum(v,1)
        self.rv=self.v/(pd.DataFrame(self.v).rolling(14).mean().shift(1).to_numpy()+1e-9)   # Volumen zur gleichen Uhrzeit
def ereignisse(M):
    """Je Ereignis: Matrix Tage x 78 mit +1/-1/0, bekannt am Schluss der 5-Minuten-Kerze."""
    c,h,l,o,a=M.c,M.h,M.l,M.o,M.atr[:,None]; E={}
    def add(n,up,dn): E[n]=np.where(up,1,0)-np.where(dn,1,0)
    spaet=lambda k: np.arange(78)>=k
    for n in (1,3,6):   # Eröffnungsspanne 5/15/30 Min
        add(f"Eröffnungsspanne {5*n} Min gebrochen", (c>h[:,:n].max(1)[:,None])&spaet(n), (c<l[:,:n].min(1)[:,None])&spaet(n))
        add(f"Erste {5*n} Min Richtung", (np.arange(78)==n-1)&(c>o[:,:1]), (np.arange(78)==n-1)&(c<o[:,:1]))
    def zurueck(x,k): return np.concatenate([np.full((len(x),k),np.nan),x[:,:-k]],1)
    for k,z in itertools.product((1,3,6),(1.5,2.0,3.0)):
        m=(c-zurueck(c,k))/(a*np.sqrt(k)); add(f"Schub über {5*k} Min, Stärke {z}", m>z, m<-z)
    for z in (3,5,8):
        d=(c-M.vwap)/a; add(f"Weit über/unter VWAP {z}", d>z, d<-z)
    d=c-M.vwap; dp=zurueck(d,1)
    add("VWAP gekreuzt", (d>0)&(dp<=0)&spaet(6), (d<0)&(dp>=0)&spaet(6))
    add("Vortageshoch/-tief gebrochen", c>M.ph[:,None], c<M.pl[:,None])
    add("Vortageshoch/-tief abgewiesen", (l<M.pl[:,None])&(c>M.pl[:,None]), (h>M.ph[:,None])&(c<M.ph[:,None]))
    add("Nachthoch/-tief gebrochen", c>M.NH[:,None], c<M.NL[:,None])
    add("Nachthoch/-tief abgewiesen", (l<M.NL[:,None])&(c>M.NL[:,None]), (h>M.NH[:,None])&(c<M.NH[:,None]))
    add("Vortagesschluss berührt", (l<=M.pc[:,None])&(c>M.pc[:,None])&spaet(1), (h>=M.pc[:,None])&(c<M.pc[:,None])&spaet(1))
    for n in (6,12,24):
        hh=pd.DataFrame(h).T.rolling(n).max().shift(1).T.to_numpy(); ll=pd.DataFrame(l).T.rolling(n).min().shift(1).T.to_numpy()
        add(f"Neues Hoch/Tief {5*n} Min", c>hh, c<ll)
        eng=(hh-ll)<a*np.sqrt(n)*1.1
        add(f"Ausbruch aus enger Zone {5*n} Min", eng&(c>hh), eng&(c<ll))
    for x in (2.0,3.0):
        add(f"Volumenspitze {x}x", (M.rv>x)&(c>o), (M.rv>x)&(c<o))
    e=pd.DataFrame(c).T.ewm(span=20,adjust=False).mean().T.to_numpy()
    add("Rücksetzer an Durchschnitt im Trend", (l<=e)&(c>e)&(e>zurueck(e,6))&spaet(12), (h>=e)&(c<e)&(e<zurueck(e,6))&spaet(12))
    for g in (0.0,4.0):
        gap=(o[:,:1]-M.pc[:,None])/a; add(f"Lücke zur Eröffnung ab {g}", (np.arange(78)==0)&(gap>g), (np.arange(78)==0)&(gap<-g))
    for k in (6,30,54,66,72): add(f"Uhrzeit {(570+5*k+5)//60}:{(570+5*k+5)%60:02d} Long", np.arange(78)[None,:].repeat(len(c),0)==k, np.zeros_like(c,bool))
    for k in (60,66,72): add(f"Tagestrend ab {(570+5*k+5)//60}:{(570+5*k+5)%60:02d}", (np.arange(78)==k)&(c>o[:,:1]), (np.arange(78)==k)&(c<o[:,:1]))
    return E
FENSTER={"Eröffnung 9:30-11":(0,18),"Mittag 11-14":(18,54),"Nachmittag 14-16":(54,77),"ganzer Tag":(0,77)}
AUSSTIEG=[(1.5,1.5,15),(1.5,3.0,30),(2.5,None,60),(2.5,2.5,30),(3.0,6.0,60),(1.0,2.0,15)]   # Stop, Ziel in ATR, Minuten
def handel(M,i,m,d,stop,ziel,dauer,kosten):
    risk=stop*M.atr[i]; px=M.O[i,m]; e=min(m+dauer,390)
    if d>0:
        s=M.L[i,m:e]<=px-risk; t=M.H[i,m:e]>=px+ziel*M.atr[i] if ziel else None
    else:
        s=M.H[i,m:e]>=px+risk; t=M.L[i,m:e]<=px-ziel*M.atr[i] if ziel else None
    ks=s.argmax() if s.any() else 999
    kt=t.argmax() if t is not None and t.any() else 999
    if ks<=kt and ks<999:   # Stop gewinnt bei Gleichstand
        o=M.O[i,m+ks]; fill=min(px-risk,o) if d>0 else max(px+risk,o); return (d*(fill-px)-kosten)/risk
    if kt<999: return (ziel*M.atr[i]-kosten)/risk
    return (d*(M.C[i,e-1]-px)-kosten)/risk
def lauf(M,S,fenster,richtung,aus,kosten=KOSTEN):
    a,b=FENSTER[fenster]; X=S[:,a:b]!=0; hat=X.any(1)&np.isfinite(M.atr); k=X.argmax(1)+a
    r=np.zeros(len(M.days))
    for i in np.flatnonzero(hat):
        m=(k[i]+1)*5
        if m<389: r[i]=handel(M,i,m,int(S[i,k[i]])*richtung,*aus,kosten)
    return r
def t(x): 
    s=x.std(-1,ddof=1); return np.where(s>0,x.mean(-1)/np.where(s>0,s,1)*np.sqrt(x.shape[-1]),0)
def _eins(k): return k,lauf(_M,_E[k[0]],k[1],k[2],k[3]).astype(np.float32)
if __name__=="__main__":
    M=Markt(); print("Tage",len(M.days),M.days[0].date(),M.days[-1].date())
    E=ereignisse(M); namen=[]; R=[]
    import multiprocessing as mp
    _M,_E=M,E
    with mp.get_context("fork").Pool() as p:
        for (key,r) in p.imap(_eins,list(itertools.product(E,FENSTER,(1,-1),AUSSTIEG)),chunksize=16):
            if (r!=0).sum()>=150: namen.append(key); R.append(r)
    R=np.array(R); tr=M.days<SUCHE_BIS; va=(M.days>=SUCHE_BIS)&(M.days<PRUEF_BIS); te=M.days>=PRUEF_BIS
    print("Varianten",len(R))
    # Zufalls-Hürde: Vorzeichen je Woche würfeln, für alle gleich
    A=R[:,tr].astype(float); A-=A.mean(1,keepdims=True); sd=A.std(1,ddof=1); sd[sd==0]=1
    wk=(M.days[tr].isocalendar().year*100+M.days[tr].isocalendar().week).to_numpy(); _,wi=np.unique(wk,return_inverse=True)
    G=np.zeros((wi.max()+1,len(A)))
    for j in range(wi.max()+1): G[j]=A[:,wi==j].sum(1)
    rng=np.random.default_rng(1); Z=rng.choice([-1.,1.],(1000,wi.max()+1))
    huerde=float(np.quantile((Z@G/sd/np.sqrt(tr.sum())).max(1),0.95))
    ta,tv,tt=t(R[:,tr]),t(R[:,va]),t(R[:,te])
    print("Hürde t =",round(huerde,2),"| Suche darüber:",int((ta>huerde).sum()),"| Suche t>2:",int((ta>2).sum()),"| Mittel aller Varianten in R je Trade:",round(float(R[R!=0].mean()),3))
    pickle.dump((namen,R,M.days,ta,tv,tt,huerde),open("scalp.pkl","wb"))
    tab=pd.DataFrame([dict(ereignis=n[0],fenster=n[1],richtung="mit" if n[2]>0 else "gegen",aus=n[3],n=int((R[i]!=0).sum()),t_suche=ta[i],t_pruef=tv[i],t_ende=tt[i],je_trade=float(R[i][R[i]!=0].mean())) for i,n in enumerate(namen)])
    tab.to_csv("scalp.csv",index=False); pd.set_option("display.width",250)
    print(tab.sort_values("t_suche",ascending=False).head(20).round(2).to_string(index=False))
    print("--- Suche t>2 UND Prüfzeit t>1.5:")
    k=tab[(tab.t_suche>2)&(tab.t_pruef>1.5)].sort_values("t_suche",ascending=False); print(len(k)); print(k.head(25).round(2).to_string(index=False))
