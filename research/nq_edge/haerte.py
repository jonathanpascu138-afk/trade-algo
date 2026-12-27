# Härtetest: Rauschzone nur in Richtung des Trends (Eröffnung über/unter dem Durchschnitt der letzten n Schlusskurse)
import sys; from suche import *; import ctypes
sys.path.insert(0,H+"/opt"); import wege as w; from opt import RISK,konto,l as lo,f,fi,RK
altr.RR=4.;altr.RRZ=True;altr.SF=1.;altr.BE=1.5
def trades(q,c,n=20):
    T,A=DAT[q];pc=np.r_[np.nan,A[:-1,3,-1]];ma=pd.Series(A[:,3,-1]).rolling(n).mean().shift(1).to_numpy();x=np.sign(A[:,0,0]-ma);ix={t:i for i,t in enumerate(T)}
    return T,A,x,[(ix[a[0]],s,a) for s in("Rauschzone","Volatilität") for a in altr.ALT[s](T,A,c)]
def reihe(T,L): v=np.zeros(len(T)); [v.__setitem__(i,v[i]+a[3]) for i,s,a in L]; return v[20:]
tw=lambda v:v.mean()/v.std()*len(v)**.5
def dd(v): c=np.r_[0,np.cumsum(v)]; return (np.maximum.accumulate(c)-c).max()
D={(q,c):trades(q,c) for q,c in(("alt",1.),("neu",2.),("neu",4.))}
print("Länge des Durchschnitts, nur Rauschzone")
for n in(5,10,15,20,30,50,100):
    o=f"{n:4} Tage"
    for q,c in(("alt",1.),("neu",2.)):
        T,A,x,L=trades(q,c,n);K=[z for z in L if z[1]=="Rauschzone" and z[0]>=20 and z[2][2]==x[z[0]]];G=[z for z in L if z[1]=="Rauschzone" and z[0]>=20 and z[2][2]==-x[z[0]]]; o+=f" | {q} mit n{len(K)} R {np.mean([z[2][3] for z in K]):+.3f} t {tw(reihe(T,K)):.2f} gegen {np.mean([z[2][3] for z in G]):+.3f}"
    print(o)
rng=np.random.default_rng(1)
print("Würfeltest: gleich viele Tage zufällig behalten, wie oft ist Zufall so gut?")
for q,c in(("alt",1.),("neu",2.)):
    T,A,x,L=D[q,c];R=[z for z in L if z[1]=="Rauschzone" and z[0]>=20];e=np.mean([z[2][3] for z in R if z[2][2]==x[z[0]]]);r=np.array([z[2][3] for z in R]);dy=np.array([z[0] for z in R]);dr=np.array([z[2][2] for z in R]);b=[]
    for _ in range(5000): y=x[rng.permutation(len(x))]; b.append(r[dr==y[dy]].mean())
    print(q,"echt",round(e,3),"p",np.mean(np.array(b)>=e))
def plan(z,x,fil): return not fil or z[1]!="Rauschzone" or z[2][2]==x[z[0]]
for (q,c),(T,A,x,L) in D.items():
    for fil in(False,True):
        K=[z for z in L if z[0]>=20 and plan(z,x,fil)];v=reihe(T,K);r=np.array([z[2][3] for z in K]);y=pd.Series(v,index=T[20:]); print(q,c,"mit Filter " if fil else "ohne Filter",f"n {len(K)} Tref {(r>0).mean():.0%} R {r.mean():+.3f} Summe {r.sum():+.0f} t {tw(v):.2f} DD {dd(v):.0f} seit25 {y[y.index>='2025'].sum():+.0f}",y.groupby(y.index.year).sum().round(0).astype(int).to_dict())
# Kontorechnung: Tageswerte der Konten nur mit den behaltenen Trades
P={"Plan":((0,500,0,350,2000,0),(0,1300,0,800,4500,0))}; w.DAT.update(DAT); roh=altr.ALT["Rauschzone"]; ERG={}
for fil in(False,True):
    def rz(T,A,c):
        L=roh(T,A,c)
        if not fil: return L
        s=pd.Series(A[:,3,-1]).rolling(20).mean().shift(1).to_numpy();x=np.sign(A[:,0,0]-s);ix={t:i for i,t in enumerate(T)};return [a for a in L if a[2]==x[ix[a[0]]]]
    altr.ALT["Rauschzone"]=rz
    for q,c in(("alt",1.),("neu",2.),("neu",4.)): ERG[fil,q,c]=w.rechne((q,4.,1.,c,1.5,390))[1:]
altr.ALT["Rauschzone"]=roh
def sim(E,W,N,k,g,ix,mod): E,W,N,ix=[np.ascontiguousarray(z) for z in(E,W,N,ix.astype(np.int32))];p=np.array([k,g],float);r=np.zeros((len(ix),11)); lo.viele(f(E),f(W),fi(N),f(RK),len(RK),E.shape[1],fi(ix),len(ix),ix.shape[1],f(p),mod,f(r)); return r
k,g=konto(0,*P["Plan"][0]),konto(1,*P["Plan"][1])
def aus(n,E,W,N,ix,mod,J): r=sim(E,W,N,k,g,ix,mod); return f"netto {r[:,2].mean():+7.0f} Mitte {np.median(r[:,2]):+7.0f} plus {np.mean(r[:,2]>0):.0%} mind.1 {np.mean(r[:,4]>0):.0%} Zahl/J {r[:,4].mean()/J:.1f} Eigengeld {np.median(-r[:,3]):.0f}/{np.quantile(-r[:,3],.9):.0f}"
for J,mod in((1,0),(2,2)):
    print("Ein Konto, 1 Jahr" if mod==0 else "Leiter, 2 Jahre")
    for n,(q,c) in{"alt":("alt",1.),"neu":("neu",2.),"seit25":("neu",2.),"4 Punkte":("neu",4.),"halb":("neu",2.)}.items():
        for fil in(False,True):
            T,E,W,L=ERG[fil,q,c]; m=np.asarray(T>=pd.Timestamp("2025-01-01")) if n=="seit25" else np.ones(len(T),bool); E,W,T=E[:,m],W[:,m],T[m]; N=np.isin(T,[a[0] for a in L]).astype(np.int32)
            if n=="halb": s=E.mean(1,keepdims=True)/2;E=E-s;W=np.minimum(W,E)
            print(f"{n:9}{'mit ' if fil else 'ohne'}",aus(n,E,W,N,w.ziehen(len(T),6000,252*J),mod,J))
print("Echte Reihenfolge ab 2025, Leiter 1 Jahr")
for fil in(False,True):
    T,E,W,L=ERG[fil,"neu",2.];N=np.isin(T,[a[0] for a in L]).astype(np.int32);s=[i for i in range(len(T)-251) if T[i].year==2025]; print("mit " if fil else "ohne",aus("",E,W,N,np.array([np.arange(i,i+252) for i in s]),2,1))
