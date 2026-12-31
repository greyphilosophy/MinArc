"""Apply the more recent shared-history checkpoint to the same 32 readers."""
from concurrent.futures import ThreadPoolExecutor
from ..search import clock,elapsed,sha,write,require
from ..model import parse_masks,encode_masks
from ..stream.plan import change
from .packing import normalized,make_packer,pack,assemble
from .screen import read
from .outer import revise

BASE='1f70139938a24aefd2c3edd36e392e9b505b223abe17147f248ebebd26476b13'
# Reuse the shared mask table and compact four-row loop in the 572615 control.
DIGITS=bytes.fromhex(
    '42ff42ff0042ffc742c742e700c04278ffe042c0c7c0ff42ff008080fc42c780'
    '80ff424280fce0e000e0e042f8c042f842d800004242ff80c742e042c7fe0042'
    '42ffff42388042f042fee7008042c0c7f84203fe42c701420f42c0ff42ff0000'
    '42ff00000042ff42')

def route_host(src):
    # At offset i, keep the three low bytes and prepend five earlier bytes.
    # The eight-byte fetch ends before i. Multiplication discards its high 24 bits.
    src=change(src,'U c=1;', '''U c=1;
        static unsigned char past[LENGTH];
        if(i>=LENGTH-4800){
            Z lag;
            __builtin_memcpy(&lag,past+i-25,8);
            history=(history&0xffffff)|(lag<<24);
        }''')
    return change(src,'U byte=READ();','U byte=past[i]=READ();')

def route_code(s):
    s=change(s,'.byte_loop:\n','''.byte_loop:
    cmp edi,offset outbuf+FILTER_SIZE
    jb .local
    mov rax,[rdi-25]
    shl r8,40
    shrd r8,rax,40
.local:
''')
    start=s.index('    mov eax,r10d\n',s.index('.bit_loop:'))
    end=s.index('    cmp ch,25',start)
    return s[:start]+'''    mov eax,r10d
    mov edx,r8d
    xor ecx,ecx; inc ch
    jmp .store
3:  movzx eax,dl
    lea eax,[r11+rax*8]
    add eax,ecx
    shr edx,8
    add ch,8
.store:
    shl eax,7
    add eax,offset weights
    stosd
'''+s[end:]

def projection(outer):
    # 104 mask bytes leave room for one two-byte addition in the short loader.
    return min((r for r in outer['rows'] if len(r['edits'])==1),
               key=lambda r:r['total'])['edits']

def build(out,i,edits,options=(2,3)):
    src=out/f'b{i}'
    r=read(src/'row.json')
    raw=(src/'inner').read_bytes()
    require(r['id']==i and sha(raw)==r['inner'],'routed input')
    front=r['front']
    data=normalized(raw,front)
    result=[]
    for k in options:
        require(k in (2,3),'routed wrapper')
        slot=i+k*32
        d=out/f'b{slot}'
        d.mkdir()
        if not result:
            make_packer(d,front+4800,routed=True)
            packer=d/'pack'
        masks=revise(parse_masks(DIGITS),edits if k==3 else [])
        packet=pack(packer,masks,data)
        actual=assemble(d,raw,front,encode_masks(masks),packet,routed=True)
        if slot==64:
            require(actual['total']==572615 and actual['sha']==BASE,'shared control')
        row=dict(id=slot,stream=r['stream'],**actual)
        write(d/'row.json',row)
        result.append(row)
        print('shared',slot,row['total'],flush=True)
    return result

def batch(out,outer,jobs,*,overlap=False):
    import time
    start=clock()
    edits=projection(outer)
    def task(i):
        if overlap:
            limit=time.monotonic()+7200
            while not (out/f'b{i}'/'row.json').is_file():
                if time.monotonic()>=limit:
                    raise TimeoutError(i)
                time.sleep(4)
        return build(out,i,edits)
    order=[0,4,1,5]+[i for i in range(32) if i not in (0,4,1,5)]
    with ThreadPoolExecutor(max_workers=jobs) as p:
        rows=sorted((r for pair in p.map(task,order) for r in pair),key=lambda r:r['id'])
    result=dict(rows=rows,jobs=jobs,time=elapsed(start),edits=edits)
    write(out/'routed.json',result)
    return result
