"""Reuse the bank address store for the first predictor key too."""
import json,sys
from pathlib import Path
import composition_search as c
from certify_composition import verify_winner

def factor(src):
    src = c.once(src,'''    shl eax,7
    add eax,offset weights
    stosd
    mov edx,r8d
    xor ecx,ecx; inc ch''','''    mov edx,r8d
    xor ecx,ecx; inc ch
    jmp .store''')
    return c.once(src,'''    shl eax,7
    add eax,offset weights
    stosd
    shr edx,8
    add ch,8''','''    shr edx,8
    add ch,8
.store:
    shl eax,7
    add eax,offset weights
    stosd''')

def run(w, parent):
    t=c.clock()
    w.mkdir()
    data=json.loads((parent/'results.json').read_text())
    r=data['best']
    old=(parent/'winner.run').read_bytes()
    if data['phase']!='shared' or c.sfx.sha(old)!=r['sha']:
        raise ValueError('parent')
    for name in ['digits','loader.ld']:
        (w/name).write_bytes((parent/name).read_bytes())
    params=(.014,.11,1.15e-10,*c.RATES[r['policy']])
    args=(w,params,c.N,old[r['loader']:-r['tail']],old[-r['tail']:],8,False,0,r['salt'],True)
    if c.link(*args)!=old:
        raise ValueError('control')
    image=c.link(*args,compact=True)
    cert=dict(bytes=len(image),sha=c.sfx.sha(image))
    verify_winner(w,image,cert)
    (w/'winner.run').write_bytes(image)
    (w/'winner.run').chmod(0o755)
    result=dict(parent=r['sha'],packed=r['packed'],tail=r['tail'],
                loader=len(image)-r['packed']-r['tail'],total=len(image),
                sha=cert['sha'],cost=c.elapsed(t))
    (w/'results.json').write_text(json.dumps(result))
    print(result)

if __name__=='__main__':
    run(*map(Path,sys.argv[1:]))
