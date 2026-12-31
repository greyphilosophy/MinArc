#include "index.h"
#include "price.h"
#include "tree.h"
#include "meter.h"
struct Rec{W n[2],loss,var;int64_t grad;};
int main(int argc,char**argv){
 if(argc!=2)return 2;
 ios::sync_with_stdio(false);cin.tie(nullptr);
 ifstream in(argv[1],ios::binary);if(!in)return 2;
 if(in.peek()==0){in.get();cout<<in.rdbuf();cout.flush();stats();return cout.bad();}
 char buf[4];if(!in.read(buf,4))return 2;string code(buf,4);
 int kind=-1,style=-1;
 bool extra=code.substr(0,3)=="FJX";
 if(extra){kind=code[3]-48;style=1;}else if(code=="PT02"){kind=0;style=0;}
 else if(code=="MS05"){kind=1;style=0;}
 else if(code=="MR03"){kind=2;style=1;}
 else if(code.substr(0,2)=="FJ"){kind=code[2]-'0';style=code[3]-'0';}
 if(kind<0||kind>2||style<0||style>2)return 2;
 U total=rd(in),len=rd(in);if(!in||!total||total>1073741824||len>600000000)return 2;
 Model model;model.m=0;init(W(total)*8);tables();
 if(kind==0){model.b.v.resize(len);if(!in.read((char*)model.b.v.data(),len))return 2;}
 else{
 auto c=make_unique<Coder>(5,true);c->adjusted=kind==2;c->ac.b.v.resize(len);
 if(!in.read((char*)c->ac.b.v.data(),len))return 2;
 c->ac.x=c->ac.b.get(32);c->node(0,0,0,180,180,0);model.b.v.swap(c->model.v);
 }
 if(total>500000000){model.t.reserve(185000000);model.a.reserve(17000000);}
 ofstream("original",ios::binary).write((char*)model.b.v.data(),model.b.v.size());
 model.parse();prices();cerr<<"leaves "<<model.val.size()<<endl;
 vector<Rec> rec(model.val.size());cerr<<"tree decoded "<<model.t.size()<<" CPU "<<double(clock())/CLOCKS_PER_SEC<<endl;int count=(total+block-1)/block;
 int width=min(count,omp_get_max_threads());
 for(int first=0;first<count;first+=width){
 int end=min(count,first+width);
 vector<vector<B>> data(count);vector<array<AC,8>> streams(count);vector<int> modes(count);vector<U> crc(count),flags(count);
 for(int r=first;r<end;r++){
 U n=min(block,total-r*block);data[r].resize(n+pad);
 if(extra){modes[r]=in.get();if(modes[r]<0||modes[r]>3)return 2;}
 flags[r]=style==2?in.get():(style?255:0);
 crc[r]=rd(in);
 for(auto &ac:streams[r]){U length=rd(in);if(!in||length>2*n+64||length<4)return 2;
 ac.b.v.resize(length);if(!in.read((char*)ac.b.v.data(),length))return 2;}
 }
 if(end==count&&in.peek()!=EOF)return 2;
 #pragma omp parallel for schedule(dynamic)
 for(int r=first;r<end;r++){
 auto state=make_unique<Plus>();B*src=data[r].data();
 W h=0;int prefix=1;U n=data[r].size()-pad;
 for(int part=0;part<8;part++){
 AC &ac=streams[r][part];ac.x=ac.b.get(32);bool dyn=flags[r]>>part&1;
 for(U i=part*n;i<(part+1)*n;i++){
 U k=i%8,pos=pad+i/8;
 if(!k){prefix=1;if(extra)state->start(src,pos);else if(flags[r])state->byte(src,pos);}
 U id=model.forecast(h,i,src,r*64+(i>>23)),p=model.val[id]<<21;
 U bit;
 if(extra)bit=state->code<true>(src,pos,p>>21,k,prefix,0,modes[r],&ac);else if(dyn)bit=state->predict(p>>21,k,prefix,state->signal(src,prefix,k),0,ac,true);
 else{
 bit=ac.code<true>(p);
 if(flags[r]){
 int s=state->signal(src,prefix,k);
 state->observe(p>>21,k,prefix,s,bit);
 }}
 assert(extra&&modes[r]==3);
 auto &m=rec[id];int q=state->lastq;
 __atomic_fetch_add(&m.n[bit],1,__ATOMIC_RELAXED);
 if(q&&q!=65536){
 __atomic_fetch_add(&m.loss,W(price[bit?q:65536-q]*1048576+.5),__ATOMIC_RELAXED);
 __atomic_fetch_add(&m.grad,q-int(bit)*65536,__ATOMIC_RELAXED);
 __atomic_fetch_add(&m.var,W(q)*(65536-q),__ATOMIC_RELAXED);}
 src[pos]|=bit<<(7-k);prefix=2*prefix+bit;h=h*2+bit;
 }}
 if(crc[r]!=crc32(0,src+pad,n))abort();
 #pragma omp critical
 cerr<<"ok "<<r<<endl;
 }
 for(int r=first;r<end;r++){auto &v=data[r];cout.write((char*)v.data()+pad,v.size()-pad);}cout.flush();if(!cout)abort();}
 cout.flush();if(!cout)abort();
 ofstream o("measure",ios::binary);o.write((char*)rec.data(),sizeof(Rec)*rec.size());o.close();assert(o);stats();
}
