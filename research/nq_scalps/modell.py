# Quant-Büro, Teil 2: lernendes Modell. Jedes Jahr wird nur mit älteren Jahren trainiert.
import numpy as np, pandas as pd, pickle, warnings, scalp
from sklearn.ensemble import HistGradientBoostingRegressor
from sklearn.linear_model import Ridge
warnings.filterwarnings("ignore")
def merkmale(M):
    c,h,l,o,a=M.c,M.h,M.l,M.o,M.atr[:,None]; D,K=c.shape
    zur=lambda k: np.concatenate([np.repeat(o[:,:1],k,1),c[:,:-k]],1)
    X=[(c-zur(k))/a/np.sqrt(k) for k in (1,2,3,6,12,24)]
    X+=[(c-M.vwap)/a,(c-o[:,:1])/a,(c-M.pc[:,None])/a,(c-M.ph[:,None])/a,(c-M.pl[:,None])/a,(c-M.NH[:,None])/a,(c-M.NL[:,None])/a]
    hh=np.maximum.accumulate(h,1); ll=np.minimum.accumulate(l,1)
    X+=[(c-ll)/(hh-ll+1e-9),(hh-ll)/a,(h-l)/a,(c-l)/(h-l+1e-9),np.log(M.rv+.05),np.tile(np.arange(K)/K,(D,1)),np.tile(M.days.dayofweek.to_numpy()[:,None],(1,K)).astype(float),np.repeat(a/c[:,:1],K,1)]
    return np.stack(X,2)
def laufe(M):
    X=merkmale(M); jahr=M.days.year.to_numpy(); aus={}
    for dauer in (30,60):
        s=dauer//5; ein=np.concatenate([M.o[:,1:],np.full((len(M.o),1),np.nan)],1); ende=np.concatenate([M.c[:,s:],np.full((len(M.o),s),np.nan)],1)
        Y=(ende-ein)/M.atr[:,None]; ok=np.isfinite(Y)&np.isfinite(X).all(2)
        for art in ("linear","Bäume"):
            P=np.full(Y.shape,np.nan); G={q:np.full(len(M.days),np.inf) for q in (.9,.97)}
            for j in range(jahr.min()+2,jahr.max()+1):
                tr=(jahr<j)[:,None]&ok; te=(jahr==j)[:,None]&np.isfinite(X).all(2)
                x=X[tr]; y=np.clip(Y[tr],-8,8); mu,sd=x.mean(0),x.std(0)+1e-9; f=lambda z:np.clip((z-mu)/sd,-5,5)
                m=(Ridge(1000) if art=="linear" else HistGradientBoostingRegressor(max_iter=80,max_depth=4,learning_rate=.03,min_samples_leaf=800,l2_regularization=50,random_state=0)).fit(f(x),y)
                P[te]=m.predict(f(X[te])); v=np.abs(m.predict(f(x)))
                for q in G: G[q][jahr==j]=np.quantile(v,q)
            for q,g in G.items():
                r=np.zeros(len(M.days))
                for i in np.flatnonzero(np.isfinite(M.atr)&np.isfinite(g)):
                    k=0;n=0
                    while k<77-s and n<3:      # höchstens drei Scalps am Tag, nie zwei zugleich
                        if abs(P[i,k])>g[i]: r[i]+=scalp.handel(M,i,(k+1)*5,int(np.sign(P[i,k])),2.5,None,dauer,scalp.KOSTEN); n+=1; k+=s+1
                        else: k+=1
                aus[(art,dauer,q)]=r
    return aus
if __name__=="__main__":
    M=scalp.Markt(); A=laufe(M); d=M.days
    for n,r in A.items():
        z=[(d>=a)&(d<b)&(d.year>=d.year.min()+2) for a,b in ((pd.Timestamp("2000"),scalp.SUCHE_BIS),(scalp.SUCHE_BIS,scalp.PRUEF_BIS),(scalp.PRUEF_BIS,pd.Timestamp("2100")))]
        print(n,"| Tage mit Trades",int((r!=0).sum()),"|",*[f"R {r[x].sum():.1f} t {float(scalp.t(r[x])):.2f} |" for x in z])
    pickle.dump((A,d),open("modell.pkl","wb"))
