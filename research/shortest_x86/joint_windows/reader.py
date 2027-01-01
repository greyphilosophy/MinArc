"""Link a constant packed prefix for every five-clock selector."""
import struct
from pathlib import Path
from ..capacity.models import render
from ..capacity.bench import r, masks, digest, configure, audit, GEO, SIDE

HERE = Path(__file__).resolve().parent
CAP = 1 << 20
HEADER = struct.Struct("<II")
BASE = "27cce344bf275e4f83e62d366b99f99735326e84c855503fa926f5b7079efd20"


def once(src,a,b):
    r.check(src.count(a)==1)
    return src.replace(a,b)


def expert(*,six=False):
    # Both teachers use identical PPM state, trained once after both updates.
    headers = []
    for name,tag in (("upper","Core96"),("routed","Recall64")):
        src,trie = render(name)
        src = once(src,'#include "backoff.h"','')
        src = once(src,"backoff::Model ppm{};","")
        src = once(src,"observe(y);ppm.learn(y);","observe(y);")
        src = src.replace("Expert",tag)
        headers.append(src+"\n#undef WIDTH\n#undef NEIGHBORS\n#undef VOCAB\n#undef BAND\n#undef STRENGTH\n")
    r.check(trie==render("upper")[1])
    src=('#include "backoff.h"\nstatic backoff::Model ppm;\n'+
            "".join(headers)+(HERE/"router.h").read_text()+"""
static clocks::Router routing;
static unsigned policy,config;
struct Expert {
    using H=unsigned short;
    Core96 left;
    Recall64 right;
    unsigned forecast(const H* f){
        unsigned a=left.forecast(f), b=right.forecast(f);
        return routing.predict(a,b,policy);
    }
    void learn(unsigned y,bool skip){
        routing.advance(y,skip,config>>22);
        left.learn(y);
        right.learn(y);
        ppm.learn(y);
    }
};
""")
    if six:
        src=once(src,"static unsigned policy,config;", "static unsigned long long policy; static unsigned config;")
        src=once(src,"config>>22","config>>20")
        src="#define SIX_WINDOWS\n"+src
    return src,trie


def build(w,seed,*,six=False,codec=None):
    layout=struct.Struct("<IQ") if six else HEADER
    length_bits=20 if six else 22
    width=layout.size if codec is None else 4+codec.width
    if codec is not None:
        r.check(codec.six==six)
    raw=seed.read_bytes()
    r.check(len(raw)==569283 and digest(raw)==BASE)
    packet=r.handoff(raw)[-(GEO+493491+SIDE):]
    (w/"side").write_bytes(packet[-SIDE:-18253])
    header=configure(w,audit.read("descent")["winner"],audit.read("pool")["params"],64)
    (w/"composition.h").write_text(header)
    src,trie=expert(six=six)
    if codec is not None:
        src=codec.specialize(src)
    (w/"backoff.h").write_text(trie)
    (w/"adaptive_expert.h").write_text(src)
    reader=r.decoder(w,493491,True)
    reader=once(reader,"post.learn(y);","post.learn(y,predicted>=0);")
    reader=once(reader,"cursor=42581;","")
    load=f"__builtin_memcpy(&policy,packet+{GEO+4},{layout.size-4});"
    if codec is not None:
        load=codec.load(GEO+4)
    reader=once(reader,f"auto bbStart=packet+{42581+493491};",f"""
    __builtin_memcpy(&config,packet+{GEO},4);
    {load}
    cursor={GEO+width};
    auto bbStart=packet+cursor+(config&{(1<<length_bits)-1});
    """)
    blank=packet[:GEO].ljust(CAP,b'\0')
    inner=r.image(w,reader,blank)
    words=masks(0)
    blob,packed,_=r.outer(w,inner,blank[4800:],words)
    # The filter crosses a 64 KiB boundary. Keep full comparisons.
    packed+=18
    r.check(blob.endswith(blank[4800:-4]) and len(blob)==CAP-SIDE+19102+packed)
    prefix=blob[:-(CAP-GEO-4)]
    r.check(b'm\0' in (w/'payload').read_bytes()[:packed-18+GEO-4800])
    r.check(struct.unpack_from('<Q',prefix,104)[0]==len(blob)+4)

    def link(index,mask,main):
        r.check(len(main)<2**length_bits)
        r.check(0<=index<2**(32-length_bits) and 0<=mask<2**(8*(layout.size-4)))
        config=(index<<length_bits)|len(main)
        header=layout.pack(config,mask) if codec is None else struct.pack("<I",config)+codec.encode(mask)
        r.check(len(header)==width)
        tail=header+main+packet[-SIDE:]
        r.check(GEO+len(tail)<=CAP and tail.endswith(bytes(4)))
        out=bytearray(prefix+tail[:-4])
        struct.pack_into('<Q',out,96,len(out))
        r.check(len(out)==61369+packed+width+len(main))
        r.check(r.handoff(out)==inner[:-CAP+GEO]+tail.ljust(CAP-GEO,b'\0'))
        return bytes(out)
    return packed,link
