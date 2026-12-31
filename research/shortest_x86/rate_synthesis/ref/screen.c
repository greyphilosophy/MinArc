#define main original_main
#include "prefix.c"
#undef main
int main(void){
    if(fread(knobs,4,3,stdin)!=3||fread(masks,8,32,stdin)!=32)return 2;
    return original_main();
}
