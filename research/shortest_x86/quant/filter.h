// Inputs are 15-bit probabilities. Weight units are 1/256.
template<int N> struct Quant {
    int w[N]{}, carry[N]{}, key=0, out=0;
    unsigned history=0;
    int predict(int p,int drop,int grid,int shift,int mask=N-1){
        key=(history^(p>>11))&mask;
        int low=(p<16384?p:32767-p);
        int x=(low>>drop)<<drop;
        int a=w[key]/grid;
        int delta=shift ? (a*x)/(256/grid) : (a*grid*x)/256;
        return out=p+delta;
    }
    void update(int y,int feedback,int rate){
        int e=32767*y-out+(feedback?carry[key]:0);
        int d=e/rate;
        if(feedback) carry[key]=e-d*rate;
        int v=w[key]+d;
        w[key]=v>128?128:v< -128?-128:v;
        history=2*history+y;
    }
};
