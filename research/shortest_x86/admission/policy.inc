// Called only at a delimiter, after training the original word scores.
#if PRICE || RESIZE
struct Record { U hash, time, group; };
static inline Record past[262144];
#endif
#if PRICE
U offers[512], repeats[512];
#endif
#if RESIZE
U target=4096, demand;
#endif
void complete(U id){
    ++wordClock;
    U limit=VOCAB;
    // novelty is p(unknown) times the PPM path for the word.
    // Approximate -log2(path) by the binary exponent, saturating at 63.
    Bits path={novelty/probWord[0]};
    int bits=127-(path.i>>23);
    U value=bits<=10?0:bits>63?53:bits-10;
    bool admit=true;
#if PRICE || RESIZE
    auto &last=past[(hashWord*2654435761u)>>14];
    U gap=last.time && last.hash==hashWord?wordClock-last.time:~0u;
    U group=2*((length&15)*16+value/4)+(gap<=8192);
#if PRICE
    if(gap<=8192)++repeats[last.group];
    admit=(repeats[group]+1)*value>=PRICE*(offers[group]+2);
    ++offers[group];
#endif
#if RESIZE
    if(2048<gap && gap<=8192)demand+=value;
    if(!(wordClock&4095)){
        target=demand<2400?2048:demand>5400?8192:4096;
        demand=0;
    }
    limit=target;
#endif
    last={hashWord,wordClock,group};
#endif
    if(!id && length<=24 && admit){
        if(countWords<limit)id=++countWords;
        else{
            id=1+(slot++%limit);
#if COMPARE
            U alt=1+((id-1)^(limit/2));
            auto &a=vocab[id], &b=vocab[alt];
            // Compare (value+1)*uses/(age+64) without rounding ratios.
            if((1ull+b.value)*b.uses*(wordClock-a.stamp+64) <
               (1ull+a.value)*a.uses*(wordClock-b.stamp+64))id=alt;
#endif
#if RESIZE
            if(countWords>limit)--countWords;
#endif
        }
        auto &w=vocab[id];
        w={};
        w.length=length;
        for(U i=0;i<length;i++)w.text[i]=spelling[i];
    }
    if(id){
        auto &w=vocab[id];
        w.stamp=wordClock;
        ++w.uses;
#if COMPARE
        w.value=value;
#endif
    }
}
