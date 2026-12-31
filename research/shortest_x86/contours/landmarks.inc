        // Rebuild target-aligned 32-bit registers from preceding rows only.
        Word scan[8], front[8], back[8], edge[8];
        for(Word r=0;r<8;r++){
            Word lag=(r+1)*stride;
            Word v=scan[r]=(window(lag+3)<<16)|window(lag-13);
            Word diff=v^(v>>1), f=diff&4095;
            front[r]=f?__builtin_clz(f)-19:13;
            back[r]=__builtin_ctz((diff>>12)|32768);
            edge[r]=front[r]+16*back[r];
        }
        Word near=(left&3)+4*((up>>6)&7),offset=28;
        Word basic=(left&7)+8*((up>>5)&31)+256*((two>>6)&7);
        static Word run,prior,vertical[65536];
        Word length=run<32?run:31,height=vertical[i%stride];
        auto push=[&](Word key){keys[offset++]=key;};
#if LAND & 1
        for(int j=0;j<3;j++){
            Word joint=edge[j]+256*edge[j+1];
            push(joint*4+(left&3));push(joint*32+near);
            push(edge[j]+256*basic);push(edge[j]+256*length+8192*(left&1));
        }
        for(Word v:{front[0],back[0],edge[0]}){
            push(v+256*(length+32*prior+1024*(left&1)));
            push(v+256*(height+32*near));
            push(v+256*(length+32*near));
            push(v+256*(prior+32*near));
        }
        for(int dx=-3;dx<=2;dx++){
            Word key=left&7;
            for(int j=0;j<6;j+=2){
                Word bits=((scan[j]>>(11+dx))&7)+8*((scan[j+1]>>(11+dx))&7);
                key=key*5+patch::distance(bits);
            }
            push(key*32+near);push(key*2048+basic);
        }
        for(int j=0;j<6;j++){
            Word v=0;
            for(int r=1;r<=8;r++)
                v=v*2+((scan[r-1]>>(12+(j<3?1:-1)*((j%3+1)*r/3)))&1);
            push(v*2048+basic);push(v*256+edge[0]);
        }
#endif
#if LAND & 2
        for(int j=0;j<4;j++){
            Word f=front[j]+16*front[j+1]+256*front[j+2];
            Word b=back[j]+16*back[j+1]+256*back[j+2];
            push(f*32+near);push(b*32+near);
            push(f*64+length*2+(left&1));push(b*64+length*2+(left&1));
            push((edge[j]*256+edge[j+2])*32+near);
            push((edge[j]*256+edge[j+2])*32+height);
        }
#endif
#if LAND & 4
        Word view[24];
        for(int j=0;j<8;j++){
            Word v=0;
            for(Word row:scan)v=2*v+((row>>(8+j))&1);
            view[j]=v;view[8+j]=(scan[j]>>4)&255;view[16+j]=(scan[j]>>12)&255;
        }
        static short embeddings[24][256][128];
        int hidden[128],activation=0;
        if(!i){
            Word seed=1;
            for(auto &tab:embeddings)for(auto &row:tab)for(auto &v:row){
                seed=1664525*seed+1013904223;
                v=int(seed>>24)-128;
            }
        }
        bool learnView=(left|up|two)!=0;
        if(learnView)for(int h=0;h<128;h++){
            int z=0;
            for(int j=0;j<24;j++)z+=embeddings[j][view[j]][h];
            hidden[h]=z;
            activation+=(h&1?1:-1)*(z<0?0:z>8192?8192:z);
        }
        activation/=128;
        activation=activation>2048?2048:activation< -2048?-2048:activation;
#endif
