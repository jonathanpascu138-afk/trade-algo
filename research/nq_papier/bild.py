# Macht aus Trades Daten für die Chart-Ansicht: 5-Minuten-Kerzen, Rauschzone, VWAP, Einstieg, Stop, Ziel, Ausstieg.
import numpy as np,pandas as pd,altr
def bilder(T,A,Z,kosten,ab=0):
    """Z: (Tag-Index, Strategie, Einstieg-Minute, Ausstieg-Minute, Richtung, R, Stop in Punkten, Grund, ...)"""
    pc,ps,_,_=altr.grund(A); O0=A[:,0,0]; C=A[:,3]; sig=pd.DataFrame(np.abs(C/O0[:,None]-1)).rolling(14).mean().shift(1).to_numpy(); ma=pd.Series(C[:,-1]).rolling(20).mean().shift(1).to_numpy(); out={}
    for i in sorted({z[0] for z in Z if z[0]>=ab}):
        a=A[i]; p=O0[i]; v=np.maximum(a[4],1e-9); vw=np.cumsum(a[1:4].mean(0)*v)/np.cumsum(v); hi=max(p,pc[i])*(1+sig[i]); lo=min(p,pc[i])*(1-sig[i]); K=[]
        for k in range(0,390,5): e=k+4; K.append([int(round(float(x)-p)) for x in (a[0,k],a[1,k:k+5].max(),a[2,k:k+5].min(),a[3,e],hi[e],lo[e],vw[e])])
        up,dn=p+.5*ps[i],p-.5*ps[i]; L=[]
        for z in sorted((z for z in Z if z[0]==i),key=lambda z:z[2]):
            _,s,m,e,d,r,st,gr=z[:8]; px=a[0,m] if s=="Rauschzone" else max(up,a[0,m]) if d>0 else min(dn,a[0,m]); m1=m+(s!="Rauschzone")
            g=(a[1,m1:e+1]-px) if d>0 else (px-a[2,m1:e+1]); b=np.flatnonzero(g>=altr.BE*st); be=int(m1+b[0]) if len(b) and m1+b[0]<e else None
            L.append(dict(s=s,a=int(m),e=int(e),d=int(d),ein=round(float(px),1),st=round(float(st),1),aus=round(float(px+d*(r*st+kosten)),1),be=be,g=gr,r=round(float(r),2),f=bool(s!="Rauschzone" or d*(p-ma[i])>0)))
        out[str(T[i].date())]=dict(p=round(float(p),1),u=int(round(up-p)),n=int(round(dn-p)),ma=round(float(ma[i]),1),k=K,t=L)
    return out
