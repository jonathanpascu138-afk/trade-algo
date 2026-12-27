# Welche Umstände machen die zwei laufenden Strategien besser? Auswahl 2018-23, Prüfung 2024-26.
from suche import *
altr.RR=4.;altr.RRZ=True;altr.SF=1.;altr.BE=1.5
Z={}
for q,c in(("alt",1.),("neu",2.)):
    T,A=DAT[q];M=merk(A);ix={t:i for i,t in enumerate(T)};L=[]
    for s in("Rauschzone","Volatilität"):
        for x in altr.ALT[s](T,A,c):
            i=ix[x[0]]
            if i<20: continue
            d,m=x[2],x[1]; L.append((i,s,m,d,x[3],{"Long":d>0,"Short":d<0,"vormittags":m<=90,"ab 12 Uhr":m>=150,"ab 14 Uhr":m>=270,"mit 20-Tage-Trend":d*(M["O0"][i]-M["ma"][i])>0,"gegen 20-Tage-Trend":d*(M["O0"][i]-M["ma"][i])<0,"mit Lücke":d*M["gap"][i]>.1,"gegen Lücke":d*M["gap"][i]<-.1,"ruhiger Vortag":M["ps"][i]<=M["sp"][i],"wilder Vortag":M["ps"][i]>M["sp"][i],"außerhalb Vortag":(A[i,0,m]>M["ph"][i]) if d>0 else (A[i,0,m]<M["pl"][i]),"innerhalb Vortag":not((A[i,0,m]>M["ph"][i]) if d>0 else (A[i,0,m]<M["pl"][i])),**{"Tag "+n:T[i].dayofweek==w for w,n in enumerate(("Mo","Di","Mi","Do","Fr"))}}))
    Z[q]=(len(A)-20,L)
def st(q,s,u):
    n,L=Z[q];v=np.zeros(n+20);k=[x for x in L if x[1]==s and(u is None or x[5][u])]; 
    for x in k: v[x[0]]+=x[4]
    v=v[20:]; return len(k),sum(x[4] for x in k)/max(1,len(k)),v.mean()/v.std()*len(v)**.5
for s in("Rauschzone","Volatilität"):
    print(s)
    for u in [None]+list(Z["alt"][1][0][5]): a,b=st("alt",s,u),st("neu",s,u); print(f"  {u or 'alle':22} alt n{a[0]:5} R {a[1]:+.3f} t {a[2]:+.2f} | neu n{b[0]:5} R {b[1]:+.3f} t {b[2]:+.2f}")
