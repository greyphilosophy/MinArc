#include "model.h"
#include "price.h"
#include "tree.h"
#include "boost.h"

int unpack(const char* path){
 ifstream in(path,ios::binary|ios::ate);
 if(!in||in.tellg()<1)return 2;
 W size=in.tellg();
 in.seekg(0);
 if(in.peek()==0){
  in.get();
  array<char,65536> buf;
  while(in){
   in.read(buf.data(),buf.size());
   if(in.gcount())cout.write(buf.data(),in.gcount());
   if(!cout)return 2;
  }
  cout.flush();stats();
  return (!in.eof()||in.bad()||!cout)?2:0;
 }
 char buf[4];if(!in.read(buf,4))return 2;string code(buf,4);
 int kind=-1,style=-1;
 bool extra=code.substr(0,3)=="FJX";
 if(extra){kind=code[3]-48;style=1;}else if(code=="PT02"){kind=0;style=0;}
 else if(code=="MS05"){kind=1;style=0;}
 else if(code=="MR03"){kind=2;style=1;}
 else if(code.substr(0,2)=="FJ"){kind=code[2]-'0';style=code[3]-'0';}
 if(kind<0||kind>2||style<0||style>2)return 2;
 U total=rd(in),len=rd(in);
 if(!in||!total||total>1073741824||len>600000000||!len||size<12ull+len+68)return 2;
 Model model;model.m=0;init(W(total)*8);tables();
 if(kind==0){model.b.v.resize(len);if(!in.read((char*)model.b.v.data(),len))return 2;}
 else{
  if(len<5)return 2;
  auto c=make_unique<Coder>(5,true);c->adjusted=kind==2;c->ac.b.v.resize(len);
  if(!in.read((char*)c->ac.b.v.data(),len))return 2;
  c->ac.x=c->ac.b.get(32);c->node(0,0,0,180,180,0);c->ac.check_end();
  model.b.v.swap(c->model.v);
 }
 if(total>500000000){model.t.reserve(185000000);model.a.reserve(17000000);}
 model.parse();cerr<<"tree decoded "<<model.t.size()<<" CPU "<<double(clock())/CLOCKS_PER_SEC<<endl;
 int count=(total+block-1)/block;
 int width=min(count,omp_get_max_threads());
 for(int first=0;first<count;first+=width){
  int end=min(count,first+width);
  vector<vector<B>> data(count);vector<array<AC,8>> streams(count);
  vector<int> modes(count);vector<U> crc(count),flags(count);
  for(int r=first;r<end;r++){
   U n=min(block,total-r*block);data[r].resize(n+pad);
   if(extra){modes[r]=in.get();if(modes[r]<0||modes[r]>3)return 2;}
   flags[r]=style==2?in.get():(style?255:0);
   crc[r]=rd(in);
   for(auto &ac:streams[r]){
    U length=rd(in);
    if(!in||length>2*n+64||length<5||W(in.tellg())+length>size)return 2;
    ac.b.v.resize(length);if(!in.read((char*)ac.b.v.data(),length))return 2;
   }
  }
  if(end==count&&in.peek()!=EOF)return 2;
  int failed=0;
  #pragma omp parallel for schedule(dynamic) num_threads(width) reduction(|:failed)
  for(int r=first;r<end;r++){
   try{
    auto state=make_unique<Plus>();B*src=data[r].data();
    W h=0;int prefix=1;U n=data[r].size()-pad;
    for(int part=0;part<8;part++){
     AC &ac=streams[r][part];ac.x=ac.b.get(32);bool dyn=flags[r]>>part&1;
     for(U i=part*n;i<(part+1)*n;i++){
      U k=i%8,pos=pad+i/8;
      if(!k){prefix=1;if(extra)state->start(src,pos);else if(flags[r])state->byte(src,pos);}
      U p=model.forecast(h,i,src,r*64+(i>>23));
      U bit;
      if(extra)bit=state->code<true>(src,pos,p>>21,k,prefix,0,modes[r],&ac);
      else if(dyn)bit=state->predict(p>>21,k,prefix,state->signal(src,prefix,k),0,ac,true);
      else{
       bit=ac.code<true>(p);
       if(flags[r])state->observe(p>>21,k,prefix,state->signal(src,prefix,k),bit);
      }
      src[pos]|=bit<<(7-k);prefix=2*prefix+bit;h=h*2+bit;
     }
     ac.check_end();
    }
    if(crc[r]!=crc32(0,src+pad,n))failed=1;
   }catch(const exception&){failed=1;}
  }
  if(failed)return 2;
  for(int r=first;r<end;r++){auto &v=data[r];cout.write((char*)v.data()+pad,v.size()-pad);}
  cout.flush();if(!cout)return 2;
 }
 stats();return 0;
}
int main(int argc,char**argv){
 if(argc!=2)return 2;
 ios::sync_with_stdio(false);cin.tie(nullptr);
 try{
  if(!unpack(argv[1]))return 0;
  cerr<<"invalid archive or I/O error\n";
 }catch(const exception&e){cerr<<"decode error: "<<e.what()<<'\n';}
 return 2;
}
