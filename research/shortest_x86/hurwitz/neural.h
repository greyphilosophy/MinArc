// Post-mixer only. Never feed corrected probabilities into the teacher.
static byte decoded[18022496/8];
static unsigned index_, node_, previous_;
static unsigned predict15(unsigned p) {
    if (!node_) node_=1;
    if (node_==1) prepare(decoded,index_,previous_);
    int delta=int(votes[2*node_+1])-int(votes[2*node_]);
    if ((MINARC_HURWITZ&8) && node_==1) {
        unsigned w=coefficient[previous_];
        Fit *f=&fit[3][previous_>>4];
        int strength=32*mass(f,w)/total[f->best];
        if (w) delta+=(w&1) ? -strength : strength;
    }
    int margin=p<16384 ? p : 32767-p;
    return int(p)+margin*delta/1024;
}
static void learn15(unsigned bit) {
    node_=2*node_+bit;
    if (node_>=256) {
        unsigned x=node_-256;
        if (MINARC_HURWITZ&8) {
            byte *w=coefficient+previous_;
            int a=(*w&1)?-1-(*w>>1):*w>>1;
            int y=x&128?1:-1;
            if (a*y<3) a+=y;
            *w=a<0?-2*a-1:2*a;
            observe(&fit[3][previous_>>4],*w);
        }
        learn(decoded,index_,previous_,x);
        decoded[index_++]=x;
        previous_=x;
        node_=1;
    }
}
