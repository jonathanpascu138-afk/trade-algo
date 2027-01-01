# Payout-Chancen mit dem blinden Händler (../nq_papier/blind.py), schlechterer Fall bei unklarer Minute.
from runden import *
import papier as p
k,g=konto(0,0,500,0,350,2000,0),konto(1,0,1300,0,800,4500,0); q=[RISK.index(x) for x in p.RISIKO]
def lauf(z):
    T,A=DAT[z]; p.KOSTEN=1. if z=="alt" else 2.; out=[]
    for n_,(Z,E,W) in (("blind",p.rechne(T,A)),("bisher",None)) if False else (("blind",p.rechne(T,A)),):
        Z=[x for x in Z if x[0]>=25]; r=np.array([x[5] for x in Z]); c=np.cumsum([x[5] for x in sorted(Z,key=lambda x:(x[0],x[2]))]); out.append(f"{z} Trades {len(Z)} Summe {r.sum():+.1f} je {r.mean():+.3f} Treffer {(r>0).mean():.0%} Rückgang {(np.maximum.accumulate(np.r_[0,c])[1:]-c).max():.1f}")
        alt=[x for x in p.rechne_alt(T,A) if x[0]>=25]; ra=np.array([x[5] for x in alt]); out.append(f"   alte Rechnung {len(alt)} {ra.sum():+.1f} je {ra.mean():+.3f}")
        F=np.zeros((len(RISK),len(T)));V=F.copy();F[q]=E;V[q]=W;F,V,t=F[:,25:],V[:,25:],T[25:]; N=np.isin(t,[T[x[0]] for x in Z]).astype(np.int32)
        for n in(("alt",) if z=="alt" else("neu","seit25","halb","null")):
            m=np.asarray(t>=pd.Timestamp("2025" if n=="seit25" else "2000"));e,v=F[:,m],V[:,m]
            if n in("halb","null"): s=e.mean(1,keepdims=True)*(.5 if n=="halb" else 1);e=e-s;v=np.minimum(v,e)
            for J,mod in((1,0),(2,2)): r=sim(e,v,N[m],k,g,w.ziehen(m.sum(),6000,252*J),mod); out.append(f"{n} {J}J netto {r[:,2].mean():+.0f} Mitte {np.median(r[:,2]):+.0f} plus {np.mean(r[:,2]>0):.0%} mind.1 {np.mean(r[:,4]>0):.0%} Zahl/J {r[:,4].mean()/J:.1f} 150K {np.mean(r[:,6]>0):.0%}")
            if n=="seit25": i=[i for i in range(len(t)-251) if t[i].year==2025]; r=sim(F,V,N,k,g,np.array([np.arange(a,a+252) for a in i]),2); out.append(f"echt Start 2025: {len(i)} Starts netto {r[:,2].mean():.0f} Payout {np.mean(r[:,4]>0):.0%}")
    return "\n".join(out)
if __name__=="__main__":
    with mp.get_context("fork").Pool(2) as P: print("\n".join(P.map(lauf,["alt","neu"])))
