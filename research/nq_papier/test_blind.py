# 1) Blinder Händler gegen bisherige Rechnung. 2) Zukunft verfälschen: Entscheidungen davor müssen gleich bleiben. Aufruf: python3 test_blind.py tage.pkl
import sys,pickle,numpy as np,pandas as pd,papier as p,blind
from concurrent.futures import ProcessPoolExecutor
T,A=pickle.load(open(sys.argv[1],"rb"))["neu"]
def eins(k):
    rng=np.random.default_rng(k); i=int(rng.integers(25,len(A))); m=int(rng.integers(1,389)); X=A[i-25:i+1].copy(); w=blind.handel(X)
    X[-1,:4,m+1:]=X[-1,3,m]*(1+rng.normal(0,.03,(1,389-m))); X[-1,1,m+1:]+=300; X[-1,2,m+1:]-=300; X[-1,4,m+1:]=rng.integers(1,9999,389-m); f=blind.handel(X)
    ein=lambda Z:[(z[1],z[2],z[4],z[8]) for z in Z if z[0]==25 and z[2]<=m]; aus=lambda Z:[z for z in Z if z[0]==25 and z[3]<=m]; return len(ein(w)),ein(w)!=ein(f) or aus(w)!=aus(f)
if __name__=="__main__":
    with ProcessPoolExecutor(4) as ex:
        b=ex.submit(blind.handel,A); t=list(ex.map(eins,range(4000),chunksize=50)); N=b.result()
    print("Zukunft verfälscht: Proben",len(t),"mit Trade",sum(x[0]>0 for x in t),"Abweichungen",sum(x[1] for x in t))
    G=p.rechne_alt(T,A); k=lambda z:(z[0],z[1],z[2],z[4]); g={k(z):z for z in G if z[0]>=25}; n={k(z):z for z in N if z[0]>=25}
    print("bisher",len(g),round(sum(z[5] for z in g.values()),2),"blind",len(n),round(sum(z[5] for z in n.values()),2)); u=[x for x in g.keys()&n.keys() if abs(g[x][5]-n[x][5])>1e-6]; print("nur bisher",len(g.keys()-n.keys()),"nur blind",len(n.keys()-g.keys()),"anderes Ergebnis",len(u))
    for x in sorted(u+list(g.keys()^n.keys()))[:20]: print(T[x[0]].date(),x[1:],[y[x][5:8] if x in y else None for y in(g,n)])
    b0=(A[:,0,0]==A[:,1,0])&(A[:,0,0]==A[:,2,0])&(A[:,4,0]==0); print("Tage ohne echte erste Minute",int(b0.sum())); print("fehlende Werktage",[str(d.date()) for d in pd.bdate_range(T[0],T[-1]) if d not in T])
