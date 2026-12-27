import sys,os; sys.path.insert(0,os.path.dirname(__file__)); sys.path.insert(1,os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import numpy as np,pandas as pd,altr,ctypes,itertools,multiprocessing as mp,pickle
H=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RISK=(200,250,300,400,500,600,750,900,1000,1125,1500,2000)
roh=altr.raus; weg={}; LIM=390
def raus60(A,i,m,d,px,st,zi,e,k): r=roh(A,i,m,d,px,st,zi,min(e,m+LIM),k); weg[(i,m,d)]=(px,int(min(r[2],389))); return r
altr.raus=raus60; DAT={}
def daten():
    f=os.path.join(H,"be/tage.pkl")
    if not os.path.exists(f):
        P=lambda x:pd.read_csv(os.path.join(H,x),parse_dates=["t"]).drop_duplicates("t"); m=P("m1.csv"); pickle.dump({"alt":altr.tage(m[m.t<"2024-01-01"],570,390,330),"neu":altr.tage(pd.concat([P("c1.csv"),P("nqdez.csv")]),570,390,330)},open(f,"wb"))
    DAT.update(pickle.load(open(f,"rb")))
def rechne(a):
    """(Zeitraum, RR oder None = bisheriger Plan, Stopfaktor, Kosten) -> Trades und je Risiko Tagesergebnis/Tiefststand"""
    global LIM; z,rr,sf,ko=a[:4]; altr.BE,LIM=a[4],a[5]; T,A=DAT[z]; altr.SF=sf; altr.RRZ=rr is not None; altr.RR=rr or 3.; ix={t:i for i,t in enumerate(T)}; Z=[]
    for s in ("Rauschzone","Volatilität"):
        weg.clear()
        for x in altr.ALT[s](T,A,ko):
            i=ix[x[0]]; px,e=weg.get((i,x[1]+(s!="Rauschzone"),x[2]),(None,x[1])); r,st=x[3],x[4]; a0=x[1]; e=max(e,a0)
            adv=np.clip(((A[i,2,a0:e+1]-px) if x[2]>0 else (px-A[i,1,a0:e+1]))/st-ko/st,min(r,-1-ko/st),0) if px is not None else np.array([r]); Z.append((i,s,r,st,a0,e,adv,x[5]))
    E=np.zeros((len(RISK),len(T)));W=E.copy(); tag={}
    for z_ in Z: tag.setdefault(z_[0],[]).append(z_)
    for i,L in tag.items():
        for q,R in enumerate(RISK):
            g=np.zeros(391);w=np.zeros(390)
            for _,s,r,st,a0,e,adv,_g in L: d=min(max(1,int(R//(2*st))),150)*2*st; g[e+1:]+=r*d; w[a0:e+1]+=adv*d
            E[q,i]=g[-1]; W[q,i]=min(0,(g[:390]+w).min(),g.min())
    return a,T[15:],E[:,15:],W[:,15:],[(T[x[0]],x[1],x[2],x[3],x[7]) for x in Z]
lib=ctypes.CDLL(os.path.join(H,"be/libl.so")); D=ctypes.POINTER(ctypes.c_double); I=ctypes.POINTER(ctypes.c_int)
def sim(E,W,risk,idx,modus,maxk=5,ab=(3000,6750),cap=(4000,10000)):
    """risk: 50K Combine, 50K Express, 150K Combine, 150K Express"""
    q=[RISK.index(r) for r in risk]; e=np.ascontiguousarray(E[q]);w=np.ascontiguousarray(W[q]); idx=np.ascontiguousarray(idx,dtype=np.int32)
    p=np.array([3000,2000,1000,85,cap[0],ab[0],9000,4500,3000,199,cap[1],ab[1]],float); o=np.zeros((len(idx),14))
    lib.viele(e.ctypes.data_as(D),w.ctypes.data_as(D),e.shape[1],idx.ctypes.data_as(I),len(idx),idx.shape[1],p.ctypes.data_as(D),modus,maxk,o.ctypes.data_as(D)); return o
def ziehen(L,m,n,seed=5,b=5): r=np.random.default_rng(seed); return (r.integers(0,L-b,(m,n//b+1))[:,:,None]+np.arange(b)).reshape(m,-1)[:,:n]
RRS=(None,1.,1.5,2.,2.5,3.,4.,5.,99.)
if __name__=="__main__":
    daten(); J=[(z,rr,1.,ko,be,390) for z,ko in (("alt",1.),("neu",2.),("neu",4.)) for rr in RRS for be in (None,1.5)]+[(z,rr,1.,ko,be,390) for z,ko in (("alt",1.),("neu",2.)) for rr in (3.,4.,5.) for be in (1.,2.)]+[(z,4.,1.,ko,be,60) for z,ko in (("alt",1.),("neu",2.)) for be in (None,1.5)]
    with mp.get_context("fork").Pool() as p: R={x[0]:x[1:] for x in p.imap_unordered(rechne,J,chunksize=1)}
    pickle.dump(R,open(os.path.join(H,"be/wege.pkl"),"wb")); tw=lambda x:x.mean()/x.std()*len(x)**.5
    for rr,be,lim in [(r,b,390) for b in (None,1.5) for r in RRS]+[(r,b,390) for b in (1.,2.) for r in (3.,4.,5.)]+[(4.,None,60),(4.,1.5,60)]:
        o=f"RR {rr or 'Plan'} BE {be} max {lim}: "
        for z,ko in (("alt",1.),("neu",2.)):
            T,E,W,L=R[z,rr,1.,ko,be,lim]; r=np.array([l[2] for l in L]); g=[l[4] for l in L]; d=pd.Series(r,index=[l[0] for l in L]).groupby(level=0).sum().reindex(T,fill_value=0.); s=sim(E,W,(500,250,500,250),ziehen(len(T),6000,252),0); c=d.cumsum()
            o+=f"| {z} n{len(r)} Tref {(r>0).mean():.0%} R/T {r.mean():+.3f} Sum {r.sum():+.0f} t {tw(d):.2f} DD {(c.cummax()-c).max():.0f} Ziel {g.count('Ziel')/len(g):.0%} BE {g.count('BE')/len(g):.0%} Pay {(s[:,4]>0).mean():.0%} {s[:,4].mean():.2f} netto {s[:,2].mean():+.0f} "
        print(o)
