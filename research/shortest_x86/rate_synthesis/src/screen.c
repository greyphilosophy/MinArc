#define main original_main
#include "prefix.c"
#undef main
int main(void){
    if(fread(masks,8,32,stdin)!=32)return 2;
    return original_main();
}
