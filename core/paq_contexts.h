#pragma once
// Independent models for OCP1. All state is private to one member.
struct CloneGraph {
    struct Node { U next[2]; U count[2]; };
    vector<Node> nodes;
    U state=0;
    CloneGraph(){
        nodes.reserve(1<<18);
        for(U i=0;i<256;i++)nodes.push_back({{2*i%256,(2*i+1)%256},{1,1}});
    }
    int predict() const {
        auto &n=nodes[state];
        return logs[min(255u,n.count[1])]-logs[min(255u,n.count[0])];
    }
    void observe(int bit,U threshold=8,U decay=256){
        auto &from=nodes[state];
        U dest=from.next[bit], visits=from.count[bit];
        auto &to=nodes[dest];
        U total=to.count[0]+to.count[1];
        // Split a well-supported inbound edge off a shared successor.
        if(state!=dest && visits>=threshold && total>=visits+2*threshold
           && nodes.size()<(1u<<18)){
            Node copy=to;
            for(int k=0;k<2;k++){
                copy.count[k]=min(to.count[k]-1,to.count[k]*visits/total);
                to.count[k]-=copy.count[k];
                copy.count[k]=max(1u,copy.count[k]);
            }
            dest=from.next[bit]=nodes.size();
            nodes.push_back(copy);
        }
        if(++from.count[bit]>=decay)
            for(auto &n:from.count)n=(n+1)/2;
        state=dest;
    }
};

struct PaqContexts {
    static constexpr int K=16;
    CloneGraph graph;
    vector<Cell> table=vector<Cell>(1<<22);
    struct Group { U closer=0, name=0, field=0; } stack[64];
    U level=0, escapes=0, field=0, line=0, chart[256]{}, follow[65536]{};
    U distance[129]{}, keys[K-1]{}, previous=0;
    int weights[512][K]{}, x[K]{};
    int *rows[3]{};
    Cell *cells[K-1]{};

    void start(const B *p,U i,U h,U word,U prev,U classes){
        U pos=i-pad,a=p[-1],b=p[-2],c=p[-3];
        if(pos){
            auto &top=stack[level];
            if(top.closer==34){
                if(a==34 && !(escapes&1))--level;
            }else if(level && a==top.closer)--level;
            else if(a==',' || a==';')++top.field;
            else if(level<63){
                U end=a=='('?')':a=='['?']':a=='{'?'}':a=='<'?'>':a==34?34:0;
                if(end)stack[++level]={end,prev,0};
            }
            escapes=a==92?escapes+1:0;
            if(a==10)field=line=0;
            else if(a==9 || a==',' || a=='|'){++field;line=0;}
            else ++line;
            chart[b]=chart[b]*256+a;
            U &f=follow[b+256*c];
            f=f*256+a;
        }
        // Rank lags by exponentially smoothed absolute error. The padding
        // permits reading the current and preceding samples in each selected column.
        U lag=1;
        for(U l=1;l<=128 && l<pos;l++){
            U &e=distance[l];
            U delta=abs(int(a)-int(p[-1-int(l)]));
            e=pos==l+1?32*delta:e-(e>>5)+delta;
            if(pos>=l+32 && e<distance[lag])lag=l;
        }
        U north=p[-int(lag)], nw=p[-1-int(lag)];
        U slope=(2*a-b)&255, plane=(a+north-nw)&255;
        U indirect=follow[h&65535];
        auto &g=stack[level];
        U group=g.closer+256*g.field;
        U features[K-1]={
            group+a*65536,group+g.name*271+word,level+256*(classes&4095),
            field+257*line+65537*a,field*257+word,
            chart[a], (chart[a]&65535)+65536*a, indirect, (indirect&255)+256*(h&65535),
            north+lag*256,plane+256*((a-nw)&255),slope+256*((a-b)&255),
            h&0x80808080u, (h&0xf0f0f0f0u)^previous, (a+256*c+65536*p[-5])
        };
        for(U j=0;j<K-1;j++)keys[j]=hash32(features[j]+j*0x9e3779b9u);
        previous=(previous<<4)|(a>>4);
    }
    int forecast(int base,int q,const int *,U pre,int depth,int k,bool active){
        rows[0]=weights[k];
        rows[1]=weights[8+pre];
        rows[2]=weights[264+depth+8*active+16*(q>>13)];
        x[K-1]=graph.predict();
        for(int j=0;j<K-1;j++){
            U id=keys[j]+pre*0x85ebca6bu;
            auto &r=table[id>>10];
            if(r.tag!=uint16_t(id))r={uint16_t(id),{0,0}};
            cells[j]=&r;
            x[j]=logs[r.count[1]]-logs[r.count[0]];
        }
        int correction=0;
        for(auto row:rows)for(int j=0;j<K;j++)correction+=row[j]*x[j];
        return prob[4096+clamp(base+(correction>>12),-4096,4096)];
    }
    void update(int bit,int q,int){
        for(int j=0;j<K;j++){
            int step=((bit*65536-q)*x[j]+32768)>>16;
            for(auto row:rows)row[j]=clamp(row[j]+step,-16384,16384);
        }
        for(auto r:cells)r->update(bit);
        graph.observe(bit);
    }
};
