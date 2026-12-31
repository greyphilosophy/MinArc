"""Check the price certificate and optionally recheck every retained byte."""
import argparse
from pathlib import Path

from check_images import ROOT, MNA, read, sha, layout

REFERENCE=ROOT/'evidence/image-refinement.json'
RESULT=ROOT/'evidence/color-channels.json'
LEAN=ROOT/'proofs/ColorChannels.lean'
MARK='-- Recorded color offers'


def certificate(rows):
    lines=[MARK,'namespace ColorChannels','open ImageModels','set_option maxRecDepth 20000',
           'set_option maxHeartbeats 6000000','','def imageRows : List Price := [']
    for j,r in enumerate(rows):
        offers=[MNA+c for _,c,_,_ in r['offers']]
        sep=',' if j+1<len(rows) else ']'
        lines.append(f"  ⟨{r['prior']}, {offers}, {r['selected']}⟩{sep} -- {r['source']}")
    total=sum(r['selected'] for r in rows)
    lines+=['','theorem valid : imageRows.all certified = true := by decide',
            f'theorem total : selectedTotal imageRows = {total} := by decide',
            f'theorem minimum : Feasible imageRows {total} ∧',
            f'    ∀ n, Feasible imageRows n → {total} ≤ n := by',
            '  rw [← total]','  exact portfolio _ valid','','end ColorChannels','']
    return '\n'.join(lines)


def check(rows, lab=None, run=None):
    old=read(REFERENCE)['rows'][2:]
    assert len(rows)==len(old)==25
    assert bool(lab)==bool(run)
    for r,prior in zip(rows,old):
        name=r['source']
        assert name==prior['source']
        assert r['restored']==r['legacy']==prior['sha256']
        assert r['prior']==prior['trial']['bytes']
        assert len(r['archive'])==64
        assert min(r[k] for k in ('stage_cpu','decode_cpu','legacy_cpu'))>0
        # Freeze the intended search on these fixtures, including all losing offers.
        before=[m for m,*_ in prior['trial']['whole']]
        expected=({(28,):[34,35],(25,26,27):[31,32,33],(18,19,20,29):[36],
                   tuple(range(18,24)):[37,38,39,40]}).get(tuple(before),[])
        assert [m for m,*_ in r['offers']]==expected
        winner=r['prior']
        for mode,cost,side,bits in r['offers']:
            assert cost==31+side+bits and side>4 and bits>=4
            if MNA+cost<winner:
                assert cost-31<=prior['n']
                winner=MNA+cost
                winning_mode=mode
        assert r['selected']==winner
        if winner==r['prior']:
            assert r['archive']==prior['trial']['archive']
        else:
            assert r['mode']==winning_mode
        if lab:
            raw=(lab/'sources'/name).read_bytes()
            d=run/name
            assert sha(raw)==prior['sha256']
            assert raw==(d/'out').read_bytes()==(d/'legacy').read_bytes()
            old_wire=(d/'before').read_bytes()
            assert sha(old_wire)==prior['trial']['archive']
            wire=(d/'wire').read_bytes()
            assert len(wire)==winner and sha(wire)==r['archive']
            plan=layout(wire,raw)
            if winner<r['prior']:
                assert plan['groups']==[[0,r['mode'],len(raw),winner-MNA-31]]
            log=(run/(name+'.log')).read_text().splitlines()
            assert [list(map(int,x.split()[1:])) for x in log if x.startswith('image ')]==prior['trial']['whole']+r['offers']
    assert LEAN.read_text().split(MARK)[1:]==[certificate(rows).split(MARK)[1]]
    print('Verified 25 image comparisons and the Lean certificate inputs.')


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('enable assertions')
    parser=argparse.ArgumentParser()
    parser.add_argument('--lab',type=Path)
    parser.add_argument('--run',type=Path)
    args=parser.parse_args()
    check(read(RESULT),args.lab,args.run)
