// Width-specific categorical models. Each row predicts one byte as 8,4,2 or 1
// symbols. Prefix sums on the binary trees factor each categorical prediction.
#ifdef MINARC_SWITCH_ELF
static constexpr int options=31;
#else
static int options;
#endif
static U fine[25][8193];
static void initialize(){
 tables();
 for(int d=12;d<=24;d++){
    W v=1ull<<30;
    for(int i=0;i<=4096;i++){
        W a=v>>12,b=1<<18;
        U q=min((1u<<d)-1,U(((a<<d)+(a+b)/2)/(a+b)))<<(30-d);
        fine[d][4096+i]=q;fine[d][4096-i]=(1u<<30)-q;
        v+=(v*2843+524288)>>20;
    }
 }
}
static int log64(U n){
    int b=31-__builtin_clz(n);
    return 64*b+int((W(n)<<6)>>b)-64;
}
struct Radix {
 struct Row {U count[4][512]={}; int cost[4]={};U seen=0;};
#ifdef MINARC_SWITCH_ELF
 Row rows[16384];
#else
 vector<Row> rows=vector<Row>((options&2)?16384:0);
#endif
 Row *r;int choice;
 static int index(int w,int k,int pre){
    int depth=k%w;
    return (k/w)*(2<<w)+(1<<depth)+(pre&((1<<depth)-1));
 }
 void start(U key){
    r=&rows[key>>18]; choice=0;
    for(int j=1;j<4;j++)if(r->cost[j]<r->cost[choice])choice=j;
 }
 int feature(int k,int pre) const{
    int w=1<<choice,id=2*index(w,k,pre),off=(k/w)*(2<<w);
    U prior=(1<<(w-1-k%w));
    U* t=r->count[choice];
    return clamp(3*(log64(2*t[id-off+1]+prior)-log64(2*t[id-off]+prior))/64,-32,32);
 }
 void update(int byte){
    for(int j=0;j<4;j++){
        int w=1<<j;U* t=r->count[j]; int loss=0;
        for(int k=0;k<8;k+=w){
            int off=(k/w)*(2<<w),val=(byte>>(8-k-w))&((1<<w)-1);
            int id=(1<<w)+val;
            loss+=log64(2*r->seen+(1<<w))-log64(2*t[off+id]+1);
            for(;id>1;id>>=1)++t[off+id];
        }
        r->cost[j]+=loss-r->cost[j]/256;
    }
    ++r->seen;
 }
};
