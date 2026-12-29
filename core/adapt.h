U lut[513][769];
void initlut(){
 W v=1ull<<24;
 for(int s=0;s<=384;s++){
 for(int p=1;p<512;p++){
 W a=p*v,b=W(512-p)<<24;
 U q=(a*65536+(a+b)/2)/(a+b);
 lut[p][384+s]=q;lut[512-p][384-s]=65536-q;
 }
 v+=(v*11692319+(1ull<<29))>>30;
 }
}
struct Adapt{
 int cal[513]={},phase[513*8]={},lag[513*9]={},pref[256*64]={},match[64*25]={};
 vector<U> heads=vector<U>(1<<21);
 int last=4,depth=0;U at=0;
 void byte(B*src,U i){
 U h=0;memcpy(&h,src+i-4,4);h=h*2654435761u>>11;
 U j=heads[h];heads[h]=i;
 if(depth&&src[at]==src[i-1]){depth=min(128,depth+1);at++;return;}
 depth=0;if(!j)return;
 while(depth<128&&src[i-1-depth]==src[j-1-depth])depth++;
 if(depth<4)depth=0;at=j;
 }
 int signal(B*src,U prefix,int k){
 if(!depth||((256+src[at])>>(8-k))!=prefix)return 0;
 int t=depth<=10?depth-4:min(11,7+int((depth-11)/6));
 return 1+2*t+((src[at]>>(7-k))&1);
 }
 static inline int step(int &w,int prev,U p,int bit,int rate){
 int d=clamp(prev+(w>>12),-384,384);
 int e=(bit<<16)-int(lut[p][384+d]);
 w=clamp(w+((e*rate)>>6),-384*4096,384*4096);return d;
 }

 void observe(U p,int k,int prefix,int s,int bit){
 if(!p||p==512){last=4;return;}
 int d=step(cal[p],0,p,bit,1);
 d=step(phase[k*513+p],d,p,bit,1);
 d=step(lag[last*513+p],d,p,bit,1);
 d=step(pref[prefix*64+(p>>3)],d,p,bit,2);
 step(match[s*64+(p>>3)],d,p,bit,6);
 last=clamp(4+((bit*512-int(p))/112),0,8);
 }
 U predict(U p,int k,int prefix,int s,int bit,AC& ac,bool dec){
 if(p==0||p==512){if(!dec&&bit!=int(p/512))abort();last=4;return p/512;}
 int coarse=p>>3;
 int *weight[]={cal+p,phase+k*513+p,lag+last*513+p,pref+prefix*64+coarse,match+s*64+coarse};
 int rate[]={1,1,1,2,6};
 int d=0;
 if(dec){
 for(int j=0;j<5;j++)d=clamp(d+(*weight[j]>>12),-384,384);
 bit=ac.code<true>(lut[p][384+d]<<14);d=0;
 }
 for(int j=0;j<5;j++)d=step(*weight[j],d,p,bit,rate[j]);
 U prob=lut[p][384+d];
 if(!dec)ac.code<false>(prob<<14,bit);
 last=clamp(4+((bit*512-int(p))/112),0,8);
 return dec?bit:prob;
 }
};
