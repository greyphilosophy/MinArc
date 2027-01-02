// Each physical slot owns its history. Revisit a node with the current
// hidden state and rescore only the previous output-vector step. The
// stored normal step is hypothetical even during a pause.
static_assert(MODE==1 && K==64 && BANKS==2 && W==30 && RATE64==1);
static_assert(OMIT_SLOT==47 && (TRAIN==1 || TRAIN==2));
static_assert(PERIOD>0 && (FLOOR_RATE==0 || FLOOR_RATE==1));
struct RateState {
    float normal[256][W], applied[256], score[3], rate;
    U visits;
#ifdef ENCODE
    U stopped, restarted, doubled, paused;
    double gap, normalGap, slopes, curvature;
    U blocks;
#endif

    void observe(U node,float *state,float logOdds,float individual,float mean,U y,float error){
        float direction=0;
        for(int i=0;i<W;i++){
            direction+=normal[node][i]*state[i];
            normal[node][i]=(error/64.f)*state[i];
        }
        for(int r=0;r<=2;r++){
            float candidate=logistic(logOdds+(r-applied[node])*direction);
#if TRAIN==1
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
        int next=1;
        if(score[2]<score[next])next=2;
#if FLOOR_RATE==0
        if(score[0]<score[next])next=0;
#endif
#ifdef ENCODE
        // Fixed-state comparator, not a replay of a different policy.
        ++blocks;
        gap+=double(score[int(rate)])-score[next];
        normalGap+=double(score[1])-score[next];
        slopes+=double(score[2])-score[0];
        curvature+=double(score[2])+score[0]-2.*score[1];
        stopped+=rate!=0 && next==0;
        restarted+=rate==0 && next!=0;
        doubled+=next==2;
#endif
        rate=next;
        visits=0;
        for(float &s:score)s=0;
    }
};
static RateState rates[available];
