# Rauschzone + Volatilität, höchstens 60 Minuten, in echten Micro-Kontrakten (MNQ, 2 $ je Punkt)
import numpy as np,pandas as pd,alt
from fonds import combine
P=lambda f:pd.read_csv(f,parse_dates=["t"]).drop_duplicates("t"); d=pd.concat([P("c1.csv"),P("nqdez.csv")]).drop_duplicates("t"); T,A=alt.tage(d,570,390,330)
roh=alt.raus; alt.raus=lambda A,i,m,d,px,st,zi,e,k:roh(A,i,m,d,px,st,zi,min(e,m+60),k)
Z={s:alt.ALT[s](T,A,2.) for s in ("Rauschzone","Volatilität")}
D={s:alt.tag(T,[(x[0],0,0,x[3]*x[4]*2) for x in z]) for s,z in Z.items()}
for s,z in Z.items():
    j=[x for x in z if x[0].year==2026]; print(s,"Stop 2026 im Mittel",round(np.mean([x[4] for x in j])),"Punkte =",round(2*np.mean([x[4] for x in j])),"$ je Micro | Trades je Woche",round(len(z)/len(T)*5,1),"| Dezember R",round(sum(x[3] for x in z if x[0]>=pd.Timestamp("2026-12-01")),2),"Trades",sum(x[0]>=pd.Timestamp("2026-12-01") for x in z),"| Treffer",round(np.mean([x[3]>0 for x in z]),2))
for a,b in ((1,1),(0,1),(0,2),(1,2),(1,0)):
    x=a*D["Rauschzone"]+b*D["Volatilität"]; x=x[:"2026-11-30"]; y=x["2025":]; print(f"Rauschzone {a} + Volatilität {b} Micro: je Jahr {x.mean()*252:.0f} $ {x.groupby(x.index.year).sum().round(0).to_dict()} schlechtester Tag {x.min():.0f} $ |",*[f"{n}: bestanden {q[0]:.0%} geplatzt {q[1]:.0%} offen {1-q[0]-q[1]:.0%} |" for n,w in (("2024-26",x),("seit 2025",y),("ohne Vorteil",x-x.mean())) for q in [combine(w.to_numpy(),1,3000,tage=240)]])
