"""Price an executable prefix and the Calgary geo header in one adaptive stream."""
import json, struct, subprocess
import boot, carry
from boot import HERE,r

GRID=[(p,a,s) for p in (0.007,0.014,0.021) for a in (0.025,0.05,0.1)
      for s in (7e-11,1e-10,1.3e-10)]
# Identity and column-first scans of the 4,800 byte header.
WIDTHS=(1,25,200)
def reorder(data,width):
    return b''.join(data[j::width] for j in range(width))

def source(width,params):
    code=(HERE/'compact.S').read_text()
    for old,v in zip(('prior: .float 0.014','alpha: .float 0.05','rate: .float 1e-10'),params):
        code=r.once(code,old,old.split('.float')[0]+'.float '+str(v))
    if width!=1:
        code=r.once(code,'outbuf: .skip LENGTH','outbuf: .skip LENGTH+4800')
        code=r.once(code,'#ifdef CHECK\n    mov edi,1',f'''
    mov esi,offset outbuf+24744
    mov edi,offset outbuf+LENGTH
    mov ecx,4800
    rep movsb
    mov edi,offset outbuf+24744
    mov edx,{4800//width}
.column:
    mov ecx,{width}
    mov esi,offset outbuf+LENGTH
    add esi,{4800//width}
    sub esi,edx
.row:
    mov al,[rsi]
    stosb
    add esi,{4800//width}
    loop .row
    dec edx
    jnz .column
#ifdef CHECK
    mov edi,1''')
    return code

def tune(w,path):
    t=r.clock()
    w.mkdir(parents=True)
    inner=path.read_bytes()
    base=json.loads((HERE/'boot.json').read_text())
    masks=base['rows'][base['selected']-1]['masks']
    if r.digest(inner)!=json.loads((HERE/'fusion.json').read_text())['rows'][0]['inner']:
        raise ValueError('expected verified round 10 inner')
    (w/'masks.inc').write_text("""static Z masks[32];
static float knobs[3];
#define PREFIX_WIDTH 32
#define PREFIX_PRIOR knobs[0]
#define PREFIX_ALPHA knobs[1]
#define PREFIX_RATE knobs[2]
""")
    (w/'host.c').write_text("""#define main prior_main
#include "prefix.c"
#undef main
int main(void){
 if(fread(knobs,4,3,stdin)!=3||fread(masks,8,32,stdin)!=32)return 2;
 return prior_main();
}
""")
    tool=r.s.backend().tool
    tool(w,'gcc','-O3','-ffp-contract=off','-DHOST','-DMIX_PREFIX','-DDISCOVERY_MASK',
         '-DLENGTH=29544','-I',str(w),'-I',str(HERE),'host.c','-o','encode')
    (w/'digits').write_bytes(boot.encode(masks))
    (w/'loader.ld').write_text((HERE/'pasqda/image.ld').read_text().replace('. = ALIGN(8);',''))
    tool(w,'gcc','-O2',HERE/'handoff.c','-o','observe')
    rows=[]
    for width in WIDTHS:
        front=r.normalize(inner[:24744])+reorder(inner[24744:29544],width)
        for params in GRID:
            start=r.clock()
            data=struct.pack('<3f32Q',*params,*masks)+front
            packed=tool(w,'./encode',data=data)
            (w/'payload').write_bytes(packed+inner[29544:])
            (w/'reader.S').write_text(source(width,params))
            tool(w,'gcc','-nostdlib','-static','-no-pie','-Wl,--build-id=none',
                 '-Wl,-T,loader.ld','-DLENGTH=29544','-DFILTER_SIZE=24744',
                 f'-DPACKED={len(packed)}','reader.S','-o','packed')
            r.s.backend().strip_sections(w/'packed')
            image=(w/'packed').read_bytes()
            if not image.endswith(packed+inner[29544:]):
                raise ValueError('layout')
            if width==1 and params==(.014,.05,1e-10) and r.digest(image)!=base['image']:
                raise ValueError('control drift')
            if subprocess.check_output(['./observe'],cwd=w,timeout=90)!=inner:
                raise ValueError('handoff failed')
            (w/f'elf{len(rows)}').write_bytes(image)
            rows.append(dict(width=width,params=params,packed=len(packed),total=len(image),
                             digest=r.digest(image),cost=r.elapsed(start)))
        print(width,min(v['total'] for v in rows if v['width']==width),flush=True)
    report=dict(rows=rows,search=r.elapsed(t),inner=r.digest(inner))
    (w/'prices.json').write_text(json.dumps(report))
    return report

def verify(w,path,report):
    start=r.clock()
    prior=json.loads((HERE/'boot.json').read_text())
    index=min(range(len(report['rows'])),key=lambda i:report['rows'][i]['total'])
    candidate=(w/f'elf{index}').read_bytes()
    if r.digest(candidate)!=report['rows'][index]['digest']:
        raise ValueError('candidate drift')
    (w/'packed').write_bytes(candidate)
    inner=path.read_bytes()
    carry.observe(w,inner)
    carry.check_lean(w,len(inner))
    replay=carry.identity(candidate,inner,'stdout')
    if not carry.source_evidence(replay) or prior['output']!=replay['target']:
        raise ValueError('replay binding')
    report.update(index=index,binding=replay,verification=r.elapsed(start))
    (w/'verified.json').write_text(json.dumps(report))
    return report

