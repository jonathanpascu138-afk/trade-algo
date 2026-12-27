# Minutenkurse 2024 bis Nov 2026 aus dem Demo-Konto, nur Lesen, nur 9:30-16:00 New York.
import os, requests, time, csv, pandas as pd
from concurrent.futures import ThreadPoolExecutor
B="https://demo-api-capital.backend-capital.com/api/v1"; s=requests.Session()
def login():
    r=s.post(B+"/session",json={"identifier":os.environ["CAPITAL_EMAIL"].strip(),"password":os.environ["CAPITAL_PASSWORT"].strip(),"encryptedPassword":False},timeout=30)
    r.raise_for_status(); s.headers.update({"CST":r.headers["CST"],"X-SECURITY-TOKEN":r.headers["X-SECURITY-TOKEN"]})
def one(d):
    a=(d+pd.Timedelta(minutes=570)).tz_localize("America/New_York").tz_convert("UTC").tz_localize(None); b=a+pd.Timedelta(minutes=390)
    for k in range(5):
        try: r=s.get(B+"/prices/US100",params={"resolution":"MINUTE","from":a.isoformat(),"to":b.isoformat(),"max":1000},timeout=30)
        except requests.RequestException: time.sleep(2**k); continue
        if r.status_code==200:
            m=lambda x,f:(x[f]["bid"]+x[f]["ask"])/2
            return [(x["snapshotTimeUTC"].replace("T"," "),m(x,"openPrice"),m(x,"highPrice"),m(x,"lowPrice"),m(x,"closePrice"),x.get("lastTradedVolume",0)) for x in r.json()["prices"]]
        if r.status_code==404: return []
        time.sleep(2**k)
    return None
login(); s.get(B+"/time"); days=list(pd.bdate_range("2024-01-01","2026-11-30")); t=time.time(); rows=[]; bad=0; leer=0
with ThreadPoolExecutor(4) as ex:
    for i,r in enumerate(ex.map(one,days)):
        if r is None: bad+=1
        elif not r: leer+=1
        else: rows+=r
        if i%120==0:
            s.get(B+"/ping",timeout=30)
with open("c1.csv","w") as f: w=csv.writer(f); w.writerow("t o h l c v".split()); w.writerows(rows)
print("Tage",len(days),"Kerzen",len(rows),"leer",leer,"Fehler",bad,round(time.time()-t),"s")
