// Causal second stage. Template bits select cell, cache, PPM, mixer, file lanes.
template<unsigned M> struct Parsons {
    using U=unsigned;
    struct Count {
        unsigned char a,b;
        void add(U y) {
            if (a+b>=250) {a>>=1;b>>=1;}
            if(y) ++b; else ++a;
        }
    };
    struct Entry { U key; float value; };
    Count low[256],high[65536],lane[96];
    Entry cache[65536];
    float w[6],x[6],cell,h,gate[4][3],input[3],i,f,o,g,prob;
    U file=99,hist=0,k=0,bit=0;
    static float clip(float v,float lo,float hi) {return v<lo?lo:v>hi?hi:v;}
    static float ppm(Count c,float back) {
        return (c.b+back)/(1+c.a+c.b);
    }
    U forecast(U p,U id) {
        if(id!=file){file=id;hist=bit=0;cell=h=prev=0;}
        float q=(p+.5f)/4096;
        k=(hist*2654435761u)>>16;
        x[0]=1;x[1]=2*q-1;
        if(M&1) {
            input[0]=1;input[1]=x[1];input[2]=h;
            float z[4]={.5f,.75f,.5f,x[1]*.5f};
            for(U j=0;j<4;j++)for(U t=0;t<3;t++)z[j]+=gate[j][t]*input[t];
            i=clip(z[0],0,1);f=clip(z[1],0,1);o=clip(z[2],0,1);g=clip(z[3],-1,1);
            cell=clip(f*cell+i*g,-2,2);
            x[2]=h=o*clip(cell,-1,1);
        }
        if(M&2)x[3]=cache[k].key==hist?cache[k].value:0;
        if(M&4)x[4]=ppm(high[hist&65535],ppm(low[hist&255],.5f))-q;
        if(M&16)x[5]=ppm(lane[8*file+bit],.5f)-q;
        float delta=0;
        for(U j=0;j<6;j++)delta+=x[j]*((M&8)?w[j]:(j>=2?.015625f:0));
        prob=clip(q+q*(1-q)*delta,0,4095.f/4096);
        return U(prob*4096);
    }
    void learn(U y) {
        float e=y-prob;
        if(M&1) {
            // Local online update, no unrolling across earlier decisions.
            float d[4]={g*o,prev*o,clip(cell,-1,1),i*o};
            for(U j=0;j<4;j++)for(U t=0;t<3;t++)
                gate[j][t]=clip(gate[j][t]+e*.0005f*d[j]*input[t],-.5f,.5f);
            prev=cell;
        }
        if(M&2)cache[k]={hist,clip(e+.25f*((M&1)?h:x[1]),-1,1)};
        if(M&4){low[hist&255].add(y);high[hist&65535].add(y);}
        if(M&8)for(U j=0;j<6;j++)w[j]=clip(w[j]+.00025f*e*x[j],-.5f,.5f);
        if(M&16)lane[8*file+bit].add(y);
        hist=hist*2+y;bit=(bit+1)&7;
    }
    float prev;
};
