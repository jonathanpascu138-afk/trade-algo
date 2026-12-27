import json,pandas as pd,alt
d=json.load(open("../live/data.json")); a=pd.read_csv("c1.csv",parse_dates=["t"]); b=pd.read_csv("nqdez.csv",parse_dates=["t"]); T,A=alt.tage(pd.concat([a[a.t>="2026-09-01"],b]).drop_duplicates("t"),570,390,330)
for t in d["teams"]:
    m={(x[0].strftime("%Y-%m-%d"),x[2]):[] for x in []}; mein=[(x[0].strftime("%Y-%m-%d"),f"{(570+x[1])//60:02d}:{(570+x[1])%60:02d}",x[2],round(x[3],2),round(x[4],1),x[5]) for x in alt.ALT[t["strat"]](T,A,2.0) if "2026-12-01"<=str(x[0])[:10]<="2026-12-24"]
    print("##",t["strat"],"alt",len(t["seit"]["liste"]),"Summe",t["seit"]["sum"],"| Nachbau",len(mein),"Summe",round(sum(x[3] for x in mein),2))
    al={(x[0],x[1]):x for x in t["seit"]["liste"]}; me={(x[0],x[1]):x for x in mein}
    for k in sorted(set(al)|set(me)): print("  ",k,al.get(k,["-"]*6)[2:],me.get(k,["-"]*6)[2:])
