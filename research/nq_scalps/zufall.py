# Gegenprobe: Zufallskurse ohne jeden Vorteil. Erwartung: ohne Kosten 0 R, mit Kosten genau minus Kosten.
import numpy as np, pandas as pd, scalp
rng=np.random.default_rng(7); D=900; days=pd.bdate_range("2019-01-01",periods=D)
st=rng.normal(0,5,(D,390,6)); weg=15000+np.cumsum(st.reshape(-1)).reshape(D,390,6)
C=weg[:,:,-1]; O=np.r_[15000,C.reshape(-1)[:-1]].reshape(D,390); H=np.maximum(weg.max(2),O); L=np.minimum(weg.min(2),O); V=rng.gamma(2,50,(D,390))
scalp.laden=lambda:(days,O,H,L,C,V,H[:,0]+20,L[:,0]-20)
M=scalp.Markt(); E=scalp.ereignisse(M)
for k in (0.0,1.5):
    x=[];ts=[]
    for n,S in E.items():
        for a in scalp.AUSSTIEG:
            r=scalp.lauf(M,S,"ganzer Tag",1,a,k); z=r[r!=0]
            if len(z)>150: x.append(z.mean()); ts.append(float(scalp.t(r)))
    print("Kosten",k,"| Mittel je Trade",round(np.mean(x),4),"R | t: Mittel",round(np.mean(ts),2),"Streuung",round(np.std(ts),2),"max",round(max(ts),2),"| erwartete Kosten",round(np.mean([k/(a[0]*np.nanmean(M.atr)) for a in scalp.AUSSTIEG]),4),"| Varianten",len(x))
