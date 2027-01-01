"""Finite recurrent and lexical width plans for the FIFO predictor."""
from ..admission.models import render as fifo

SCALES = [8 << i for i in range(8)]
FULL = [w for w in SCALES if 32 <= w <= 256]
PLANS = {name:(w,w,0) for name,w in zip(("base","double","quad","wide"),FULL,strict=True)}
PLANS.update(split=(128,32,0),grow=(128,32,1),routed=(64,32,0))


def bracket(prices):
    if len(prices)!=3:
        raise ValueError("need three prices")
    center = min(range(3),key=prices.__getitem__)
    if center!=1:
        raise ValueError("interior minimum required for this refinement")
    return [(FULL[i]+FULL[center])//2 for i in (0,2)]


PLANS.update(lower=(48,48,0),upper=(96,96,0))


def render(name):
    width, words, grow = PLANS[name]
    src,trie = tied(width)
    if grow or words!=width:
        src = specialize(src,words,grow)
    if name=="routed":
        src = route(src, width, recall=16, readout=48)
    return src,trie


def specialize(src, words, grow):
    """Separate lexical storage and project the first word dimensions."""
    def once(s, old, new):
        if s.count(old)!=1:
            raise ValueError(old)
        return s.replace(old,new)
    start = src.index("struct Lexeme")
    end = src.index("void consult(",start)
    lex = src[start:end].replace("Vector","WordVector").replace("WIDTH",str(words))
    # Generate overloads with the exact same summation order as the original.
    helpers = (src[src.index("static float inner("):src.index("static float power(")] +
               src[src.index("static void adjust("):src.index("static void tree(")])
    word = f"struct WordVector {{ float v[{words}]; }};\n"
    word += helpers.replace("Vector","WordVector").replace("WIDTH",str(words))
    src = src[:start]+word+lex+src[end:]
    if grow:
        # No signal or table is serialized. Grow after a whole decoded byte.
        src = once(src,"Vector state, delta;", "Vector state, delta; U misses, stage;\n"
                   "int activeWidth(){return 32*(1+stage);}")
        src = once(src,"static float inner(const Vector","float inner(const Vector")
        src = once(src,"static void adjust(Vector","void adjust(Vector")
        if src.count("i<WIDTH;")!=4:
            raise ValueError("recurrent loop count")
        src = src.replace("i<WIDTH;","i<activeWidth();")
        src = once(src,"void observe(U y){","""void observe(U y){
    if(misses<196608 && (prediction>=.5f)!=bool(y))++misses;""")
        # Latch the active width after all eight bit readout updates.
        src = once(src,"++position;","++position;stage=misses>>16;")
    return src


def tied(width):
    if type(width) is not int or not 8<=width<=1024:
        raise ValueError(width)
    src,trie = fifo("fifo")
    if src.count("#define WIDTH 32")!=1:
        raise ValueError("missing recurrent width")
    return src.replace("#define WIDTH 32", f"#define WIDTH {width}"),trie


def route(src,width,*,recall,readout):
    """Independent prefix projections for retrieval and recurrent mixer input."""
    if not (1<=recall<=width and 1<=readout<=width):
        raise ValueError("invalid projection")
    if src.count("Channels=INPUTS+4;")!=2 or src.count("#define NEIGHBORS 0")!=1:
        raise ValueError("unexpected expert")
    src = src.replace("Channels=INPUTS+4;","Channels=INPUTS+5;")
    src = src.replace("#define NEIGHBORS 0","#define NEIGHBORS 16")
    a,b = src.index("struct Point"),src.index("struct WordVector")
    ring = src[a:b].replace("WIDTH",str(recall))
    ring = ring.replace("float norm=inner(state,state)+1e-16f;",
        f"float norm=1e-16f;for(int i=0;i<{recall};i++)norm+=state.v[i]*state.v[i];")
    # Readout and its local gradient use the same coordinates.
    front = src[:a]
    if front.count("i<WIDTH;")!=2:
        raise ValueError("unexpected readout")
    return front.replace("i<WIDTH;",f"i<{readout};")+ring+src[b:]
