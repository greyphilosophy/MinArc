#include "adapt.h"
struct Hint{
 U pos=0;int len=0;B value=0;
};
struct Links{
 U at[4]={};
};
struct Search{
 vector<Links> four=vector<Links>(1<<20);
 vector<U> longer=vector<U>(1<<21),gap=vector<U>(1<<20);
 Hint list[8],carry;int num=0;U interrupted=0;int remaining=0;
 U word=0,prev=0,before=0;
 U key[8]={};int alt=-1,wordHint=-1;
 static U hash(U h){h^=h>>16;h*=0x7feb352du;h^=h>>15;return h;}
 void start(const B*src,U i){
 const B*p=src+i;
 U x,y;memcpy(&x,p-4,4);memcpy(&y,p-8,4);
 auto &e=four[hash(x)&1048575];
 auto &l=longer[hash(x+271*y)&2097151];
 U ch=p[-1]|32;
 if(ch>=97&&ch<=122)word=word*263+ch;
 else if(word){before=prev;prev=word;word=0;}
 key[0]=p[-1]*256u;key[1]=x&0xffffffu;
 key[2]=(U(p[-5])<<16)|(p[-3]<<8)|p[-1];key[3]=word*65537+prev*31;
 key[4]=word+before*65537;key[5]=word*65537+prev*31+before*271;
 key[6]=U(p[-2])*256+p[-1];key[7]=x+199*y;
 auto &g=gap[hash((word?word+prev*197:prev*199+before)+p[-1]*2441)&1048575];
 wordHint=g?src[g]:-1;g=i;
 num=0;
 if(carry.len){
 if(carry.value==p[-1]){carry.pos++;carry.len=min(255,carry.len+1);carry.value=src[carry.pos];list[num++]=carry;}
 else if(carry.len>=8){interrupted=carry.pos+1;remaining=5;}
 }
 if(remaining){alt=src[interrupted];interrupted++;remaining--;}else alt=-1;
 for(U j:{l,e.at[0],e.at[1],e.at[2],e.at[3]}){
 if(!j)continue;
 U z;memcpy(&z,src+j-4,4);if(z!=x)continue;
 bool dup=false;for(int a=0;a<num;a++)dup|=list[a].pos==j;
 if(dup)continue;
 int d=4;while(d<128&&p[-1-d]==src[j-1-d])++d;
 list[num++]={j,d,src[j]};
 }
 for(int k=3;k;k--)e.at[k]=e.at[k-1];e.at[0]=l=i;
 carry={};for(int a=0;a<num;a++)if(list[a].len>carry.len)carry=list[a];
 }
 static int hint(int v,int pre,int k){
 return v<0||((256+v)>>(8-k))!=pre?0:1+((v>>(7-k))&1);
 }
};
struct Counter{B n[2]={};
 void add(int b){if(n[b]>=254){n[b]>>=1;n[1-b]>>=1;}++n[b];}
};
int lg2ct[256];
void tables(){
 initlut();
 for(int n=0;n<256;n++){
 W a=2*n+1;W b=a*a;b*=b;int high=63-__builtin_clzll(b);
 lg2ct[n]=high+(((__uint128_t(b)*b)>>(2*high+1))!=0);
 }
}
struct Plus:Adapt{
 Search search;
 int lastq; int w[8][4096]={};
 vector<Counter> cells=vector<Counter>(8<<20);
 int weights[96][8]={};
 void start(B*src,U pos){byte(src,pos);search.start(src,pos);}
 template<bool dec>int code(B*src,U pos,int p,int k,int pre,int bit,int mode,AC *stream,AC *controls=nullptr){
 int sig0=signal(src,pre,k);
 int group=k+8*((sig0!=0)+(sig0>10));
 Counter* ctr[8];int xx[8]={};
 if(mode>=3){
 for(int a=0;a<8;a++){
 U id=(a?Search::hash(search.key[a]*257u+pre)&1048575:search.key[a]+pre);
 auto c=ctr[a]=&cells[(a<<20)+id];
 xx[a]=lg2ct[c->n[1]]-lg2ct[c->n[0]];
 }}
 if(!p||p==512){if(!dec&&bit!=p/512)abort();bit=p/512;last=4;lastq=bit*65536;}
 else{
 int *base[5]={cal+p,phase+k*513+p,lag+last*513+p,pref+pre*64+(p>>3),match+sig0*64+(p>>3)};
 int d=0;for(int a=0;a<5;a++)d=clamp(d+(*base[a]>>12),-384,384);
 int prior=lut[p][384+d],q=prior,q1=prior,q2=prior;
 if(controls)controls[0].code<false>(q<<14,bit);
 int *ptr[8];int count=0;int rate[8]={4,3,2,2,3,3,2,2};
 auto apply=[&](int id){auto t=ptr[count]=w[count]+id;d=clamp(d+(*t>>12),-384,384);++count;};
 if(mode){
 int n0=0,n1=0,best=0,len=0;
 for(int a=0;a<search.num;a++){
 auto h=search.list[a];int sign=Search::hint(h.value,pre,k);if(!sign)continue;
 if(sign==1)++n0;else ++n1;
 if(h.len>len){len=h.len;best=sign;}
 }
 int vote=n0*7+n1,lb=len<10?len:10+min(9,(len-10)/5);
 apply((lb*3+best)*32+(prior>>11));
 apply(vote*32+(prior>>11));
 apply((best*25+sig0)*32+(p>>4));
 apply((n0+n1)*256+pre);
 q=lut[p][384+d];
 q1=q;if(controls)controls[1].code<false>(q<<14,bit);
 if(mode>=2){
 int alt=Search::hint(search.alt,pre,k),word=Search::hint(search.wordHint,pre,k);
 apply((alt*3+word)*32+(q>>11));
 apply((alt*8+k)*32+(p>>4));
 apply(word*256+pre);
 apply((best*3+word)*32+(p>>4));
 q=lut[p][384+d];
 q2=q;if(controls)controls[2].code<false>(q<<14,bit);
 }
 if(mode>=3){
 group+=24*(q>>14);
 int dot=0;for(int a=0;a<8;a++)dot+=weights[group][a]*xx[a];
 d=clamp(d+(dot>>14),-384,384);q=lut[p][384+d];
 }}
 lastq=q;bit=stream->code<dec>(q<<14,bit);
 observe(p,k,pre,sig0,bit);
 int err=bit*65536-q;
 for(int a=0;a<count;a++)*ptr[a]=clamp(*ptr[a]+(((bit*65536-(a<4?q1:q2))*rate[a])>>6),-1572864,1572864);
 if(mode>=3)for(int a=0;a<8;a++)weights[group][a]=clamp(weights[group][a]+((err*xx[a]+2048)>>12),-65536,65536);
 }
 if(mode>=3)for(auto c:ctr)c->add(bit);
 return bit;
 }
};
