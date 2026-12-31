// One stream; continuation length k excludes the current output byte.
// Sort cyclic shifts with a unique terminator below every real symbol.
#include <algorithm>
#include <array>
#include <cstdint>
#include <fstream>
#include <cstring>
#include <iostream>
#include <numeric>
#include <stdexcept>
#include <vector>
using namespace std;
using Bytes = vector<unsigned char>;

static vector<int> suffixes(const Bytes& x) {
    int n = int(x.size())+1;
    vector<int> sa(n), cls(n), buf(n), count(max(257,n));
    for(int i=0; i<n-1; ++i) cls[i]=1+x[i];
    auto order = [&](int shift, int bins) {
        fill_n(count.begin(),bins,0);
        for(int i=0; i<n; ++i) {
            int j=sa[i]-shift;
            buf[i]=j<0?j+n:j;
            ++count[cls[buf[i]]];
        }
        partial_sum(count.begin(),count.begin()+bins,count.begin());
        for(int i=n-1; i>=0; --i) sa[--count[cls[buf[i]]]]=buf[i];
    };
    iota(sa.begin(),sa.end(),0);
    order(0,257);
    int bins=257;
    for(int d=1; d<n; d*=2) {
        order(d,bins);
        bins=1;
        buf[sa[0]]=0;
        for(int i=1; i<n; ++i) {
            int a=sa[i-1], b=sa[i];
            bins += cls[a]!=cls[b] || cls[(a+d)%n]!=cls[(b+d)%n];
            buf[b]=bins-1;
        }
        cls.swap(buf);
        if(bins==n) break;
    }
    sa.erase(sa.begin());
    return sa;
}

static void put32(ostream& out, uint32_t value) {
    for(int i=0; i<4; ++i) out.put(char((value>>(8*i))&255));
}

int main(int argc,char** argv) {
    if(argc!=2) return 2;
    ios::sync_with_stdio(false);
    Bytes x(istreambuf_iterator<char>(cin),{});
    if(x.empty() || x.size() >= (1u<<24)) return 3;
    const int n=x.size();
    auto sa=suffixes(x);
    vector<int> rank(n);
    for(int i=0; i<n; ++i) rank[sa[i]]=i;
    // A suffix adds one new class at each k in [lcp, suffix_length).
    vector<uint32_t> starts(n);
    int repeat=0, back=0;
    int64_t common=0;
    for(int i=0,h=0; i<n; ++i) {
        int r=rank[i];
        if(!r) h=0;
        else {
            int j=sa[r-1];
            while(i+h<n && j+h<n && x[i+h]==x[j+h]) ++h;
        }
        if(h>=n-i) throw logic_error("invalid suffix order");
        starts[i]=(uint32_t(h)<<8)|x[i];
        common+=h;
        // A suffix repeated earlier is immediately followed in sorted
        // order by a longer suffix sharing the whole shorter one.
        if(r && h==n-sa[r-1] && h>repeat) { repeat=h; back=i; }
        if(h) --h;
    }
    sort(starts.begin(),starts.end());
    ofstream out(argv[1],ios::binary);
    out.exceptions(ios::failbit|ios::badbit);
    out.write("FUT1",4); put32(out,n);
    array<int,256> counts{};
    int peak=0, winner=0, width=0, p=0, total=0;
    int64_t area=0;
    cout<<"{\"samples\":[";
    for(int k=0; k<n; ++k) {
        if(k) { --counts[x[n-k]]; --total; }
        while(p<n && int(starts[p]>>8)==k) {
            ++counts[starts[p]&255]; ++total; ++p;
        }
        // Each row contains just the changes: which suffix expired,
        // followed by the run of suffixes whose classes first appear.
        out.put(k ? x[n-k] : 0);
        put32(out,p);
        int a=max_element(counts.begin(),counts.end())-counts.begin();
        if(counts[a]>peak) { peak=counts[a]; winner=a; width=k; }
        if(total<1 || total>n-k) throw logic_error("invalid count");
        area+=total;
        if(!(k&(k-1)) || k==n-1)
            cout<<(k?",":"")<<"["<<k<<","<<a<<","<<counts[a]<<","<<total<<"]";
    }
    for(auto v:starts) out.put(char(v&255));
    out.close();
    if(p!=n || area!=int64_t(n)*(n+1)/2-common) return 4;
    // Independently compare exact adjacent windows at the reported peak.
    int prev=-1, distinct=0, eligible=0;
    ofstream witnesses(string(argv[1])+".positions",ios::binary);
    witnesses.exceptions(ios::failbit|ios::badbit);
    for(int i:sa) if(x[i]==winner && i+width<n) {
        ++eligible;
        int cmp=prev<0 ? -1 : memcmp(x.data()+prev+1,x.data()+i+1,width);
        if(cmp>0) throw logic_error("witness order");
        if(cmp<0) { ++distinct; put32(witnesses,i); }
        prev=i;
    }
    witnesses.close();
    if(distinct!=peak) return 5;
    cout<<"],\"peak\":"<<peak<<",\"byte\":"<<winner<<",\"width\":"<<width
        <<",\"eligible\":"<<eligible<<",\"distinct_nonempty\":"<<area<<",\"states\":"<<n-repeat
        <<",\"back\":"<<back<<"}\n";
}
