"""Check offline receipts and generate the finite Lean witness and work order."""
import csv
import hashlib
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
ORDER = 'book1 book2 paper1 paper2 news bib trans progc progl progp obj1 obj2 geo pic'.split()
PIN = '8a0197cedbb2e383a780fb9ac00951c540b1c8b54795ff2325d996e25b472264'
OUTPUT = '3a1586fb28c0d9b767e561b604092ce73336cd3eedc5df0f29c9db1a63f0f124'


def check(condition):
    if not condition:
        raise ValueError('invalid Calgary split evidence')


def sha(data):
    return hashlib.sha256(data).hexdigest()


def manifest():
    return {n: h for h,n in (line.split() for line in
            (HERE.parents[1]/'calgary.sha256').read_text().splitlines())}


def references():
    with (HERE/'forum.csv').open() as f:
        labels,*rows = csv.reader(f)
    check(len(rows)==14 and len(labels)==7)
    prices = {n:[int(x.removeprefix('~')) for x in cells] for n,*cells in rows}
    check(set(prices)==set(ORDER))
    check(list(map(sum,zip(*prices.values(),strict=True)))==
          [615268,544830,538751,533116,527566,523936])
    return prices


def collect(w, recovered, exe):
    target = recovered.read_bytes()
    check(sha(exe.read_bytes())==PIN and exe.stat().st_size==569139)
    check(len(target)==3141622 and sha(target)==OUTPUT)
    charges=json.loads((w/'charges.json').read_text())
    offsets=json.loads((w/'rows.json').read_text())
    check(sha((w/'coded').read_bytes())==
          'b41500bf553a22d424a38eb25496af8cbdb12e25608b4654bf9d7ac67596919f')
    rows={}
    for i,n in enumerate(ORDER):
        path=w/n
        receipt=json.loads((path/'price.json').read_text())
        blob=(path/'standalone').read_bytes()
        check(sha(blob)==receipt['sha'] and len(blob)==receipt['elf'])
        if i<12:
            index,emitted,restart=charges[i]
            check(index==i and receipt['main']==(path/'coded').stat().st_size+4)
            side=offsets[i][1]-(offsets[i-1][1] if i else 0)
        else:
            emitted=restart=receipt['main']-(0 if n=='geo' else 4)
            side=0
        output=(path/'standalone.out').read_bytes()
        rows[n]=dict(lookahead=0 if n=='geo' else 4,emitted=emitted,side=side,restart=restart,output=sha(output),
                     size=len(output),**receipt)
    check(b''.join((w/n/'standalone.out').read_bytes() for n in manifest())==target)
    return dict(winner=PIN,output=OUTPUT,files=rows)


def audit(data):
    refs=references()
    files=data['files']
    check(data['winner']==PIN and data['output']==OUTPUT and list(files)==ORDER)
    grid=json.loads((HERE.parent/'inheritance/grid.json').read_text())
    check(any(row['sha']==PIN and row['total']==569139 and row['packed']==14768
              for row in grid['single_keep']['repack']['rows']))
    hashes=manifest()
    check(sum(x['size'] for x in files.values())==3141622)
    check(sum(files[n]['emitted'] for n in ORDER[:12])==493002)
    check([files[n]['emitted'] for n in ORDER[12:]]==[42267,18249])
    check([x['side'] for x in files.values()]==[1820,2124,59,114,456]+[0]*9)
    result=[]
    for i,(name,x) in enumerate(files.items()):
        check(x['output']==hashes[name] and x['size']>0)
        check(len(bytes.fromhex(x['sha']))==32 and x['decode_seconds']>0)
        check(x['header']==11+x['side']-(5 if i==0 else 0))
        check(min(x['main'],x['emitted'],x['restart'])>4)
        reader=x['elf']-x['header']-x['main']
        check(reader>0 and abs(x['restart']-x['emitted'])<=8)
        check(x['lookahead']==(0 if name=='geo' else 4))
        if i in (0,12,13):
            check(x['main']-x['lookahead']==x['restart'])
        joint=x['emitted']+x['side']
        result.append((name,joint-min(refs[name]),joint,refs[name],reader))
    check(sum(r[2] for r in result)+14768-4800+1080==569139)
    return sorted(result,key=lambda r:-r[1])


def witness(data):
    ranked=audit(data)
    rows=[]
    for name,_,_,ref,reader in ranked:
        x=data['files'][name]
        rows.append('  ⟨"%s", %d, %d, %d, %d, %d, %d, %d, %s⟩' % (
            name,x['emitted'],x['side'],x['restart'],x['main']-x['lookahead'],x['lookahead'],x['header'],reader,ref))
    return '''import Gap
namespace CalgarySplit

def prices : List FilePrice := [
'''+',\n'.join(rows)+'''
]

set_option maxRecDepth 4096 in
theorem measured :
    prices.length = 14 ∧
    prices.all (fun x => !x.references.isEmpty) = true ∧
    (prices.map joint).sum + (14768 - 4800) + 1080 = 569139 ∧
    (prices.map best).sum = 519998 ∧
    (prices.map gap).sum = 38093 ∧
    (prices.map FilePrice.cold).sum = (prices.map FilePrice.restarted).sum + 22719 ∧
    prices.all (fun x => decide (x.restarted ≤ x.cold)) = true ∧
    (prices.map gap).Pairwise (· ≥ ·) ∧
    (prices.map (fun x => x.references.getD 5 0)).sum + 15527 + 29 = 539492 ∧
    (prices.map standalone).sum = %d := by decide

end CalgarySplit
''' % sum(x['elf'] for x in data['files'].values())


def main():
    path=HERE/'measurements.json'
    lean=HERE/'SplitPrices.lean'
    if len(sys.argv)>1:
        check(sys.argv[1]=='record' and len(sys.argv)==5)
        data=collect(*map(Path,sys.argv[2:]))
        proof=witness(data)
        path.write_text(json.dumps(data,indent=2)+'\n')
        lean.write_text(proof)
    data=json.loads(path.read_text())
    check(witness(data)==lean.read_text())
    print('file joint best gap cold-minus-restarted standalone')
    for n,g,j,ref,_ in audit(data):
        x=data['files'][n]
        print(n,j,min(ref),g,x['main']-x['lookahead']-x['restart'],x['elf'])


if __name__=='__main__':
    main()
