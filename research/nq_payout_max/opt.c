// Kontoleiter mit einstellbarem Risiko: fest in $ oder als Anteil am Puffer bis zur Verlustgrenze. weg 0: 5 Tage ab 150 $, weg 1: 3 Handelstage und bester Tag <= 40 %.
#include <string.h>
typedef struct{double ziel,mll,dll,geb,cap,ab,weg,cm,cv,xm,xv;}P;
typedef struct{int da,ph,abo,t5,nt,fest,paid;double k,hoch,top,gz;}S;
#define mn(a,b) ((a)<(b)?(a):(b))
#define mx(a,b) ((a)>(b)?(a):(b))
void viele(const double*e,const double*w,const int*tr,const double*risk,int nr,int L,const int*ix,int m,int n,const P*pp,int modus,double*out){
 for(int r=0;r<m;r++){const int*idx=ix+(long)r*n;S s[5];memset(s,0,sizeof s);int erl=1,g=0,aus=0,zahl=0,erst=0,t150=0,z150=0,kauf=0,best=0,xb=0;double cash=0,tief=0,geb=0,pay=0;
  for(int t=0;t<n;t++){int i=idx[t];const P*p=pp+g;
   if(!aus)for(int j=0;j<erl;j++)if(!s[j].da){int pd=s[j].paid;memset(s+j,0,sizeof(S));s[j].da=1;s[j].paid=pd;geb+=p->geb;cash-=p->geb;kauf++;}
   tief=mn(tief,cash);int neu=0;
   for(int j=0;j<erl;j++){S*a=s+j;if(!a->da)continue;double fl=a->fest?0:mn(a->hoch-p->mll,0),m0=a->ph?p->xm:p->cm,v=a->ph?p->xv:p->cv,R=m0>0?v*(a->k-fl):v;int q=0;while(q+1<nr&&risk[q+1]<=R+1e-9)q++;
    double E=e[(long)q*L+i],W=w[(long)q*L+i],d=W<=-p->dll?-p->dll:E;
    if(!a->ph){if(a->abo==21){geb+=p->geb;cash-=p->geb;a->abo=0;}a->abo++;}
    if(a->k+mx(W,-p->dll)<=fl||a->k+d<=fl){if(a->ph)xb++;a->da=0;continue;}
    a->k+=d;a->hoch=mx(a->hoch,a->k);a->top=mx(a->top,d);
    if(!a->ph){if(a->k>=p->ziel&&a->top<=.55*a->k){best++;a->ph=1;a->k=a->hoch=a->top=a->gz=0;a->t5=a->nt=0;a->fest=0;}}
    else{a->gz+=d;a->t5+=d>=150;a->nt+=tr[i];int ok=p->weg<.5?(a->t5>=5&&a->gz>0):(a->nt>=3&&a->gz>0&&a->top<=.4*a->gz);
     if(ok&&a->k>=p->ab){double z=mn(.5*a->k,p->cap*(p->weg<.5?1:p->ziel<5000?1.5:1.2));if(z>=125){pay+=.9*z;cash+=.9*z;zahl++;if(!erst)erst=t+1;a->k-=z;a->fest=1;a->t5=a->nt=0;a->gz=a->top=0;a->paid=1;neu++;z150+=g;}}}}
   tief=mn(tief,cash);
   if(modus>=1&&neu&&!aus)erl=mn(5,erl+2*neu);
   if(modus==2&&!g){int al=1,da=0;for(int j=0;j<5;j++){al&=s[j].paid;da|=s[j].da;}if(al)aus=1;if(aus&&!da){g=1;aus=0;erl=1;memset(s,0,sizeof s);t150=t+1;}}}
  double o[]={geb,pay,cash,tief,zahl,erst,t150,z150,kauf,best,xb};memcpy(out+r*11,o,sizeof o);}}
