# Nur Lesen. Gold: Tag, Stunde, Minute; dazu Nasdaq-Minuten Dezember 2026 zum Abgleich der alten Regeln.
import os, requests, time, csv, pandas as pd
from concurrent.futures import ThreadPoolExecutor
B="https://demo-api-capital.backend-capital.com/api/v1"; s=requests.Session()
r=s.post(B+"/session",json={"identifier":os.environ["CAPITAL_EMAIL"].strip(),"password":os.environ["CAPITAL_PASSWORT"].strip(),"encryptedPassword":False},timeout=30); r.raise_for_status()
s.headers.update({"CST":r.headers["CST"],"X-SECURITY-TOKEN":r.headers["X-SECURITY-TOKEN"]})
def hol(a):
    epic,res,x,y=a
    for k in range(5):
        try: r=s.get(B+"/prices/"+epic,params={"resolution":res,"from":x.isoformat(),"to":y.isoformat(),"max":1000},timeout=30)
        except requests.RequestException: time.sleep(2**k); continue
        if r.status_code==200:
            m=lambda q,f:(q[f]["bid"]+q[f].get("ask",q[f]["bid"]))/2
            return [(q["snapshotTimeUTC"].replace("T"," "),m(q,"openPrice"),m(q,"highPrice"),m(q,"lowPrice"),m(q,"closePrice"),q.get("lastTradedVolume",0),round(q["closePrice"].get("ask",q["closePrice"]["bid"])-q["closePrice"]["bid"],3)) for q in r.json()["prices"] if all("bid" in q[f] for f in ("openPrice","highPrice","lowPrice","closePrice"))]
        if r.status_code in (400,404): return []
        time.sleep(2**k)
    return None
def lade(name,epic,res,F):
    t=time.time(); R={}; bad=0
    with ThreadPoolExecutor(4) as ex:
        for z in ex.map(hol,[(epic,res,a,b) for a,b in F]):
            if z is None: bad+=1
            else: R.update({q[0]:q for q in z})
    with open(name,"w") as f: w=csv.writer(f); w.writerow("t o h l c v spread".split()); w.writerows(R[k] for k in sorted(R))
    print(name,len(R),min(R),max(R),"Fehler",bad,round(time.time()-t),"s",flush=True)
def fenster(a,e,d):
    x=pd.Timestamp(a); o=[]
    while x<pd.Timestamp(e): o.append((x,min(x+pd.Timedelta(d),pd.Timestamp(e)))); x+=pd.Timedelta(d)
    return o
def tage(a,e,von,dauer): return [((d+pd.Timedelta(minutes=von)).tz_localize("America/New_York").tz_convert("UTC").tz_localize(None),(d+pd.Timedelta(minutes=von+dauer)).tz_localize("America/New_York").tz_convert("UTC").tz_localize(None)) for d in pd.bdate_range(a,e)]
lade("gold/day.csv","GOLD","DAY",fenster("2010-01-01","2026-12-01","900D"))
lade("gold/hour.csv","GOLD","HOUR",fenster("2018-01-01","2026-12-01","41D"))
lade("nqdez.csv","US100","MINUTE",tage("2026-12-01","2026-12-24",570,390))
lade("gold/min.csv","GOLD","MINUTE",tage("2024-01-01","2026-11-30",500,460))
