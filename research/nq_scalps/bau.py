import lzma, struct, pathlib, numpy as np, pandas as pd
T=[]
for f in sorted(pathlib.Path("duka").glob("*.bi5")):
    b=f.read_bytes()
    if not b: continue
    try: raw=lzma.decompress(b)
    except lzma.LZMAError: print("kaputt",f); continue
    a=np.frombuffer(raw,dtype=[("s",">i4"),("o",">i4"),("c",">i4"),("l",">i4"),("h",">i4"),("v",">f4")])
    x=pd.DataFrame({k:a[k].astype(float) for k in "ohlcv"}); x[["o","h","l","c"]]/=1000; x.insert(0,"t",pd.Timestamp(f.stem)+pd.to_timedelta(a["s"].astype(int),unit="s")); T.append(x[x.v>0])
d=pd.concat(T); c=pd.read_csv("c1.csv",parse_dates=["t"]).drop_duplicates("t")
m=pd.read_csv("m5.csv",parse_dates=["t"]); ny=m.t.dt.tz_localize("UTC").dt.tz_convert("America/New_York"); m=m[(ny.dt.hour*60+ny.dt.minute)<570][["t","o","h","l","c","v"]]
z=pd.concat([d[d.t<"2024-01-01"],c,m]).sort_values("t"); z.to_csv("m1.csv",index=False)
print("Kerzen",len(z),z.t.min(),z.t.max()); print("Handelstage je Jahr",z.groupby(z.t.dt.year).t.apply(lambda x:x.dt.date.nunique()).to_dict())
# Abgleich beider Quellen am Übergang
print("letzter Kurs 2023",d.c.iloc[-1],"erster 2024",c.o.iloc[0]); print("Sprünge >3% je Minute:",int((z.c.pct_change().abs()>.03).sum()))
