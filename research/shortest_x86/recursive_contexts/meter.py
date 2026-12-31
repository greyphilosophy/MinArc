import resource,subprocess,sys,time,json
from pathlib import Path
t=time.monotonic()
proc=subprocess.run([sys.executable,str(Path(__file__).with_name('replay.py')),*sys.argv[1:]])
wall=time.monotonic()-t
r=resource.getrusage(-1)
Path('meter.json').write_text(json.dumps(dict(exit=proc.returncode,user=r.ru_utime,system=r.ru_stime,cpu=r.ru_utime+r.ru_stime,wall=wall,maxrss_KiB=r.ru_maxrss),indent=2))
sys.exit(proc.returncode)
