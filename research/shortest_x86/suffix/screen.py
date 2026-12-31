import hashlib
import json
from pathlib import Path
import subprocess
import sys
from .models import generate, PLANS, SECOND, THIRD, FOURTH, r

HERE=Path(__file__).resolve().parent
PIN='c704aaea42d9c0d1a942f47640ebb527c97667b6a61132ec86b13e8baee6eb0b'


def signals(path):
    with path.open('rb') as f:
        r.check(hashlib.file_digest(f,'sha256').hexdigest()==PIN)


def compile_model(w,name,render=generate):
    src,trie=render(name)
    (w/'backoff.h').write_text(trie)
    (w/'adaptive_expert.h').write_text(src)
    subprocess.run(['g++','-O3','-ffp-contract=off','-I',w,HERE/'probe.cpp','-o',w/'probe'],check=True)
    return src


def screen(w,path,menu=PLANS,render=generate):
    start=r.clock()
    w.mkdir()
    signals(path)
    rows={}
    for name in menu:
        compile_model(w,name,render)
        vals=subprocess.check_output([w/'probe',path,'524288']).split()
        rows[name]=list(map(float,vals))
        print(name,rows[name],flush=True)
        (w/'screen.json').write_text(json.dumps(dict(rows=rows,cost=r.elapsed(start)),indent=2)+'\n')


if __name__=='__main__':
    screen(*(Path(p).resolve() for p in sys.argv[1:3]),menu={"first":PLANS,"second":SECOND,"third":THIRD,"fourth":FOURTH}[sys.argv[3] if len(sys.argv)>3 else "first"])
