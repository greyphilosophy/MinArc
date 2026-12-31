"""Verify the additional default selection stage from PR 57 on both portfolios."""
import argparse
import json
from pathlib import Path
import sys
import tempfile
from unittest.mock import patch

from check_refinement import ROOT, EVIDENCE, MNA, STANDARD, read, sha

RECEIPTS=ROOT/'evidence/image-routing.json'
MODULES=('__init__','automatic','bitpack','targets','transforms','splice','x86_general','semantic')


def verify(d, lab=None):
    measurements=read(EVIDENCE)
    assert d['revision']=='fea88cb60974643caadd2d91faaab724677c097c'
    assert d['modules']==dict(zip(MODULES,[53,3213,5893,13815,4304,2639,4934,1319]))
    assert d['cli']==34889 and measurements['trial']['components']['minarc.py']==33412
    if lab:
        sys.path.insert(0,str(ROOT))
        import minarc as m
        assert (ROOT/'minarc.py').stat().st_size==d['cli']
        for name,size in d['modules'].items():
            assert (ROOT/'optimization'/(name+'.py')).stat().st_size==size
    for side in ('base','trial'):
        assert len(d[side])==27
        for row in measurements['rows']:
            name=row['source']
            prior=row[side]
            r=d[side][name]
            stats=r['auto']
            assert stats['prior_bytes']==prior['bytes']==stats['selected_bytes']
            assert r['same'] and stats['winners']=={'prior':1}
            assert r['archive']==prior['archive'] and r['cpu']>0 and stats['cpu_ns']>0
            if lab:
                src=(lab.parent if name in STANDARD else lab/'sources')/name
                wire=(lab/side/name/'wire').read_bytes()
                assert sha(wire)==r['archive'] and m.digest(src)==row['sha256']
                audit={}
                with tempfile.TemporaryDirectory() as td, patch.object(
                        m,'member',return_value=wire[MNA:]) as member:
                    out=Path(td)/'check'
                    m.pack(src,out,Path(td),8*m.MIB,(),stats=audit,automatic=True)
                    member.assert_called_once()
                    assert out.read_bytes()==wire
                    for field,value in stats.items():
                        if field!='cpu_ns':
                            assert audit['auto'][field]==value
        cpu=sum(r['auto']['cpu_ns'] for r in d[side].values())/1e9
        assert round(cpu,9)==d['cpu'][side]
    print('54 automatic choices retained the verified wires.')


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('enable assertions')
    parser=argparse.ArgumentParser()
    parser.add_argument('--lab',type=Path)
    verify(read(RECEIPTS), parser.parse_args().lab)
