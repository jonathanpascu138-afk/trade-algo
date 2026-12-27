import numpy as np, wege as w
L=800; I=np.arange(756)[None,:]; n=len(w.RISK); f=lambda a,b,c,d:(lambda E:(E,np.minimum(E,0)))(np.array([a,b,c,d]+[np.zeros(L)]*(n-4),float))
def s(E,W,modus,m=756):
    r=w.RISK; return w.sim(E,W,r[:4],I[:,:m],modus)[0]
k=lambda v:np.full(L,float(v))
# +500/+250: Combine 6 Tage, Payout an Tag 18 (3000 -> 1350 netto)
o=s(*f(k(500),k(250),k(0),k(0)),0,18); assert o[4]==1 and o[5]==18 and o[0]==85 and abs(o[1]-1350)<1e-6,o
# Leiter: Tag 18 Payout -> ab Tag 19 zwei weitere, Kosten 3 Käufe
o=s(*f(k(500),k(250),k(0),k(0)),1,19); assert o[11]==3 and o[0]==255,o
# Tag 24 zweiter Payout Konto 1 (5 Tage, 1500+1500=3000 erst nach 6 Tagen) -> 5 Konten ab Tag 25
o=s(*f(k(500),k(250),k(0),k(0)),1,25); assert o[4]==2 and o[11]==5 and o[6]==24,o
# Alle fünf haben ausgezahlt; dann Absturz -> kein Nachkauf, danach ein 150K-Konto für 199
a=k(500);b=k(250);a[60:]=-1100;b[60:]=-1100
o=s(*f(a,b,k(0),k(0)),2,70); assert o[7]>0 and o[7]<60 and o[8]>=61 and o[11]==6,o
geb50=o[0]-199; assert geb50%85==0,o
# ohne Wechsel wird weiter 50K gekauft
o1=s(*f(a,b,k(0),k(0)),1,70); assert o1[8]==0 and o1[11]>6,o1
print("Leiter-Fälle stimmen")
