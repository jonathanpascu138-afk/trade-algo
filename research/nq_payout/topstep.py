# Kontorechnung 50K: Combine -> Express. Rauschzone + Volatilität, höchstens 60 Minuten, ganze Micro-Kontrakte.
import numpy as np,pandas as pd,alt
P=lambda f:pd.read_csv(f,parse_dates=["t"]).drop_duplicates("t")
def daten():
    m=P("m1.csv"); a=alt.tage(m[m.t<"2024-01-01"],570,390,330); b=alt.tage(pd.concat([P("c1.csv"),P("nqdez.csv")]),570,390,330); return a,b
_roh=alt.raus; _weg={}
def _raus(A,i,m,d,px,st,zi,e,k):
    r=_roh(A,i,m,d,px,st,zi,min(e,m+60),k); _weg[(i,m,d)]=(px,int(min(r[2],389))); return r
alt.raus=_raus
def trades(TA,kost):
    """je Tag: Liste (Name, Start, Ende, Richtung, Einstieg, Stop, R)"""
    T,A=TA; out=[[] for _ in T]; ix={t:i for i,t in enumerate(T)}
    for s in ("Rauschzone","Volatilität"):
        _weg.clear()
        for x in alt.ALT[s](T,A,kost):
            i=ix[x[0]]; px,e=_weg.get((i,x[1]+(s!="Rauschzone"),x[2]),(None,x[1]))   # Stop in der Einstiegsminute: kein Weg
            out[i].append((s,x[1],max(e,x[1]),x[2],px,x[4],x[3]))
    return T,A,out
def tagwerte(TA,kost,risiko,stopfaktor=None):
    """Tagesergebnis und schlechtester Stand am Tag in Dollar. Offene Verluste zählen sofort. Kontrakte abgerundet, mindestens 1."""
    T,A,Z=trades(TA,kost); E=np.zeros(len(T));W=np.zeros(len(T));L=[]
    for i,z in enumerate(Z):
        g=np.zeros(391); w=np.zeros(390); 
        for s,a,e,d,px,st,r in z:
            sf=st*(stopfaktor[i] if stopfaktor is not None else 1); n=max(1,int(risiko//(sf*2))); dol=n*2*sf; L.append((T[i],s,r,n,dol,r*dol)); g[e+1:]+=r*dol
            if px is not None:
                adv=(A[i,2,a:e+1]-px) if d>0 else (px-A[i,1,a:e+1]); w[a:e+1]+=np.clip((adv-kost)/st,min(r,-1-kost/st),0)*dol
            else: w[a]+=r*dol
        E[i]=g[-1]; W[i]=min(0,(g[:390]+w).min(),g.min())
    return T[15:],E[15:],W[15:],[l for l in L]
