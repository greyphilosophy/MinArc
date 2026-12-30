namespace splice9 {
int allowed[512],extra;
bool active;
void init(){
 for(unsigned c=32;c<=126;c++){
  if(!isalnum(c)&&!strchr(" \"'(),-.:;<>?",c))continue;
  for(int k=c+256;k>1;k>>=1)allowed[k>>1]|=1<<(k&1);
 }
}
template<class T> unsigned read(T& t,unsigned node,unsigned p){
 if(active && lens::seen<8192){
   int a=allowed[node];
   if(!a)exit(8);
   if(a!=3)return a==2;
 }
 return t.E(p);
}
template<class T> void restore(T& t){
 auto &s=lens::streams[5];
 long bytes=ftell(t.c)-4;
 if(bytes<0||fseek(t.c,bytes+extra,SEEK_SET))exit(9);
 t.x=s.lo;t.m=s.hi;t.Zo=0;
 for(int k=0;k<4;k++)t.L();
 if(t.Zo<t.x||t.Zo>t.m)exit(10);
 std::ofstream f("join.txt"); f<<bytes<<" "<<s.buf.size()<<" "<<s.lo<<" "<<s.hi<<" "<<t.Zo<<"\n";
}
}
