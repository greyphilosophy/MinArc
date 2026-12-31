"""Instrument the joint encoder and require all its forecasts to remain identical."""
import json
from pathlib import Path
import subprocess
import sys

from ..suffix import screen
from .models import generate, once
from ..suffix.models import r


def measure(w,signals,digest,name="joint"):
    start = r.clock()
    w.mkdir()
    screen.signals(signals)
    src,trie = generate(name)
    src = once(src,'void complete(U id){','''unsigned long long occupied=0;
    U accepted=0, rejected=0, hits=0, overlong=0, shifts=0, alternate=0, retired=0;
    U epochs[4]={}, peak=0;
void complete(U id){
    U previous=target;
    if(id)++hits;''')
    src = once(src,'    if(!id && length<=24 && admit){','''    if(previous!=target)++shifts;
    if(!(wordClock&4095))++epochs[target==8192?3:target/2048];
    if(!id){
        if(length>24)++overlong;
        else if(admit)++accepted;
        else ++rejected;
    }
    if(!id && length<=24 && admit){''')
    src = once(src,'+64))id=alt;', '+64)){id=alt;++alternate;}')
    src = once(src,'if(countWords>limit)--countWords;',
               'if(countWords>limit){--countWords;++retired;}')
    src = once(src,'    complete(id);','''    complete(id);
    occupied+=countWords;
    if(countWords>peak)peak=countWords;''')
    probe = (screen.HERE/'probe.cpp').read_text()
    probe = once(probe,'    assert(backoff::trie', '''    fprintf(stderr,"%u %u %u %u %u %u %u %u %u %u %u %u %llu",
        e.wordClock,e.hits,e.accepted,e.rejected,e.overlong,e.alternate,e.retired,
        e.shifts,e.epochs[1],e.epochs[2],e.epochs[3],e.peak,e.occupied);
    assert(backoff::trie''')
    (w/'measured.cpp').write_text(probe)
    (w/'adaptive_expert.h').write_text(src)
    (w/'backoff.h').write_text(trie)
    subprocess.run(['g++','-O3','-ffp-contract=off','measured.cpp','-o','measured'],cwd=w,check=True)
    with (w/'trace').open('wb') as out:
        result=subprocess.run([w/'measured',signals,str(r.N)],check=True,stdout=out,stderr=subprocess.PIPE)
    actual = r.sha256((w/'trace').read_bytes()).hexdigest()
    r.check(actual==digest)
    fields = 'clock hits accepted rejected overlong alternate retired shifts low mid high peak occupied'
    metrics = dict(zip(fields.split(),map(int,result.stderr.split()),strict=True))
    (w/'activity.json').write_text(json.dumps(dict(metrics=metrics,forecast=actual,cost=r.elapsed(start)),indent=2)+'\n')
    return metrics


if __name__=='__main__':
    print(measure(Path(sys.argv[1]).resolve(),Path(sys.argv[2]).resolve(),
                  json.loads(Path(sys.argv[3]).read_text())['rows'][0]['forecast'], *sys.argv[4:]))
