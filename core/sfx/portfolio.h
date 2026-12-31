// Incremental corrections on the failure-history forecast. All state is
// updated after coding and persists across arithmetic interval restarts.
namespace portfolio {
struct Corrector {
    Cell cells[1<<21];
    U word, previous, classes, errors, keys[16];
    int weights[3][512][16], votes[16], *selected[3];
    Cell *active[16];
    int count;
    void start(const B *p,U pos){
        U a=p[-1],b=p[-2],c=p[-3],u=a|32;
        if(u>=97 && u<=122)word=word*263+u;
        else if(word){previous=word;word=0;}
        classes=classes*8+((a>>5)&7);
        keys[0]=word; keys[1]=previous*271+word;
        keys[2]=classes; keys[3]=errors*256+a;
        U h=0;
        for(int j=1,k=4;j<=32;j++){
            h=h*257+p[-j];
            if(j<=3 || j==4 || j==6 || j==9 || j==16 || j==32)keys[k++]=h;
        }
        // The repeated lag-108 XOR program reduces to lag 216 over zero padding.
        constexpr int lag=MAB_RESIDUAL_LAG;
        U residual=a^(pos>=lag+1?p[-lag-1]:0);
        keys[12]=a+256*p[-5]+65536*p[-9];
        keys[13]=b+256*c+65536*(classes&255);
        keys[14]=pos>=217?residual+256*p[-216]+65536*p[-217]:a;
        keys[15]=pos>=432?p[-216]+256*p[-432]+65536*p[-215]:b;
    }
    void predict(int *scores,U pre,int k,const B *p,U pos){
        if(!k)start(p,pos);
        count=CAUSAL==2?4:CAUSAL==3?12:16;
        for(int i=0;i<count;i++){
            U hash=hash32(keys[i]+U(i)*2654435769u+pre*2718281);
            auto &r=cells[((i/4)<<19)+(hash>>13)];
            if(r.tag!=uint16_t(hash))r={uint16_t(hash),{0,0}};
            active[i]=&r;
            int v=logs[r.count[1]]-logs[r.count[0]];
            votes[i]=v+(i>=4 && (!r.count[0] || !r.count[1]) ? (v>0?16:v<0?-16:0) : 0);
        }
        for(int s=1;s<CAUSAL && s<=3;s++){
            auto w=selected[s-1]=&weights[s-1][s==1?k*32+(errors&31):pre+256*(p[-1]>=128)][0];
            int sum=0;
            for(int i=s==1?0:s==2?4:12;i<(s==1?4:s==2?12:16);i++)sum+=w[i]*votes[i];
            scores[s]=clipScore(scores[s-1]+(sum>>12));
        }
        if constexpr(CAUSAL>=4){
            // Two five-input text calibrations from the historical adapter.
            // Use the four new probes and the preceding mixed forecast.
            int a=prob[4096+votes[12]*16],b=prob[4096+votes[13]*16];
            int c=prob[4096+votes[14]*16],d=prob[4096+votes[15]*16];
            int e=prob[4096+scores[3]];
            int sk=(6*a+6*b+3*c+2*d+2*e+9)/19;
            int rh=(7*a+5*b+3*c+2*d+2*e+9)/19;
            int blend=(sk+rh+1)/2;
            int correction=4*(log64(1+2*blend)-log64(1+2*(65536-blend)));
            scores[3]=clipScore(scores[3]+((correction-scores[3])>>9));
        }
    }
    void learn(const int *scores,int bit){
        errors=((errors<<1)|(bit!=(scores[1]>=0)))&255;
        for(int i=0;i<count;i++){
            int stage=i<4?1:i<12?2:3;
            int err=bit*65536-prob[4096+scores[stage]];
            moveWeight(selected[stage-1][i],scaled(err*votes[i],16));
            active[i]->update(bit);
        }
    }
};
static Corrector extra;
}
