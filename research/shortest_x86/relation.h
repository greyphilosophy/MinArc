// A side-information-free correction of the frozen round 11 probability.
// All persistent state starts at zero. One instance per coded stream.
struct Relation {
    using U=unsigned;
    using B=unsigned char;
    U tail[1<<17],pos,bit,symbol,pred,active,guess,errors,second,key;
    B text[2252812];
    int bias[1024];

    static U kind(U x){
        return x-48<10?1:x-65<26?2:x-97<26?3:x<=32?4:5;
    }
    void next(U mode){
        active=0;
        if(pos<9)return;
        U hash=0;
        for(U j=1;j<=6;j++){
            U a=text[pos-j], b=text[pos-j-1];
            U v=mode==1?text[pos-j-2]:
                mode==2?(kind(a)==1?256:a):
                mode==3?B(a-b):
                (kind(a)*256+(j<=2?a:0)+(j<=4?512*B(a-b):0));
            hash=hash*521+v;
        }
        U &slot=tail[(hash*2654435769u)>>15];
        U ref=slot;
        slot=pos;
        if(!ref)return;
        if(mode==1){
            // An exact six-byte anchor ends two symbols before this point.
            // Bridge one substitution or a one-symbol insertion/deletion.
            if(ref+1>=pos)return;
            for(U j=3;j<=8;j++)if(text[pos-j]!=text[ref-j])return;
            U a=text[pos-2], b=text[pos-1], x=text[ref-2], y=text[ref-1];
            if(a==x && b==text[ref] && b!=y){ref++;active=2;}
            else if(b==x && a!=x){ref--;active=3;}
            else if((a==x) != (b==y))active=1;
            else return;
        }else active=1;
        pred=text[ref];
        if(mode==3)pred=B(pred+text[pos-1]-text[ref-1]);
    }
    U forecast(U p,U mode,U rate){
        guess=p>>11;
        if(mode==4){
            // Errors relative to the base, plus errors of a repeat-error forecast.
            key=(errors&31)*32+(second&7)*4+((guess?4095-p:p)>>9);
        }else{
            if(!bit)next(mode);
            if(!active || symbol!=(pred>>(8-bit))){key=1024;return p;}
            key=(active-1)*256+bit*32+(p>>8)*2+((pred>>(7-bit))&1);
        }
        int z=bias[key]/(1<<rate);
        z=z>128?128:z< -128?-128:z;
        // Scale by local variance to keep even extreme probabilities legal.
        return p+int(p*(4095-p))*z/1048576;
    }
    void learn(U p,U y,U mode){
        if(key<1024){
            int &w=bias[key];
            w+=int(y)*4096-int(p);
            w=w>1048576?1048576:w< -1048576?-1048576:w;
        }
        if(mode==4){
            U miss=guess^y;
            second=2*second+(miss^(errors&1));
            errors=2*errors+miss;
        }else{
            symbol=2*symbol+y;
            if(++bit==8){text[pos++]=symbol;symbol=bit=0;}
        }
    }
};
