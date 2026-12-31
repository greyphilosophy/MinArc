"""Replay the measured winner with diagnostic instrumentation."""
import json
from pathlib import Path
import sys
from diagnose import compare
from object_search import definitions, region, calgary, elapsed, clock


def run(folder, forecast):
    start=clock()
    report=json.loads(Path(__file__).with_name('object.json').read_text())
    best=min(report['rows'],key=lambda row:row['bytes'])
    bounds=region(calgary(folder))
    result=compare(folder,forecast,best['plan'],definitions=definitions(best['plan'],*bounds))
    if result['packet']!=best['packet']:
        raise ValueError('instrumentation changed packet size')
    result['total']=elapsed(start)
    return result


if __name__=='__main__':
    print(json.dumps(run(*map(Path,sys.argv[1:])),indent=2))
