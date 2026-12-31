#pragma once
// Landmark distances from completed rows. All contexts share the
// existing causal shift registers, including their raster-edge convention.
struct Contour {
    static constexpr int F=72;
    vector<Pair> mem;
    Pair* cells[F]{};
    explicit Contour(int count):mem(count<<16){}
    void prepare(const U *rows,U basic,U near,U length,U height,U previous,int *out,const int *logit){
        U l=rows[0],n=0;
        auto push=[&](U key){
            U j=n++;
            auto &p=mem[(j<<16)+(key*2654435761u>>16)];
            cells[j]=&p;
            out[j]=logit[p.count[1]]-logit[p.count[0]];
        };
        U edges[6],front[6],back[6];
        for(int j=0;j<6;j++){
            U r=rows[j+1],e=r^(r>>1);
            U f=e&4095;
            front[j]=f?12-(31-__builtin_clz(f)):13;
            back[j]=min(15,__builtin_ctz((e>>12)|32768));
            edges[j]=front[j]+16*back[j];
        }
        // Adjacent edge pairs and alignment with horizontal runs.
        for(int j=0;j<3;j++){
            U joint=edges[j]+256*edges[j+1];
            push(joint*4+(l&3));push(joint*32+near);
            push(edges[j]+256*basic);
            push(edges[j]+256*length+8192*(l&1));
        }
        for(int j=0;j<3;j++){
            U v=j==0?front[0]:j==1?back[0]:edges[0];
            push(v+256*(length+32*min(previous,31u)+1024*(l&1)));
            push(v+256*(height+32*near));
            push(v+256*(length+32*near));
            push(v+256*(previous%32+32*near));
        }
        // Coarse silhouettes. The base-five rolling hash intentionally
        // allows collisions between dense tiles (counts range from 0 to 6).
        for(int dx=-3;dx<=2;dx++){
            U key=l&7;
            for(int y=1;y<=6;y+=2){
                U bits=((rows[y]>>(11+dx))&7)+8*((rows[y+1]>>(11+dx))&7);
                key=key*5+__builtin_popcount(bits);
            }
            push(key*32+near);push(key*2048+basic);
        }
        // Six sloping eight-pixel paths.
        for(int j=0;j<6;j++){
            U v=0;
            for(int r=1;r<=8;r++){
                int off=12+(j<3?1:-1)*((j%3+1)*r/3);
                v=v*2+((rows[r]>>off)&1);
            }
            push(v*2048+basic);push(v*256+edges[0]);
        }
        if(mem.size()==(48u<<16))return;
        // Three-row endpoint trajectories and skip-row comparisons.
        for(int j=0;j<4;j++){
            U f=front[j]+16*front[j+1]+256*front[j+2];
            U b=back[j]+16*back[j+1]+256*back[j+2];
            push(f*32+near);push(b*32+near);
            push(f*64+length*2+(l&1));push(b*64+length*2+(l&1));
            push((edges[j]*256+edges[j+2])*32+near);
            push((edges[j]*256+edges[j+2])*32+height);
        }
    }
    void finish(U y){
        for(auto cell:cells)if(cell){
            auto &v=cell->count;
            if(v[y]<255)++v[y];
            if(v[1-y]>5)v[1-y]=3+v[1-y]/2;
        }
    }
};
