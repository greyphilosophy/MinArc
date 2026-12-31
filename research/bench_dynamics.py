"""Build each candidate over the pinned, unchanged specialized groups."""
import json,struct,sys,subprocess
from pathlib import Path
from unittest.mock import patch
from research.bench_geometry import pinned, GROUP, m, sha, cpu

def run(root,name):
    start=cpu()
    raw,_,digest,_,prefix,groups,n,_=pinned(root,name)
    with (root/(name+'.all')).open('rb') as f:
        rows=[]
        while header:=f.read(5):
            mode,size=struct.unpack('<BI',header)
            body=f.read(size)
            assert len(body)==size and mode==65
            desc=4*body[0]+1
            member=prefix+GROUP.pack(0,mode,n,size)+body
            rows.append(dict(program=body[:desc].hex(),payload=size-desc,total=len(member)+88,sha=sha(member)))
            if len(rows)==1 or len(member)<len(best): best=member
    out=root/(name+'-dynamics')
    out.mkdir(exist_ok=True)
    wire=out/'selected.mna'
    def cached(data,temp):
        assert data==raw
        return best
    with patch.object(m,'member',side_effect=cached):
        m.pack(root/name,wire,out,8*m.MIB,(),stats={},automatic=True)
    assert wire.read_bytes()[88:]==best
    report=dict(rows=rows,groups=groups,fixed=88+len(prefix)+10,raw=sha(raw),trace=digest,
                selected=m.digest(wire),size=wire.stat().st_size,frame_check_cpu=cpu()-start)
    (out/'prices.json').write_text(json.dumps(report,indent=2))
    subprocess.run([sys.executable,'minarc.py','decompress',wire,out/'restored','-j1'],check=True)
    assert (out/'restored').read_bytes()==raw
    print('Exact',name,wire.stat().st_size)
if __name__=='__main__':
    run(Path(sys.argv[1]).resolve(),sys.argv[2])
