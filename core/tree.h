constexpr int N=26;
struct Count{uint16_t n[2];};
int lg[65536],sig[8193];
U hash32(U x){x^=x>>16;x*=0x7feb352d;x^=x>>15;x*=0x846ca68b;return x^(x>>16);}
struct Group{
 int w[N]={};
};
struct Summary{ U mean=256,sz=0;};
U bucket(U p){return p==0?0:p==512?18:1+(p>>5);}
U summary(Summary a){return a.sz?bucket(a.mean)+20*min(7,31-__builtin_clz(a.sz)):180;}
struct Adjustment {
 int16_t table[12][16384]={},small[4][16384]={};
 int id[12],largeP,smallP;
 int predict(int z,int p,U f,U kind,U prev,U sib,U anc,U depth,U path,U head,U trace,U time){
 U k[12]={kind*2+!!time,f,prev,sib,anc,depth,path&255,head&255,trace&255,
 f*256+prev,f*256+sib,f*32+depth/4};
 int delta=0;
 for(int a=0;a<12;a++){
 id[a]=((hash32(k[a])&511)<<5)+(p>>11);
 delta+=table[a][id[a]];
 }
 largeP=sig[4096+clamp(z+clamp(delta/4,-512,512),-4096,4096)];
 delta=0;for(int k=8;k<12;k++)delta+=small[k-8][id[k]];
 smallP=sig[4096+clamp(z+clamp(delta/4,-512,512),-4096,4096)];
 return (kind==2||kind==5||(kind==0&&time))?smallP:largeP;

 }
 void update(int bit){
 int e=bit*65536-largeP;
 for(int k=8;k<12;k++){auto &u=small[k-8][id[k]];u=clamp((u*1023+(bit*65536-smallP)/4)/1024,-1024,1024);}
 for(int a=0;a<12;a++){
 auto &t=table[a][id[a]];
 t=clamp((t*1023+e/4)/1024,-1024,1024);
 }}
};
struct Span {U begin=0,end=0;double loss=0;};
struct Coder{
 bool adjusted=true;AC plain;double totalCost=0;
 vector<Span> spans;
 Adjustment adj;
 Bits model;AC ac;int mode;bool dec;
 vector<Count> counts;vector<Group> mix;
 U prev=0,old=0,depth=0,path=0,head=0,sib=180,anc=180,time=0,trace=0;
 W nodes=0,probabilities=0;
 static U modeCap(int m){return m>=4?1u<<26:1u<<24;}
 Coder(int m,bool d):mode(m),dec(d),counts(modeCap(m)),mix(1<<16){
 // rounded log2(2*n+1), using integer normalization and iterative squaring
 for(U i=0;i<65536;i++){
 W x=2*i+1;int k=63-__builtin_clzll(x);x<<=31-k;int y=k;
 for(int j=0;j<9;j++){x=x*x>>31;y*=2;if(x>>32){x>>=1;y++;}}
 lg[i]=(y+1)/2;
 }
 // Integer logistic table via 2^(1/256) in Q30
 W x=1ull<<26;
 for(int i=0;i<=4096;i++){
 int p=((1ull<<42)+(x+(1<<26))/2)/(x+(1<<26));
 sig[4096-i]=max(1,p);sig[4096+i]=65536-max(1,p);
 x+=(x*2911200+(1<<29))>>30;
 }
 }
 U code(U kind,U prefix){
 U f=kind*2048+prefix+(time?32768:0);
 U d=min(depth,127u),r=(d>>2)+time*32;
 U keys[N]={f,f*32+(d>>3),f*256+r,f*256+prev,f*256+sib,f*256+anc,
 f*65536+prev*256+old,f*65536+sib*256+r,f*65536+anc*256+sib,
 f*4096+(path&4095),f*4096+(head&4095),f*65536+(trace&65535),
 f*65536+((path&255)<<8)+sib,f*65536+((head&255)<<8)+prev,
  f*256+(path&255),f*65536+(path&65535),f*65536+(head&65535),
  f*4096+(head&255)*8+depth%8,f*65536+(head&4095)*8+depth%8,
  f*65536+(path&255)*8+depth%8,
  f*1048576+(path&0xfffff),f*1048576+(head&0xfffff),
  f*65536+(prev<<8)+(path&255),f*65536+(sib<<8)+(head&255),
  f*65536+((path&255)<<8)+(head&255),f*256+(trace&255)};
 int num=mode==0?1:mode==1?3:mode==2?9:mode==3?14:mode==4?20:N;
 Count *c[N];int v[N],ctx=kind*2+(time!=0);
 Group &g=mix[ctx],&g2=mix[64+(hash32(f*1024+(sib%20)*32+(depth/8)%32)%65472)];
 int64_t sum=0;
 for(int j=0;j<num;j++){
 c[j]=&counts[hash32(keys[j]+0x9e3779b9u*j)&(counts.size()-1)];
 auto n=c[j]->n;v[j]=lg[n[1]]-lg[n[0]];
 sum+=int64_t(v[j])*(g.w[j]+(mode>=2?g2.w[j]:0)+(j==0?65536:0));
 }
 int z=mode?clamp<int64_t>(sum>>16,-4096,4096):v[0];
 U base=sig[z+4096];
 U p=adjusted?adj.predict(z,base,f,kind,prev,sib,anc,depth,path,head,trace,time):base;U bit=dec?ac.code<true>(p<<14):ac.code<false>(p<<14,model.get());
 if(dec)model.put(bit);

 if(adjusted)adj.update(bit);
 if(!dec){plain.code<false>(base<<14,bit);totalCost+=price[bit?p:65536-p];}
 int err=int(bit)*65536-int(base);
 for(int j=0;j<num;j++){
 auto n=c[j]->n;
 if(++n[bit]>=32768){n[0]>>=1;n[1]>>=1;}
 if(mode){
 int delta=(v[j]*err+524288)>>20;
 g.w[j]=clamp(g.w[j]+delta,-262144,262144);
 if(mode>=2)g2.w[j]=clamp(g2.w[j]+delta*3,-262144,262144);
 }}
 trace=2*trace+bit;return bit;
 }
 U bits(U kind,int n){U a=1;for(int i=0;i<n;i++)a=a*2+code(kind,a);return a-(1u<<n);}
 Summary done(U p){old=prev;prev=bucket(p);probabilities++;return {p,1};}
 Summary node(U d,U h,U a,U s,U upper,U tm){
 if(dec||tm||d>16)return inner(d,h,a,s,upper,tm);
 auto &entry=spans[(1u<<d)+a];
 entry.begin=model.pos;double start=totalCost;
 auto result=inner(d,h,a,s,upper,tm);
 entry.end=model.pos;entry.loss=totalCost-start;return result;
 }
 Summary inner(U d,U h,U a,U s,U upper,U tm){
 if(d>1024||tm>11)throw runtime_error("model depth out of range");
 depth=d;path=h;head=a;sib=s;anc=upper;time=tm;
 nodes++;
 bool branch=tm?code(5,1):false;U tag=branch?3:bits(0,2);
 if(tag==0)return done(256);
 if(tag==1)return done(code(1,1)*512);
 if(tag==2){
 U k=2+bits(2,3);U p=(2*bits(3,k-1)+1)<<(9-k);
 if(tm||p!=255||!code(4,1))return done(p);
 tm=1;
 }else if(tm==1)abort();
 U next=s==180?upper:s;
 Summary left,right;
 if(tm){
 // Time root was already signalled by the escape. Children start at level 2.
 left=node(d,h,a,180,next,tm+1);
 right=node(d,h,a,summary(left),next,tm+1);
 }else{
 left=node(d+1,h*2,a,180,next,0);
 right=node(d+1,h*2+1,a|(d<(mode>=4?20:12)?1u<<d:0),summary(left),next,0);
 }
 return {(left.mean+right.mean+1)/2,left.sz+right.sz};
 }

};

