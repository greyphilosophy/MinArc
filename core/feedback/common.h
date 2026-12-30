#pragma once
#include "codec.h"
struct Rec{W n[2],loss,var;int64_t grad;};
template<class T> vector<T> load(string path){
 ifstream in(path,ios::binary|ios::ate);assert(in);
 size_t n=in.tellg();assert(n%sizeof(T)==0);
 vector<T> data(n/sizeof(T));in.seekg(0);
 in.read((char*)data.data(),n);assert(in);return data;
}
template<class T> void save(string path,const vector<T>&a){
 ofstream out(path,ios::binary);out.write((char*)a.data(),a.size()*sizeof(T));out.close();assert(out);
}
int readp(Bits& b,int tag){
 if(!tag)return 256;
 if(tag==1)return b.get()*512;
 assert(tag==2);int k=2+b.get(3);return (2*b.get(k-1)+1)<<(9-k);
}
void emit(Bits& b,int p){
 if(p==256)b.put(0,2);
 else if(!p||p==512)b.put(2+(p==512),3);
 else {int k=9-__builtin_ctz(p);b.put(2,2);b.put(k-2,3);b.put(p>>(10-k),k-1);if(p==255)b.put(0);}
}
void copybits(Bits& dst,const Bits& src,W start,W end){
 for(W j=start;j<end;j++)dst.put((src.v[j>>3]>>(7-j%8))&1);
}
void rewindTo(Bits& b,W i){
 b.pos=i;b.v.resize((i+7)/8);if(i%8)b.v.back()&=255<<(8-i%8);
}
