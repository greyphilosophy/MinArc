"""Finite joint predictor search for the pinned 572716 Calgary reader."""
import itertools, json, struct, sys, time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
from optimization import sfx

N, CODE = 29480, 24680
PIN = '49099546e4b8726823aa870ccfc70dee9e80137f6bfd7e0c1ecf38c78a3d4a2f'
INNER = 'a42726c6e7a0d44ad273ce086f817af142b54bf52c767cd6371b883fda6d96ee'
TARGET = '3a1586fb28c0d9b767e561b604092ce73336cd3eedc5df0f29c9db1a63f0f124'
LIMIT = 561481
RATES = [(0.6, 2., 1.25, 1.24, .04), (.5, 1.75, 1.5, 1.4, .06)]
def once(src, a, b):
    if src.count(a) != 1:
        raise ValueError(a)
    return src.replace(a, b)

def clock():
    return time.monotonic(), sfx.cpu()

def elapsed(t):
    return dict(wall=time.monotonic()-t[0], cpu=sfx.cpu()-t[1],
                peak_process_KiB=max(u.ru_maxrss for u in sfx.usage()))

def normalize(front):
    buf = bytearray(front)
    i = 0
    while i + 4 < len(buf):
        if buf[i] in (232, 233):
            target = i + 5 + int.from_bytes(buf[i + 1 : i + 5], 'little', signed=True)
            if 256 <= target < len(buf) and target < 65536:
                buf[i + 1 : i + 5] = target.to_bytes(4, 'big')
                i += 4
        i += 1
    return bytes(buf)
def asm(params,tail):
    code=once((HERE/'partition_loader.S').read_text(),'mov edx,558819',f'mov edx,{tail}')
    for label,v in zip(['prior','alpha','rate','rates','decay'],
                       [*params[:3],','.join(map(str,params[3:7])),params[7]]):
        key=label+': .float '
        old=next(s for s in code.splitlines() if s.startswith(key))
        code=once(code,old,key+str(v))
    return code

def host(w,size,shift,share,salt,lag):
    tool=sfx.tool
    src=(HERE/'prefix.c').read_text()
    src = architecture(src,shift,share)
    if lag:
        src = once(src,'U byte=READ();',"""static B past[LENGTH];
        U byte=past[i]=READ();
        if(i>=24680){
            Z row;
            __builtin_memcpy(&row,past+i-25,8);
            history=(history&0xffffff)|(row<<24);
        }""")
    src = once(src,"0x9e3779b97f4a7c15ul",hex(salt)+"ul")
    src=once(src,'static const float rates[]={.32f,2.f,1.48f,1.24f};','const float *rates=knobs+3;')
    src=once(src,'1+.09f*a','1+knobs[7]*a')
    (w/'prefix.c').write_text(src)
    (w/'masks.inc').write_text("""static Z masks[32];
static float knobs[8];
#define PREFIX_RATE knobs[2]
#define PREFIX_PRIOR knobs[0]
#define PREFIX_ALPHA knobs[1]
#define PREFIX_WIDTH 32
""")
    (w/'host.c').write_text("""#define main original
#include "prefix.c"
#undef main
int main(void){
 if(fread(knobs,4,8,stdin)!=8||fread(masks,8,32,stdin)!=32)return 2;
 return original();
}
""")
    tool(w,'gcc','-O3','-ffp-contract=off','-DHOST','-DMIX_PREFIX','-DDISCOVERY_MASK',
         f'-DLENGTH={size}','host.c','-o','encode')
    tool(w,'gcc','-O2',HERE/'handoff.c','-o','observe')
    (w/'loader.ld').write_text((HERE/'pasqda/image.ld').read_text().replace('. = ALIGN(8);',''))

def link(w,params,size,stream,tail,shift,share,stride,salt,lag,compact=False):
    tool=sfx.tool
    src=reader(params,len(tail),shift,share,stride,salt,lag)
    if compact:
        from factor_store import factor
        src=factor(src)
    (w/'code.S').write_text(src)
    (w/'payload').write_bytes(stream+tail)
    digits=(w/'digits').read_bytes()
    tool(w,'gcc','-nostdlib','-static','-no-pie','-Wl,--build-id=none','-Wl,-T,loader.ld',
         f'-DLENGTH={size}',f'-DFILTER_SIZE={CODE}',f'-DNDIGITS={len(digits)}',
         f'-DPACKED={len(stream)}','-DSMALL','code.S','-o','packed')
    sfx.strip_sections(w/'packed')
    image=(w/'packed').read_bytes()
    if not image.endswith(digits+stream+tail):
        raise ValueError('layout')
    return image

def shorten(src,n):
    if n>=1:
        # Compare and subtract set identical unsigned flags. After subtracting
        # the expected low 24 bits the shift alone tests equality modulo 2^24.
        src=once(src,'cmp eax,232','sub eax,232')
        src=once(src,'shl eax,8; cmp eax,59392','shl eax,8')
    if n>=2:
        # Retain the address of the null argv terminator as the empty pathname.
        src=once(src,'push rdx\n    push offset name','push rdx\n    push rsp; pop rsi\n    push offset name')
        src=once(src,'    lea rsi,[rdx+8]\n','')
    if n>=3:
        # Both send buffers and their ends fit below 4 GiB in this layout.
        src=once(src,'add rsi,rax\n    sub rdx,rax','add esi,eax\n    sub edx,eax')
    if n>=4:
        src=once(src,'    mov eax,[rsi-32]','    movss xmm6,[rsi-16]\n    mov eax,[rsi-32]')
        src=src.replace('movss xmm0,[rsi-16]','movaps xmm0,xmm6')
        src=once(src,'addss xmm0,[rsi-16]','addss xmm0,xmm6')
    return src

