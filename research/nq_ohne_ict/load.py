import os, requests, sys, time, csv
from datetime import datetime, timedelta
B="https://demo-api-capital.backend-capital.com/api/v1"
s=requests.Session()
def login():
    r=s.post(B+"/session",json={"identifier":os.environ["CAPITAL_EMAIL"].strip(),"password":os.environ["CAPITAL_PASSWORT"].strip(),"encryptedPassword":False},timeout=30)
    r.raise_for_status(); s.headers.update({"CST":r.headers["CST"],"X-SECURITY-TOKEN":r.headers["X-SECURITY-TOKEN"]})
def load(res, start, step, name, end=datetime(2026,12,1)):
    rows={}; a=start; t0=time.time()
    while a<end:
        b=min(a+step,end)
        for k in range(5):
            time.sleep(0.15)
            try: r=s.get(B+"/prices/US100",params={"resolution":res,"from":a.isoformat(),"to":b.isoformat(),"max":1000},timeout=30)
            except requests.RequestException: time.sleep(2**k); continue
            if r.status_code==401: login(); continue
            if r.status_code in (200,404,400): break
            time.sleep(2**k)
        if r.status_code==200:
            p=r.json()["prices"]
            for x in p:
                m=lambda f:(x[f]["bid"]+x[f]["ask"])/2
                rows[x["snapshotTimeUTC"]]=(m("openPrice"),m("highPrice"),m("lowPrice"),m("closePrice"),x.get("lastTradedVolume",0),x["closePrice"]["ask"]-x["closePrice"]["bid"])
        elif r.status_code not in (404,): print("status",r.status_code,a,r.text[:100])
        a=b
    with open(name,"w") as f:
        w=csv.writer(f); w.writerow("t o h l c v spread".split())
        for t in sorted(rows): w.writerow((t,*rows[t]))
    ks=sorted(rows); print(name,len(ks),ks[:1],ks[-1:],round(time.time()-t0),"s")
login()
load("DAY",datetime(2010,1,1),timedelta(days=900),"day.csv")
load("HOUR",datetime(2018,1,1),timedelta(hours=999),"hour.csv")
load("MINUTE_5",datetime(2020,1,1),timedelta(minutes=5*999),"m5.csv")
