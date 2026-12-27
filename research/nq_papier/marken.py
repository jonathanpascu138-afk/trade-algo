# Marken für den nächsten Handelstag, nur aus abgeschlossenen vollen Tagen. Eröffnung kommt erst am Tag selbst dazu.
import numpy as np
def marken(T,A,kosten=2.):
    H=A[:,1].max(1); L=A[:,2].min(1); C=A[:,3,-1]; pc=np.r_[np.nan,C[:-1]]; sp=H-L; tr=np.fmax(H,pc)-np.fmin(L,pc); sig=np.abs(A[-14:,3]/A[-14:,0,0][:,None]-1).mean(0)
    return dict(nach=str(T[-1].date()),schluss=round(float(C[-1]),1),ma=round(float(C[-20:].mean()),1),spanne=round(float(sp[-1]),1),schnitt=round(float(sp[-14:].mean()),1),ruhig=bool(sp[-1]<=sp[-14:].mean()),stopR=round(float(.2*tr[-14:].mean()),1),stopV=round(float(.15*sp[-14:].mean()),1),halb=round(float(sp[-1]/2),1),zone=[[m,round(float(sig[m-1]),6)] for m in range(30,361,30)])
if __name__=="__main__":   # Probe: aus den Marken des Vortags müssen genau die Einstiege des Tests entstehen. Aufruf: python3 marken.py tage.pkl
    import sys,pickle,papier as p
    T,A=pickle.load(open(sys.argv[1],"rb"))["neu"]; Z=[z for z in p.rechne(T,A)[0] if z[0]>=25]; n=f=0; R={}
    for z in Z: R.setdefault(z[0],[]).append(z)
    for i in range(25,len(T)):
        k=marken(T[:i],A[:i]); o=A[i,0,0]; d=1 if o>k["ma"] else -1; V=[z for z in R.get(i,[]) if z[1]=="Volatilität"]; tp=A[i,1:4].mean(0); v=np.maximum(A[i,4],1e-9); vw=np.cumsum(tp*v)/np.cumsum(v)
        for z in R.get(i,[]):
            n+=1; m=z[2]
            if z[1]=="Rauschzone":
                s=dict(k["zone"])[m]; c=A[i,3,m-1]; f+=not(z[4]==d and abs(z[6]-k["stopR"])<.06 and (c>max(o,k["schluss"])*(1+s)-.2 and c>vw[m-1] if d>0 else c<min(o,k["schluss"])*(1-s)+.2 and c<vw[m-1]))
            else: f+=not(k["ruhig"] and abs(z[6]-k["stopV"])<.06 and (A[i,1,m]>=o+k["halb"]-.1 if z[4]>0 else A[i,2,m]<=o-k["halb"]+.1))
        n+=1; hit=k["ruhig"] and ((A[i,1,:150]>=o+k["halb"]+.1).any() or (A[i,2,:150]<=o-k["halb"]-.1).any()); f+=bool(hit)!=bool(V) and bool(hit)
    print("Prüfungen",n,"Fehler",f)
