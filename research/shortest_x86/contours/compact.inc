        // Compact landmarks. Read the distance to the next older
        // transition in each existing 16-bit horizontal history.
        Word track=0;
        for(Word j=0;j<6;j++){
            Word v=window((j+1)*stride-8);
            Word d=__builtin_ctz(((v^(v>>1))>>7)|256);
            track=(track*16+d)&4095;
            keys[28+j]=(track<<8)+keys[8];
#if LAND & 16
            keys[34+j]=track*2048+keys[6];
            keys[40+j]=(track<<6)+(left&63);
#endif
        }
