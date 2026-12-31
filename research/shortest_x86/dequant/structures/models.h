// Fragments inserted inside the existing causal learner. The updater runs
// after observing the bit. Each projection uses the previous factors.
    static float clip4(float x) { return x<-4?-4:x>4?4:x; }
#if LOW
    float left[256], right[256];
    U lx,ly;
#endif
#if TRAIN
    // Two-dimensional internal bonds. The first and last cores are
    // represented as deviations from two fixed signed boundary vectors.
    float coreA[64][2], coreB[32][2][2], coreC[64][2];
    U tx,ty,tz;
    float a[2],c[2],bc[2],ab[2];
#endif
#if BORN
    float re[256],im[256],phase;
    U state;
#endif
// --score--
#if LOW
    lx=LOW==1?prefix:LOW==2?votes:(hist&255);
    ly=LOW==1?confidence:LOW==2?prefix:(fails&255);
    z+=left[lx]*(1+right[ly]);
#endif
#if TRAIN
    tx=TRAIN==1?(hist&63):TRAIN==2?(votes&63):(fails&63);
    ty=TRAIN==1?(order&31):TRAIN==2?(confidence&31):(order&31);
    tz=TRAIN==1?(fails&63):TRAIN==2?(prefix&63):((hist>>8)&63);
    a[0]=coreA[tx][0]+1; a[1]=coreA[tx][1]+(tx&1?1:-1);
    c[0]=coreC[tz][0]+1; c[1]=coreC[tz][1]+(tz&1?1:-1);
    for(U j=0;j<2;j++){
        bc[j]=coreB[ty][j][0]*c[0]+coreB[ty][j][1]*c[1];
        ab[j]=a[0]*coreB[ty][0][j]+a[1]*coreB[ty][1][j];
        z+=a[j]*bc[j];
    }
#endif
// --odds--
#if BORN
    // Relative amplitudes (1+i*phase) +/- (re+i*im). The floor makes
    // either outcome possible even at perfect destructive interference.
    state=BORN==1?votes:BORN==2?prefix:(hist&255);
    phase=(BORN==1?guess:BORN==2?(fails&1):(order&1))?1.f:-1.f;
    float r=re[state],s=im[state];
    float pos=(1+r)*(1+r)+(phase+s)*(phase+s)+.25f;
    float neg=(1-r)*(1-r)+(phase-s)*(phase-s)+.25f;
    prob=x*pos/(x*pos+(8191-2*p)*neg);
#endif
// --learn--
#if LOW
    float u=left[lx],v=right[ly];
    float g=(float(y)-prob)*(LOW==3?1.f/1024:1.f/256);
    left[lx]=clip4(u+g*(1+v));
    right[ly]=clip4(v+g*u);
#endif
#if TRAIN
    float h=(float(y)-prob)*(TRAIN==3?1.f/4096:1.f/1024);
    for(U j=0;j<2;j++){
        coreA[tx][j]=clip4(coreA[tx][j]+h*bc[j]);
        coreC[tz][j]=clip4(coreC[tz][j]+h*ab[j]);
        for(U k=0;k<2;k++)
            coreB[ty][j][k]=clip4(coreB[ty][j][k]+h*a[j]*c[k]);
    }
#endif
#if BORN
    float update=(float(y)-prob)*(BORN==3?1.f/4096:1.f/1024);
    re[state]=clip4(re[state]+update);
    im[state]=clip4(im[state]+phase*update);
#endif
