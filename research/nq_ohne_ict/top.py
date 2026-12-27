import json, pandas as pd
r=pd.DataFrame(json.load(open("ergebnis.json")))
pd.set_option("display.width",250)
for s,g in r.groupby("set"):
    print("=====",s,"| Varianten",len(g),"| alt>0:",(g.t_alt>0).sum(),"| Hürde",round(g.huerde.iloc[0],2))
    b=g.sort_values("t_alt",ascending=False).groupby("fam").head(1)
    print(b[["fam","name","t_alt","t_neu","R_alt","R_neu","n"]].round(2).to_string(index=False))
# was in beiden Zeiträumen gut war
print("===== beide Zeiträume t>1.5")
print(r[(r.t_alt>1.5)&(r.t_neu>1.0)].sort_values("t_alt",ascending=False)[["set","fam","name","t_alt","t_neu","R_alt","R_neu","n"]].round(2).head(30).to_string(index=False))
