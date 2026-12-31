#define main original
#include "prefix.c"
#undef main
int main(void){
 if(fread(knobs,4,8,stdin)!=8||fread(masks,8,32,stdin)!=32)return 2;
 if(fread(mode,1,4,stdin)!=4 || mode[3]<42 || mode[3]>46)return 3; return original();
}
