# Papier-Handel nach festem Plan. Liest nur Kurse aus dem Capital.com-Demo-Konto, sendet keine Orders.
# Aufruf: python3 papier.py AUSGABE.json   Rechnet bei jedem Lauf alles seit START neu, darf also beliebig oft laufen.
import os,sys,json,time,datetime as dt
from concurrent.futures import ThreadPoolExecutor
import numpy as np,pandas as pd,requests
HIER=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,os.path.join(HIER,"..","nq_breakeven")); import altr,bild,marken,blind
START=os.environ.get("PAPIER_START","2026-12-28"); KOSTEN=2.; altr.BE=1.5; altr.RR=4.; altr.RRZ=True; altr.SF=1.
RISIKO=(500,350,1300,800)   # 50K Combine, 50K Express, 150K Combine, 150K Express
KONTO=(dict(ziel=3000,mll=2000,dll=1000,geb=85,cap=4000,ab=2000),dict(ziel=9000,mll=4500,dll=3000,geb=199,cap=10000,ab=4500))
B="https://demo-api-capital.backend-capital.com/api/v1"
def kurse(von,bis):
    s=requests.Session(); r=s.post(B+"/session",json={"identifier":os.environ["CAPITAL_EMAIL"].strip(),"password":os.environ["CAPITAL_PASSWORT"].strip(),"encryptedPassword":False},timeout=30); r.raise_for_status()
    s.headers.update({"CST":r.headers["CST"],"X-SECURITY-TOKEN":r.headers["X-SECURITY-TOKEN"]}); m=lambda x,f:(x[f]["bid"]+x[f].get("ask",x[f]["bid"]))/2
    def tag(d):
        a=(d+pd.Timedelta(minutes=570)).tz_localize("America/New_York").tz_convert("UTC").tz_localize(None)
        for k in range(5):
            try: r=s.get(B+"/prices/US100",params={"resolution":"MINUTE","from":a.isoformat(),"to":(a+pd.Timedelta(minutes=390)).isoformat(),"max":1000},timeout=30)
            except requests.RequestException: time.sleep(2**k); continue
            if r.status_code==200: return [(x["snapshotTimeUTC"].replace("T"," "),m(x,"openPrice"),m(x,"highPrice"),m(x,"lowPrice"),m(x,"closePrice"),x.get("lastTradedVolume",0)) for x in r.json()["prices"]]
            if r.status_code==404: return []
            time.sleep(2**k)
        raise SystemExit(f"Kurse für {d.date()} nicht lesbar, nichts geschrieben")
    with ThreadPoolExecutor(4) as ex: z=[q for t in ex.map(tag,pd.bdate_range(von,bis)) for q in t]
    d=pd.DataFrame(z,columns=list("tohlcv")); d["t"]=pd.to_datetime(d.t); return d.drop_duplicates("t")
_roh=altr.raus; _weg={}
def _raus(A,i,m,d,px,st,zi,e,k): r=_roh(A,i,m,d,px,st,zi,e,k); _weg[(i,m,d)]=(px,int(min(r[2],389))); return r
altr.raus=_raus
def trend(A):   # +1/-1: Eröffnung über/unter dem Durchschnitt der letzten 20 Schlusskurse
    return np.sign(A[:,0,0]-pd.Series(A[:,3,-1]).rolling(20).mean().shift(1).to_numpy())
