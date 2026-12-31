// Included in Expert. All rows and recurrent state start at zero.
struct Vector { float v[WIDTH]; };
static inline Vector inputRows[131328], outputs[256];
Vector state, delta;
U position, bitNode, history;
float prediction;
static float squash(float x){return x/(1.f+__builtin_fabsf(x));}
static float inner(const Vector &a,const Vector &b){
    float x=0;
    for(int i=0;i<WIDTH;i++)x+=a.v[i]*b.v[i];
    return x;
}
static float power(float z){
    z=z>12?12:z< -16?-16:z;
    Bits x;
    x.i=0x3f800000+int(z*8388608.f);
    return x.f;
}
static void adjust(Vector &w,Vector &grad,const Vector &h,float error,float rate){
    for(int i=0;i<WIDTH;i++){
        grad.v[i]+=w.v[i]*error;
        w.v[i]+=rate*error*h.v[i];
    }
}
static void tree(float *a){
    for(int i=255;i;i--)a[i]=a[2*i]+a[2*i+1];
}
static float odds(const float *a,U node){
    float p=a[2*node+1]/a[node];
    U q=U(p*4096);
    return stretchOdds(q<4096?q:4095);
}
U key(U k){
    if(!k)return history&255;
    return 256+(k-1)*65536+(((k==1?history&65535:history)*2654435761u)>>16);
}

#if NEIGHBORS
struct Point { signed char x[WIDTH]; U time, next; };
static inline Point recent[256][NEIGHBORS];
U cursor[256];
Point query;
float recallMass[512];
void retrieve(){
    float norm=inner(state,state)+1e-16f;
    asm("sqrtss %1,%0":"=x"(norm):"x"(norm));
    for(int j=0;j<WIDTH;j++)query.x[j]=int(state.v[j]*(127.f/norm));
    for(int i=256;i<512;i++)recallMass[i]=.1f*ppm.mass[i]+1.e-20f;
    int scores[NEIGHBORS],best=-1000000;
    Point *bucket=recent[history&255];
    for(int i=0;i<NEIGHBORS;i++){
        auto &s=bucket[i];
        if(!s.time)continue;
        int value=-80*(32-__builtin_clz(position-s.time+1));
        for(int j=0;j<WIDTH;j++)value+=int(s.x[j])*int(query.x[j]);
        scores[i]=value;
        if(value>best)best=value;
    }
    for(int i=0;i<NEIGHBORS;i++)if(bucket[i].time){
        unsigned d=(best-scores[i])/BAND;
        if(d<31)recallMass[256+bucket[i].next]+=1.f/(1u<<d);
    }
    tree(recallMass);
}
#endif

