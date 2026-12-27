import numpy as np,pandas as pd,alt,itertools,multiprocessing as mp
from fonds import combine
P=lambda f:pd.read_csv(f,parse_dates=["t"]).drop_duplicates("t"); m=P("m1.csv"); X={"2018-23":(alt.tage(m[m.t<"2024-01-01"],570,390,330),1.),"2024-26":(alt.tage(P("c1.csv"),570,390,330),2.),"2024-26 Kosten 4":(alt.tage(P("c1.csv"),570,390,330),4.)}
roh=alt.raus
def eins(a):
    z,s,g=a; (T,A),k=X[z]; alt.raus=lambda A,i,m,d,px,st,zi,e,k:roh(A,i,m,d,px,st,zi,min(e,m+g),k); return a,alt.tag(T,alt.ALT[s](T,A,k))
if __name__=="__main__":
    with mp.get_context("fork").Pool() as p: R=dict(p.map(eins,list(itertools.product(X,alt.ALT,(30,45,60,90,390)))))
    for z in X:
        for s in alt.ALT: print(f"{z:17s} {s:12s}",*[f"| {g} Min: {R[z,s,g].sum():+.0f} R t {alt.tw(R[z,s,g]):+.2f}" for g in (30,45,60,90,390)])
    for z in X:
        x=R[z,"Rauschzone",60]+R[z,"Volatilität",60]; c=x.cumsum(); print(z,"Rauschzone+Volatilität 60 Min: R/Jahr",round(x.mean()*252,1),"t",round(alt.tw(x),2),"Rückgang",round((c.cummax()-c).max()),x.groupby(x.index.year).sum().round(0).to_dict(),[(r,)+tuple(round(q,2) for q in combine(x.to_numpy(),r,3000)) for r in (150,250)])
        x=R[z,"Volatilität",60]; print("   nur Volatilität 60:",x.groupby(x.index.year).sum().round(0).to_dict())
    x=(R["2024-26","Rauschzone",60]+R["2024-26","Volatilität",60])["2025":]; print("seit 2025 t",round(alt.tw(x),2),[(r,)+tuple(round(q,2) for q in combine(x.to_numpy(),r,3000)) for r in (150,250)])
