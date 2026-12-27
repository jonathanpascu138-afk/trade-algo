// Kontoleiter: 1 Konto, nach jedem Payout 2 dazu bis 5; haben alle 5 ausgezahlt, wird nicht mehr nachgekauft; sind alle weg, dasselbe mit 150K.
#include <string.h>
typedef struct{double ziel,mll,dll,geb,cap,ab;}P;
typedef struct{int da,ph,abo,t5,fest,paid;double k,hoch,top,gz;}S;
static double mn(double a,double b){return a<b?a:b;} static double mx(double a,double b){return a>b?a:b;}
// e,w: [4][L] = Tagesergebnis, schlechtester Stand: 50K Combine, 50K Express, 150K Combine, 150K Express
void lauf(const double*e,const double*w,int L,const int*idx,int n,const P*pp,int modus,int maxk,double*out){
 S s[5];memset(s,0,sizeof s);int erl=1,g=0,aus=0;double cash=0,tief=0,geb=0,pay=0;int zahl=0,erst=0,z150=0,t5=0,taus=0,t150=0,kauf=0,best=0,xb=0;double pay150=0;
 for(int t=0;t<n;t++){int i=idx[t];const P*p=pp+g;
  if(!aus)for(int j=0;j<erl;j++)if(!s[j].da){int pd=s[j].paid;memset(s+j,0,sizeof(S));s[j].da=1;s[j].paid=pd;geb+=p->geb;cash-=p->geb;kauf++;}
  tief=mn(tief,cash);int neu=0;
  for(int j=0;j<5;j++){S*a=s+j;if(!a->da)continue;int c=2*g+a->ph;double E=e[c*L+i],W=w[c*L+i],d=W<=-p->dll?-p->dll:E,fl=a->fest?0:mn(a->hoch-p->mll,0);
   if(!a->ph){if(a->abo==21){geb+=p->geb;cash-=p->geb;a->abo=0;}a->abo++;}
   if(a->k+mx(W,-p->dll)<=fl||a->k+d<=fl){if(a->ph)xb++;a->da=0;continue;}
   a->k+=d;a->hoch=mx(a->hoch,a->k);a->top=mx(a->top,d);
   if(!a->ph){if(a->k>=p->ziel&&a->top<=.55*a->k){best++;a->ph=1;a->k=a->hoch=a->top=a->gz=0;a->t5=0;a->fest=0;}}
   else{a->gz+=d;a->t5+=d>=150;if(a->t5>=5&&a->gz>0&&a->k>=p->ab){double q=mn(.5*a->k,p->cap);if(q>=125){pay+=.9*q;cash+=.9*q;zahl++;if(!erst)erst=t+1;a->k-=q;a->fest=1;a->t5=0;a->gz=a->top=0;a->paid=1;neu++;if(g){z150++;pay150+=.9*q;}}}}}
  tief=mn(tief,cash);
  if(modus>=1&&neu&&!aus){erl=erl+2*neu;if(erl>maxk)erl=maxk;if(erl==5&&!t5)t5=t+1;}
  if(modus==2&&g==0){int al=1,da=0;for(int j=0;j<5;j++){al&=s[j].paid;da|=s[j].da;}if(al&&!aus){aus=1;taus=t+1;}if(aus&&!da){g=1;aus=0;erl=1;memset(s,0,sizeof s);t150=t+1;}}
 }
 double o[]={geb,pay,cash,tief,zahl,erst,t5,taus,t150,z150,pay150,kauf,best,xb};memcpy(out,o,sizeof o);}
void viele(const double*e,const double*w,int L,const int*idx,int m,int n,const P*pp,int modus,int maxk,double*out){for(int r=0;r<m;r++)lauf(e,w,L,idx+(long)r*n,n,pp,modus,maxk,out+r*14);}
