# Neue Ideen für den Nasdaq, Halten bis höchstens 15:55. Auswahl nur 2018-2023, Prüfung 2024 bis Dez 2026.
import sys,os; H=os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0,H+"/be")
import numpy as np,pandas as pd,altr,pickle,itertools,multiprocessing as mp
DAT=pickle.load(open(H+"/be/tage.pkl","rb")); N=390; ENDE=385
def zufall(A,seed=3):   # gleiche Schwankung, aber jede Minute mit Zufallsvorzeichen: hier darf es keine Edge geben
    r=np.random.default_rng(seed); O,HH,L,C=[A[:,k] for k in range(4)]; s=r.choice([-1,1],C.shape); dc=(C-O)*s; up=np.where(s>0,HH-O,O-L); dn=np.where(s>0,O-L,HH-O)
    g=np.r_[0,A[1:,0,0]-A[:-1,3,-1]]*r.choice([-1,1],len(A)); B=A.copy(); end=np.cumsum(dc.sum(1)+g)+20000; st=end-dc.sum(1); c=st[:,None]+np.cumsum(dc,1); o=c-dc
    B[:,0],B[:,1],B[:,2],B[:,3]=o,o+np.maximum(up,0),o-np.maximum(dn,0),c; return B
def merk(A):
    pc,ps,sp,atr=altr.grund(A); O,HH,L,C,V=[A[:,k] for k in range(5)]; tp=A[:,1:4].mean(1); v=np.maximum(V,1e-9); d=dict(A=A,pc=pc,ps=ps,sp=sp,atr=atr,O=O,H=HH,L=L,C=C,O0=O[:,0],vw=np.cumsum(tp*v,1)/np.cumsum(v,1))
    d["hh"]=np.maximum.accumulate(HH,1); d["ll"]=np.minimum.accumulate(L,1); s=pd.Series(C[:,-1]); d["ma"]=s.rolling(20).mean().shift(1).to_numpy(); d["ph"]=np.r_[np.nan,HH.max(1)[:-1]]; d["pl"]=np.r_[np.nan,L.min(1)[:-1]]
    r=HH.max(1)-L.min(1); d["nr"]=np.r_[False,(pd.Series(r).rolling(7).min()==r).to_numpy()[:-1]]; d["clv"]=np.r_[np.nan,((C[:,-1]-L.min(1))/np.maximum(r,1e-9))[:-1]]
    d["gap"]=(d["O0"]-pc)/atr; return d
erst=lambda x,a,b:(lambda k:k[0]+a if len(k) else None)(np.flatnonzero(x[a:b]))
def ideen():
    J=[]; a=lambda idee,fkt,**k:J.append((idee,fkt,k))
    for n in (5,15,30,60):
        for bis in (120,240): a("Ausbruch Eröffnung","orb",n=n,bis=bis); a("Fehlausbruch Eröffnung","forb",n=n,bis=bis)
    for t in (30,60,90,120,180,240,300):
        for k in (.2,.35,.5,.75): a("Trend folgen","trend",t=t,k=k,s=1); a("Bewegung umkehren","trend",t=t,k=k,s=-1)
    for k in (.1,.25,.5):
        for t in (1,15,30): a("Lücke folgen","gap",k=k,t=t,s=1); a("Lücke schließen","gap",k=k,t=t,s=-1)
    for bis in (60,180,330): a("Ausbruch Vortag","pd",bis=bis,s=1); a("Fehlausbruch Vortag","fpd",bis=bis)
    for t in (30,60,120):
        for k in (.2,.35,.5): a("Rücksetzer zum VWAP","vwap",t=t,k=k)
    for t in (300,330,360):
        for k in (0,.2,.4): a("Letzte Stunde","last",t=t,k=k)
    for t in (90,150,210,270):
        for w in (30,60): a("Ausbruch aus Ruhephase","ruhe",t=t,w=w)
    for k in (.2,.8): a("Schluss am Rand","clv",k=k)
    return J
def sig(M,i,f,k):
    A=M["A"];C=M["C"][i];HH=M["H"][i];L=M["L"][i];at=M["atr"][i];o=M["O0"][i]
    if f in("orb","forb"):
        n=k["n"];hi=HH[:n].max();lo=L[:n].min();u=erst(C>hi,n,k["bis"]);d=erst(C<lo,n,k["bis"])
        if u is None and d is None: return
        m,s=(u,1) if d is None or (u is not None and u<d) else (d,-1)
        if f=="orb": return m+1,s
        z=erst(C<hi if s>0 else C>lo,m+1,min(m+31,ENDE-30)); return None if z is None else (z+1,-s)
    if f=="trend": x=(C[k["t"]-1]-o)/at; return (k["t"],int(np.sign(x))*k["s"]) if abs(x)>=k["k"] else None
    if f=="gap": x=M["gap"][i]; return (k["t"],int(np.sign(x))*k["s"]) if abs(x)>=k["k"] and np.sign(x)*(C[k["t"]-1]-o)*k["s"]>=0 else None
    if f in("pd","fpd"):
        hi,lo=M["ph"][i],M["pl"][i]
        if not lo<o<hi: return
        u=erst(C>hi,0,k["bis"]);d=erst(C<lo,0,k["bis"])
        if u is None and d is None: return
        m,s=(u,1) if d is None or (u is not None and u<d) else (d,-1)
        if f=="pd": return m+1,s
        z=erst(C<hi if s>0 else C>lo,m+1,min(m+31,ENDE-30)); return None if z is None else (z+1,-s)
    if f=="vwap":
        x=(C[k["t"]-1]-o)/at
        if abs(x)<k["k"]: return
        s=int(np.sign(x));v=M["vw"][i];z=erst(L<=v if s>0 else HH>=v,k["t"],300); return None if z is None else (z+1,s)
    if f=="last": x=(C[k["t"]-1]-M["pc"][i])/at; return (k["t"],int(np.sign(x))) if abs(x)>k["k"] else None
    if f=="ruhe":
        t,w=k["t"],k["w"];hi=HH[t-w:t].max();lo=L[t-w:t].min()
        if hi-lo>.25*at*(w/60)**.5: return
        u=erst(C>hi,t,t+90);d=erst(C<lo,t,t+90)
        if u is None and d is None: return
        return (u+1,1) if d is None or (u is not None and u<d) else (d+1,-1)
    if f=="clv": x=M["clv"][i]; return (1,-1) if k["k"]<.5 and x<k["k"] else (1,1) if k["k"]>.5 and x>k["k"] else None
