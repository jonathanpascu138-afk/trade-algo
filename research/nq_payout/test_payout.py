import numpy as np, payout as p
def K(e,w=None): e=np.array(e,float); return e,(np.minimum(e,0) if w is None else np.array(w,float)),np.ones(len(e),int)
I=np.arange(252)
# +500 am Tag: Combine nach 6 Tagen, Express +250: ab 3000 also Tag 18 erster Payout 1500, 90 % = 1350
r=p.jahr(K([500]*252),K([250]*252),I,"5 Tage",3000,4000); assert r[3]==18 and r[4]==1 and r[5]==1 and r[0]==85,r
# -500 am Tag: platzt alle 4 Tage, 252/4=63 mal, je 85 $, dazu der erste Kauf
r=p.jahr(K([-500]*252),K([0]*252),I,"5 Tage",3000,4000); assert r[4]==64 and r[0]==64*85 and r[1]==0,r
# Tageslimit: Tag mit +2000, der zwischendurch bei -1200 lag, zählt als -1000
r=p.jahr(K([2000]*252,[-1200]*252),K([0]*252),I,"5 Tage",3000,4000); assert r[4]==127,r
# Bester Tag: 2000 + 1000 = 3000, bester Tag 67 % -> noch nicht bestanden, erst bei 3637 also mit weiteren 1000
assert p.jahr(K([2000,1000]+[0]*250),K([0]*252),I,"5 Tage",3000,4000)[5]==0
assert p.jahr(K([2000,1000,1000]+[0]*249),K([0]*252),I,"5 Tage",3000,4000)[5]==1
# Keine Bewegung: nur Monatsgebühr, 12 Monate
assert p.jahr(K([0]*252),K([0]*252),I,"5 Tage",3000,4000)[0]==12*85
print("alle Kontofälle stimmen")
