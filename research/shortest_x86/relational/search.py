"""Infer fixed columns and references to earlier length-prefixed records."""

import re


def discover(data):
    # A constant marker, a two-byte counter, a constant suffix and a variable
    # key. Grow each leftmost seed forward while the counter stays or advances.
    choices = []
    for width in range(7, 17):
        pattern = rb"(?=(..)(..)(..)(.{%d})(?:..\2..\4){5})" % (width - 6)
        for m in re.finditer(pattern, data, re.S):
            i = m.start()
            if len(set(m[2] + m[4])) < 3:
                continue

            def matches(p):
                return (
                    p >= 0
                    and data[p + 2 : p + 4] == m[2]
                    and data[p + 6 : p + width] == m[4]
                )

            if matches(i - width):
                continue
            for order in ["big", "little"]:

                def counter(p):
                    return int.from_bytes(data[p + 4 : p + 6], order)

                end = i + width
                while matches(end) and counter(end) - counter(end - width) in (0, 1):
                    end += width
                n = (end - i) // width
                if n >= 32 and counter(end - width) > counter(i):
                    choices.append((n * (width - 4), i, width, n, order))
    # Match cumulative lengths to the first 16 keys in a later directory.
    refs = []
    for order in ["big", "little"]:
        for origin in range(len(data) - 64):
            step = int.from_bytes(data[origin : origin + 4], order) + 4
            if not 4 < step < 65536:
                continue
            p = origin + step
            keys = [0]
            while p + 4 <= len(data) and len(keys) < 16:
                keys.append(p - origin)
                p += 4 + int.from_bytes(data[p : p + 4], order)
            if len(keys) < 16 or p > len(data):
                continue
            for stride in range(8, 17):
                seed = keys[1].to_bytes(3, order)
                at = data.find(seed, p)
                while at >= 0:
                    base = at - stride
                    if base >= p and all(
                        data[base + j * stride : base + j * stride + 3]
                        == k.to_bytes(3, order)
                        for j, k in enumerate(keys)
                    ):
                        refs.append((origin, base, stride, order))
                    at = data.find(seed, at + 1)
    return max(choices, default=None), sorted(set(refs))


def emit(row, mode):
    if not mode:
        return ""
    _, start, w, n, order = row
    low = 5 if order == "big" else 4
    guard = f"j>=2 && j!={low}" if mode == 1 else "j>=2 && (j<4 || j>=6)"
    return f"""
static inline int repeat_column(const unsigned char *b,unsigned i){{
    unsigned j=(i-{start})%{w};
    if(i-{start+w}u<{(n-1)*w} && {guard})return b[i-{w}];
    return -1;
}}
"""


def directory(data, ref):
    """Recover the full rank sequence and fit a two-lane deinterleave."""
    origin, base, stride, order = ref
    p = origin
    offsets = {}
    while p + 4 <= base:
        offsets[p - origin] = len(offsets)
        p += 4 + int.from_bytes(data[p : p + 4], order)
    ranks = []
    for i in range(base, len(data) - 2, stride):
        key = int.from_bytes(data[i : i + 3], order)
        if key not in offsets or offsets[key] in ranks:
            break
        ranks.append(offsets[key])
    n = len(ranks)
    for a in range(n):
        for b in range(a + 4, n + 1, 2):
            seq = list(range(n))
            seq[a:b] = seq[a:b:2] + seq[a + 1 : b : 2]
            if seq == ranks:
                return origin, base, stride, n, a, b
    raise ValueError("no two-lane fit")


def specialize(src, fit):
    """Instantiate the seed reader from the inferred layout and permutation."""
    origin, base, w, n, a, b = fit
    if "static inline int field(" in src:
        first = src.index("static inline int field(")
        last = src.index("\n}", first) + 2
        # Use the seed's host and freestanding load idioms, but derive all
        # parameters of the reference walk from the discovered records.
        load = (
            "unsigned len;__builtin_memcpy(&len,p,4);offset+=4+__builtin_bswap32(len);"
            if "class Der{" in src
            else "offset+=4+(p[1]*256+p[2])*256+p[3];"
        )
        src = (
            src[:first]
            + f"""static inline int field(const unsigned char *obj,unsigned i){{
    if(i>={n*w} || i%{w}>=3)return -1;
    unsigned rank=i/{w};
    if(rank-{a}<{b-a})
        rank=rank<{(a+b)//2} ? rank*2-{a} : rank*2-{b-1};
    unsigned offset=0;
    while(rank--){{
        const unsigned char *p=obj+{origin}+offset;
        {load}
    }}
    return (offset>>(16-8*(i%{w})))&255;
}}"""
            + src[last:]
        )
    if "class Der{" in src:
        src, count = re.subn(
            r"field\(output\+1991901,dst-\d+u\)",
            f"field(output+1991901,dst-{1991901+base}u)",
            src,
        )
    elif "static int implied" in src:
        src, count = re.subn(r"field\(b,off-\d+\)", f"field(b,off-{base})", src)
    else:
        return src
    if count != 1:
        raise ValueError("unexpected directory call site")
    return src