# Replay-backed dequantization reference. Never execute supplied files.
EXTRA=[(p,a,s) for p in (.012,.014,.016) for a in (.05,.08,.1,.12) for s in (9e-11,1e-10)]
REFERENCE='2bf7ab2536e1bb7208ddba74e08592caae5bd2bf03a2a2eabc62dc22791bfa1a'
INNER='320c7b9315e8db240eeab689df8a9eb35afae6c41c530c65caf5a8f5484449f7'
def transfer(w,ref,corpus):
    start=r.clock()
    w.mkdir(parents=True)
    target=dict(r.cases(corpus))['calgary-solid']
    old=json.loads((HERE/'partition_reference.json').read_text())
    original=ref.read_bytes()
    if (r.digest(original)!=REFERENCE or old['winner']!=REFERENCE or
        old['output']!=r.digest(target) or old['bytes']!=len(original)):
        raise ValueError('wrong reference')
    digits=original[986:1086]
    masks=boot.expand(digits)
    if len(masks)!=32 or boot.encode(masks)!=digits:
        raise ValueError('masks')
    tool=r.s.backend().tool
    (w/'digits').write_bytes(digits)
    (w/'loader.ld').write_text((HERE/'pasqda/image.ld').read_text().replace('. = ALIGN(8);',''))
    tool(w,'gcc','-O2',HERE/'handoff.c','-o','observe')
    def build(params,stream):
        prior,alpha,rate=params
        src=(HERE/'partition_loader.S').read_text()
        src=r.once(src,'prior: .float 0.014',f'prior: .float {prior}')
        src=r.once(src,'alpha: .float 0.05',f'alpha: .float {alpha}')
        (w/'code.S').write_text(src)
        (w/'payload').write_bytes(stream+original[14030:])
        tool(w,'gcc','-nostdlib','-static','-no-pie','-Wl,--build-id=none',
             '-Wl,-T,loader.ld','-DLENGTH=29544','-DFILTER_SIZE=24744','-DNDIGITS=100',
             f'-DPACKED={len(stream)}',f'-DSPEED={rate}','-DSMALL','code.S','-o','packed')
        r.s.backend().strip_sections(w/'packed')
        image=(w/'packed').read_bytes()
        if not image.endswith(digits+stream+original[14030:]):
            raise ValueError('tail layout')
        return image
    if build((.014,.05,9e-11),original[1086:14030])!=original:
        raise ValueError('rebuild')
    inner=subprocess.check_output(['./observe'],cwd=w,timeout=90)
    if r.digest(inner)!=INNER or inner[29544:]!=original[14030:]:
        raise ValueError('inner drift')
    front=r.normalize(inner[:24744])+inner[24744:29544]
    boot.host(w,len(front))
    inc=(w/'masks.inc').read_text().replace('1e-10f','knobs[2]').replace('0.05f','knobs[1]').replace('0.014f','knobs[0]')
    (w/'masks.inc').write_text('static float knobs[3];\n'+inc)
    src=(w/'screen.c').read_text().replace('if(fread(masks','if(fread(knobs,4,3,stdin)!=3||fread(masks')
    (w/'screen.c').write_text(src)
    tool(w,'gcc','-O3','-DHOST','-DMIX_PREFIX','-DDISCOVERY_MASK','-I',str(w),'-I',str(HERE),
         '-ffp-contract=off','-DLENGTH=29544','screen.c','-o','encode')
    rows=[]
    for params in EXTRA:
        t=r.clock()
        stream=tool(w,'./encode',data=struct.pack('<3f32Q',*params,*masks)+front)
        image=build(params,stream)
        if subprocess.check_output(['./observe'],cwd=w,timeout=90)!=inner:
            raise ValueError('inner mismatch')
        if params==(.014,.05,9e-11) and image!=original:
            raise ValueError('reference mismatch')
        if not rows or len(image)<min(row['total'] for row in rows):
            (w/'winner.run').write_bytes(image)
        rows.append(dict(params=params,packed=len(stream),total=len(image),
                         digest=r.digest(image),cost=r.elapsed(t)))
    best=min(range(len(rows)),key=lambda i:rows[i]['total'])
    (w/'packed').write_bytes((w/'winner.run').read_bytes())
    carry.observe(w,inner)
    carry.check_lean(w,len(inner))
    result=dict(rows=rows,index=best,inner=INNER,source=REFERENCE,output=r.digest(target),
                evidence='exact handoff plus prior replay under equivalent launch',total=r.elapsed(start))
    (w/'result.json').write_text(json.dumps(result))
    return result
