#include "interval.h"
#include "obj_lanes.h"
struct Row{uint16_t p;uint8_t f,y;};
static Row rows[18022496];
static constexpr int first=18022496-1974520;
static Coder prefix;
template<int N,int P> void trial(){
    Lanes<N,P> model{};
    Coder ac=prefix;
    for(int i=first;i<18022496;i++){
        Row v=rows[i];
        if(v.f!=11)std::abort();
        ac.add(model.forecast(v.p),v.y);
        model.learn(v.y);
    }
    char name[32];std::sprintf(name,"m%d_%d",N,P);
    ac.finish(name);
    printf("%d %d %zu\n",N,P,ac.data.size());fflush(stdout);
}
int main(){
    if(fread(rows,4,18022496,stdin)!=18022496||getchar()!=EOF)return 1;
    for(int i=0;i<first;i++)prefix.add(rows[i].p,rows[i].y);
    trial<1,16>();trial<2,32>();trial<3,48>();trial<4,64>();trial<6,96>();trial<8,128>();
    trial<4,32>();trial<6,48>();trial<8,64>();trial<8,32>();trial<4,16>();
}
