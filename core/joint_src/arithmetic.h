#pragma once
// Integer decoder for a frozen mode-8 forecast with an independent
// adaptive odds multiplier followed by a static per-cell calibration.
constexpr U fittedMode=16,unit=1<<20;
static U odds(U q,U m){
    W a=W(q)*m,b=a+W(65536-q)*unit;
    return clamp(U((a*65536+b/2)/b),1u,65535u);
}
struct Calibrator {
    array<U,8> masks{};
    array<int,256> state{};
    array<U,256> multiplier{};
    U rate=0,kind=0,last=0,prior=0;
    Calibrator(){state.fill(unit);multiplier.fill(128);}
    U cell(U key)const{
        U r=0;
        for(U j=0;j<8;j++)r|=U(__builtin_parity(key&masks[j]))<<j;
        return r;
    }
    U predict(U q,U key){
        last=cell(key);
        prior=rate?odds(q,state[last]):q;
        return kind?odds(prior,multiplier[last]*(unit/128)):prior;
    }
    void update(int bit){
        int err=bit*65536-int(prior);
        int &v=state[last];
        v=clamp(v+int(rate)*err/256,int(unit/2),int(2*unit));
    }
    Bytes save()const{
        Bytes out{B(rate),B(kind)};
        for(auto m:masks){out.push_back(B(m));out.push_back(B(m>>8));}
        if(kind==2)out.resize(50);
        if(kind)for(U j=0;j<256;j++){
            if(kind==2){
                if(multiplier[j]==128)continue;
                out[18+(j>>3)]|=1u<<(j&7);
            }
            out.push_back(B(multiplier[j]-64));
        }
        return out;
    }
    void parse(Bytes &packet){
        require(packet.size()>=18);
        rate=packet[0];kind=packet[1];require(kind<=2);
        for(U j=0;j<8;j++){
            masks[j]=packet[2+j*2]+256u*packet[3+j*2];
            require(masks[j]>0 && masks[j]<32768);
        }
        U pos=kind==2?50:18;
        require(packet.size()>=pos+5);
        if(kind)for(U j=0;j<256;j++){
            if(kind==2 && !(packet[18+(j>>3)]&(1u<<(j&7))))continue;
            require(pos<packet.size() && packet[pos]<=192);
            multiplier[j]=64+packet[pos++];
            require(kind!=2 || multiplier[j]!=128);
        }
        require(packet.size()>=pos+5);
        packet.erase(packet.begin(),packet.begin()+pos);
    }
};
