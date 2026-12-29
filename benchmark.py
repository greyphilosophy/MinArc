"""Measure CPU and wall time around the complete public command. Supply the original enwik9."""
import tempfile,subprocess,json,hashlib,random,time,resource,sys
from pathlib import Path as P
root=P(__file__).resolve().parent
original=P(sys.argv[1])
with original.open("rb") as f:
 if hashlib.file_digest(f,'sha256').hexdigest()!='159b85351e5f76e60cbe32e04c677847a9ecba3adc79addab6f4c6c7aa3744bc':sys.exit('expected enwik9')
ed='Slim' if (root/'core/slim').exists() else 'General'
out=sys.stdout
file=original.open('rb')
cases={}
for k in [0,500000000,999737856]:
 file.seek(k)
 cases[f'enwik9@{k}']=file.read(262144)
cases['mixed binaries']=P('/usr/bin/bash').read_bytes()[:131072]
cases['noise']=random.Random(3787380).randbytes(131072)
cases['repeated XML']=(b'<title>MinArc</title>\n<date>2026</date>\n'*4096)
cases['periodic binary']=bytes(range(256))*512
for name,data in cases.items():
  with tempfile.TemporaryDirectory() as d:
   src=P(d)/'input';arc=P(d)/'archive';dst=P(d)/'recovered';src.write_bytes(data)
   cmd=[sys.executable,root/'minarc.py']
   def run(*args):
    t=time.monotonic();u=resource.getrusage(resource.RUSAGE_CHILDREN)
    r=json.loads(subprocess.check_output(cmd+list(args)))
    v=resource.getrusage(resource.RUSAGE_CHILDREN)
    r['wall_s']=round(time.monotonic()-t,5);r['cpu_s']=round(v.ru_utime+v.ru_stime-u.ru_utime-u.ru_stime,5)
    return r
   c=run('compress',src,arc);u=run('decompress',arc,dst)
   if dst.read_bytes()!=data:raise RuntimeError("restore mismatch")
   row=dict(name=name,edition=ed,sha256=hashlib.sha256(data).hexdigest(),compress=c,decompress=u)
   print(json.dumps(row),file=out,flush=True)
