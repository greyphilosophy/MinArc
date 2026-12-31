"""Compare the pinned winner against all 14 Calgary files in manifest order."""
import json,resource,subprocess,sys,time
from pathlib import Path
from transform_classes import HERE,require,digest

def corpus(cal):
    files=[]
    for line in (HERE/'../../calgary.sha256').read_text().splitlines():
        h,name=line.split()
        raw=(cal/name).read_bytes()
        require(digest(raw)==h)
        files.append(raw)
    require(len(files)==14 and sum(map(len,files))==3141622)
    return b''.join(files)

if __name__=='__main__':
    image,cal,out=map(Path,sys.argv[1:])
    target=corpus(cal)
    sha=digest(image.read_bytes())
    require(sha in {
        'b06d03dbc1fabfc8c3477220b129314d9d7ed7587daf9e2dda94345f23dc8316',
        'f23aad02ef4ae1211453a3f315be8a83f05a48ab4a0c5393fc95eb77a6583e32',
        'f779da06709b976cfaa068b9f84e912fc7c622319e11b6ac6f212c3ce68ead03',
        'ab7d5d9c859dccf906bbea8feffc439a6ec2524353cefdabc7d8ffd41200e193',
        '369d7d0e55f46a625263dc86ee96acfc5370ddbd4b0822c4dfcf30586a5209c1',
        'eb92c0375ca7cac14e3e6be0ef95ff39d9126047f35a0cf3b715735300614d11',
        'cd4ddd2d77164c2dff3a7833a69d81e9c335d4f34d7813131e9409447dfdaf43',
    })
    start=time.monotonic()
    run=subprocess.run([image.resolve()],stdout=subprocess.PIPE)
    u=resource.getrusage(-1)
    row=dict(image=sha,exit=run.returncode,wall=time.monotonic()-start,
             user=u.ru_utime,system=u.ru_stime,peak_KiB=u.ru_maxrss,
             size=len(run.stdout),output=digest(run.stdout),exact=run.stdout==target)
    out.write_text(json.dumps(row,indent=2))
    print(row)
    require(run.returncode==0 and row['exact'])