def architecture(src, shift, share):
    # The reader takes its keys from the low 32 bits of the history.
    src = once(src,'history>>8',f'history>>{shift}')
    src = once(src,'history>>16',f'history>>{2*shift}')
    if share:
        src = src.replace('&255)*8+j', '&127)*8+j')
    return src

def reader(params, tail, shift, share, stride, salt, lag):
    src = shorten(asm(params,tail),4)
    src = once(src,"0x9e3779b97f4a7c15",hex(salt))
    src = once(src, 'shr edx,8', f'shr edx,{shift}')
    if share:
        src = once(src,'movzx eax,dl','movzx eax,dl; and al,127')
    if lag:
        src = once(src,'.byte_loop:\n',""".byte_loop:
    cmp edi,offset outbuf+FILTER_SIZE
    jb .local
    mov rax,[rdi-25]
    shl r8,40
    shrd r8,rax,40
.local:
""")
    if stride:
        # At the end of normalization rdi may be past the last call site.
        loop = f"""
    mov edi,offset outbuf+FILTER_SIZE+{stride}
.inverse:
    mov al,[rdi-{stride}]
    xor [rdi],al
    inc edi
    cmp edi,offset outbuf+LENGTH
    jb .inverse
"""
        src = once(src,'#ifdef PIVOT',loop+'#ifdef PIVOT')
    return src

def route(header, stride):
    if not stride:
        return header
    return header[:stride]+bytes(a^b for a,b in zip(header[stride:],header))

SALT = 0x9e3779b97f4a7c15
def choices(phase):
    if phase == "grid":
        for spec in itertools.product((8,4,12),(False,True),(0,1,25),range(len(RATES))):
            yield (*spec,0,SALT)
    elif phase == "boundary":
        # A positive cut sends bytes of the next stream through the prefix
        # predictor. A negative cut moves the end of the header to the raw tail.
        for cut in (0,-8,-32,8,32,128):
            for policy in range(2):
                yield (8,False,0,policy,cut,SALT)
    elif phase == "address":
        for i in range(12):
            yield (8,False,0,0,0,SALT+2*i)
    elif phase == "shared":
        for i in range(8):
            for policy in range(2):
                yield (8,False,0,policy,0,SALT+2*i)
    else:
        raise ValueError(phase)

def compare(size, same_output, comparable):
    if not (same_output and comparable):
        return 'unresolved'
    return 'witness' if size <= LIMIT else 'above budget'

def run(w, ref, corpus, phase):
    t = clock()
    w.mkdir(parents=True)
    old = ref.read_bytes()
    raw = corpus.read_bytes()
    if sfx.sha(old)!=PIN or sfx.sha(raw)!=TARGET:
        raise ValueError('input')
    lag = phase == 'shared'
    digits = bytes.fromhex('42ff42ff0042ffc742c742e700c04278ffe042c0c7c0ff42ff008080fc42c78080ff424280fce0e000e0e042f8c042f842d800004242ff80c742e042c7fe004242ffff42388042f042fee7008042c0c7f84203fe42c701420f42c0ff42ff000042ff00000042ff42') if lag else old[977:1077]
    (w/'digits').write_bytes(digits)
    masks = [int.from_bytes(x,'big') for x in digits.split(b'B')[:-1]]
    tool = sfx.tool
    tool(w,'gcc','-O2',HERE/'handoff.c','-o','observe')
    (w/'packed').write_bytes(old)
    (w/'packed').chmod(0o755)
    inner = tool(w,'./observe')
    if sfx.sha(inner)!=INNER:
        raise ValueError('inner')
    (w/'inner').write_bytes(inner)
    rows = []
    best = float("inf")
    for shift, share, stride, policy, cut, salt in choices(phase):
        n = N+cut
        start = clock()
        if not stride and not policy:
            host(w,n,shift,share,salt,lag)
        params = (.014,.11,1.15e-10,*RATES[policy])
        front = normalize(inner[:CODE])+route(inner[CODE:n],stride)
        data = struct.pack('<8f32Q',*params,*masks)+front
        stream = tool(w,'./encode',data=data)
        image = link(w,params,n,stream,inner[n:],shift,share,stride,salt,lag)
        if not rows and sfx.sha(image)!=('b601794d4dc6614f0877403a172a1d521ae6edf6209c5947ddcaf7d40d7768ac' if lag else PIN):
            raise ValueError('control')
        verify = clock()
        if tool(w,'./observe')!=inner:
            raise ValueError('handoff')
        row = dict(shift=shift,share=share,stride=stride,policy=policy,
                   cut=cut,salt=salt,tail=len(inner[n:]),
                   loader=len(image)-len(stream)-len(inner[n:]),packed=len(stream),
                   total=len(image),sha=sfx.sha(image),handoff=elapsed(verify),cost=elapsed(start))
        rows.append(row)
        if len(image)<best:
            best = len(image)
            (w/'winner.run').write_bytes(image)
            (w/'winner.run').chmod(0o755)
            print(row,flush=True)
        (w/'rows.json').write_text(json.dumps(rows))
    result = dict(rows=rows,inner=INNER,corpus=TARGET,phase=phase,
                  best=min(rows,key=lambda x:x['total']),cost=elapsed(t),
                  contest=compare(best,True,False))
    (w/'results.json').write_text(json.dumps(result,indent=2))

if __name__=='__main__':
    run(*map(Path,sys.argv[1:4]),sys.argv[4])
