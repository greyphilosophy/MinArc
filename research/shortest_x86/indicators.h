// Causal residual calibration after the heavyweight Expert. One state per
// file. No libm, clocks, training tables or external history.
struct Indicators {
    using U=unsigned;
    U file=255,index=0;
    float residuals[32]{},sum=0,squares=0,fast=0,slow=0,signal=0;
    float up=0,down=0,mean=0,variance=.001f;
    float wealth=.5f,base=0,alternative=0;
    static float clip(float x,float lo,float hi){return x<lo?lo:x>hi?hi:x;}
    U forecast(U p,U id,U mask){
        if(!mask)return p;
        if(id!=file){
            index=0; sum=squares=fast=slow=signal=up=down=mean=0;
            variance=.001f;wealth=.5f;file=id;
        }
        base=(p+.5f)/4096;
        float z=0;
        if((mask&1)&&index>=32){
            // Two standard deviations, with the last innovation included
            // in the window. Fade a surprise by reducing confidence.
            float d=residuals[(index-1)&31]-sum/32;
            if(d*d>4*(squares/32-(sum/32)*(sum/32)))z+=(.5f-base)*.125f;
        }
        if(mask&2)z+=(fast-slow-signal)*.25f;
        if(mask&4)z+=(up-down)/(.01f+up+down)*.015625f;
        if(mask&8)z+=mean;
        if(!(mask&15))z=(.5f-base)*.125f;
        alternative=clip(base+base*(1-base)*z,.5f/4096,4095.5f/4096);
        // Full proportional wagers under equal payoff odds. The two
        // experts share a small fixed fraction after settlement.
        float q=(mask&16)?base+wealth*(alternative-base):alternative;
        return U(q*4096);
    }
    void learn(U y,U mask){
        if(!mask)return;
        float e=float(y)-base;
        if(mask&1){
            float &slot=residuals[index&31], old=index<32?0:slot;
            sum+=e-old;squares+=e*e-old*old;slot=e;++index;
        }
        if(mask&2){
            fast+=(e-fast)*(2.f/13);slow+=(e-slow)*(2.f/27);
            signal+=(fast-slow-signal)*.2f;
        }
        if(mask&4){
            up+=((e>0?e:0)-up)/14;
            down+=((e<0?-e:0)-down)/14;
        }
        if(mask&8){
            float prior=variance+.000001f;
            float gain=prior/(prior+.125f);
            mean+=gain*(e-mean);
            variance=(1-gain)*prior;
        }
        if(mask&16){
            float a=wealth*(y?alternative:1-alternative);
            float b=(1-wealth)*(y?base:1-base);
            wealth=(a/(a+b))*(1023.f/1024)+1.f/2048;
        }
    }
};
