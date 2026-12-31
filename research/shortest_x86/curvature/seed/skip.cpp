#include <cstdio>
#include "fork_jump.h"
#include "fork_fields.h"
int main(){
    unsigned char obj[246814];
    if(fread(obj,1,sizeof obj,stdin)!=sizeof obj)return 1;
    for(int i=0;i<18022496-8*sizeof obj;i++)putchar(0);
    int count=0;
    for(unsigned i=0;i<sizeof obj;i++){
        int p=entry(obj,i);
        if(p<0)p=field(obj,i-245639);
        if(p>=0 && p!=obj[i])return 2;
        count+=p>=0;
        for(int j=0;j<8;j++)putchar(p>=0);
    }
    return count!=1008;
}
