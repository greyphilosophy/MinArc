#define MINARC_CODER_ONLY
#include "pasqda/recode.cpp"
#include "pasqda/validate.cpp"

// Re-encode the bits still assigned to the original model. Check that
// skipped labels are exactly the raw bytes plus each file's zero flag.
int main(){
    Reader r[4]; Coder w[4];
    unsigned char side[4],geo[102400],pic[513216];
    if(fread(side,1,4,stdin)!=4 || fread(geo,1,sizeof geo,stdin)!=sizeof geo ||
       fread(pic,1,sizeof pic,stdin)!=sizeof pic)return 2;
    constexpr int g=18022496,p=g+8*(1+sizeof geo),end=p+8*(1+sizeof pic);
    static unsigned short trace[end];
    if(fread(trace,2,end,stdin)!=end||getchar()!=EOF)return 3;
    const char *names[]={"ref.bin","no_geo.bin","no_pic.bin","neither.bin"};
    for(int i=0;i<end;i++){
        unsigned y=trace[i]&1,group=i<g?0:i<p?1:2;
        if(group){
            int k=i-(group==1?g:p);
            unsigned b=k<8?0:(group==1?geo:pic)[k/8-1];
            if(y!=((b>>(7-k%8))&1))return 4;
        }
        for(int m=1;m<4;m++)if(!(m&group))w[m].add(trace[i]>>1,y);
    }
    for(int m=0;m<4;m++){
        if(m)w[m].finish(names[m]);
        r[m].init(names[m],side);
        for(int i=0;i<end;i++)
            if(!(m&(i<g?0:i<p?1:2))&&r[m].read(trace[i]>>1)!=(trace[i]&1))return 5;
    }
}
