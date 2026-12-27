import numpy as np,pandas as pd,itertools,pickle,sys,multiprocessing as mp,topstep as ts
# Regeln: Ziel 3000, Verlustgrenze 2000 (Tagesende nachziehend bis 0, Verstoß sofort), Tageslimit 1000, bester Tag <= 55 % (Combine).
# Express: Weg "5 Tage" (5 Tage ab 150 $) oder "40 %" (3 Tage, bester Tag <= 40 %); bis 50 % vom Guthaben, Obergrenze, Anteil 90 %.
def tag(e,w): return -1000. if w<=-1000 else e      # Tageslimit: Rest des Tages Schluss
def jahr(C,X,idx,weg,ab,cap,gebuehr=85,n=252):
    """Ein Konto, nach Platzen sofort neu. Rückgabe: Gebühren, Auszahlungen, Zahl, Tag erster Payout, Combines, bestanden, Express geplatzt"""
    geb=pay=0.;zahl=0;erst=0;nc=1;best=xb=0;ph=0;k=hoch=top=0.;abo=0;fest=False;T5=0;nt=0;gz=0.;pays=[]
    geb+=gebuehr
    for t in range(n):
        i=idx[t]
        if ph==0:
            if abo==21: geb+=gebuehr; abo=0
            abo+=1; e,w=C[0][i],C[1][i]; fl=min(hoch-2000,0); d=tag(e,w)
            if k+max(w,-1000)<=fl or k+d<=fl: k=hoch=top=0.; geb+=gebuehr; nc+=1; abo=0; continue
            k+=d; hoch=max(hoch,k); top=max(top,d)
            if k>=3000 and top<=.55*k: best+=1; ph=1; k=hoch=top=0.; fest=False; T5=nt=0; gz=0.
        else:
            e,w=X[0][i],X[1][i]; fl=0. if fest else min(hoch-2000,0); d=tag(e,w)
            if k+max(w,-1000)<=fl or k+d<=fl: xb+=1; ph=0; k=hoch=top=0.; abo=0; geb+=gebuehr; nc+=1; continue
            k+=d; hoch=max(hoch,k); gz+=d; nt+=X[2][i]; T5+=d>=150; top=max(top,d)
            ok=(T5>=5 and gz>0) if weg=="5 Tage" else (nt>=3 and gz>0 and top<=.4*gz)
            if ok and k>=ab:
                p=min(.5*k,cap)
                if p>=125: pay+=.9*p; pays.append(.9*p); zahl+=1; erst=erst or t+1; k-=p; fest=True; T5=nt=0; gz=top=0.
    return geb,pay,zahl,erst,nc,best,xb,ph
def einmal(C,X,rng,B,weg,ab,cap,n):
    """Ein einzelner Combine-Kauf, bis er platzt oder den ersten Payout bringt (höchstens 252 Tage)"""
    b=p=0
    for _ in range(n):
        r=jahr_einmal(C,X,ziehen(rng,len(C[0]),252),weg,ab); b+=r[0]; p+=r[1]
    return b/n,p/n
def jahr_einmal(C,X,idx,weg,ab):
    g=jahr1(C,X,idx,weg,ab); return g
def jahr1(C,X,idx,weg,ab):
    ph=0;k=hoch=top=gz=0.;T5=nt=0
    for i in idx:
        e,w=(C if ph==0 else X)[0][i],(C if ph==0 else X)[1][i]; d=tag(e,w); fl=min(hoch-2000,0)
        if k+max(w,-1000)<=fl or k+d<=fl: return ph,0
        k+=d;hoch=max(hoch,k);top=max(top,d)
        if ph==0:
            if k>=3000 and top<=.55*k: ph=1;k=hoch=top=gz=0.
        else:
            gz+=d;nt+=X[2][i];T5+=d>=150
            if ((T5>=5) if weg=="5 Tage" else (nt>=3 and top<=.4*gz)) and k>=max(ab,250): return 1,1
    return ph,0
