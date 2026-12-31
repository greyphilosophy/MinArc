"""Compile a small DAG grammar to the same C++ for the screen and decoder."""

from itertools import product

# The low two bits select incoming edges. The last mode fans out bank scores.
SOURCES = ("identity", "prefix_mass", "bank_scores", "both", "ensemble")
KEYS = ("0", "prefix", "(prefix^fails)&255", "(hist^prefix)&255")
RATES = ("0.0009765625f", "0.00390625f")
CONTROL = (0, 0, 0)


def graphs():
    yield CONTROL
    for scores, mass in product((False, True), repeat=2):
        if scores or mass:
            edges = (scores << 1) | mass
            yield from product([edges], range(len(KEYS)), range(len(RATES)))

    yield from product([4], [0], range(len(RATES)))


def once(s, a, b):
    if s.count(a) != 1:
        raise ValueError(a)
    return s.replace(a, b)


def compile_graph(src, plan):
    if tuple(plan) not in graphs():
        raise ValueError(plan)
    mode, key, rate = plan
    if not mode:
        return src
    scores = bool(mode & 2) or mode == 4
    mass = bool(mode & 1)
    size = 16 * scores + mass
    # Completed byte counts at the leaves, sums at the interior nodes.
    # Both children are known before decoding the next bit.
    decl = (
        f"float hidden[{size}],correction[{256 if key else 1}][{size}],*active,finalP;"
    )
    if mode == 4:
        decl = "float hidden[16],correction[7][256][16],*banks[7],finalP;"
    if mass:
        decl += "U counts[512],node;"
    src = once(src, "U fails=0,hist=0,guess;", decl + "\nU fails=0,hist=0,guess;")
    if scores:
        src = once(
            src,
            "for(int k=0;k<Channels;k++)z+=a[k]*features[k];",
            "float dot=0;for(int k=0;k<Channels;k++){float r=a[k]*features[k];dot+=r;z+=r;}hidden[j]=dot;",
        )
    extra = "active=correction[" + KEYS[key] + "];"
    if mass:
        extra += f"""node=prefix;
        float l=counts[2*node]+1.f,h=counts[2*node+1]+1.f;
        hidden[{size-1}]=(h-l)/(h+l);"""
    extra += f"""for(int i=0;i<{size};i++)z+=active[i]*hidden[i];"""
    if mode == 4:
        extra = """U routes[]={0,file,prefix,hist&255,fails&63,order&255,lg*8+(31-__builtin_clz(prefix))};
        for(int j=0;j<7;j++){
            banks[j]=correction[j][routes[j]];
            for(int i=0;i<16;i++)z+=banks[j][i]*hidden[i];
        }"""
    # Retain the upstream learning trajectory while training the extra stage.
    src = once(
        src,
        "U v=U(prob*32768);",
        extra + """
        z=z>8?8:z< -8?-8:z;
        gain.i=0x3f800000+int(z*8388608);
        x=(2*p+1)*gain.f;
        finalP=x/(x+(8191-2*p));
        U v=U(finalP*32768);""",
    )
    update = f"for(int i=0;i<{size};i++)active[i]+=(y-finalP)*{RATES[rate]}*hidden[i];"
    if mode == 4:
        update = "for(int j=0;j<7;j++)" + update.replace("active[i]", "banks[j][i]")
    if mass:
        update += "++counts[2*node+y];"
    return once(src, "void learn(U y){", "void learn(U y){" + update)


def hidden_sources(seed):
    """Build the common Calgary template and initial hidden predictor."""
    src = (seed / "decoder.cpp").read_text().replace("4628", "4573")
    widths = next(l for l in src.splitlines() if "static const U8 widths[]" in l)
    pieces = widths.split(",")
    for j, v in [
        (32, 7),
        (34, 15),
        (43, 1),
        (48, 26),
        (58, 7),
        (59, 6),
        (62, 2),
        (66, 17),
        (67, 16),
        (76, 15),
        (79, 22),
        (82, 6),
        (104, 11),
        (106, 3),
        (113, 12),
        (118, 9),
        (120, 10),
    ]:
        pieces[j] = str(v)
    src = once(once(src, widths, ",".join(pieces)), "actual*3/4", "actual*10/16+5")
    expert = (seed / "adaptive_expert.h").read_text()
    for a, b in [
        ("Channels=INPUTS+1", "Channels=INPUTS+2"),
        (
            "        float z=0;",
            "        {float z=features[0]+(1.0f)*features[16];features[17]=(__builtin_fabsf(z)*features[15])*.25f;}\nfloat z=0;",
        ),
        (
            "float e=(float(y)-prob)*(18.f/(16*(1<<RATE)));",
            "float e=(float(y)-prob)*(18.f/(16*(1<<RATE)));\nif(fnu>=10)e*=2.f;if(order==0)e*=1.90625f;",
        ),
        ("float step=e;", "float step=e;step*=((15387>>j)&1)?2.125f:5.875f;"),
        (
            "rows[j][k]+=step*features[k];",
            "{float a=step;a*=((103617>>k)&1)?0.140625f:0.359375f;rows[j][k]+=a*features[k];}",
        ),
    ]:
        expert = once(expert, a, b)
    return src, expert
