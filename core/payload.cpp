#include "model.h"
#include "price.h"
#include "adapt.h"
Model model;
#include "batch.h"
struct Region{
 double cost[D16]={};
 vector<B> plain,dyn;
};
int main(int argc,char**argv){
 if(argc!=3)return 2;
 string name=argv[2];
 ifstream tree(name,ios::binary|ios::ate),raw(argv[1],ios::binary|ios::ate);
 if(!tree||!raw||raw.tellg()>1073741824||raw.tellg()<1)abort();
 U total=raw.tellg();model.m=0;if(total>=500000000){model.t.reserve(185000000);model.a.reserve(17000000);}model.b.v.resize(tree.tellg());tree.seekg(0);tree.read((char*)model.b.v.data(),model.b.v.size());model.parse();
 initlut();prices();
 int count=(total+block-1)/block;
 vector<Region> v(count);
 bool resume=getenv("SAVE_REGIONS")!=nullptr;
 if(resume)omp_set_num_threads(min(omp_get_max_threads(),4));
 #pragma omp parallel for schedule(dynamic)
 for(int r=0;r<count;r++){
 string part=name+".region"+to_string(r);
 if(resume&&ifstream(part,ios::binary).good())continue;
 U n=min(block,total-r*block);
 vector<B> bytes(n+pad);B *src=bytes.data();
 ifstream in(argv[1],ios::binary);in.seekg(W(r)*block);if(!in.read((char*)src+pad,n))abort();
 auto state=make_unique<Adapt>();
 Batch batch;U tmp[A];AC ac[2];int prefix=1;
 auto &reg=v[r];U crc=crc32(0,src+pad,n);
 auto write=[&](vector<B>& buf,U u){for(int j=0;j<4;j++)buf.push_back(u>>(8*j));};
 write(reg.plain,crc);write(reg.dyn,crc);
 int chunk=0;
 for(U start=0;start<8*n;start+=A){
 U size=min(U(A),8*n-start);batch.run(src,r,start,size,tmp);
 for(U j=0;j<size;j++){
 U i=start+j,k=i%8,pos=pad+i/8;
 if(!k){state->byte(src,pos);prefix=1;}
 U bit=src[pos]>>(7-k)&1,p=tmp[j];
 if(p&&p!=512){
 ac[0].code<false>(p<<21,bit);
 int s=state->signal(src,prefix,k);
 U q=state->predict(p,k,prefix,s,bit,ac[1],false);
 reg.cost[batch.hist[j]&65535]+=price[bit?q:65536-q];
 }else{if(bit!=p/512)abort();state->last=4;}
 prefix=2*prefix+bit;
 if(i+1==(chunk+1)*n){
 for(int l=0;l<2;l++){
 ac[l].finish();auto &buf=l?reg.dyn:reg.plain;auto &arr=ac[l].b.v;
 write(buf,arr.size());buf.insert(buf.end(),arr.begin(),arr.end());ac[l]=AC();
 }chunk++;}
 }
 }
 if(resume){
 ofstream f(part+".tmp",ios::binary);
 f.write((char*)reg.cost,sizeof(reg.cost));
 for(auto arr:{&reg.plain,&reg.dyn}){
 wr(f,arr->size());f.write((char*)arr->data(),arr->size());}
 f.close();if(!f||rename((part+".tmp").c_str(),part.c_str()))abort();
 }
 #pragma omp critical
 cerr<<r<<" "<<reg.plain.size()<<" "<<reg.dyn.size()<<" elapsed_cpu "<<double(clock())/CLOCKS_PER_SEC<<endl;
 if(resume){vector<B>().swap(reg.plain);vector<B>().swap(reg.dyn);}
 }
 ofstream a(name+".base",ios::binary),b(name+".dyn",ios::binary),c(name+".loss",ios::binary);
 for(auto&r:v){
 if(resume){
 string part=name+".region"+to_string(&r-&v[0]);
 ifstream f(part,ios::binary);f.read((char*)r.cost,sizeof(r.cost));
 for(auto arr:{&r.plain,&r.dyn}){
 arr->resize(rd(f));f.read((char*)arr->data(),arr->size());}
 if(!f)abort();
 }
 a.write((char*)r.plain.data(),r.plain.size());b.write((char*)r.dyn.data(),r.dyn.size());
 if(resume){vector<B>().swap(r.plain);vector<B>().swap(r.dyn);}
 if(&r!=&v[0])for(U i=0;i<D16;i++)v[0].cost[i]+=r.cost[i];}
 c.write((char*)v[0].cost,sizeof(v[0].cost));a.close();b.close();c.close();if(!a||!b||!c)abort();stats();
}