def ziehen(rng,L,n,b=5): return (rng.integers(0,L-b,n//b+1)[:,None]+np.arange(b)).ravel()[:n]
def lade():
    a,b=ts.daten(); O={}
    for r in (500,400,300,250,200,150):
        t1,e1,w1,l1=ts.tagwerte(a,1.,r); t2,e2,w2,l2=ts.tagwerte(b,2.,r); t3,e3,w3,_=ts.tagwerte(b,4.,r); f=lambda T,E,W,L:(E,W,np.isin(T,[x[0] for x in L]).astype(int),T,L)
        O[r]={"2018-23":f(t1,e1,w1,l1),"2024-26":f(t2,e2,w2,l2),"4 Punkte Kosten":f(t3,e3,w3,l2)}
    return O
def basis(O,z,r):
    if z=="seit 2025": E,W,N,T,L=O[r]["2024-26"]; m=T>="2025"; return E[m],W[m],N[m]
    if z in("halb","null"): E,W,N,*_=O[r]["2024-26"]; s=E.mean()*(1 if z=="null" else .5); return E-s,np.minimum(W,E-s),N
    if z=="alle Jahre": A,B=O[r]["2018-23"],O[r]["2024-26"]; return tuple(np.r_[A[i],B[i]] for i in range(3))
    return O[r][z][:3]
def job(a):
    z,rc,rx,weg,ab,cap,n=a; C,X=basis(O,z,rc),basis(O,z,rx); rng=np.random.default_rng(5); J=np.array([jahr(C,X,ziehen(rng,len(C[0]),252),weg,ab,cap) for _ in range(n)]); b,p=einmal(C,X,rng,None,weg,ab,cap,n)
    ne=J[:,1]-J[:,0]; return a,dict(payout=(J[:,2]>0).mean(),payouts=J[:,2].mean(),je=J[:,1].sum()/max(J[:,2].sum(),1),aus=J[:,1].mean(),geb=J[:,0].mean(),netto=ne.mean(),med=np.median(ne),p10=np.quantile(ne,.1),p90=np.quantile(ne,.9),plus=(ne>0).mean(),erst=np.median(J[J[:,2]>0,3]) if (J[:,2]>0).any() else 0,combines=J[:,4].mean(),bestanden=J[:,5].mean(),xplatz=J[:,6].mean(),einzel_best=b,einzel_pay=p)
O=None
def lauf(L):
    with mp.get_context("fork").Pool() as p: return p.map(job,L,chunksize=1)
if __name__=="__main__":
    O=lade(); pickle.dump(O,open("payout_daten.pkl","wb"))
    W=[("2018-23",500,250,w,ab,c,1500) for w,c in (("5 Tage",4000),("40 %",6000)) for ab in (0,1000,2000,3000,4000,6000)]
    R=lauf(W); print("Auszahlungsregel, gewählt auf 2018-23"); [print("  ",a[3],"ab",a[4],{k:round(float(v),2) for k,v in d.items() if k in("payout","payouts","netto","plus","je")}) for a,d in R]
    best=max(R,key=lambda x:x[1]["netto"])[0]; w,ab,c=best[3:6]; print("gewählt:",w,ab,c)
    L=[(z,500,250,w,ab,c,4000) for z in ("2018-23","2024-26","seit 2025","alle Jahre","4 Punkte Kosten","halb","null")]+[(z,500,250,w,ab,c//2,4000) for z in ("2024-26","seit 2025")]+[("2024-26",a,b,w,ab,c,4000) for a,b in ((400,250),(300,250),(250,250),(200,200),(150,150),(500,500))]+[("seit 2025",a,b,w,ab,c,4000) for a,b in ((300,250),(200,200))]
    R=lauf(L); pickle.dump(R,open("payout_erg.pkl","wb"))
    for a,d in R: print(a[:3],"Obergrenze",a[5],{k:round(float(v),2) for k,v in d.items()})
    print("Echte Reihenfolge, Start an jedem Handelstag, 252 Tage:")
    for y in range(2018,2026):
        E=[basis(O,"alle Jahre",r) for r in (500,250)]; T=O[500]["2018-23"][3].append(O[500]["2024-26"][3]); s=[i for i in np.flatnonzero(T.year==y) if i+252<=len(T)]
        J=np.array([jahr(E[0],E[1],np.arange(i,i+252),w,ab,c) for i in s]); ne=J[:,1]-J[:,0]; print("  Start",y,"n",len(s),"Payout",round((J[:,2]>0).mean(),2),"Zahl",round(J[:,2].mean(),1),"netto",round(ne.mean()),"plus",round((ne>0).mean(),2))
    for z in ("2018-23","2024-26"):
        _,_,_,T,L=O[500][z]; r=np.array([x[2] for x in L]); d=pd.Series(r,index=[x[0] for x in L]).groupby(level=0).sum().reindex(T,fill_value=0.); c=d.cumsum(); v=(r<0).astype(int); s=mx=0
        for x in v: s=s+1 if x else 0; mx=max(mx,s)
        mo=d.groupby([d.index.year,d.index.month]).sum(); print(z,"Trades",len(r),"je Woche",round(len(r)/len(T)*5,1),"Treffer",round((r>0).mean(),3),"R/Trade",round(r.mean(),3),"Gewinnfaktor",round(r[r>0].sum()/-r[r<0].sum(),2),"Summe",round(r.sum(),1),"Rückgang R",round((c.cummax()-c).max(),1),"Verluste in Folge",mx,"Monate plus",round((mo>0).mean(),2),"t",round(d.mean()/d.std()*len(d)**.5,2),"Ø Gewinn",round(r[r>0].mean(),2),"Ø Verlust",round(r[r<0].mean(),2),"Risiko $",round(np.mean([x[4] for x in L])))
