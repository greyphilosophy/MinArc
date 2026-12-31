// Forward match discovery, then minimum-cost suffixes over the resulting DAG.
#include <algorithm>
#include <cstdint>
#include <fstream>
#include <string>
#include <iostream>
#include <vector>
using namespace std;
using Byte = unsigned char;

int main(int argc, char **argv) {
    if (argc != 1 && argc != 4) return 4;
    int lit = argc == 1 ? 128 : stoi(argv[1]);
    int split = argc == 1 ? 192 : stoi(argv[2]);
    bool compact = argc != 1 && stoi(argv[3]);
    if (lit < 8 || split <= lit || split > 248) return 4;
    vector<Byte> x(istreambuf_iterator<char>(cin), {});
    if (x.empty() || x.size() >= (1u << 24)) return 1;
    int n = int(x.size());
    vector<int> last(1 << 22, -1), prev(n, -1);
    for (int i = 0; i + 3 < n; ++i) {
        uint32_t h = 0;
        for (int k = 0; k < 4; ++k) h = h*257 + x[i+k];
        auto &slot = last[(h*2654435761u) >> 10];
        prev[i] = slot;
        slot = i;
    }
    for (int mask = argc == 1 ? 0 : 3; mask < 4; ++mask) {
        vector<int> cost(n+1), len(n), op(n);
        vector<int> prefix(n+1,3*n);
        prefix[0]=0;
        vector<Byte> runs(n), copies(n);
        for (int i = n-1; i >= 0; --i) {
            cost[i] = 3*n;
            auto offer = [&](int k, int code, int bytes) {
                if (cost[i+k] + bytes < cost[i]) {
                    cost[i] = cost[i+k] + bytes;
                    len[i] = k;
                    op[i] = code;
                }
            };
            for (int k=1; k<=min(n-i,lit); ++k) offer(k,0,k+1);
            if ((mask & 1) && n-i >= 3) {
                Byte step = Byte(x[i+1]-x[i]);
                for (int k=3; k<=min(n-i,split-lit+2); ++k) {
                    if (Byte(x[i+k-1]-x[i+k-2]) != step) break;
                    offer(k,1,3);
                    runs[i]=k;
                }
            }
            if ((mask & 2) && prev[i]>=0 && (!compact || i-prev[i] < (1<<23))) {
                int j = prev[i];
                for (int k=1; k<=min(n-i,259-split) && x[j+k-1]==x[i+k-1]; ++k)
                    if (k>=4) { copies[i]=k; offer(k,2,compact && i-j<32768 ? 3 : 4); }
            }
        }
        // Independently meet across every edge crossing the midpoint.
        int mid=n/2, joined=3*n;
        for (int i=0; i<=mid; ++i) {
            auto reach = [&](int k, int price) {
                int v=prefix[i]+price;
                if (i+k>mid) joined=min(joined,v+cost[i+k]);
                else prefix[i+k]=min(prefix[i+k],v);
            };
            for (int k=1; k<=min(n-i,lit); ++k) reach(k,k+1);
            for (int k=3; k<=runs[i]; ++k) reach(k,3);
            for (int k=4; k<=copies[i]; ++k) reach(k,compact && i-prev[i]<32768 ? 3 : 4);
        }
        if (joined != cost[0]) return 3;
        ofstream out("stream"+to_string(mask), ios::binary);
        int counts[3]{};
        for (int i=0; i<n; i+=len[i]) {
            ++counts[op[i]];
            if (!op[i]) {
                out.put(len[i]-1);
                out.write(reinterpret_cast<const char*>(&x[i]),len[i]);
            } else if (op[i]==1) {
                out.put(lit+len[i]-3).put(x[i]).put(Byte(x[i+1]-x[i]));
            } else {
                out.put(split+len[i]-4);
                int d = i-prev[i];
                if (compact) {
                    out.put(d).put(((d>>8)&127) | (d>=32768 ? 128 : 0));
                    if (d>=32768) out.put(d>>15);
                } else {
                    for (int k : {0,8,16}) out.put(d>>k);
                }
            }
        }
        if (!out || out.tellp()!=cost[0]) return 2;
        cout << cost[0] << ' ' << counts[0] << ' ' << counts[1] << ' ' << counts[2] << '\n';
    }
}
