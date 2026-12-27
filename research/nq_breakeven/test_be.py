import numpy as np, altr
def t(p,ziel=4,be=1.5,ende=10):
    altr.BE=be; c=np.array(p,float); o=np.r_[100.,c[:-1]]; A=np.stack([o,np.maximum(o,c),np.minimum(o,c),c,c])[None]; return altr.raus(A,0,0,1,100.,10.,ziel*10. if ziel else None,ende,0.)
assert t([110,116,99,99])[:2]==(0.,"BE"); assert t([110,116,99,99],be=None,ende=4)[1]=="Zeit"
assert t([110,114,99,89])[:2]==(-1.,"Stop"); assert t([116,130,141])[:2]==(4.,"Ziel"); assert t([95,89])[:2]==(-1.,"Stop")
print("Break-even-Fälle stimmen")
