import numpy as np,pickle,os,wege as w,ctypes,pandas as pd
R=pickle.load(open(os.path.join(w.H,"leiter/wege.pkl"),"rb")); RR=4.; G=lambda z,rr=RR,ko=None:R[z,rr,1.,ko or (1. if z=="alt" else 2.)]
def welt(n,rr=RR):
    if n=="2018-23": T,E,W,_=G("alt",rr); return T,E,W
    if n=="4 Punkte": T,E,W,_=G("neu",rr,4.); return T,E,W
    T,E,W,_=G("neu",rr)
    if n=="seit 2025": m=np.asarray(T>=pd.Timestamp("2025-01-01")); return T[m],E[:,m],W[:,m]
    if n in("halb","null"): s=E.mean(1,keepdims=True)*(1 if n=="null" else .5); return T,E-s,np.minimum(W,E-s)
    return T,E,W
def nur150(E,W,c,x,idx,modus=1):
    q=[w.RISK.index(v) for v in (c,x,c,x)]; e=np.ascontiguousarray(E[q]);ww=np.ascontiguousarray(W[q]); idx=np.ascontiguousarray(idx,dtype=np.int32); p=np.array([9000,4500,3000,199,10000,6750]*2,float); o=np.zeros((len(idx),14))
    w.lib.viele(e.ctypes.data_as(w.D),ww.ctypes.data_as(w.D),e.shape[1],idx.ctypes.data_as(w.I),len(idx),idx.shape[1],p.ctypes.data_as(w.D),modus,5,o.ctypes.data_as(w.D)); return o
print("150K-Risiko, ein Konto, ein Jahr (Auswahl nur 2018-23)"); B=[]
for c in (500,750,1000,1125,1500,2000):
    for x in (250,500,600,750,1000):
        o=[]
        for z in ("2018-23","2024-26","seit 2025"): T,E,W=welt(z); s=nur150(E,W,c,x,w.ziehen(len(T),5000,252),0); o+=[(s[:,4]>0).mean(),s[:,4].mean(),s[:,2].mean(),np.quantile(s[:,2],.1)]
        B.append((o[2],c,x)); print(c,x,"| alt %.0f%% %.2f %+.0f (p10 %+.0f) | neu %.0f%% %.2f %+.0f (p10 %+.0f) | ab25 %.0f%% %.2f %+.0f"%tuple(v*100 if i%4==0 else v for i,v in enumerate(o[:11])))
_,c,x=max(B); print("gewählt",c,x); wahl=(500,250,c,x); prop=(500,250,1125,600)
def zeige(n,s,j): print(f"{n:34s}",f"netto {s[:,2].mean():+7.0f} Mitte {np.median(s[:,2]):+7.0f} p10 {np.quantile(s[:,2],.1):+6.0f} plus {(s[:,2]>0).mean():.0%} | mind.1 {(s[:,4]>0).mean():.0%} Payouts/J {s[:,4].mean()/j:.1f} Gebühr/J {s[:,0].mean()/j:.0f} | 5 Konten {(s[:,6]>0).mean():.0%} alle 5 bezahlt {(s[:,7]>0).mean():.0%} (Tag {np.median(s[s[:,7]>0,7]) if (s[:,7]>0).any() else 0:.0f}) 150K {(s[:,8]>0).mean():.0%} (Tag {np.median(s[s[:,8]>0,8]) if (s[:,8]>0).any() else 0:.0f}) 150K-Payout {(s[:,9]>0).mean():.0%} | Eigengeld Mitte {-np.median(s[:,3]):.0f} schlecht {-np.quantile(s[:,3],.1):.0f}")
erg={}
for j in (1,2,3):
    print("== Jahre",j)
    for z in ("2018-23","2024-26","seit 2025","4 Punkte","halb","null"):
        T,E,W=welt(z); I=w.ziehen(len(T),6000,252*j)
        for m,t,ri in ((0,"nur 1 Konto",wahl),(1,"Leiter 50K",wahl),(2,"Leiter + 150K",wahl),(2,"Leiter + 150K verhältnisgleich",prop)):
            if (z in("halb","null","4 Punkte") and m==1): continue
            s=w.sim(E,W,ri,I,m); erg[j,z,t]=s; zeige(z+" "+t,s,j)
pickle.dump(erg,open(os.path.join(w.H,"leiter/erg.pkl"),"wb"))
print("== RR in der ganzen Leiter, 2 Jahre")
for rr in (1.,2.,3.,4.,5.):
    for z in ("2018-23","2024-26","seit 2025"): T,E,W=welt(z,rr); zeige(f"RR {rr:.0f} {z}",w.sim(E,W,wahl,w.ziehen(len(T),6000,504),2),2)
print("== Echte Reihenfolge, 2 Jahre"); a,b=welt("2018-23"),welt("2024-26"); T=a[0].append(b[0]); E=np.concatenate([a[1],b[1]],1);W=np.concatenate([a[2],b[2]],1)
for y in range(2018,2026):
    for n in (252,504):
        i=[k for k in np.flatnonzero(T.year==y) if k+n<=len(T)]
        if len(i)>20: zeige(f"Start {y} {n} Tage ({len(i)})",w.sim(E,W,wahl,np.array(i)[:,None]+np.arange(n),2),n/252)
