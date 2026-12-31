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


if __name__ == '__main__':
    folder,cal = map(Path,sys.argv[1:])
    folder.mkdir()
    for name,raw in [*[(key,bytes(8192)+val) for key,val in samples()
                       if key in ('lanes','waves')],('calgary',corpus(cal))]:
        row=measure(raw)
        print(name,row['winner'],row['output_bytes'],flush=True)
        (folder/(name+'.json')).write_text(json.dumps(row,indent=2)+'\n')
