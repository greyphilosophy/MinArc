        if(Word(bit)!=(left&1)){prior=length;run=0;}
        ++run;
        vertical[i%stride]=Word(bit)==((up>>7)&1)?(height<31?height+1:31):1;
#if LAND & 4
        if(learnView){
            int err=bit*65536-probability[Radius+activation*2/3];
            int step=(err+(err<0?-1024:1024))/2048;
            for(int h=0;h<128;h++)if(hidden[h]>0&&hidden[h]<8192)
                for(int j=0;j<24;j++){
                    short &w=embeddings[j][view[j]][h];
                    int u=w+(h&1?step:-step);
                    w=u< -8192?-8192:u>8192?8192:u;
                }
        }
#endif
