"""Price and rerun the standard SFX menu on the two regressions and Calgary."""
import json
import resource
import subprocess
import sys
import tempfile
from pathlib import Path
from research.bench_guild import samples
from ..suffix.models import r


def measure(data):
    t = r.clock()
    with tempfile.TemporaryDirectory() as td:
        source = Path(td)/'source'
        exe = Path(td)/'winner'
        source.write_bytes(data)
        result = json.loads(subprocess.check_output(
            [sys.executable,'minarc.py','sfx',source,exe,'--lean']))
        source.unlink()
        check = r.clock()
        output = subprocess.check_output([exe], cwd=td, env={}, stdin=subprocess.DEVNULL)
        r.check(output == data and exe.stat().st_size == result['output_bytes'])
        result['replay'] = r.elapsed(check)
        result['inclusive'] = r.elapsed(t)
        result['child_peak_kib'] = resource.getrusage(-1).ru_maxrss
        return result


def corpus(cal):
    data = bytearray()
    for line in (r.X.parent/'calgary.sha256').read_text().splitlines():
        digest, name = line.split()
        content = (cal/name).read_bytes()
        r.check(r.sha256(content).hexdigest()==digest)
        data.extend(content)
    return bytes(data)


def direct(data,folder):
    """Benchmark the nine Guild families independently of non-Guild readers."""
    from optimization import sfx
    t=r.clock()
    rows=[]
    with tempfile.TemporaryDirectory() as td:
        w=Path(td)
        sfx.tool(w,'gcc','-O3',sfx.BASE/'encode.c','-o','encode')
        for search in (sfx.guild_candidates,sfx.numerical_candidates):
            for name,info,offers in sfx.finalists(data,w,search):
                image=w/'image'
                image.chmod(0o700)
                size=image.stat().st_size
                print(name,size,flush=True)
                begin=r.clock()
                result=subprocess.run([image],cwd=w,env={},stdin=subprocess.DEVNULL,capture_output=True)
                r.check(result.returncode==0 and not result.stderr and result.stdout==data)
                row=dict(name=name,bytes=size,reader=size-info['payload'],offers=offers,
                         sha256=sfx.sha(image.read_bytes()),replay=r.elapsed(begin),**info)
                rows.append(row)
                (folder/'progress.json').write_text(json.dumps(rows))
    best=sfx.choose([item['bytes'] for item in rows])
    claim=sfx.statement(len(data),rows,best,guild_only=True)
    source=(sfx.ROOT/'proofs/SFX.lean').read_text()+'\n'+claim+'\n'
    sfx.tool(sfx.ROOT,'lean','-DwarningAsError=true','--stdin',data=source.encode())
    report=dict(input_bytes=len(data),input_sha256=sfx.sha(data),candidates=rows,
                winner=rows[best]['name'],output_bytes=rows[best]['bytes'],
                output_sha256=rows[best]['sha256'],claim=claim,lean_checked=True,
                inclusive=r.elapsed(t),child_peak_kib=resource.getrusage(-1).ru_maxrss)
    (folder/'direct.json').write_text(json.dumps(report,indent=2)+'\n')


if __name__ == '__main__':
    if sys.argv[1:2]==['--guild-only']:
        folder,cal=map(Path,sys.argv[2:])
        folder.mkdir()
        direct(corpus(cal),folder)
        sys.exit(0)
    folder,cal = map(Path,sys.argv[1:])
    folder.mkdir()
    for name,raw in [*[(key,bytes(8192)+val) for key,val in samples()
                       if key in ('lanes','waves')],('calgary',corpus(cal))]:
        row=measure(raw)
        print(name,row['winner'],row['output_bytes'],flush=True)
        (folder/(name+'.json')).write_text(json.dumps(row,indent=2)+'\n')
