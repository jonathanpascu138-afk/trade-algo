import json, pickle, numpy as np, pandas as pd
import lab
res=pd.DataFrame(json.load(open("ergebnis.json"))); keep,(M,A,idx,bench)=pickle.load(open("reihen.pkl","rb"))
def day_series(label, fam, name):
    r=res[(res.set==label)&(res.fam==fam)&(res.name==name)].iloc[0]; X,d=keep[label]; return pd.Series(X[r.i],index=d)
three={"Rauschzone":day_series("Stunden","Rauschzone (im Einsatz)","1.0, mit das Signal, Stop 0.5 ATR"),
       "Ausbruch":day_series("Stunden","Eröffnungsspanne","60 Min, mit das Signal, Stop 0.5 ATR"),
       "Volatilität":day_series("Stunden","Volatilitätsausbruch","0.6 ATR, mit das Signal, Stop 0.5 ATR")}
td=res[res.set.str.startswith("Tageskerzen")]
for fam,name in (("Rücksetzer RSI","5/20 kaufen, ohne Filter"),("Schluss nahe Tief (IBS)","<0.2 kaufen, ohne Filter"),("Bollinger Tage","20/2.0 Rücklauf, nur über 200-Tage-Linie")):
    r=td[(td.fam==fam)&(td.name==name)].iloc[0]
    s=pd.Series(M[r.i],index=idx).shift(1)   # Ergebnis dem Tag zuordnen, an dem es entsteht
    print(fam,name,"| Korrelation:",{k:round(float(pd.concat([s,v],axis=1,join="inner").dropna().corr().iloc[0,1]),2) for k,v in three.items()})
    cum=s.fillna(0).cumsum(); print("   größter Rückgang in ATR:",round(float((cum.cummax()-cum).max()),1),"Gewinn:",round(float(cum.iloc[-1]),1),"Tage im Markt:",round(float(r.expo)*100),"%")
    y=pd.Series(M[r.i],index=idx).groupby(idx.year).sum().round(1); print("   je Jahr:",dict(y))
