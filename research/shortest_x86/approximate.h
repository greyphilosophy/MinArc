// Called after matchm has consumed the preceding bit. No write to the
// teacher's state. Policy 0 is the incumbent. 1 and 2 use no new state.
static inline int matchVote(int policy, int threshold){
    int j;
    if(policy<=2){
        if(len || res<threshold || !bpos || ptr<=0 || ptr>=pos)return -1;
        unsigned d=c0^((256+buf[ptr])>>(8-bpos));
        if(!d || (policy==1 && (d&(d-1))))return -1;
        j=ptr;
    }else{
        // The pointer from two bytes ago follows a matching anchor.
        j=anchor;
        if(support<threshold || j<=0 || j+3>=pos)return -1;
        int a=buf(2), b=buf(1), x=buf[j], z=buf[j+1];
        if((policy==5 || policy==6) && a==x && b!=z && b==buf[j+2])j+=3;
        else if((policy==4 || policy==6) && a!=x && b==x)j+=1;
        else if((policy==3 || policy==6) && ((a==x)!=(b==z)))j+=2;
        else return -1;
        if(c0!=((256+buf[j])>>(8-bpos)))return -1;
    }
    return (buf[j]>>(7-bpos))&1;
}
static inline unsigned adjustMatch(unsigned p,int vote,int shift){
    if(vote<0)return p;
    unsigned step=(p*(4095-p))>>(12+shift);
    return vote?p+step:p-step;
}
