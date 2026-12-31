        // Paired landmarks using the existing 16-bit windows.
        Word front=0,back=0;
        Word near=(left&3)+4*((up>>6)&7);
        Word length=__builtin_ctz((left^(left>>1))|32768);
        for(Word j=0;j<6;j++){
            Word v=window((j+1)*stride-8);
            Word diff=v^(v>>1), f=diff&127;
            front=(front*16+(f?__builtin_clz(f)-24:8))&4095;
            back=(back*16+__builtin_ctz((diff>>7)|256))&4095;
            if(j>=2){
                keys[20+4*j]=front*32+near;
                keys[21+4*j]=back*32+near;
                keys[22+4*j]=front*32+length*2+(left&1);
                keys[23+4*j]=back*32+length*2+(left&1);
            }
        }
