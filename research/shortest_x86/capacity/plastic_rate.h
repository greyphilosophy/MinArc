// Each physical slot owns its history. Revisit a node with the current
// hidden state and rescore only the previous output-vector step. The
// stored normal step is hypothetical even during a pause.
static_assert(MODE==1 && K==64 && BANKS==2 && W==30 && RATE64==1);
static_assert(OMIT_SLOT==47 && TRAIN>=1 && TRAIN<=9);
static_assert(PERIOD>0 && (TRAIN>=4 ? (FLOOR_RATE==1 || FLOOR_RATE==2) : TRAIN==3 ? FLOOR_RATE>=1 && FLOOR_RATE<=3 : FLOOR_RATE==0 || FLOOR_RATE==1));
struct RateState {
    float normal[256][W], applied[256], score[3], rate;
    U visits;
#ifdef ENCODE
    U stopped, restarted, doubled, paused;
    double gap, normalGap, slopes, curvature;
    U blocks;
#endif

#if TRAIN>=6
#include "moving_rate.inc"
    float multiplier(int i) const { return (center+(i-1)*radius)/16.f; }
#else
    // Mode 3 uses index zero for a positive multiple of one quarter.
    static constexpr float multiplier(int i){
        if(TRAIN>=4)return 1.f+(i-1)*(FLOOR_RATE*.25f);
        return TRAIN==3 && i==0 ? FLOOR_RATE*.25f : float(i);
    }

#endif
    void observe(U node,float *state,float logOdds,float individual,float mean,U y,float error){
        float direction=0;
        for(int i=0;i<W;i++){
            direction+=normal[node][i]*state[i];
            normal[node][i]=(error/64.f)*state[i];
        }
        for(int r=0;r<=2;r++){
            float candidate=logistic(logOdds+(multiplier(r)-applied[node])*direction);
#if TRAIN==1 || TRAIN==3 || TRAIN==4 || TRAIN>=6
            float residual=y-candidate;
#else
            float residual=(y-mean)+(individual-candidate)/63.f;
#endif
            score[r]+=residual*residual;
        }
        applied[node]=rate;
    }

    void finish(){
#ifdef ENCODE
        paused+=rate==0;
#endif
        if(++visits!=PERIOD)return;
#if TRAIN>=6
        window();
#elif TRAIN>=4
        // Fit in offset coordinates -1, 0, +1. Clamp before division
        // so a flat or concave fit never produces an unstable quotient.
        float tilt=score[0]-score[2];
        float bend=(score[0]-score[1])+(score[2]-score[1]);
        float x=0;
        if(bend>0){
            float den=2*bend;
            x=tilt>=den ? 1 : tilt<=-den ? -1 : tilt/den;
        }else if(tilt!=0 || bend<0){
            x=tilt>0 ? 1 : -1;
        }
        rate=1.f+x*(FLOOR_RATE*.25f);
#ifdef ENCODE
        ++blocks;
        stopped+=x==-1;
        restarted+=x==1;
        doubled+=x==0;
        paused+=x!=0 && x>-1 && x<1;
        gap+=bend>0;
        normalGap+=rate;
        slopes-=tilt;
        curvature+=bend;
#endif
#else
        int next=1;
        if(score[2]<score[next])next=2;
#if FLOOR_RATE==0 || TRAIN==3
        if(score[0]<score[next])next=0;
#endif
#ifdef ENCODE
        // Fixed-state comparator, not a replay of a different policy.
        ++blocks;
        gap+=double(score[int(rate)])-score[next];
        normalGap+=double(score[1])-score[next];
        slopes+=double(score[2])-score[0];
        curvature+=double(score[2])+score[0]-2.*score[1];
#if TRAIN==3
        stopped+=next==0; // fractional selections, returns and completed reduced blocks
        restarted+=rate<1 && next!=0;
        paused+=rate<1;
#else
        stopped+=rate!=0 && next==0;
        restarted+=rate==0 && next!=0;
#endif
        doubled+=next==2;
#endif
        rate=multiplier(next);
#endif
        visits=0;
        for(float &s:score)s=0;
    }
};
static RateState rates[available];
