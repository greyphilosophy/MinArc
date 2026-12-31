#pragma once

// Complement the component dictionary with translation-invariant fragments.
// Anchor at the target column. A sample is a visible prefix and one label,
// so even the first run of a symbol can teach the next occurrence.
struct PartialShapes {
    static constexpr int features=12, capacity=64;
    struct Fragment {
        W head, tail, stem;
        U left, bit;
    };
    struct Bucket {
        Fragment items[capacity];
        U size=0, next=0;
    };
    struct Trust {
        U correct=0, wrong=0;
        int scale(int vote) const {
            return int(int64_t(vote)*(int(correct)-int(wrong))/(correct+wrong+4));
        }
        void observe(bool hit){
            ++(hit?correct:wrong);
            if(correct+wrong>=256){correct/=2;wrong/=2;}
        }
    };
    vector<unique_ptr<Bucket>> index=vector<unique_ptr<Bucket>>(11776);
    Bucket *bucket=nullptr;
    Fragment sample{};
    Trust trust[4][2][8][2]{};
    Trust *pending[4]{};
    bool predicted[4]{};
    U hits=0,votes=0,early=0,detached=0,adapted=0,additional=0;

    // rows[r] has the bit directly above at offset 12. Suppress bits
    // outside this scanline, including on the two-byte minimum stride.
    void prepare(const U *rows,U x,U width,int *out,bool covered=false){
        bucket=nullptr;
        U left=rows[0]&((1u<<min(12u,x))-1);
        U valid=((1u<<(7+min(x,6u)))-1)&~((1u<<(7-min(7u,width-x)))-1);
        U lines[8]{},ink=0;
        W head=0,tail=0,stem=0;
        for(int r=0;r<8;r++){
            U row=lines[r]=((rows[r+1]>>6)&valid);
            ink|=row;
            W &half=r<4?head:tail;
            half=(half<<13)|row;
            stem=(stem<<7)|((row>>3)&127);
        }
        if(!(ink|left))return;
        // A blank band under a nearby fragment can precede a detached
        // dot/accent. Index the offset and silhouette above the gap.
        int gap=0;
        while(gap<8 && !lines[gap])gap++;
        bool separate=gap>0 && gap<8;
        U key=(left&15)+16*((lines[0]>>3)&127)+2048*((lines[1]>>5)&3);
        if(separate)key=8192+512*(gap-1)+8*((lines[gap]>>3)&63)+(left&7);
        auto &ptr=index[key];
        if(!ptr)ptr=make_unique<Bucket>();
        bucket=ptr.get();
        sample={head,tail,stem,left,0};
        if(!bucket->size)return;
        int nearest[4][2]={{32,32},{32,32},{32,32},{32,32}};
        U count[4][2]={{1,1},{1,1},{1,1},{1,1}};
        for(U j=0;j<bucket->size;j++){
            const auto &s=bucket->items[j];
            int l=__builtin_popcount(left^s.left);
            int h=__builtin_popcountll(head^s.head);
            int t=__builtin_popcountll(tail^s.tail);
            int v=__builtin_popcountll(stem^s.stem);
            int d[]={2*l+h, l+v, l+h+t, 2*l+v+h};
            for(int k=0;k<4;k++){
                int cost=d[k];
                nearest[k][s.bit]=min(nearest[k][s.bit],cost);
                count[k][s.bit]+=(1u<<18)>>min(19,k<2?cost:cost/2);
            }
        }
        hits++;
        bool signal=false,adjusted=false;
        for(int k=0;k<4;k++){
            int vote=image::Dictionary::lg(count[k][1])-image::Dictionary::lg(count[k][0]);
            int delta=nearest[k][0]-nearest[k][1];
            out[3*k]=4*vote;
            out[3*k+1]=16*delta;
            bool positive=vote>0;
            predicted[k]=positive;
            auto &cell=trust[k][separate][min(7,abs(vote)/16)][positive];
            pending[k]=vote?&cell:nullptr;
            out[3*k+2]=cell.scale(4*vote);
            signal|=vote!=0 || delta!=0;
            adjusted|=out[3*k+2]!=0;
        }
        if(signal){
            votes++;
            if(!covered)additional++;
            if(!lines[1]&&!lines[2]&&(lines[0]||left))early++;
            if(separate)detached++;
            if(adjusted)adapted++;
        }
    }
    void finish(U bit){
        if(!bucket)return;
        if(bucket->size)for(int k=0;k<4;k++)
            if(pending[k])pending[k]->observe(predicted[k]==bool(bit));
        sample.bit=bit;
        bucket->items[bucket->next]=sample;
        bucket->next=(bucket->next+1)%capacity;
        bucket->size=min<U>(capacity,bucket->size+1);
    }
};