#if VOCAB
// A bounded vocabulary of completed words. Slot zero represents a new word.
// History embeddings are keyed by content so recycling a slot cannot change
// the identity of a previously observed word in a context.
struct Lexeme { unsigned char text[24]; U length, stamp; Vector weights; float bias; };
static inline Lexeme vocab[VOCAB+1];
static inline Vector contexts[3][8192];
Vector thought;
U previousWord, olderWord, wordClock, countWords, length, hashWord, slot;
unsigned char spelling[24];
float probWord[VOCAB+1], wordMass[512], novelty, ageBonus[32];
static bool letter(U c){return (c|32u)-97u<26 || c>=128;}
U contextKey(U j){
    U k=j==0?previousWord:j==1?olderWord:previousWord+65537u*olderWord;
    return k*2654435761u>>19;
}
U ageOf(U j){return j?32-__builtin_clz(wordClock+1-vocab[j].stamp):0;}
void scoreWords(){
    for(int i=0;i<WIDTH;i++){
        float v=state.v[i];
        for(U j=0;j<3;j++)v+=contexts[j][contextKey(j)].v[i];
        thought.v[i]=squash(v);
    }
    float total=0;
    for(U j=0;j<=countWords;j++){
        auto &w=vocab[j];
        total+=probWord[j]=power(inner(w.weights,thought)+w.bias+ageBonus[ageOf(j)]);
    }
    for(U j=0;j<=countWords;j++)probWord[j]/=total;
    novelty=probWord[0];
}
bool matches(const Lexeme &w){
    if(length>w.length)return false;
    for(U j=0;j<length;j++)if(w.text[j]!=spelling[j])return false;
    return true;
}
void narrow(){
    if(!length)scoreWords();
    float ends=0,other=0;
    for(U i=0;i<256;i++){
        wordMass[256+i]=0;
        if(!letter(i))other+=ppm.mass[256+i];
    }
    for(U j=1;j<=countWords;j++){
        auto &w=vocab[j];
        if(!matches(w))continue;
        if(length==w.length)ends+=probWord[j];
        else wordMass[256+w.text[length]]+=probWord[j];
    }
    for(U i=0;i<256;i++){
        float base=ppm.mass[256+i];
        float v=novelty;
        if(!letter(i))v+=ends/(other+1.e-15f);
        wordMass[256+i]+=base*v+1.e-15f;
    }
    tree(wordMass);
}
void observeWord(U c){
    if(letter(c)){
        if(length<24)spelling[length]=c;
        ++length;
        hashWord=hashWord*257+c;
        novelty*=ppm.mass[256+c];
        return;
    }
    if(!length)return;
    U id=0;
    for(U j=1;j<=countWords;j++)
        if(length==vocab[j].length && matches(vocab[j])){id=j;break;}
    Vector grad{};
    for(U j=0;j<=countWords;j++){
        float e=float(j==id)-probWord[j];
        auto &w=vocab[j];
        adjust(w.weights,grad,thought,e,.125f);
        w.bias+=.125f*e;
        ageBonus[ageOf(j)]+=.015625f*e;
    }
    for(int i=0;i<WIDTH;i++){
        float s=1-__builtin_fabsf(thought.v[i]);
        for(U j=0;j<3;j++)contexts[j][contextKey(j)].v[i]+=.0625f*grad.v[i]*s*s;
    }
    ++wordClock;
    if(!id && length<=24){
        id=1+(slot++%VOCAB);
        if(countWords<VOCAB)++countWords;
        auto &w=vocab[id];
        w={};
        w.length=length;
        for(U i=0;i<length;i++)w.text[i]=spelling[i];
    }
    if(id)vocab[id].stamp=wordClock;
    olderWord=previousWord;
    previousWord=hashWord;
    hashWord=length=0;
}
#endif

void consult(U node,U file){
    bitNode=node;
    float baseline=features[0]+features[16]*.5f;
    float z=inner(state,outputs[node]);
    float multiplier=power(z);
    prediction=multiplier/(1+multiplier);
    features[18]=.25f*(z-baseline);
#if NEIGHBORS
    if(node==1)retrieve();
    features[19]=STRENGTH*(odds(recallMass,node)-baseline);
#endif
#if VOCAB
    float v=0;
    if(file<10){
        if(node==1)narrow();
        v=STRENGTH*(odds(wordMass,node)-baseline);
    }
    features[Channels-1]=v;
#endif
}

void observe(U y){
    adjust(outputs[bitNode],delta,state,float(y)-prediction,.03125f);
    U c=2*bitNode+y;
    if(c<256)return;
    c-=256;
    ++position;
#if NEIGHBORS
    query.time=position;
    query.next=c;
    U b=history&255;
    recent[b][cursor[b]++%NEIGHBORS]=query;
#endif
#if VOCAB
    if(fnu<10)observeWord(c);
#endif
    for(int i=0;i<WIDTH;i++){
        float s=1-__builtin_fabsf(state.v[i]);
        for(U j=0;j<3;j++)inputRows[key(j)].v[i]+=.015625f*s*s*delta.v[i];
    }
    history=history*256+c;
    U seed=(history&255)+1;
    for(int i=0;i<WIDTH;i++){
        seed=seed*1664525+1013904223;
        float x=.75f*state.v[i]+(int(seed>>24)-128)*.0009765625f;
        for(U j=0;j<3;j++)x+=inputRows[key(j)].v[i];
        state.v[i]=squash(x);
        delta.v[i]=0;
    }
}
