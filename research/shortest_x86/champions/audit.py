"""Receipt checker. No compilation of submitted programs or network access."""
import json
from pathlib import Path
from . import anneal, bank, search, universe
from .bank import r
from .project import PROJECTED

HERE=Path(__file__).resolve().parent


def read(name):
    return json.loads((HERE/(name+'.json')).read_text())


def schedules(trials, count):
    r.check(len(trials)==count)
    for loss, spans in trials:
        r.check(0<loss<1e6)
        seen=[]
        pos=0
        for size,order,memory in spans:
            if size<0:
                seen.append((pos,size))
                r.check(order==memory==0)
            else:
                r.check(size>=32 and 2<=order<=28 and 8<=memory<=255)
            pos+=abs(size)
        r.check(pos==25600)
        expected=[]
        start=0
        for n,*_ in read('annealed')['trials'][0][1]:
            if n<0:
                expected.append((start,n))
            start+=abs(n)
        r.check(seen==expected and len(seen)==25)


def candidates(load=read):
    costs=[]
    def add(row,main=496323,geo=42581,pic=18253):
        price=main+geo-4800+pic-4+4573+1080+row['packed']
        r.check(row.get('total',row.get('size'))==price)
        r.check(len(bytes.fromhex(row['sha']))==32 and row['packed']>0)
        costs.append((price,row['sha'],(main,geo,pic,row['packed'])))
    p=load('prices')
    r.check([x['plan'] for x in p['rows']]==list(search.PLANS))
    for row in p['rows']:
        r.check(row['source']==r.sha256(search.source(row['plan']).encode()).hexdigest())
        r.check(0<row['bits']<1e6 and len(bytes.fromhex(row['trace']))==32)
        r.check([x['transpose'] for x in row['images']]==[False,True])
        r.check(row['images'][0]['main']==row['images'][1]['main'])
        for x in row['images']:
            add(x,x['main'])
    r.check(costs[0][1]==bank.ANCHOR and min(x[0] for x in costs)==p['size'])
    rows=load('bank')['rows']
    r.check([tuple(x['plan']) for x in rows]==bank.MENU)
    chosen=[0]+[min((i for i in range(1,len(rows)) if bank.MENU[i][2]==mode),
                    key=lambda i:rows[i]['geo']) for mode in range(3)]
    for i,row in enumerate(rows):
        r.check(('size' in row)==(i in chosen))
        if i in chosen:
            add(row,geo=row['geo'])
    sg=load('seidel')
    r.check([sg['best'],sg['size']]==min(sg['trials'],key=lambda x:x[1]))
    add(sg,geo=sg['size'])
    pages=load('page')['rows']
    r.check([x['mask'] for x in pages]==list(range(4)))
    for item in pages:
        add(item,pic=item['pic'])
    cross=iter(load('cross')['rows'])
    bindings=iter(load('binding')['rows'])
    geo_digest=next(line.split()[0] for line in (r.X.parent/'calgary.sha256').read_text().splitlines()
                    if line.split()[1]=='geo')
    for name,n in [('annealed',4),('compact',9)]:
        grid=load(name)
        schedules(grid['trials'],n)
        r.check(len(grid['rows'])==n)
        for i,item in enumerate(grid['rows']):
            receipt=next(bindings)
            r.check((receipt['name'],receipt['index'],receipt['sha'])==(name,i,geo_digest))
            content=anneal.learned(grid['trials'][i][1]).encode()
            r.check(receipt['schedule']==r.sha256(content).hexdigest())
            add(item,geo=item['geo'])
            for length,layout in ((496323,True),(496311,False),(496311,True)):
                row=next(cross)
                r.check((row['schedule'],row['index'],row['main'],row['transpose'],
                         row['geo'])==(name,i,length,layout,item['geo']))
                add(row,length,item['geo'])
                if name=='annealed' and not i and length==496311 and layout:
                    r.check(row['sha']==PROJECTED)
    r.check(next(cross,None) is None and next(bindings,None) is None)
    return costs


def certificate(costs):
    entries=list(universe.entries())
    r.check(len(entries)==29 and len({x['author'] for x in entries})==11)
    prices=[row['price'] for row in entries]
    r.check(prices==sorted(set(prices),reverse=True))
    tuples=[row[2] for row in costs]
    best=min(x[0] for x in costs)
    return f"""import Champions

namespace CalgaryLedger

def targets : List Nat := {prices}
def measured : List (Nat × Nat × Nat × Nat) := {tuples}

def cost (x : Nat × Nat × Nat × Nat) :=
  x.1 + (x.2.1 - 4800) + (x.2.2.1 - 4) + 4573 + 1080 + x.2.2.2

theorem bounded : measured.length = 81 ∧
    {best} ∈ measured.map cost ∧
    measured.all (fun x => decide ({best} ≤ cost x)) = true := by decide +kernel

theorem board : targets.length = 29 ∧
    (targets.filter (fun p => decide (p < {best}))).length = 16 ∧
    {best} - 511909 = {best-511909} := by decide +kernel

end CalgaryLedger
"""


if __name__=='__main__':
    costs=candidates()
    r.check(certificate(costs)==(HERE/'Ledger.lean').read_text())
    print(min(costs))
