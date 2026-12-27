import sys,os; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from opt import *
F={"Plan":((0,500,0,250,3000,0),(0,1500,0,1000,6750,0)),"Neu":((0,500,0,350,2000,0),(0,1300,0,800,4500,0))}
def z(r,J): return f"netto {r[:,2].mean():+8.0f} Mitte {np.median(r[:,2]):+8.0f} plus {np.mean(r[:,2]>0):4.0%} mind.1 {np.mean(r[:,4]>0):4.0%} Zahl/J {r[:,4].mean()/J:.1f} Eigengeld {np.median(-r[:,3]):.0f}/{np.quantile(-r[:,3],.9):.0f}"
print("Echte Reihenfolge, Leiter")
for n in ("alt","neu"):
    T=O[n][0]
    for j in sorted(set(T.year)):
        for L in (252,504):
            s=[i for i in range(len(T)) if T[i].year==j and i+L<=len(T)]
            if len(s)>=100:
                for a,(k,g) in F.items(): print(j,L,f"{a:5}",z(sim(O[n],konto(0,*k),konto(1,*g),np.array([np.arange(i,i+L) for i in s]),2),L/252))
print("\nNachbarn 50K, ein Konto ein Jahr: Express-Risiko, Schwelle | alt | neu | seit 2025")
t=pd.read_pickle(H+"/opt/raster0.pkl"); x=t[(t.cm==0)&(t.cv==500)&(t.xm==0)&(t.weg==0)&t.xv.isin([250,300,350,400])&t.ab.isin([1000,1500,2000,3000,4000])]
print(x[["xv","ab","alt_netto","alt_zahl","alt_chance","neu_netto","neu_zahl","neu_chance","ab25_netto","ab25_zahl","ab25_chance"]].round(2).to_string(index=False))
print("\nandere Zufallsreihen, 20-Tage-Blöcke, Leiter 2 Jahre")
rng=np.random.default_rng(99)
for n in ("alt","neu","ab25"):
    N=len(O[n][0]); ix=((rng.integers(0,N,(6000,26))[:,:,None]+np.arange(20))%N).reshape(6000,-1)[:,:504]
    for a,(k,g) in F.items(): print(n,f"{a:5}",z(sim(O[n],konto(0,*k),konto(1,*g),ix,2),2))
