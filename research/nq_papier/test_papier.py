# Vergleicht die Kontoleiter hier mit leiter.c auf Zufallstagen. Aufruf: python3 test_papier.py PFAD/libl.so
import sys,ctypes,numpy as np,papier as p
l=ctypes.CDLL(sys.argv[1]); D=ctypes.POINTER(ctypes.c_double); I=ctypes.POINTER(ctypes.c_int); q=np.array([x[k] for x in p.KONTO for k in("ziel","mll","dll","geb","cap","ab")],float); rng=np.random.default_rng(1); ab=0;w150=0
for _ in range(300):
    n=600; E=rng.normal(60,450,(4,n))*np.array([[1],[.5],[3],[2]]); W=np.minimum(np.minimum(E,0)-rng.exponential(80,(4,n)),0); i=np.arange(n,dtype=np.int32)[None].copy(); o=np.zeros((1,14))
    l.viele(E.ctypes.data_as(D),W.ctypes.data_as(D),n,i.ctypes.data_as(I),1,n,q.ctypes.data_as(D),2,5,o.ctypes.data_as(D)); k,_,_=p.leiter(E,W); o=o[0]; w150+=k["groesse"]=="150K"
    ab+=not(abs(o[0]-k["gebuehren"])<1e-6 and abs(o[1]-k["payouts"])<1e-4 and o[4]==k["zahl"] and o[11]==k["kauf"] and o[12]==k["bestanden"])
print("Verläufe 300, davon mit 150K",w150,"Abweichungen",ab); assert ab==0