def stueck(q,R,st): return min(max(1,int(R/(2*st)+.5) if q%2==0 else int(R//(2*st))),150)   # Combine: nächste ganze Zahl, Express: abrunden
def rechne_alt(T,A,filter_=True):   # bisherige Rechnung auf dem ganzen Tag, nur noch zum Vergleich in test_blind.py
    ix={t:i for i,t in enumerate(T)}; Z=[]; tr=trend(A)
    for s in ("Rauschzone","Volatilität"):
        _weg.clear()
        for x in altr.ALT[s](T,A,KOSTEN):
            i=ix[x[0]]
            if filter_ and s=="Rauschzone" and x[2]!=tr[i]: continue   # Rauschzone nur mit dem Trend
            px,e=_weg.get((i,x[1]+(s!="Rauschzone"),x[2]),(None,x[1])); r,st,a=x[3],x[4],x[1]; e=max(e,a)
            adv=np.clip(((A[i,2,a:e+1]-px) if x[2]>0 else (px-A[i,1,a:e+1]))/st-KOSTEN/st,min(r,-1-KOSTEN/st),0) if px is not None else np.array([r]); Z.append((i,s,a,e,x[2],float(r),float(st),x[5],adv))
    return Z
def rechne(T,A,filter_=True):   # Trades kommen vom blinden Händler (blind.py), der spätere Kurse nicht kennt
    Z=[]
    for i,s,a,e,d,r,st,gr,px in blind.handel(A,KOSTEN,filter_):
        adv=np.clip(((A[i,2,a:e+1]-px) if d>0 else (px-A[i,1,a:e+1]))/st-KOSTEN/st,min(r,-1-KOSTEN/st),0); Z.append((i,s,a,min(e,389),d,r,st,gr,adv))
    E=np.zeros((4,len(T)));W=E.copy()
    for q,R in enumerate(RISIKO):
        for i in range(len(T)):
            g=np.zeros(391);w=np.zeros(390)
            for _,s,a,e,d,r,st,gr,adv in (z for z in Z if z[0]==i): n=stueck(q,R,st)*2*st; g[e+1:]+=r*n; w[a:e+1]+=adv*n
            E[q,i]=g[-1]; W[q,i]=min(0,(g[:390]+w).min(),g.min())
    return Z,E,W
def leiter(E,W):
    neu=lambda paid=False:dict(da=True,ph=0,abo=0,t5=0,fest=False,paid=paid,k=0.,hoch=0.,top=0.,gz=0.)
    S=[dict(neu(),da=False) for _ in range(5)]; erl=1;g=0;aus=False;geb=pay=0.;zahl=kauf=best=platz=0;log=[]
    for t in range(E.shape[1]):
        p=KONTO[g]
        if not aus:
            for j in range(erl):
                if not S[j]["da"]: S[j]=neu(S[j]["paid"]); geb+=p["geb"]; kauf+=1; log.append((t,f"Konto {j+1}: {('50K','150K')[g]} Combine gekauft"))
        frisch=0
        for j,a in enumerate(S):
            if not a["da"]: continue
            c=2*g+a["ph"]; w=W[c,t]; d=-p["dll"] if w<=-p["dll"] else E[c,t]; fl=0 if a["fest"] else min(a["hoch"]-p["mll"],0)
            if not a["ph"]:
                if a["abo"]==21: geb+=p["geb"]; a["abo"]=0
                a["abo"]+=1
            if a["k"]+max(w,-p["dll"])<=fl or a["k"]+d<=fl: a["da"]=False; platz+=1; log.append((t,f"Konto {j+1}: {('Combine','Express')[a['ph']]} geplatzt")); continue
            a["k"]+=d; a["hoch"]=max(a["hoch"],a["k"]); a["top"]=max(a["top"],d)
            if not a["ph"]:
                if a["k"]>=p["ziel"] and a["top"]<=.55*a["k"]: best+=1; a.update(ph=1,k=0.,hoch=0.,top=0.,gz=0.,t5=0,fest=False); log.append((t,f"Konto {j+1}: Combine bestanden"))
            else:
                a["gz"]+=d; a["t5"]+=d>=150
                if a["t5"]>=5 and a["gz"]>0 and a["k"]>=p["ab"]:
                    q=min(.5*a["k"],p["cap"]); pay+=.9*q; zahl+=1; a["k"]-=q; a.update(fest=True,t5=0,gz=0.,top=0.,paid=True); frisch+=1; log.append((t,f"Konto {j+1}: Payout {.9*q:.0f} $"))
        if frisch and not aus: erl=min(5,erl+2*frisch)
        if g==0:
            if not aus and all(a["paid"] for a in S): aus=True
            if aus and not any(a["da"] for a in S): g=1;aus=False;erl=1;S=[dict(neu(),da=False) for _ in range(5)]; log.append((t,"Wechsel auf 150K"))
    return dict(gebuehren=geb,payouts=pay,zahl=zahl,kauf=kauf,bestanden=best,geplatzt=platz,groesse=("50K","150K")[g]),S,log
if __name__=="__main__":
    jetzt=pd.Timestamp.now(tz="America/New_York").tz_localize(None); heute=jetzt.normalize(); ende=heute if jetzt>=heute+pd.Timedelta(hours=16,minutes=5) else heute-pd.Timedelta(days=1)
    s0=pd.Timestamp(START); d=kurse(s0-pd.Timedelta(days=50),ende); T,A=altr.tage(d,570,390,330); n0=int((T<s0).sum())
    if n0<21: raise SystemExit("Zu wenig Vorlauf, nichts geschrieben")
    Z,E,W=rechne(T,A); L=[z for z in Z if z[0]>=n0]; k,S,log=leiter(E[:,n0:],W[:,n0:]); r=np.array([z[5] for z in L]); c=np.r_[0.,np.cumsum([sum(z[5] for z in L if z[0]==i) for i in range(n0,len(T))])]
    uhr=lambda m:f"{(570+m)//60:02d}:{(570+m)%60:02d}"; tg=lambda i:str(T[i].date())
    fehlt=[str(x.date()) for x in pd.bdate_range(s0,ende) if x not in T] if ende>=s0 else []
    o=dict(stand=dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),start=START,tage=len(T)-n0,letzter=tg(len(T)-1) if len(T)>n0 else None,fehlt=fehlt,
        summe=round(float(r.sum()),2),trades=len(L),treffer=round(float((r>0).mean()),3) if len(L) else None,je=round(float(r.mean()),3) if len(L) else None,test_je=.19,abstand=round(float((np.maximum.accumulate(c)-c)[-1]),2),
        kasse={a:(round(b,2) if isinstance(b,float) else b) for a,b in k.items()},netto=round(k["payouts"]-k["gebuehren"],2),
        konten=[dict(nr=j+1,art=k["groesse"]+(" Express" if a["ph"] else " Combine"),stand=round(a["k"]),grenze=0 if a["fest"] else round(min(a["hoch"]-KONTO[k["groesse"]=="150K"]["mll"],0))) for j,a in enumerate(S) if a["da"]],
        ereignisse=[[tg(n0+t),x] for t,x in log][-15:],liste=[[tg(z[0]),uhr(z[2]),z[1],z[4],round(z[5],2),z[7]] for z in sorted(L,key=lambda z:(z[0],z[2]))][-40:],verlauf=[round(float(x),2) for x in c[1:]])
    o["marken"]=marken.marken(T,A)
    o["bilder"]=bild.bilder(T,A,sorted(L,key=lambda z:z[0])[-90:],KOSTEN)
    if len(sys.argv)>1: json.dump(o,open(sys.argv[1],"w"),ensure_ascii=False)
    print({a:b for a,b in o.items() if a not in("liste","verlauf","bilder")}); [print(*x) for x in o["liste"][-6:]]
