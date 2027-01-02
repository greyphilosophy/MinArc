// Included by both forecast replay and the freestanding decoder.
// DIRECT_SHARED controls only warm/cold recall. No transmitted dictionary.
namespace tierdirect {
using I = unsigned;
using Byte = unsigned char;
using Wide = unsigned long long;
struct Word { Byte text[24]; I n; };
static Word pool[22264], pending;
static Word *recent[22264];
static I used, previous[3], prefix=1;
static signed char weights[3][16][512], memory[DIRECT_SHARED ? 2 : 3][851968];
static I choice[3], strength[3];
static int slope[3][4], vote[3];
static I adjusted;
#ifdef TIER_STATS
static I hits[3], changes, events[3];
#endif

static void adjust(signed char &v,int d) {
    if (v*d<7) v+=d;
}

// Follow the higher probability child for a causal rank proposal. During
// learning walk the actual path instead, just as in the separate rank codec.
static void walk(I t, bool learn, I offset) {
    I prev=previous[t], node=1, mass=1u<<24;
    I bits=t==0 ? 7 : t==1 ? 10 : 15;
    auto mem=memory[DIRECT_SHARED && t==2 ? 1 : t];
    for (int j=int(bits)-1;j>=0;--j) {
        I h=node*2654435761u;
        I keys[]={0,1+(prev&7),9+((h>>24)&15),
                  25+((h^(prev*2246822519u))%487),25+((h>>8)%487)};
        auto z=weights[t][j];
        auto &mref=mem[(h^(prev*3266489917u))%851968];
        int s=mref;
        for (I u:keys) s+=z[u];
        I p=2048+2040*s/(__builtin_abs(s)+64);
        I y=learn ? (offset>>j)&1 : p>=2048;
        if (learn && (y ? p<3584 : p>512)) {
            int d=y ? 1 : -1;
            for (I u:keys) adjust(z[u],d);
            adjust(mref,d);
        }
        mass=Wide(mass)*(y ? p : 4096-p)>>12;
        node=node*2+y;
    }
    if (learn) previous[t]=offset;
    else {
        choice[t]=node-(1u<<bits)+(t==0 ? 0 : t==1 ? 128 : 1152);
        // Q8 confidence relative to uniform mass within this tier.
        strength[t]=mass>>(16-bits);
        if (strength[t]>1024) strength[t]=1024;
    }
}

static bool matches(const Word &w) {
    for (I j=0;j<pending.n;j++)
        if (w.text[j]!=pending.text[j]) return false;
    return true;
}

static I bucket() { return pending.n<3 ? pending.n : 3; }

// Signed soft evidence for the next bit of each compatible spelling.
// A variance-scaled residual preserves the incumbent learning trajectory.
static I predict(I p, I file) {
    if (file>=10) return p;
    long sum=0;
    for (I t=0;t<3;t++) {
        vote[t]=0;
        if (choice[t]>=used) continue;
        auto &w=*recent[choice[t]];
        if (w.n<=pending.n || !matches(w)) continue;
        I code=256+w.text[pending.n], shift=__builtin_clz(prefix)-23;
        if ((code>>shift)!=prefix) continue;
        vote[t]=((code>>(shift-1))&1 ? 1 : -1)*int(strength[t]);
        sum+=long(vote[t])*slope[t][bucket()];
#ifdef TIER_STATS
        hits[t]++;
#endif
    }
    // |sum| <= 3 * 1024 * 16384. LP64 throughout the x86-64 build.
    long q=long(p)+sum*p*(32767-p)/(1L<<40);
    adjusted=q<0 ? 0 : q>32767 ? 32767 : I(q);
#ifdef TIER_STATS
    changes+=adjusted!=p;
#endif
    return adjusted;
}

static void observe(I y,I file) {
    if (file>=10) return;
    for (I t=0;t<3;t++) {
        int &v=slope[t][bucket()];
        int next=v+(int(32768*y)-int(adjusted))*vote[t]/1048576;
        v=next < -16384 ? -16384 : next>16384 ? 16384 : next;
    }
    prefix=prefix*2+y;
    if (prefix<256) return;
    I c=prefix-256;
    prefix=1;
    if ((c|32u)-97u<26 || c>=128) {
        if (pending.n<24) pending.text[pending.n]=c;
        ++pending.n;
        return;
    }
    if (!pending.n) return;
    if (pending.n<=24) {
        I i=0;
        while (i<used && (recent[i]->n!=pending.n || !matches(*recent[i]))) ++i;
        Word *w;
        if (i==used) {
            if (used==22264) { pending.n=0; return; }
            w=pool+used++;
            *w=pending;
        } else {
            I t=(i>=128)+(i>=1152);
            walk(t,true,i-(t==0 ? 0 : t==1 ? 128 : 1152));
#ifdef TIER_STATS
            events[t]++;
#endif
            w=recent[i];
        }
        while (i) { recent[i]=recent[i-1]; --i; }
        recent[0]=w;
    }
    pending.n=0;
    for (I t=0;t<3;t++) walk(t,false,0);
}
}
