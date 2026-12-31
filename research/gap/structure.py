"""Check two structural hypotheses independently on manifest-verified data."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from research.structured_bench import corpus

def verify(files):
    pic,geo=files['pic'],files['geo']
    # The reference starts its picture history cursor at 50000. Reversing
    # whole rows leaves these within-row column numbers unchanged.
    cols=[j for j in range(1728) if (50010+j)%1728>=1406 or (51072+j)%1728<=34]
    if len(cols)!=357 or any((pic[r+j//8]>>(7-j%8))&1
            for j in cols for r in range(0,len(pic),216)):
        raise ValueError('unexpected bitmap column')
    # Compare 24 candidate 200-byte template windows before applying the
    # sample writes. One window overlaps the samples at absolute byte 98304.
    matched=0
    written=set()
    for k in range(1,25):
        seq=5*k-k//3
        channel=seq%48
        pos=channel+5*(channel//24)
        field=40*(pos-2)-(pos>=47)
        header=bytearray(geo[:200])
        for index in (59,95,139):header[index]=channel+1
        header[61]=seq//24+1
        header[63]=channel%24+1
        header[93]=header[135]=seq//48+1
        header[111]=seq+1
        for index in (115,118,148,149):header[index]=0
        header[150:152]=field.to_bytes(2,'big')
        for index in (179,183):header[index]+=pos
        start=5576*k-4296*(k//3)
        n=128 if k==23 else 200
        if header[:n]!=geo[start:start+n]:raise ValueError('unexpected sample header')
        written.update(range(start,start+n))
        matched+=n
    if matched!=4728 or len(written)!=matched:raise ValueError('overlapping windows')
    print('Implicit zero bits',len(cols)*(len(pic)//216))
    print('Template bytes retained',matched)
    print('LF markers in book1',files['book1'].count(b'\n'))
    print('Joined lines in book1',files['book1'].count(b'+\n'))

if __name__=='__main__':
    verify(corpus(Path(sys.argv[1])))
