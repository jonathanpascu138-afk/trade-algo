import sys,os; H=os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0,H+"/be")
import numpy as np,pandas as pd,ctypes,itertools,multiprocessing as mp,pickle,wege as w
RISK=(100,150,200,250,300,350,400,450,500,600,700,800,900,1000,1150,1300,1500,1750,2000,2500); w.RISK=RISK
l=ctypes.CDLL(H+"/opt/libo.so"); D=ctypes.POINTER(ctypes.c_double); I=ctypes.POINTER(ctypes.c_int); f=lambda a:a.ctypes.data_as(D); fi=lambda a:a.ctypes.data_as(I); RK=np.array(RISK,float)
def lade():
    p=H+"/opt/wege.pkl"
    if not os.path.exists(p):
        w.daten()
        with mp.get_context("fork").Pool(3) as q: R={x[0][0]+str(int(x[0][3])):x[1:] for x in q.map(w.rechne,[("alt",4.,1.,1.,1.5,390),("neu",4.,1.,2.,1.5,390),("neu",4.,1.,4.,1.5,390)])}
        pickle.dump(R,open(p,"wb"))
    R=pickle.load(open(p,"rb")); O={}
    for n,k in (("alt","alt1"),("neu","neu2"),("teuer","neu4")):
        T,E,W,L=R[k]; O[n]=(T,E,W,np.isin(T,[x[0] for x in L]).astype(np.int32))
    T,E,W,N=O["neu"]; m=np.asarray(T>=pd.Timestamp("2025-01-01")); O["ab25"]=(T[m],E[:,m],W[:,m],N[m])
    for n,x in (("halb",.5),("null",1.)): s=E.mean(1,keepdims=True)*x; O[n]=(T,E-s,np.minimum(W,E-s),N)
    return O
def konto(g,cm,cv,xm,xv,ab,weg): return ([3000,2000,1000,85,4000] if g==0 else [9000,4500,3000,199,10000])+[ab,weg,cm,cv,xm,xv]
def sim(o,k50,k150,idx,modus):
    T,E,W,N=o; E=np.ascontiguousarray(E);W=np.ascontiguousarray(W);N=np.ascontiguousarray(N);p=np.array([k50,k150],float);idx=np.ascontiguousarray(idx,dtype=np.int32);r=np.zeros((len(idx),11))
    l.viele(f(E),f(W),fi(N),f(RK),len(RK),E.shape[1],fi(idx),len(idx),idx.shape[1],f(p),modus,f(r)); return r
O=lade(); BASIS=konto(0,0,500,0,250,3000,0); B150=konto(1,0,1500,0,1000,6750,0)
IX={n:w.ziehen(len(O[n][0]),2000,252) for n in O}
def eins(a):
    g,c=a; k=konto(g,*c); o=[]
    for n in ("alt","neu","ab25"): r=sim(O[n],k,k,IX[n],0); o+=[r[:,2].mean(),r[:,4].mean(),(r[:,4]>0).mean(),np.median(r[:,2])]
    return (*c,*o)
if __name__=="__main__":
    for n in ("alt","neu"): r=sim(O[n],BASIS,B150,w.ziehen(len(O[n][0]),6000,252),0); print("Abgleich",n,round(r[:,2].mean()),"soll",{"alt":7116,"neu":4292}[n])
    for g in (0,1):
        s=1 if g==0 else 2.25
        C=[(0,v) for v in ((250,300,400,500,600,700,800,1000) if g==0 else (500,700,900,1150,1300,1500,1750,2000,2500))]+[(1,v) for v in (.1,.15,.2,.25,.3,.4,.5)]
        X=[(0,v) for v in ((150,200,250,300,350,400,500,600,800) if g==0 else (300,450,600,800,1000,1300,1500,2000))]+[(1,v) for v in (.05,.08,.1,.12,.15,.2,.25,.3,.4)]
        J=[(g,(*c,*x,round(ab*s),weg)) for c in C for x in X for ab in (250,500,1000,1500,2000,3000,4000,5000) for weg in (0,1)]
        with mp.get_context("fork").Pool() as p: R=p.map(eins,J,chunksize=20)
        t=pd.DataFrame(R,columns=["cm","cv","xm","xv","ab","weg"]+[a+"_"+b for a in ("alt","neu","ab25") for b in ("netto","zahl","chance","mitte")]); t.to_pickle(H+f"/opt/raster{g}.pkl"); pd.set_option("display.width",250)
        print("\n### ","50K" if g==0 else "150K",len(t),"Einstellungen | Zusammenhang alt/neu netto",round(t.alt_netto.corr(t.neu_netto),2),"Zahl",round(t.alt_zahl.corr(t.neu_zahl),2))
        for z in ("alt_netto","alt_zahl","neu_netto"): print("beste nach",z); print(t.sort_values(z,ascending=False).head(6).round(2).to_string(index=False))
        b=t[(t.cm==0)&(t.cv==(500 if g==0 else 1500))&(t.xm==0)&(t.xv==(250 if g==0 else 1000))&(t.ab==round(3000*s))&(t.weg==0)]; print("jetziger Plan"); print(b.round(2).to_string(index=False,header=False))
