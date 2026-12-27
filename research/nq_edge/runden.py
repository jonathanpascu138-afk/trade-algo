# Wie runden? Echtes Risiko je Trade und Kontorechnung mit Trend-Filter.
import sys; from suche import *; sys.path.insert(0,H+"/opt"); import wege as w,inspect; from opt import RISK,konto,l as lo,f,fi,RK
altr.RR=4.;altr.RRZ=True;altr.SF=1.;altr.BE=1.5; w.DAT.update(DAT); roh=altr.ALT["Rauschzone"]
def rz(T,A,c): s=pd.Series(A[:,3,-1]).rolling(20).mean().shift(1).to_numpy();x=np.sign(A[:,0,0]-s);ix={t:i for i,t in enumerate(T)};return [a for a in roh(T,A,c) if a[2]==x[ix[a[0]]]]
altr.ALT["Rauschzone"]=rz
MOD={"abrunden (jetzt)":lambda R,st:int(R//(2*st)),"bis 10 % drüber":lambda R,st:int(1.1*R//(2*st)),"bis 20 % drüber":lambda R,st:int(1.2*R//(2*st)),"nächste Zahl":lambda R,st:int(R/(2*st)+.5),"aufrunden":lambda R,st:int(np.ceil(R/(2*st)))}
q=inspect.getsource(w.rechne); a="min(max(1,int(R//(2*st))),150)"; assert q.count(a)==1; ns=dict(w.__dict__); exec(q.replace(a,"min(max(1,STUECK(R,st)),150)"),ns)
def rechne(x): n,z,c=x; ns["STUECK"]=MOD[n]; return x,ns["rechne"]((z,4.,1.,c,1.5,390))[1:]
def sim(E,W,N,k,g,ix,mod): E,W,N,ix=[np.ascontiguousarray(z) for z in(E,W,N,ix.astype(np.int32))];p=np.array([k,g],float);r=np.zeros((len(ix),11)); lo.viele(f(E),f(W),fi(N),f(RK),len(RK),E.shape[1],fi(ix),len(ix),ix.shape[1],f(p),mod,f(r)); return r
if __name__=="__main__":
    with mp.get_context("fork").Pool(4) as p: X=dict(p.map(rechne,[(n,z,c) for n in MOD for z,c in(("alt",1.),("neu",2.))],chunksize=1))
    L=X["abrunden (jetzt)","neu",2.][3]; S=np.array([x[3] for x in L if x[0].year==2026])
    for n,g in MOD.items():
        for R in(500,350): v=np.array([max(1,g(R,s))*2*s for s in S]); print(f"{n:18} Ziel {R}: echt im Schnitt {v.mean():.0f} $, Mitte {np.median(v):.0f}, größtes {v.max():.0f}, über {1.2*R:.0f} $: {(v>1.2*R).mean():.0%}")
    k,g=konto(0,0,500,0,350,2000,0),konto(1,0,1300,0,800,4500,0); com=[RISK.index(x) for x in(500,1300)]; ex=[RISK.index(x) for x in(350,800)]
    for J,mod in((1,0),(2,2)):
        print("\n","Ein Konto, 1 Jahr" if mod==0 else "Leiter, 2 Jahre")
        for z,c,ab in(("alt",1.,None),("neu",2.,None),("neu",2.,"2025")):
            for a,b in[(n,n) for n in MOD]+[(n,"abrunden (jetzt)") for n in list(MOD)[1:]]:
                T,E,W,L=X[a,z,c]; E=E.copy();W=W.copy();E[ex]=X[b,z,c][1][ex];W[ex]=X[b,z,c][2][ex]; m=np.asarray(T>=pd.Timestamp(ab or "2000")); E,W,T=E[:,m],W[:,m],T[m]; N=np.isin(T,[x[0] for x in L]).astype(np.int32); r=sim(E,W,N,k,g,w.ziehen(len(T),6000,252*J),mod)
                print(f"{'seit25' if ab else z:7}Combine {a:17} Express {b:17} netto {r[:,2].mean():+7.0f} Mitte {np.median(r[:,2]):+7.0f} plus {np.mean(r[:,2]>0):.0%} mind.1 {np.mean(r[:,4]>0):.0%} Zahl/J {r[:,4].mean()/J:.1f} Käufe/J {r[:,8].mean()/J:.1f} Eigengeld {np.median(-r[:,3]):.0f}/{np.quantile(-r[:,3],.9):.0f}")
