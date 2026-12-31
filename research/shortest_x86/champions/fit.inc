#include <cstdlib>
#include <cmath>
#include <cstring>
#include <random>
#define fwrite(...) ((void)0)
#include "composition.h"
#undef fwrite
using namespace geo;
static B original[102400],scratch[102400];
double loss(){
    memcpy(scratch,original,sizeof scratch);
    price=0;
    run(scratch,nullptr);
    return price;
}
void emit(double bits){
    fprintf(stderr,"%.4f\n",bits);
    fprintf(stdout,"[%.9f,[",bits);
    for(auto &s:plan)printf("%s[%d,%d,%d]",&s==plan?"":",",s.length,s.order,s.memory);
    printf("]]");
}
int main(int argc,char**argv){
    const bool compact=argc==2;
    if(fread(original,1,sizeof original,stdin)!=sizeof original)return 1;
    // The encoder writes its headers to stdout. Route them to a discard sink
    // through a local preprocessor override in the probe.
    std::mt19937 random(compact?std::atoi(argv[1]):511909);
    double best=loss();
    printf("[");emit(best);
    for(int phase=0;phase<3;phase++){
        double current=best;
        decltype(plan) saved;
        memcpy(saved,plan,sizeof plan);
        for(int step=0;step<(compact?1200:420);step++){
            int i=random()%(sizeof plan/sizeof *plan);
            if(plan[i].length<0){--step;continue;}
            Span old=plan[i];
            int move=random()%3;
            if(!phase || (compact && move)){
                if(move==0)plan[i].order=2+2*(random()%14);
                else plan[i].memory=1<<(3+random()%5);
            }else if(!compact && phase==1){
                if(move==0)plan[i].order=2+random()%27;
                else plan[i].memory=8+random()%241;
            }else{
                if(!i||plan[i-1].length<0){--step;continue;}
                int delta=compact?(int(random()%17)-8)*16:(int(random()%33)-16)*4;
                if(plan[i-1].length+delta<32||plan[i].length-delta<32)continue;
                plan[i-1].length+=delta;
                plan[i].length-=delta;
            }
            double candidate=loss();
            double temp=.01+8*exp(-step/(compact?230.:80.));
            if(candidate-current < -temp*log((random()+1.)/4294967297.)){
                current=candidate;
                if(current<best){best=current;memcpy(saved,plan,sizeof plan);}
            }else{
                if(i)plan[i-1].length+=plan[i].length-old.length;
                plan[i]=old;
            }
        }
        memcpy(plan,saved,sizeof plan);
        printf(",");emit(best);
    }
    puts("]");
}
