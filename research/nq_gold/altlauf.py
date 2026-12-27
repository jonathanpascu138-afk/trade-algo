# Alte Strategien auf Capital.com (2024 bis Nov 2026), Nasdaq und Gold; Nasdaq 2018-2023 (Dukascopy) zum Vergleich.
import pandas as pd, numpy as np, alt, pickle
P=lambda f:pd.read_csv(f,parse_dates=["t"]); nq=P("c1.csv").drop_duplicates("t"); m=P("m1.csv"); m=m[m.t<"2024-01-01"]; g=P("gold/min.csv")
def zeig(n,T,A,k,**kw):
    S={}
    for s,f in alt.ALT.items():
        tr=f(T,A,k,**(kw if s!="Rauschzone" else {})); d=alt.tag(T,tr); S[s]=d; r=np.array([x[3] for x in tr]); j=d.groupby(d.index.year).sum().round(1).to_dict(); c=d.cumsum()
        print(f"{n:34s} {s:12s} Trades {len(r):4d} | {r.mean():+.3f} R | Summe {r.sum():+7.1f} | t {alt.tw(d):+.2f} | Treffer {(r>0).mean():.0%} | Rückgang {(c.cummax()-c).max():.0f} R | {j}")
    a=pd.DataFrame(S).sum(axis=1); c=a.cumsum(); print(f"{n:34s} {'ALLE DREI':12s} Summe {a.sum():+.1f} t {alt.tw(a):+.2f} Rückgang {(c.cummax()-c).max():.0f}"); return S
E={}
TN,AN=alt.tage(nq,570,390,330); E["nq"]=zeig("NQ Capital Kosten 2",TN,AN,2.); zeig("NQ Capital Kosten 4",TN,AN,4.); zeig("NQ Capital ohne Ruhefilter",TN,AN,2.,filter_=False)
T,A=alt.tage(m,570,390,330); E["nq_alt"]=zeig("NQ Dukascopy 2018-23 Kosten 1",T,A,1.)
for st,N,l in ((500,460,"8:20-16:00"),(570,390,"9:30-16:00")):
    T,A=alt.tage(g,st,N,int(N*.85)); E["gold"+str(st)]=zeig("Gold Capital "+l+" Kosten 0,4",T,A,.4)
pickle.dump(E,open("alt.pkl","wb"))
