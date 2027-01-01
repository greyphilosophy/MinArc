"""Offline audit of prices, nominations, cold samples and exact winner identity."""
import json
from .feedback import nominate
from .search import BASE, HERE, PLANS, audit, r, rank, windows, sources
from ..suffix.runner import cpu


def check_pair(rows,names):
    r.check(len(rows)==2*len(names))
    for i,row in enumerate(rows):
        audit.price(row)
        r.check(row['name']==names[i//2] and row['columns'] is (i%2==0))
        if i%2:
            r.check(all(row[k]==rows[i-1][k] for k in ('forecast','main','groups')))
            r.check(cpu(row['pair_cost'])>0)


def validate(first,second):
    r.check(first['sources']==sources())
    losses=first['losses']
    r.check(first['bits']==65536 and first['offsets']==windows(r.N,65536,5))
    r.check(list(losses)==[BASE,*PLANS])
    for name,loss in losses.items():
        r.check(len(loss)==5 and all(0<x<65536 for x in loss))
        op,tap=PLANS.get(name,('',0))
        r.check(first['work'][name]==tap+{'':0,'g':8,'f':4}[op])
        r.check(cpu(first['costs'][name])>0)
    r.check(losses['g-1']==losses['f-1']==losses['raw-1'])
    scores=rank(losses,first['work'])
    r.check(first['scores']==scores)
    names=[BASE,*sorted(PLANS,key=scores.get)[:2]]
    r.check(first['chosen']==names)
    check_pair(first['rows'],names)
    incumbent=audit.verify()
    r.check(first['rows'][0]['sha']==incumbent['sha'])
    r.check(first['winner']==min(first['rows'],key=lambda x:x['total'])['sha'])
    selected,estimates=nominate(first)
    r.check(second['selected']==selected and second['estimates']==estimates)
    check_pair(second['batch']['rows'],selected)
    rows=first['rows']+second['batch']['rows']
    winner=min(rows,key=lambda row:row['total'])
    r.check(second['winner']==winner['sha'])
    return rows,winner


def certificate(rows):
    # Reuse the exact suffix accounting equation. Kernel reduction on ten rows.
    return audit.certificate(rows).replace('namespace Suffix','namespace GuildPrice').replace(
        'end Suffix','end GuildPrice').replace('by decide +kernel','by decide')


def verify(folder=HERE):
    def read(name):
        return json.loads((folder/name).read_text())
    first,second=read('report.json'),read('feedback.json')
    rows,winner=validate(first,second)
    r.check((folder/'Minimum.lean').read_text()==certificate(rows))
    native=read('native.json')
    audit.verify_native(winner,native)
    return dict(winner=winner,rows=len(rows),cpu=sum(cpu(x['total_cost']) for x in (first,second))
                +cpu(native['cost']))


def standalone(row, *, guild_only=False):
    from optimization.sfx import statement
    rows=row['candidates']
    i=min(range(len(rows)), key=lambda j:rows[j]['bytes'])
    r.check(row['lean_checked'] and row['output_sha256']==rows[i]['sha256'])
    r.check(row['winner']==rows[i]['name'] and row['output_bytes']==rows[i]['bytes'])
    r.check(row['claim']==statement(row['input_bytes'],rows,i,guild=True,guild_only=guild_only))
    for entry in rows:
        offers=entry.get('offers',[entry])
        r.check(entry['bytes']==min(o['reader']+o['payload'] for o in offers))
        r.check(all(o['reader']+o['payload']==o['bytes'] for o in offers))
    # First offer in each group preserves the PR's original nomination.
    return min(entry.get('offers',[entry])[0]['bytes'] for entry in rows)
