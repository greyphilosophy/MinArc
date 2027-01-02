// Rate ticks are sixteenths. Keep the old grid through the feedback
// block even when deploying a different rate. Each slot has its own clock.
int center, radius, nextRadius, allowance, previous[3];
bool feedback;

void window(){
    int s[3];
    for(int i=0;i<3;i++)s[i]=int((TRAIN>=8?1024:16)*score[i]+.5f);
    if(!feedback){
        int bend=s[0]+s[2]-2*s[1], tilt=s[2]-s[0];
        int x=center;
        nextRadius=radius;
        if(bend>4*allowance){
            if(tilt+2*bend+8*allowance<0)x+=radius;
            else if(tilt>2*bend+8*allowance)x-=radius;
            else if(tilt>=4*allowance-bend && tilt+4*allowance<=bend)
                nextRadius=(radius+1)/2;
            if(x!=center){
                if(x-2*radius>=1 && x+2*radius<=48)nextRadius=2*radius;
                else if(x-radius<1 || x+radius>48)x=center;
            }
        }
        rate=x/16.f;
        for(int i=0;i<3;i++)previous[i]=s[i];
    }else{
        int lo=s[0]-previous[0],hi=lo;
        for(int i=1;i<3;i++){
            int d=s[i]-previous[i];
            if(d<lo)lo=d;
            if(d>hi)hi=d;
        }
        bool miss=(hi-lo+1)/2>allowance;
        int x=int(rate*16);
#ifdef ENCODE
        // Completed pairs only. See dual.py for trace field names.
        ++blocks;
        stopped+=x<center;
        restarted+=x>center;
        doubled+=nextRadius>radius;
        paused+=nextRadius<radius;
        gap+=miss;
        normalGap+=x!=center && s[x<center?0:2]>=s[1];
        slopes+=allowance;
        curvature+=x;
#endif
#if TRAIN==7 || TRAIN==9
        if(miss)allowance+=9;
        else if(allowance)--allowance;
#endif
        center=x;
        radius=nextRadius;
    }
    feedback=!feedback;
}
