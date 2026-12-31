#pragma once
// One record per bit. Low 16 bits are the independent mode 8 forecast,
// then 15 causal feature bits, then the label. The decoder never sees
// the label until after the arithmetic split.
struct Event {
    U value;
    U q()const{return value&65535;}
    U key()const{return (value>>16)&32767;}
    U y()const{return value>>31;}
};
static U fieldsOf(const Input &i,U k,U left,int q){
    return U(i.bucket)|(i.depth<<4)|(i.match<<7)|(k<<8)|((left>>5)<<11)|((q>=32768)<<14);
}
