"""Current Calgary leaderboard, evidence levels, and finite competitors.

A posted length can define a target but cannot by itself supply a decoder.
"""
import hashlib
import json
from pathlib import Path

HERE=Path(__file__).resolve().parent
X=HERE.parent
ROOT=X.parents[1]
TARGET='3a1586fb28c0d9b767e561b604092ce73336cd3eedc5df0f29c9db1a63f0f124'
EVIDENCE={
    645667: ('source packaging','historical.py'),
    603416: ('PAsQDa adapter','historical.json'),
    589863: ('PAQAR joint search','pasqda/joint.py'),
    580170: ('recursive reader','recursive.json'),
    574266: ('record segmentation','composition.h'),
    570421: ('LSTM description and ELF split','rivals.json'),
    567847: ('targeted PPM and ELF split','backoff.h'),
    561481: ('five-stream source import','inclusion.json'),
    548447: ('ELF split','rivals.json'),
    544546: ('ELF split','rivals.json'),
    540067: ('ELF split','rivals.json'),
    537172: ('reported architecture','champions/models.h'),
    529104: ('source-level seismic ablations','champions/geo.cpp'),
    511909: ('package replay and splice','../champion_budget.py'),
}


def entries():
    hashes={row['archive']:row['archive_sha256'] for row in
            json.loads((X/'rivals.json').read_text())}
    hashes.update({
        603416:'cc3a9bd3471747f20d3b50279350d8ce35e33a47dee5e0cbe77f035ad60490cb',
        561481:'61ba916a54585498b08d2a7b650fa11377e26f3e886298403ffc59bc2b450610',
        529104:'69ab68289e29e788d806c13e409e02b148260c48232fdff989bb846ff544add2',
        511909:'341b193bb986db06e0fdd78001362c09d5511cc7a1aee378f8907e9d937c7b02'})
    for line in (HERE/'standings.tsv').read_text().splitlines():
        price,name,date,url=line.split('\t')
        if url == '-':
            url = ''
        price=int(price)
        evidence,path=EVIDENCE.get(price,('target only',None))
        if path and not (X/path).is_file():
            raise ValueError(path)
        yield dict(author=name,date=date,price=price,url=url,evidence=evidence,
                   reference=path,archive=hashes.get(price))


def match_archive(data):
    """Match the raw package, without running it or inferring price from ZIP size."""
    digest=hashlib.sha256(data).hexdigest()
    return next((row for row in entries() if row['archive']==digest),None)


def verify_output(data):
    offset=0
    for line in (ROOT/'research/calgary.sha256').read_text().splitlines():
        digest,name=line.split()
        if not name or hashlib.sha256(data[name]).hexdigest()!=digest:
            raise ValueError(name)
        offset+=len(data[name])
    if len(data)!=14 or offset!=3141622:
        raise ValueError("wrong corpus")
    return offset


def gap(price):
    """Decompose the difference against three known data-package boundaries."""
    values={561481:sum(json.loads((X/'inclusion.json').read_text())['layout']['streams'])+131,
            529104:519064,511909:498866}
    data=values[price]
    ours=496323+37781+4573+18249
    return ours-data,(571239-ours)-(price-data)


if __name__=='__main__':
    import sys
    if len(sys.argv)==1:
        print(json.dumps(list(entries()),indent=2))
    else:
        for path in sys.argv[1:]:
            print(path,match_archive(Path(path).read_bytes()))
