// Keep the low word read by Ilog. Clear evidence after each prefix.
res &= 65535;
if(!len){
    int j=ptr;
    unsigned d=c0^((256+buf[j])>>(8-bpos));
    if(!(res>=MATCH_MIN && j>0 && j<pos && d && !(d&(d-1)))){
        // After a substituted byte, continue from its successor only
        // while the new prefix agrees. Never modify the exact pointer.
        if(!MATCH_NEXT || !resume ||
           c0!=((256+buf[resume])>>(8-bpos)))return res;
        j=resume;
    }
    res+=((buf[j]>>(7-bpos)&1)*2-1)*65536;
}
