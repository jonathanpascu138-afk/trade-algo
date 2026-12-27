# Hedgefonds: Propfirm-Rechnung, 50K-Konto. Ziel 3.000 $, größter Verlust 2.000 $ (zieht am Tagesende nach, bis zum Startwert),
# bester Tag höchstens 1.500 $. Annahme: Trades werden nur am Tagesende geprüft.
import numpy as np
def combine(r, risiko, n=4000, tage=120, block=5, seed=1):
    """r: Tagesergebnisse in R (auch Null-Tage). Rückgabe: bestanden, geplatzt, mittlere Tage bis bestanden."""
    rng=np.random.default_rng(seed); T=len(r); best=platz=0; dauer=[]
    s=rng.integers(0,T-block,(n,tage//block+1)); idx=(s[:,:,None]+np.arange(block)).reshape(n,-1)[:,:tage]; W=r[idx]*risiko
    for w in W:
        k=0.;hoch=0.;top=0.
        for i,x in enumerate(w):
            k+=x; top=max(top,x)
            if k<=min(hoch-2000,0): platz+=1; break
            hoch=max(hoch,k)
            if k>=3000 and top<=.5*k: best+=1; dauer.append(i+1); break
    return best/n, platz/n, float(np.median(dauer)) if dauer else float("nan")
