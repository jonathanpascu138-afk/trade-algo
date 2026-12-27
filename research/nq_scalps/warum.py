import numpy as np, pandas as pd, scalp, multiprocessing as mp, itertools
from fonds import combine
M=scalp.Markt(); E=scalp.ereignisse(M)
c,o=M.c,M.o; bew=np.abs(c/o[:,:1]-1); sig=pd.DataFrame(bew).rolling(14).mean().shift(1).to_numpy()
hi=np.fmax(o[:,:1],M.pc[:,None])*(1+sig); lo=np.fmin(o[:,:1],M.pc[:,None])*(1-sig); k5=np.arange(78)>=5
Z={"Rauschzone (Nachbau)":np.where((c>hi)&k5,1,0)-np.where((c<lo)&k5,1,0)}
for n in (3,6): Z[f"Eröffnungsspanne {5*n} Min"]=E[f"Eröffnungsspanne {5*n} Min gebrochen"]
da=pd.Series(M.h.max(1)-M.l.min(1)).rolling(14).mean().shift(1).to_numpy()[:,None]
Z["Volatilitätsausbruch (Nachbau)"]=np.where(c>o[:,:1]+.4*da,1,0)-np.where(c<o[:,:1]-.4*da,1,0)
def h(a):
    n,d=a; r=scalp.lauf(M,Z[n],"ganzer Tag",1,(5.0,None,d)); z=r[r!=0]; return n,d,len(z),z.mean(),float(scalp.t(r))
def ohne(a):
    n,f,x,k=a; r=scalp.lauf(M,E[n],f,1,x,k); z=r[r!=0]; return k,z.sum(),len(z),float(scalp.t(r))
if __name__=="__main__":
    with mp.get_context("fork").Pool() as p:
        T=pd.DataFrame(p.map(h,list(itertools.product(Z,(15,30,60,120,390)))),columns=["s","dauer","n","R je Trade","t"])
        U=pd.DataFrame(p.map(ohne,list(itertools.product(E,scalp.FENSTER,scalp.AUSSTIEG,(0.,1.5,3.)))),columns=["k","s","n","t"])
    print(T.pivot(index="s",columns="dauer",values="t").round(2).to_string()); print(T.pivot(index="s",columns="dauer",values="R je Trade").round(3).to_string())
    for k,g in U.groupby("k"): print("Kosten",k,"Punkte: Mittel je Trade",round(g.s.sum()/g.n.sum(),4),"R")
    print("ATR5 zuletzt (2026):",round(float(np.nanmean(M.atr[M.days.year==2026])),1),"Punkte; 2019:",round(float(np.nanmean(M.atr[M.days.year==2019])),1))
    rng=np.random.default_rng(3); kost=1.5/(1.5*np.nanmean(M.atr[M.days.year==2026])); print("Kosten je Scalp 2026 bei Stop 1,5 ATR:",round(kost,3),"R")
    print("Combine, 2 Scalps am Tag, Ziel = Stop, höchstens 120 Tage:")
    for p in (.48,.50,.52,.55,.58,.60):
        r=(np.where(rng.random((20000,2))<p,1,-1)-kost).sum(1)
        print(f"Trefferquote {p:.0%}: Erwartung {2*p-1-kost:+.3f} R |",*[f"{x}$ je Trade: bestanden {a:.0%} geplatzt {b:.0%} Tage {d:.0f} |" for x in (100,200,400) for a,b,d in [combine(r,x,2000)]])
