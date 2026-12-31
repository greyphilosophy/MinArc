// Re-encode source with an imported ZPAQL probability model, not an
// imported arithmetic stream. Accept only the pinned model via inclusion.py.
#include "libzpaq.h"
#include <cstdio>
#include <cstdlib>
#include <fstream>
#include <iterator>
#include <string>
namespace libzpaq {
void error(const char* message) { std::fprintf(stderr,"%s\n",message); std::exit(2); }
}
struct Input: libzpaq::Reader { int get() override {return std::getchar();} };
struct Output: libzpaq::Writer {
    void put(int c) override {if(std::putchar(c)==EOF) std::exit(3);}
};
int main(int argc,char** argv){
    if(argc!=2) return 1;
    std::ifstream in("model",std::ios::binary);
    std::string h((std::istreambuf_iterator<char>(in)),{});
    if(h.size()!=325 || (unsigned char)h[0]!=67 || h[1]!=1) return 4;
    Input src;
    Output dest;
    libzpaq::Compressor c;
    c.setOutput(&dest);
    c.writeTag();
    c.startBlock(h.data());
    c.startSegment("d.cpp",argv[1]);
    c.setInput(&src);
    c.setVerify(true);
    c.compress();
    c.endSegmentChecksum();
    c.endBlock();
    return std::ferror(stdin) || std::fflush(stdout);
}
