# Scalp-Regeln (scalp.py) auf Capital.com-Daten: python3 gscalp.py gold|nq
import sys,pandas as pd,numpy as np,scalp,alt,itertools,multiprocessing as mp
w=sys.argv[1]; start,f,k=(500,"gold/min.csv",.4) if w=="gold" else (570,"c1.csv",1.5)
d=pd.read_csv(f,parse_dates=["t"]).drop_duplicates("t"); T,A=alt.tage(d,start,390,330)
h=pd.read_csv("gold/hour.csv" if w=="gold" else "hour.csv",parse_dates=["t"]); ny=h.t.dt.tz_localize("UTC").dt.tz_convert("America/New_York").dt.tz_localize(None); h=h[ny.dt.hour<start//60]; n=h.groupby(ny[h.index].dt.normalize()).agg(a=("h","max"),b=("l","min")).reindex(T)
scalp.laden=lambda:(T,A[:,0],A[:,1],A[:,2],A[:,3],A[:,4],n.a.to_numpy(),n.b.to_numpy()); M=scalp.Markt(); E=scalp.ereignisse(M)
def eins(x): return x,scalp.lauf(M,E[x[0]],x[1],x[2],x[3],k)
if __name__=="__main__":
    with mp.get_context("fork").Pool(2) as p: Z=[z for z in p.imap(eins,list(itertools.product(E,scalp.FENSTER,(1,-1),scalp.AUSSTIEG)),chunksize=16) if (z[1]!=0).sum()>=80]
    R=np.array([z[1] for z in Z]); s=np.asarray(T<pd.Timestamp("2025-07-01")); wi=pd.factorize(T[s].isocalendar().year*100+T[s].isocalendar().week)[0]
    B=R[:,s]-R[:,s].mean(1,keepdims=True); sd=B.std(1,ddof=1); G=np.array([B[:,wi==j].sum(1) for j in range(wi.max()+1)]); q=np.random.default_rng(1).choice([-1.,1.],(1000,len(G)))
    hu=np.quantile((q@G/sd/np.sqrt(s.sum())).max(1),.95); a,b=scalp.t(R[:,s]),scalp.t(R[:,~s])
    print(w,"Tage",len(T),"Varianten",len(R),"Hürde",round(hu,2),"darüber",int((a>hu).sum()),"| Zusammenhang",round(np.corrcoef(a,b)[0,1],2),"| Mittel R je Trade",round(R[R!=0].mean(),3),"| Suche t>2:",int((a>2).sum()),"davon danach t>1,5:",int(((a>2)&(b>1.5)).sum()),"| Stop-Kosten",round(k/np.nanmean(M.atr),3))
    for i in np.argsort(-a)[:12]: print("  ",Z[i][0],int((R[i]!=0).sum()),"Suche",round(a[i],2),"danach",round(b[i],2),"R",round(R[i].sum(),1))
    print("  beide gut:",[(Z[i][0],round(a[i],2),round(b[i],2)) for i in np.flatnonzero((a>2)&(b>1.5))][:12])
