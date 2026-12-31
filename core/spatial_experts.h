#pragma once

// Mode 49 is the control. The new selector carries a five-bit experiment mask.
struct SpatialExperts {
    static constexpr U calibrate=1, persist=2, periodic=4, dual=8, errors=16;
    static constexpr int features=4+4+24+4;
    const U mask;
    struct History {
        U count[2]{},fast=0;
        void push(U y){
            count[y]++;
            fast=(31*fast+y*32768+16)/32;
        }
    };
    struct Track { U source=0,length=0; };
    struct Map { int bias[33]{}; };
    struct Entry { U next=0,key=0; };
    vector<Entry> last;
    Track tracks[4]{};
    vector<History> histories;
    History *cells[12]{};
    vector<Map> maps;
    int *knots[8]{};
    U misses=0,axis[2][65]{},period[2]{},samples=0;
    U fraction=0;
    History missStats[4][4096]{};
    History *errorCells[4]{};
    explicit SpatialExperts(U flags):mask(flags),
        last(mask&persist?4<<16:0), histories(mask&dual?12<<15:0),
        maps(mask&calibrate?8<<11:0){}

    // Only indices strictly below i contain decoded bits. A track is
    // continued only while both ends remain on their original rows.
    void prepare(const B *bits,U i,U stride,U *row,U *keys,U basic,int *x){
        U l=row[0],a=row[1],b=row[2];
        if(mask&persist){
            U patterns[]={keys[7],keys[25],keys[40],(l&65535)^(a*257)};
            for(int j=0;j<4;j++){
                Track &t=tracks[j];
                auto &slot=last[(j<<16)+(patterns[j]*2654435761u>>16)];
                if(!t.length||i%stride==0||t.source%stride==0){
                    t={};
                    if(slot.next && slot.key==patterns[j])t={slot.next-1,1};
                }
                slot={i+1,patterns[j]};
                if(t.length){
                    int strength=128*(32-__builtin_clz(t.length));
                    x[j]=bits[t.source]?strength:-strength;
                }
            }
        }
        if(mask&periodic){
            for(U k=0;k<2;k++){
                U lag=period[k]*(k?stride:1);
                if(lag && i>=lag+3 && (k||i%stride>=lag+3)){
                    U pos=i-lag;
                    int vote=bits[pos]?256:-256;
                    x[4+2*k]=vote;
                    if(bits[pos-1]==(l&1)&&bits[pos-2]==((l>>1)&1)&&bits[pos-3]==((l>>2)&1))
                        x[5+2*k]=vote;
                }
            }
        }
        if(mask&dual){
            const U list[]={0,1,4,5,8,20,23,26,31,32,37,60};
            for(int j=0;j<12;j++){
                auto &h=histories[(j<<15)+(keys[list[j]]*2654435761u>>17)];
                cells[j]=&h;
                U n=h.count[0]+h.count[1];
                if(n){
                    int slow=int(W(h.count[1])*1024/n)-512;
                    x[8+2*j]=slow;
                    x[9+2*j]=int(h.fast/32)-512-slow;
                }else h.fast=16384;
            }
        }
        if(mask&errors){
            U tags[]={basic+2048*(misses&1), (basic&127)+128*(misses&31),
                      (l&15)+16*(misses&255), ((a>>8)&255)+256*(misses&15)};
            for(int j=0;j<4;j++){
                auto &h=missStats[j][tags[j]];
                errorCells[j]=&h;
                int d=int(h.count[1])-int(h.count[0]);
                x[32+j]=int(int64_t(d)*512/(h.count[0]+h.count[1]+2));
            }
        }
    }
    // Interpolate signed logit corrections. Unseen tables give identity.
    int correct(int z,U near,U fine,U shape,U ink,U length,U height,U a,U b){
        if(!(mask&calibrate))return z;
        U tags[]={0,near,fine,shape,ink,length*32+height,
                  ((a>>8)^(b>>10))&2047,near+32*(mask&errors?misses&31:ink&31)};
        U bin=min(31u,U(z+4096)/256);
        fraction=z+4096-bin*256;
        // Each bias has 14 fractional bits. The interpolation weights
        // sum to 256, so the combined correction is scaled by 2^22.
        int64_t sum=0;
        for(U j=0;j<8;j++){
            int *v=maps[(j<<11)+tags[j]].bias+bin;
            knots[j]=v;
            sum+=int64_t(v[0])*(256-fraction)+int64_t(v[1])*fraction;
        }
        return clamp(z+int(sum/(65536*64)),-4096,4096);
    }
    void finish(U bit,int q){
        if(mask&calibrate){
            int error=int(bit)*65536-q;
            for(auto v:knots)for(int k=0;k<2;k++){
                int gain=k?fraction:256-fraction;
                v[k]=clamp(v[k]+error*gain/(1<<9),-2097152,2097152);
            }
        }
        if(mask&errors)for(auto h:errorCells)h->push(bit);
        if(mask&dual)for(auto h:cells)h->push(bit);
    }
    // Blank pixels use the original shortcut but still advance the
    // history of errors and the period estimator.
    void observe(const B *bits,U i,U stride,U bit,int q,bool flat){
        misses=2*misses+(bit!=U(q>=32768));
        if(mask&persist)for(auto &t:tracks){
            if(flat||!t.length||bits[t.source]!=bit)t={};
            else {t.source++;t.length++;}
        }
        if((mask&periodic)&&bit){
            // Estimate nonlocal autocorrelation peaks from previous ink.
            for(U d=4;d<=64;d++){
                if(i%stride>=d)axis[0][d]+=bits[i-d];
                if(i>=d*stride)axis[1][d]+=bits[i-d*stride];
            }
            if(++samples%512==0)for(U k=0;k<2;k++){
                auto &v=axis[k];
                int best=0;
                for(U d=5;d<64;d++){
                    int score=2*int(v[d])-int(v[d-1]+v[d+1]);
                    if(score>best){best=score;period[k]=d;}
                }
                for(auto &value:v)value=value*3/4;
            }
        }
    }
};
