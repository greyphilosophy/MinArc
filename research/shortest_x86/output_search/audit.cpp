// Separate forward shortest path oracle. No synthesized packet or suffix costs.
#include <algorithm>
#include <cstdint>
#include <iostream>
#include <vector>
using namespace std;

int main() {
    int n, configs;
    if (!(cin >> n >> configs) || n < 1 || n >= (1<<24) || configs < 1) return 1;
    vector<int> source(n,-1), buckets(1<<22,-1);
    vector<unsigned char> data(n);
    if (cin.get()!='\n' || !cin.read(reinterpret_cast<char*>(data.data()), n)) return 2;
    for (int i=0; i+4<=n; ++i) {
        uint32_t word = data[i]*16974593u + data[i+1]*66049u + data[i+2]*257u + data[i+3];
        int key = (word*2654435761u) >> 10;
        source[i] = buckets[key];
        buckets[key] = i;
    }
    for (int r=0; r<configs; ++r) {
        int mask, lit, split, compact, price;
        if (!(cin >> mask >> lit >> split >> compact >> price) ||
            lit<8 || lit>=split || split>248 || mask<0 || mask>3) return 3;
        vector<int> d(n+1,3*n);
        d[0]=0;
        for (int i=0; i<n; ++i) {
            for (int j=i+1; j<=min(n,i+lit); ++j)
                d[j]=min(d[j],d[i]+1+j-i);
            if ((mask&1) && i+2<n) {
                int step=data[i+1]-data[i];
                for (int k=2; k<min(n-i,split-lit+2); ++k) {
                    if ((data[i]+step*k+65536)%256 != data[i+k]) break;
                    d[i+k+1]=min(d[i+k+1],d[i]+3);
                }
            }
            int dist=i-source[i];
            if ((mask&2) && source[i]>=0 && (!compact || dist<8388608)) {
                int bytes=compact && dist<=32767 ? 3 : 4;
                for (int j=i; j<min(n,i+259-split); ++j) {
                    if (data[j]!=data[j-dist]) break;
                    if (j>=i+3) d[j+1]=min(d[j+1],d[i]+bytes);
                }
            }
        }
        if (d.back()!=price) return 4;
        cout << d.back() << '\n';
    }
}
