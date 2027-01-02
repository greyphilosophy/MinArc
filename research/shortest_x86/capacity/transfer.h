// One irreversible contraction. Nothing depends on future bits.
static_assert(MODE==1 && !SAT_BLOCK && W>=4 && TRANSFER<=6);
constexpr int D=W/4;
constexpr U cut=(LENGTH/2/16384+1)*16384;
#if TRANSFER==4
static float student[K][256][D];
#endif
#if TRANSFER==2 || TRANSFER==3 || TRANSFER==6
// Disjoint strided groups. Fit a separate rank-one direction per group.
static void compressState(int j,int i){
    float a[W]={};
    int count=0;
    for(int t=i;t<W;t+=D){a[t]=1;count++;}
#if TRANSFER==6
    // Power iteration on the learned output columns.
    for(int iter=0;iter<6;iter++){
        float next[W]={};
        for(auto &row:weights[j]){
            float coeff=0;
            for(int t=i;t<W;t+=D)coeff+=a[t]*row[t];
            for(int t=i;t<W;t+=D)next[t]+=coeff*row[t];
        }
        float norm=0;
        for(int t=i;t<W;t+=D)norm+=next[t]*next[t];
        if(norm<1e-20f)break;
        for(int t=i;t<W;t+=D)a[t]=next[t]/__builtin_sqrtf(norm);
    }
#elif TRANSFER==3
    // Flip anti-aligned output columns before averaging states.
    for(int t=i+D;t<W;t+=D){
        float c=0;
        for(auto &row:weights[j])c+=row[i]*row[t];
        if(c<0)a[t]=-1;
    }
#endif
    float norm=0;
    for(int t=i;t<W;t+=D)norm+=a[t]*a[t];
    auto reduce=[&](float *x,bool output){
        float v=0;
        for(int t=i;t<W;t+=D)v+=a[t]*x[t];
#if TRANSFER==3
        x[i]=output?v:v/count;
#else
        x[i]=v/__builtin_sqrtf(norm);
#endif
    };
    reduce(hidden[j],false);
    for(auto &row:rows[j])reduce(row,false);
    for(auto &row:weights[j])reduce(row,true);
}
#endif

static void resizeAt(U pos){
    active=pos<cut?W:D;
#if TRANSFER==5
    // Four discrete reductions in the second quarter.
    if(pos<cut && pos>=cut/2)
        active=W-(W-D)*(1+(pos-cut/2)*3/(cut-cut/2))/4;
#endif
    if(pos!=cut)return;
#if TRANSFER==2 || TRANSFER==3 || TRANSFER==6
    for(int j=0;j<K;j++)for(int i=0;i<D;i++)compressState(j,i);
#elif TRANSFER==4
    for(int j=0;j<K;j++)for(int n=0;n<256;n++)
        for(int i=0;i<D;i++)weights[j][n][i]=student[j][n][i];
#endif
}
