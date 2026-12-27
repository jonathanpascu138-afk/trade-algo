import sys,os; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from opt import *
K=["cm","cv","xm","xv","ab","weg"]; t=[pd.read_pickle(H+f"/opt/raster{g}.pkl") for g in (0,1)]
def wahl(g,z,c): x=t[g]; x=x[x.alt_chance>=c]; return tuple(x.loc[x[z].idxmax(),K])
F={"Plan jetzt":((0,500,0,250,3000,0),(0,1500,0,1000,6750,0)),"Plan, Payout ab 500":((0,500,0,250,500,0),(0,1500,0,1000,1125,0)),"meiste Anzahl":(wahl(0,"alt_zahl",0),wahl(1,"alt_zahl",0)),"Geld, Chance>=95":(wahl(0,"alt_netto",.95),wahl(1,"alt_netto",.95)),
"Geld, Chance>=90":(wahl(0,"alt_netto",.90),wahl(1,"alt_netto",.90)),"Geld, Chance>=85":(wahl(0,"alt_netto",.85),wahl(1,"alt_netto",.85)),"meistes Geld":(wahl(0,"alt_netto",0),wahl(1,"alt_netto",0))}
for a,b in F.items(): print(a,[tuple(float(v) for v in x) for x in b])
def zeile(r,J): c=r[:,2]; return f"netto {c.mean():+8.0f} Mitte {np.median(c):+8.0f} p10 {np.quantile(c,.1):+7.0f} plus {np.mean(c>0):4.0%} | mind.1 {np.mean(r[:,4]>0):4.0%} Zahl/J {r[:,4].mean()/J:5.1f} $/Payout {r[:,1].sum()/max(1,r[:,4].sum()):5.0f} geplatzte Express/J {r[:,10].mean()/J:.1f} | 150K {np.mean(r[:,6]>0):4.0%} Eigengeld {np.median(-r[:,3]):5.0f} schlecht {np.quantile(-r[:,3],.9):5.0f}"
for J,mod in ((1,0),(2,2)):
    print("\n==","1 Konto, 1 Jahr" if mod==0 else "Leiter, 2 Jahre")
    for n in O:
        ix=w.ziehen(len(O[n][0]),6000,252*J); print("--",n)
        for a,(k,g) in F.items(): print(f"{a:20}",zeile(sim(O[n],konto(0,*k),konto(1,*g),ix,mod),J))
print("\n== Leiter 2 Jahre, nie auf 150K (50K immer nachkaufen)")
for n in ("alt","neu","ab25","halb","null"):
    ix=w.ziehen(len(O[n][0]),6000,504)
    for a in ("Plan jetzt","Geld, Chance>=90"): k,g=F[a]; print(f"{n:6}{a:20}",zeile(sim(O[n],konto(0,*k),konto(1,*g),ix,1),2))
print("\n== Echte Reihenfolge, Leiter")
for n in ("alt","neu"):
    T=O[n][0]
    for j in sorted(set(T.year)):
        for L in (252,504):
            s=[i for i in range(len(T)) if T[i].year==j and i+L<=len(T)]
            if len(s)<100: continue
            ix=np.array([np.arange(i,i+L) for i in s])
            for a in ("Plan jetzt","Plan, Payout ab 500","Geld, Chance>=90","meistes Geld"): k,g=F[a]; r=sim(O[n],konto(0,*k),konto(1,*g),ix,2); print(j,L,f"{a:20} netto {r[:,2].mean():+8.0f} Mitte {np.median(r[:,2]):+8.0f} mind.1 {np.mean(r[:,4]>0):4.0%} Zahl/J {r[:,4].mean()/L*252:.1f}")
