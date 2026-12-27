# Einmaliger Export aller Test-Trades eines Jahres für die Chart-Ansicht. Aufruf: python3 export.py tage.pkl AUSGABE.json 2026
import sys,json,pickle,numpy as np,papier as p,bild
T,A=pickle.load(open(sys.argv[1],"rb"))["neu"]; Z,_,_=p.rechne(T,A,False); ab=int((T<sys.argv[3]).sum()); B=bild.bilder(T,A,[z for z in Z if z[0]>=ab],p.KOSTEN)
# Probe: Einstieg und Ausstieg müssen in der Kerze ihrer Minute liegen, R muss zum Preis passen
ix={str(t.date()):i for i,t in enumerate(T)}; n=f=0
for tag,b in B.items():
    for t in b["t"]:
        n+=1; a=A[ix[tag]]; e=min(t["e"],389); f+=not(a[2,t["a"]]-.1<=t["ein"]<=a[1,t["a"]]+.1 and a[2,e]-.1<=t["aus"]<=a[1,e]+.1 and abs((t["d"]*(t["aus"]-t["ein"])-p.KOSTEN)/t["st"]-t["r"])<.02)
json.dump(B,open(sys.argv[2],"w"),ensure_ascii=False,separators=(",",":")); r=[t["r"] for b in B.values() for t in b["t"]]; g=[t["r"] for b in B.values() for t in b["t"] if t["f"]]; print("Tage",len(B),"Trades",n,"Fehler",f,"Summe",round(sum(r),1),"mit Trend-Filter",len(g),round(sum(g),1),[(k,t) for k,b in list(B.items())[:300] for t in b["t"] if t["r"]==max(r)])