FI=("alle","ruhig","mit Trend","gegen Trend","enge Vortage"); AUS=(("RR4+BE",4.,1.5),("RR2",2.,None),("Schluss",None,None))
def lauf(a):
    q,j,kost=a; M=ME[q]; n,f,k=J[j]; A=M["A"]; S=[(i,)+x for i in range(20,len(A)) for x in [sig(M,i,f,k)] if x and x[1] and x[0]<ENDE-10]; o={}
    ok={"alle":lambda i,d:True,"ruhig":lambda i,d:M["ps"][i]<=M["sp"][i],"mit Trend":lambda i,d:d*(M["O0"][i]-M["ma"][i])>0,"gegen Trend":lambda i,d:d*(M["O0"][i]-M["ma"][i])<0,"enge Vortage":lambda i,d:M["nr"][i]}
    mk={x:np.array([bool(g(i,d)) for i,m,d in S]) for x,g in ok.items()}
    for sf in (.1,.2,.35):
        for an,rr,be in AUS:
            altr.BE=be; R=np.zeros(len(S))
            for z,(i,m,d) in enumerate(S): st=sf*M["atr"][i]; R[z]=altr.raus(A,i,m,d,A[i,0,m],st,rr and rr*st,ENDE,kost)[0]
            for x in FI:
                v=np.zeros(len(A)); w=mk[x]
                if w.sum(): np.add.at(v,[s[0] for s,b in zip(S,w) if b],R[w])
                o[(j,sf,an,x)]=(v[20:].astype(np.float32),int(w.sum()))
    return q,o
J=ideen(); ME={}
def main():
    ME.update(alt=merk(DAT["alt"][1]),neu=merk(DAT["neu"][1]),wurf=merk(zufall(DAT["alt"][1])))
    with mp.get_context("fork").Pool(4) as p: R=p.map(lauf,[(q,j,c) for q,c in(("alt",1.),("neu",2.),("wurf",0.)) for j in range(len(J))],chunksize=1)
    E={"alt":{},"neu":{},"wurf":{}}
    for q,o in R: E[q].update(o)
    pickle.dump((J,E),open("suche.pkl","wb")); K=[k for k in E["alt"] if E["alt"][k][1]>=150]; X=np.array([E["alt"][k][0] for k in K]); Y=np.array([E["neu"][k][0] for k in K]); tw=lambda x:x.mean(1)/np.maximum(x.std(1,ddof=1),1e-9)*x.shape[1]**.5
    r=np.random.default_rng(1); Z=X-X.mean(1,keepdims=True); mx=[]
    for _ in range(500): mx.append(tw(Z[:,r.integers(0,X.shape[1],X.shape[1])]).max())
    h=np.quantile(mx,.95); a,b=tw(X),tw(Y); wu=np.array([E["wurf"][k][0].sum()/max(1,E["wurf"][k][1]) for k in K]); print("Ideen",len(J),"Varianten",len(E["alt"]),"mit genug Trades",len(K),"Hürde t",round(h,2),"| Zufallskurse R je Trade im Schnitt",round(wu.mean(),4),"bester t",round(tw(np.array([E["wurf"][k][0] for k in K])).max(),2),"| Zusammenhang alt/neu",round(np.corrcoef(a,b)[0,1],2))
    f=pd.DataFrame([(J[k[0]][0],str(J[k[0]][2]),*k[1:],E["alt"][k][1],a[i],X[i].sum()/E["alt"][k][1],E["neu"][k][1],b[i],Y[i].sum()/max(1,E["neu"][k][1])) for i,k in enumerate(K)],columns="Idee Werte Stop Ausstieg Filter n_alt t_alt R_alt n_neu t_neu R_neu".split())
    pd.set_option("display.width",220); print(f.sort_values("t_alt",ascending=False).head(25).round(3).to_string(index=False)); print(f.groupby("Idee")[["t_alt","t_neu","R_alt","R_neu"]].mean().round(3).assign(best=f.groupby("Idee").t_alt.max().round(2)).to_string()); f.to_pickle("tab.pkl")
if __name__=="__main__": main()
