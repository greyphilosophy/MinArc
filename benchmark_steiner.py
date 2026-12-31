"""Reprice cached native fits, run General's packer and audit every new page."""
import hashlib
import json
from pathlib import Path
import resource
import sys
import time
from unittest.mock import patch
import minarc as m
from optimization import steiner as s

start = time.perf_counter()
name,folder,work = sys.argv[1:]
folder,work = Path(folder).resolve(),Path(work).resolve()
src = folder/name
raw = src.read_bytes()
ref = next(r for r in json.loads(Path('evidence/controller.json').read_text())['results']
           if r['source']==name)
fit = folder/(name+'-fit')
def check(ok):
    if not ok:
        raise ValueError('invalid certificate')
def sha(data):
    return hashlib.sha256(data).hexdigest()

check(sha(raw)==ref['raw_sha256'])
offers = {k:(fit/k).read_bytes() for k in ('packet','online','expert','joint')}
offers.update(literal=b'\0'+raw, images=(fit/'wire').read_bytes()[88:])
check({k:sha(v) for k,v in offers.items()}==ref['member_sha256'])
work.mkdir()
stats = {}
def cached(data,tmp):
    check(data==raw)
    return min(offers.values(),key=len)

pages = []
original = s.solve
def measured(page):
    packet,row = original(page)
    pages.append((page,packet))
    print(len(pages),row['minimum'],flush=True)
    return packet,row

wire = work/'selected'
with patch.object(m,'member',side_effect=cached),patch.object(s,'solve',side_effect=measured):
    m.pack(src,wire,work,8*m.MIB,(),stats=stats,automatic=True,steiner=True)
g = stats['reconstruction']
old = 89+sum(3+r['legacy'] for r in g['plans'])
new = 89+sum(3+min(r['legacy'],r['minimum']) for r in g['plans'])
check(new==g['candidate_bytes'] and g['prior_bytes']==stats['auto']['selected_bytes'])
check(wire.stat().st_size==min(new,g['prior_bytes']))
data = dict(source=name,input_bytes=len(raw),raw_sha256=sha(raw),archive=sha(wire.read_bytes()),
            selected=wire.stat().st_size,legacy=old,graph=new,stats=stats,
            cpu=time.process_time(),wall=time.perf_counter()-start)
(work/'encoded.json').write_text(json.dumps(data))
cpu,wall = time.process_time(),time.perf_counter()
for i,(page,packet) in enumerate(pages):
    proof,record = original(page,prune=False,crosscheck=True)
    check(proof==packet and s.read(proof,len(page))==page)
    check(record['minimum']==g['plans'][i]['minimum'])
    g['plans'][i]['unpruned']=[r['price'] for r in record['proposals']]
data.update(audit_cpu=time.process_time()-cpu,audit_wall=time.perf_counter()-wall,
            peak_kib=resource.getrusage(0).ru_maxrss)
(work/'checked.json').write_text(json.dumps(data))
