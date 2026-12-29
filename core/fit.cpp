#include "prob.h"
#include <sys/mman.h>
#include <fcntl.h>
#include <unistd.h>
using I=__int128;
constexpr long long S=1000000000000000LL;
long long PRICE;
struct F{I c;U p;};
vector<W> loss0,loss1;
F lut[2][256][256];
int first,NB;
F fit(int m,U n,U o){
 U z=n-o;if(!n)return {2*I(PRICE),256};if(!z||!o)return {3*I(PRICE),o?512u:0u};
 F best={n*I(S)+2*I(PRICE),256};
 auto test=[&](U p,int bits){
 I c=I(z)*loss0[p]+I(o)*loss1[p]+I(bits)*PRICE;
 if(c<best.c)best={c,p};};
 if(m){
 U k=min(K-1,U((2*K/M_PI)*asin(sqrt(double(o)/n))));
 test(JB+k,2+BW);
 }else for(int b=2;b<=9;b++){
 int k=W(o)*(1<<b)/n;k-=!(k&1);
 for(int u:{k,k+2})if(u>0&&u<(1<<b))test(u<<(9-b),b+4);
 }
 return best;
}
F leaf(int m,U n,U o){return ((n-o)|o)<256?lut[m][n-o][o]:fit(m,n,o);}
void writep(Bits &x,U p){
 if(p==256)x.put(0,2);
 else if(p==0||p==512)x.put(2+(p==512),3);
 else if(p>=JB){x.put(2,2);x.put(p-JB,BW);}
 else {int k=9-__builtin_ctz(p);x.put(2,2);x.put(k-2,3);x.put(p>>(10-k),k-1);}
}
struct Node{U n,p;};
struct Tree{vector<Node> nodes;Bits bits;};
struct Root{Tree t[2];};
struct Cost{F a[2];};
B *src;
inline U older(W e,U d){
 W i=e>>1,j=i+8*pad-d-1;
 return (i%((W)block*8)>d)&&((src[(j>>3)-pad]>>(7-j%8))&1);
}
Cost build(Root &r,W*v,U n,U o,U d){
 Cost c;U pos[2];
 for(int m=first;m<1;m++){
 c.a[m]=leaf(m,n,o);auto &a=r.t[m].nodes;pos[m]=a.size();a.push_back({n,c.a[m].p});}
 if(n*I(S)<=6*I(PRICE)||!o||o==n||d==1024)return c;
 U l=0,b=n,m1=0;
 while(l<b){W e=v[l];if(older(e,d)){v[l]=v[--b];v[b]=e;}else{m1+=e&1;l++;}}
 auto x=build(r,v,l,m1,d+1),y=build(r,v+l,n-l,o-m1,d+1);
 for(int m=first;m<1;m++){
 I cost=x.a[m].c+y.a[m].c+2*PRICE;auto&a=r.t[m].nodes;
 if(cost<c.a[m].c){a[pos[m]].p=BR;c.a[m]={cost,BR};}else a.resize(pos[m]+1);
 }
 return c;
}
struct Time{
 U n[2048]={},o[2048]={},p[2048],active[2048],num=0;
 I solve(int m,int k){
 auto f=leaf(m,n[k],o[k]);p[k]=f.p;
 I a=f.c+PRICE;
 if(k<NB&&n[k]*I(S)>7*I(PRICE)&&o[k]&&o[k]!=n[k]){
 I b=solve(m,2*k)+solve(m,2*k+1)+PRICE;
 if(b<a){p[k]=BR;return b;}}
 return a;
 }
 void write(Bits&b,int k){
 b.put(p[k]==BR);if(p[k]==BR){write(b,k*2);write(b,k*2+1);}else writep(b,p[k]);
 }
 void emit(Tree &t,int m,W*v){
 for(auto [len,x]:t.nodes){
 auto &b=t.bits;
 if(x==BR){b.put(3,2);continue;}
 bool change=false;
 if(len*I(S)>20*I(PRICE)&&x&&x!=512){
 for(U j=0;j<len;j++){W e=v[j];U k=NB+(e>>24);if(!n[k])active[num++]=k;n[k]++;o[k]+=e&1;}
 for(U j=0;j<num;j++){U a=active[j];if(a>1){U k=a/2;if(!n[k])active[num++]=k;n[k]+=n[a];o[k]+=o[a];}}
 I normal=leaf(m,len,o[1]).c+(!m&&x==255?PRICE:0);
 I alt=(m?2+BW:13)*I(PRICE)+solve(m,1);
 if(alt<normal){change=true;if(m){b.put(2,2);b.put(K,BW);}else writep(b,255);write(b,1);}
 while(num){U k=active[--num];n[k]=o[k]=0;}
 }
 if(!change){writep(b,x);if(!m&&x==255)b.put(0);}
 v+=len;
 }
 vector<Node>().swap(t.nodes);
 }
};
Root roots[H];Cost costs[H];U cnt[H],ones[H],at[H];
vector<array<U,2>> hist;
vector<W> q;
void walk(int m,U h,int d,Bits&b){
 if(d==12){auto &a=roots[h].t[m].bits;for(W j=0;j<a.pos;j++)b.put((a.v[j/8]>>(7-j%8))&1);return;}
 b.put(3,2);walk(m,h,d+1,b);walk(m,h+(1<<d),d+1,b);
}
int main(int argc,char**argv){
 double start=omp_get_wtime();if(argc!=5)return 2;first=0;NB=1024;
 ifstream f(argv[1],ios::binary|ios::ate);if(!f||f.tellg()>1073741824LL||f.tellg()<1)return 2;
 U len=f.tellg();f.seekg(0);
 PRICE=I(S)*stoull(argv[2])/stoull(argv[3]);if(PRICE<S/4)PRICE=S/4;if(PRICE>S)PRICE=S;
 loss0.resize(513);loss1.resize(513);
 for(U i=0;i<513;i++)if(!(cin>>loss1[i]))abort();
 for(U i=0;i<513;i++)loss0[i]=loss1[512-i];
 for(U i=0;i<256;i++)for(U j=0;j<256;j++)lut[0][i][j]=fit(0,i+j,j);
 int fd=open(argv[1],O_RDONLY);src=(B*)mmap(nullptr,len,PROT_READ,MAP_PRIVATE,fd,0);if(src==MAP_FAILED)abort();
 if(len<=8388608){
 q.resize(len*8);U o=0;
 for(U i=0;i<len*8;i++){U y=(src[i/8]>>(7-i%8))&1;q[i]=2*i+y;o+=y;}
 build(roots[0],q.data(),len*8,o,0);Time a;auto&t=roots[0].t[0];a.emit(t,0,q.data());
 ofstream out(argv[4],ios::binary);out.write((char*)t.bits.v.data(),t.bits.v.size());out.close();if(!out)abort();stats();return 0;}
 for(U j=0;j<len;j++){
 U a=(j%block<2? (j%block?src[j-1]:0):U(src[j-2])*256+src[j-1])*256+src[j];
 for(int k=7;k>=0;k--){U e=a>>k,h=(e>>1)&4095;// Cap the largest work queue at one billion bytes before allocation.
 // A single skewed history cannot be divided across the current fitter.
 if(cnt[h]>=125000000)return 75;
 cnt[h]++;ones[h]+=e&1;}
 }
 U limit=125000000;for(auto x:cnt)limit=max(limit,x);
 for(U l=0;l<H;){
 U r=l,n=0;while(r<H&&W(n)+cnt[r]<=limit){at[r]=n;n+=cnt[r++];}if(l==r)abort();
 string name=string(argv[4])+"."+to_string(l)+".part";
 bool cache=getenv("CHECKPOINT");
 if(cache&&access(name.c_str(),R_OK)==0){
 ifstream part(name,ios::binary); if(rd(part)!=r)abort();
 for(U h=l;h<r;h++){auto &b=roots[h].t[0].bits;b.pos=rd(part);b.v.resize((b.pos+7)/8);if(!part.read((char*)b.v.data(),b.v.size()))abort();}l=r;continue;}
 if(!l)q.reserve(limit);q.resize(n);
 for(U j=0;j<len;j++){
 U a=(j%block<2? (j%block?src[j-1]:0):U(src[j-2])*256+src[j-1])*256+src[j];
 for(int k=7;k>=0;k--){U e=a>>k,h=(e>>1)&4095;if(h-l<r-l)q[at[h]++]=W(j)*16+2*(7-k)+(e&1);}
 }
 #pragma omp parallel for schedule(dynamic)
 for(U h=l;h<r;h++){
 W*v=q.data()+at[h]-cnt[h];costs[h]=build(roots[h],v,cnt[h],ones[h],12);
 Time a;for(int m=0;m<1;m++)a.emit(roots[h].t[m],m,v);
 }
 if(cache){ofstream part(name+".tmp",ios::binary);wr(part,r);
 for(U h=l;h<r;h++){auto&b=roots[h].t[0].bits;wr(part,b.pos);part.write((char*)b.v.data(),b.v.size());}
 part.close();if(!part||rename((name+".tmp").c_str(),name.c_str()))abort();}
 cerr<<PRICE<<" "<<l<<" "<<r<<" "<<omp_get_wtime()-start<<endl;l=r;
 }
 for(int m=0;m<1;m++){
 Bits b;walk(m,0,0,b);ofstream out(argv[4],ios::binary);out.write((char*)b.v.data(),b.v.size());out.close();if(!out)abort();cerr<<"model "<<m<<" "<<b.v.size()<<endl;
 }
 stats();
}
