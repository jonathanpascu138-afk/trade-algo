import numpy as np,pandas as pd,alt,itertools,multiprocessing as mp
from fonds import combine
P=lambda f:pd.read_csv(f,parse_dates=["t"]).drop_duplicates("t"); T,A=alt.tage(P("c1.csv"),570,390,330)
S=pd.DataFrame({s:alt.tag(T,f(T,A,2.)) for s,f in alt.ALT.items()}); kurz=S.copy()
roh=alt.raus
def raus60(A,i,m,d,px,stop,ziel,ende,k): return roh(A,i,m,d,px,stop,ziel,min(ende,m+60),k)
alt.raus=raus60; K60=pd.DataFrame({s:alt.tag(T,f(T,A,2.)) for s,f in alt.ALT.items()}); alt.raus=roh
M={"Rauschzone":["Rauschzone"],"Volatilität":["Volatilität"],"Rauschzone + Volatilität":["Rauschzone","Volatilität"],"alle drei":list(S)}
def job(a):
    n,z,r=a; x=S[M[n]].sum(axis=1); x=x if z=="2024-26" else x["2025":]; return n,z,r,*combine(x.to_numpy(),r,3000)
def null(a):   # gleiche Verteilung, aber Durchschnitt null = kein Vorteil
    n,r=a; x=S[M[n]].sum(axis=1).to_numpy(); return n,r,*combine(x-x.mean(),r,3000)
if __name__=="__main__":
    print("Zusammenhang der Tage\n",S.corr().round(2).to_string())
    print("Höchstens 60 Minuten gehalten:"); [print("  ",s,"Summe",round(K60[s].sum(),1),"t",round(alt.tw(K60[s]),2),"| normal",round(S[s].sum(),1),"t",round(alt.tw(S[s]),2)) for s in S]
    for n,l in M.items(): x=S[l].sum(axis=1); print("  ",n,"R/Jahr",round(x.mean()*252,1),"t",round(alt.tw(x),2),"| seit 2025: R/Jahr",round(x["2025":].mean()*252,1),"t",round(alt.tw(x["2025":]),2),"| schlechtester Tag",round(x.min(),1))
    with mp.get_context("fork").Pool() as p:
        for q in p.map(job,list(itertools.product(M,("2024-26","seit 2025"),(150,250,400)))): print("  %-26s %-9s %d$: bestanden %.0f%% geplatzt %.0f%% Tage %.0f"%(q[0],q[1],q[2],q[3]*100,q[4]*100,q[5]))
        for q in p.map(null,[("Rauschzone + Volatilität",r) for r in (150,250,400)]): print("  ohne Vorteil",q[1],"$: bestanden %.0f%% geplatzt %.0f%%"%(q[2]*100,q[3]*100))
