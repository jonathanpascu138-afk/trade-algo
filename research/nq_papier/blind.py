# Blinder Händler: bekommt Kurse einzeln und der Reihe nach (Eröffnung, dann Hoch/Tief, dann Schluss jeder Minute).
# Er besitzt keine späteren Kurse. Bleibt in einer Minute offen, was zuerst kam, zählt der schlechtere Fall.
import numpy as np
BE=1.5; RR=4.
class Haendler:
    def __init__(s,kosten=2.,filter_=True): s.ko=kosten; s.fi=filter_; s.tage=[]; s.trades=[]
    def start(s):   # vor der Eröffnung, nur aus abgeschlossenen Tagen
        t=s.tage; s.P={}; s.pv=s.vv=0.; s.neu={}; s.m=-1; s.M=[]; s.bereit=len(t)>=(20 if s.fi else 15)
        s.c=[]; s.hi=-np.inf; s.lo=np.inf; s.frei=True; s.sperre=0
        if not s.bereit: return
        sp=np.array([x["h"]-x["l"] for x in t[-14:]]); s.pc=t[-1]["c"]; s.ps=sp[-1]; s.ruhig=sp[-1]<=sp.mean()+1e-9
        s.stR=.2*np.mean([x["tr"] for x in t[-14:]]); s.stV=.15*sp.mean(); s.sig=np.mean([x["ab"] for x in t[-14:]],0); s.ma=np.mean([x["c"] for x in t[-20:]])
    def _zu(s,w,punkte,g,m): p=s.P.pop(w); s.M.append((w,p["a"],m,p["d"],(punkte-s.ko)/p["st"],p["st"],g,p["px"]))
    def eroeffnung(s,o):
        s.m+=1; m=s.m
        if m==0: s.o0=o; s.ri=np.sign(o-s.ma) if s.bereit and s.fi else 0
        s.o=o
        if not s.bereit: return
        for w,p in list(s.P.items()):   # Ausstieg zum Marktpreis
            if (w=="Rauschzone" and s.neu.get("lage",p["d"])!=p["d"]) or (w=="Volatilität" and m==385): s._zu(w,p["d"]*(o-p["px"]),"Zone" if w=="Rauschzone" else "Zeit",m)
        if "lage" in s.neu and s.neu["lage"]!=s.sperre: s.sperre=0
        l=s.neu.pop("lage",0)
        if l and l!=s.sperre and "Rauschzone" not in s.P and (not s.fi or l==s.ri): s.P["Rauschzone"]=dict(a=m,d=l,px=o,st=s.stR,be=False)
    def spanne(s,h,l):
        m,o=s.m,s.o; s.hi=max(s.hi,h); s.lo=min(s.lo,l)
        if not s.bereit: return
        for w,p in list(s.P.items()):
            d,st=p["d"],p["st"]; gut=(h-p["px"]) if d>0 else (p["px"]-l); weh=(l-p["px"]) if d>0 else (p["px"]-h); lv=0. if p["be"] else -st
            if weh<=lv: s._zu(w,min(lv,d*(o-p["px"])),"BE" if p["be"] else "Stop",m)
            elif gut>=RR*st: s._zu(w,RR*st,"Ziel",m); s.sperre=d if w=="Rauschzone" else s.sperre   # nach dem Ziel warten, bis das Signal einmal weg war
            elif gut>=BE*st: p["be"]=True   # gilt ab der nächsten Minute
        if s.ruhig and s.frei and m<150:
            up,dn=s.o0+.5*s.ps,s.o0-.5*s.ps; a,b=h>=up,l<=dn
            if a or b:
                s.frei=False; d=(1 if up-o<=o-dn else -1) if a and b else 1 if a else -1; px=max(up,o) if d>0 else min(dn,o); s.P["Volatilität"]=dict(a=m,d=d,px=px,st=s.stV,be=False)
                if (a and b) or (l<=px-s.stV if d>0 else h>=px+s.stV): s._zu("Volatilität",-s.stV,"Stop",m)
    def schluss(s,c,v):
        m=s.m; v=max(v,1e-9); s.c.append(c)
        # VWAP aus Hoch, Tief, Schluss dieser Minute
        s.pv+=(s.h1+s.l1+c)/3*v; s.vv+=v
        if s.bereit and (m+1)%30==0 and 30<=m+1<=360:
            vw=s.pv/s.vv; hi=max(s.o0,s.pc)*(1+s.sig[m]); lo=min(s.o0,s.pc)*(1-s.sig[m]); s.neu["lage"]=1 if c>hi and c>vw else -1 if c<lo and c<vw else 0
    def minute(s,o,h,l,c,v): s.eroeffnung(o); s.spanne(h,l); s.h1,s.l1=h,l; s.schluss(c,v)
    def ende(s):
        for w,p in list(s.P.items()): s._zu(w,p["d"]*(s.c[-1]-p["px"]),"Zeit",s.m)
        pc=s.tage[-1]["c"] if s.tage else np.nan; s.tage.append(dict(h=s.hi,l=s.lo,c=s.c[-1],tr=np.fmax(s.hi,pc)-np.fmin(s.lo,pc),ab=np.abs(np.array(s.c)/s.o0-1))); s.tage=s.tage[-25:]; return s.M
def handel(A,kosten=2.,filter_=True):
    """A[Tag, OHLCV, Minute]. Gibt je Trade (Tag, Strategie, Einstieg, Ausstieg, Richtung, R, Stop, Grund, Einstiegskurs)."""
    H=Haendler(kosten,filter_); Z=[]
    for i in range(len(A)):
        H.start()
        for m in range(A.shape[2]): H.minute(*A[i,:,m].tolist())   # nur diese eine Minute wird übergeben
        Z+=[(i,w,a,e,d,float(r),float(st),g,px) for w,a,e,d,r,st,g,px in H.ende()]
    return sorted(Z,key=lambda z:(z[1],z[0],z[2]))
