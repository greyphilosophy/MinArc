#include "index.h"
#include "common.h"
#include "price.h"
#include "meter.h"
vector<W> losses;
Model model;
#include "batch.h"
void readTree(const string&path){
 ifstream tree(path,ios::binary|ios::ate);assert(tree);model.m=0;
 model.b.v.resize(tree.tellg());tree.seekg(0);tree.read((char*)model.b.v.data(),model.b.v.size());assert(tree);
 model.t.reserve(model.b.v.size()*5);model.parse();tables();prices();losses.resize(model.val.size());
}
U run(int r,string input,string name,U n){
 vector<B> data(n+pad);B*src=data.data();
 ifstream in(input,ios::binary);in.seekg(W(r)*block);in.read((char*)src+pad,n);assert(in);
 auto state=make_unique<Plus>();int prefix=1;Batch batch;U tmp[A];AC ac[8][4];int t=0;
 for(U start=0;start<8*n;start+=A){
 U size=min(U(A),8*n-start);batch.run(src,r,start,size,tmp);
 for(U j=0;j<size;j++){
 U i=start+j,k=i%8,pos=pad+i/8;
 if(!k){state->start(src,pos);prefix=1;}
 int bit=src[pos]>>(7-k)&1;
 state->code<false>(src,pos,model.val[tmp[j]],k,prefix,bit,3,&ac[t][3]);
 int q=state->lastq;
 if(q&&q!=65536)__atomic_fetch_add(&losses[tmp[j]],W(price[bit?q:65536-q]*1048576+.5),__ATOMIC_RELAXED);
 prefix=2*prefix+bit;if(i+1==(t+1)*n)t++;
 }}
 U sizes[4]={};
 for(int i=0;i<8;i++)for(int m=3;m<4;m++){auto &s=ac[i][m];s.finish();sizes[m]+=s.b.v.size();}
 int best=3;
 string path=name+"."+to_string(r);
 ofstream out(path+".tmp",ios::binary);out.put(best);wr(out,crc32(0,src+pad,n));
 for(int i=0;i<8;i++){auto &s=ac[i][best].b.v;wr(out,s.size());out.write((char*)s.data(),s.size());}
 out.close();assert(out);assert(!rename((path+".tmp").c_str(),path.c_str()));
 #pragma omp critical
 cerr<<r<<" "<<sizes[0]<<" "<<sizes[1]<<" "<<sizes[2]<<" "<<sizes[3]<<" "<<best<<" "<<clock()/1e6<<endl;
 return sizes[best];
}
int main(int argc,char**argv){
 assert(argc==4||argc==5);readTree(argv[2]);
 W n=ifstream(argv[1],ios::binary|ios::ate).tellg();assert(n&&n<=1073741824);
 int count=(n+block-1)/block;
 #pragma omp parallel for schedule(dynamic)
 for(int r=0;r<count;r++){
 if(argc==5&&r%4)continue;
 U length=min(W(block),n-W(r)*block);if(argc==5)length=min(length,U(atoi(argv[4])));
 run(r,argv[1],argv[3],length);}
 save(string(argv[2])+".bits",losses);stats();}
