# Geschont: 3 Anfragen zugleich, je Tag eine Datei, abbrechbar und fortsetzbar. Neueste Tage zuerst.
import requests, time, pathlib, csv, lzma, struct
from datetime import date, datetime, timedelta
from concurrent.futures import ThreadPoolExecutor
S=requests.Session(); C=pathlib.Path("duka"); C.mkdir(exist_ok=True)
def url(d): return f"https://datafeed.dukascopy.com/datafeed/USATECHIDXUSD/{d.year}/{d.month-1:02d}/{d.day:02d}/BID_candles_min_1.bi5"
def one(d):
    f=C/f"{d}.bi5"
    if f.exists(): return True
    for k in range(4):
        try:
            r=S.get(url(d),timeout=40)
            if r.status_code in (200,404):
                f.write_bytes(r.content if r.status_code==200 else b""); time.sleep(0.5); return True
        except requests.RequestException: pass
        time.sleep(10*(k+1))
    return False
days=[]; d=date(2023,12,29)
while d>=date(2017,1,1):
    if d.weekday()<5: days.append(d)
    d-=timedelta(1)
t=time.time()
for durchgang in range(3):
    todo=[d for d in days if not (C/f"{d}.bi5").exists()]
    if not todo: break
    with ThreadPoolExecutor(3) as ex:
        for i,ok in enumerate(ex.map(one,todo)):
            if time.time()-t>6000: break
            if i%100==99: print(durchgang,i+1,len(todo),round(time.time()-t),flush=True)
    if time.time()-t>6000: break
    time.sleep(60)
rows=[]
for d in sorted(days):
    f=C/f"{d}.bi5"
    if not f.exists() or not f.stat().st_size: continue
    try: raw=lzma.decompress(f.read_bytes())
    except lzma.LZMAError: f.unlink(); continue
    t0=datetime(d.year,d.month,d.day)
    rows+=[(t0+timedelta(seconds=s),o/1000,h/1000,l/1000,c/1000,v) for s,o,c,l,h,v in struct.iter_unpack(">5if",raw) if v>0]
with open("m1.csv","w") as f:
    w=csv.writer(f); w.writerow("t o h l c v".split()); w.writerows(rows)
print("fertig: Tage da",sum((C/f"{d}.bi5").exists() for d in days),"von",len(days),"Kerzen",len(rows))
