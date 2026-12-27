# Die drei laufenden Strategien, genau nach den Regeln in data.json. Ein Tag = N Minuten ab Handelsbeginn.
import numpy as np, pandas as pd
SF=1.;RR=3.;RRZ=False
def tage(df, start, N, mind):
    ny=df.t.dt.tz_localize("UTC").dt.tz_convert("America/New_York").dt.tz_localize(None)
    d=df.assign(m=ny.dt.hour*60+ny.dt.minute-start,day=ny.dt.normalize()); d=d[(d.m>=0)&(d.m<N)&(ny.dt.dayofweek<5)]
    T=[];A=[]
    for day,g in d.groupby("day"):
        if len(g)<mind: continue
        g=g.drop_duplicates("m").set_index("m").reindex(range(N)); c=g.c.ffill().bfill()
        A.append(np.stack([g.o.fillna(c),g.h.fillna(c),g.l.fillna(c),c,g.v.fillna(0)])); T.append(day)
    return pd.DatetimeIndex(T),np.array(A)
BE=None   # ab so vielen R im Plus liegt der Stop auf dem Einstieg, gültig ab der nächsten Minute
def raus(A,i,m,d,px,stop,ziel,ende,kost):
    O,H,L,C=A[i,0],A[i,1],A[i,2],A[i,3]; e=min(ende,len(O)); gut=(H[m:e]-px) if d>0 else (px-L[m:e]); weh=(L[m:e]-px) if d>0 else (px-H[m:e])
    lvl=np.full(e-m,-stop,float)
    if BE is not None:
        k=np.flatnonzero(gut>=BE*stop)
        if len(k): lvl[k[0]+1:]=0.
    s=weh<=lvl; ks=s.argmax() if s.any() else 9999; kt=9999
    if ziel:
        t=gut>=ziel; kt=t.argmax() if t.any() else 9999
    if ks<=kt and ks<9999:
        f=min(lvl[ks],d*(O[m+ks]-px)); return (f-kost)/stop,("BE" if lvl[ks]==0 else "Stop"),m+ks
    if kt<9999: return (ziel-kost)/stop,"Ziel",m+kt
    f=O[ende] if ende<len(O) else C[-1]; return (d*(f-px)-kost)/stop,"Zeit",e
def grund(A):
    H=A[:,1].max(1);L=A[:,2].min(1);C=A[:,3,-1];pc=np.r_[np.nan,C[:-1]]; sp=H-L; tr=np.fmax(H,pc)-np.fmin(L,pc)
    m=lambda x:pd.Series(x).rolling(14).mean().shift(1).to_numpy(); return pc,np.r_[np.nan,sp[:-1]],m(sp),m(tr)
def rauschzone(T,A,kost):
    pc,_,_,atr=grund(A); O0=A[:,0,0]; C=A[:,3]; N=C.shape[1]; ch=list(range(30,N-29,30)); out=[]
    sig=pd.DataFrame(np.abs(C/O0[:,None]-1)).rolling(14).mean().shift(1).to_numpy(); tp=A[:,1:4].mean(1); v=np.maximum(A[:,4],1e-9); vw=np.cumsum(tp*v,1)/np.cumsum(v,1)
    for i in range(15,len(A)):
        pos=None; frei=0; st=.2*atr[i]*SF
        def lage(m):
            p=C[i,m-1]; hi=max(O0[i],pc[i])*(1+sig[i,m-1]); lo=min(O0[i],pc[i])*(1-sig[i,m-1])
            return 1 if p>hi and p>vw[i,m-1] else -1 if p<lo and p<vw[i,m-1] else 0
        k=0
        while k<len(ch):
            m=ch[k]; d=lage(m)
            if not d: k+=1; continue
            j=k+1
            while j<len(ch) and lage(ch[j])==d: j+=1
            ende=ch[j] if j<len(ch) else N
            r,g,wo=raus(A,i,m,d,A[i,0,m],st,(RR*st if RRZ else None),ende,kost)
            out.append((T[i],m,d,r,st,"Zone" if g=="Zeit" and j<len(ch) else g))
            if g in ("Stop","BE"):
                while k<len(ch) and ch[k]<=wo: k+=1
            else: k=j
    return out
def ausbruch(T,A,kost,filter_=True):
    pc,ps,sp,_=grund(A); N=A.shape[3-1]; out=[]
    for i in range(15,len(A)):
        if filter_ and not ps[i]<=sp[i]: continue
        O,H,L,C=A[i,:4]; hi=H[:10].max()+.1*sp[i]; lo=L[:10].min()-.1*sp[i]; st=.15*sp[i]*SF
        for d in (1,-1):
            for m in range(15,121,5):
                if (d>0 and C[m-1]>hi) or (d<0 and C[m-1]<lo):
                    if m<121: r,g,_w=raus(A,i,m,d,O[m],st,3*st,N-5,kost); out.append((T[i],m,d,r,st,g))
                    break
    return out
def vola(T,A,kost,filter_=True):
    pc,ps,sp,_=grund(A); N=A.shape[2]; out=[]
    for i in range(15,len(A)):
        if filter_ and not ps[i]<=sp[i]: continue
        O,H,L,C=A[i,:4]; up=O[0]+.5*ps[i]; dn=O[0]-.5*ps[i]; st=.15*sp[i]*SF
        u=np.flatnonzero(H[:150]>=up); n=np.flatnonzero(L[:150]<=dn); a=u[0] if len(u) else 999; b=n[0] if len(n) else 999
        if a==b: continue
        m,d=(a,1) if a<b else (b,-1); px=max(up,O[m]) if d>0 else min(dn,O[m])
        if d*(C[m]-px)<=-st: out.append((T[i],m,d,-1-kost/st,st,"Stop")); continue
        r,g,_w=raus(A,i,m+1,d,px,st,RR*st,N-5,kost); out.append((T[i],m,d,r,st,g))
    return out
ALT={"Rauschzone":rauschzone,"Ausbruch":ausbruch,"Volatilität":vola}
def tag(T,tr): return pd.Series([x[3] for x in tr],index=[x[0] for x in tr],dtype=float).groupby(level=0).sum().reindex(T[15:],fill_value=0.)
def tw(x): x=np.asarray(x,float); s=x.std(ddof=1); return float(x.mean()/s*np.sqrt(len(x))) if s>0 else 0.
