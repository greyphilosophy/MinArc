// Encoder-only observational counters, indexed by logical prediction lane
// for moments and by physical slot/tree node for previous output updates.
static_assert(K==64 && W==30 && BANKS==2 && GUIDE==8 && MODE==1);
namespace diagnostics {
static double sums[K], diagonal, aggregate, beforeBits, afterBits, frozenBits, fullBits;
static unsigned long long steps, reuses, better, worse, unanimous, flips, zeros, ones;
static float previous[available][256][W];
static bool seen[available][256];

static double bits(double p, U y) {
    return -std::log2(y?p:1.-p);
}

template<class Slot>
void observe(const float *p, float base, U node, U y, Slot slot) {
    double total=0, shared=0;
    bool same=true;
    for(int j=0;j<K;++j){
        double e=double(p[j])-y;
        sums[j]+=e;
        diagonal+=e*e;
        total+=e;
        if(j<K-8)shared+=e;
        same &= U(p[j]*65533)==U(p[0]*65533);
        int s=slot(j);
        if(seen[s][node]){
            float old=logistic(base+dot(hidden[s],previous[s][node]));
            beforeBits+=bits(old,y);
            afterBits+=bits(p[j],y);
            better+=y?p[j]>old:p[j]<old;
            worse+=y?p[j]<old:p[j]>old;
            ++reuses;
        }
        seen[s][node]=true;
        __builtin_memcpy(previous[s][node],weights[s][node],sizeof previous[s][node]);
    }
    aggregate+=total*total;
    frozenBits+=bits(y+shared/(K-8),y);
    fullBits+=bits(y+total/K,y);
    unanimous+=same;
    ++steps;
    if(y)++ones;else ++zeros;
}

void report(){
    double total=0,center=0;
    for(double s:sums){total+=s;center+=s*s;}
    double D=diagonal-center/steps, A=aggregate-total*total/steps;
    fprintf(stderr,"\n%llu %llu %llu %llu %llu %llu %llu %llu %.17g %.17g %.17g %.17g %.17g %.17g\n",
            steps,zeros,ones,unanimous,reuses,better,worse,flips,D,A,
            beforeBits,afterBits,frozenBits,fullBits);
}
}
