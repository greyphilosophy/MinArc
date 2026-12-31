"""Recheck the measured menu and derive a Lean minimum certificate."""
import json
from collections import Counter
import subprocess
import discovery_layout as layout
import discovery_range as ar
import unified_payload as base
import predictor_grid as grid
import window_bound
from frontier import HERE,r
from reachability import TARGET

NAMES=['log','cross']+[f'gate{i}' for i in range(5)]+[f'combo{j}{i}' for j in range(2) for i in range(1,5)]
# Each field is a count of bytes in the delivered executable.
FIXED=dict(elf=232,constants=50,digits=105,geo=37781,side=5702,picture=18275)
PROOFS=['ArbitrarySearch','DiscoveryEngine','PredDiscovery','GeneralX86','Fallthrough',
        'WindowBound','ElfFrontier','DiscoveryRange']


def require(test,message):
    if not test:raise ValueError(message)


def menu(a):
    _,prior,widths=layout.reference()
    rows=a['prices']['rows']+a['joint']['rows']
    require([x['name'] for x in rows]==NAMES,'combination coverage')
    screen=a['sample']['rows']
    require([x['key'] for x in screen]==[[i,j] for i in range(4) for j in range(3)]
            and all(x['n']==grid.SAMPLE for x in screen),'sample grid')
    key=min(screen[1:],key=lambda x:x['main'])['key']
    models=a['full']['rows']
    require(key==a['sample']['winner']==[3,0] and [x['key'] for x in models]==[[0,0],key]
            and all(x['n']==grid.N for x in models),'promotion')
    gates=[a['original']]+a['joint']['screens']
    require(len(gates)==3,'screens')
    for group,trace,sha in zip(gates,[base.TRACE]+[x['trace'] for x in models],
                                [base.MAIN]+[x['sha'] for x in models],strict=True):
        opts=group['rows']
        require(group['trace']==trace and group['main']==sha==opts[0]['stream']
                and group['decisions']==grid.N and [o['key'][0] for o in opts]==list(range(5))
                and [o['screened'] for o in opts]==[0,288,2880,2016,4032],'gate coverage')
    require(gates[2]['rows'][1]['key']==ar.KEY,'selected calibration')
    variants=[gates[1]['rows'][0],gates[2]['rows'][0]]+gates[0]['rows']+[
        o for group in gates[1:] for o in group['rows'][1:]]
    for row,variant in zip(rows,variants,strict=True):
        z=row['z3']
        p=z['profile']
        require(row['stream']==variant['stream'] and row['main']==variant['main']
                and row['main']+61758==p['tail'] and p['packed']==row['packed']
                and p['length']==p['filter_size']+4800,'inner price')
        require(387+p['code']==row['loader']==1094 and
                row['main']+row['packed']+sum(FIXED.values())+p['code']==row['total'],'file size')
        require(row['sha']==z['image'] and z['proved']==len(z['obligations'])==12
                and set(z['obligations'].values())=={'unsat'} and not z['complete_isa'],'SMT evidence')
    f=a['widths']
    require(f['histogram']=={str(k):v for k,v in Counter(widths).items()}
            and f['width_sha256']==r.digest(json.dumps(widths).encode())
            and f['packets']==NAMES and f['regions']==32 and f['layouts']==90
            and f['retained']==len(widths)==2880 and f['reassembled']==len(rows)*len(widths)
            and f['index']==prior['region']*90+prior['layout'] and widths[f['index']]==min(widths)==707,
            'price schedule')
    top=min(rows,key=lambda x:x['total'])
    require(top['name']=='combo11' and top['sha']==ar.ELF and top['stream']==ar.MAIN
            and top['total']==572972 and top['total']<=prior['cost']['stored'],'witness')
    return rows,top,prior,widths


def check(a,native=True):
    rows,top,prior,widths=menu(a)
    require(a['output']==TARGET and a['fixed']==FIXED and a['outside']=='unresolved','scope')
    em=a['emulation']
    require(em['inner']==top['inner'] and em['length']==top['z3']['profile']['length']+
            top['z3']['profile']['tail'] and em['calls']==[319,1,1,322],'emulation')
    packet=a['arithmetic']
    require(packet['trace']==ar.TRACE and packet['calibrated']==ar.CALIBRATED and
            packet['elf']==top['sha'] and packet['main']==ar.MAIN and packet['side']==ar.SIDE
            and packet['minimum']==top['main']==497152 and packet['valid_last_bytes']==list(range(128,134))
            and packet['block_offsets']==[-1,0] and packet['forced_bits']==3977208
            and packet['decisions']==grid.N and packet['key']==ar.KEY,'arithmetic')
    for key in ['excluded','previous_excluded']:
        part=packet[key]
        require(part['four_byte_misses']==497148 and [p[0] for p in part['partial_misses']]==
                list(range(497148,497152)) and all(x!=y for i,n,x,y in part['partial_misses']),'overlap')
    windows=a['windows']
    b=windows['bound']
    require(windows['target']==TARGET and windows['max_bytes']==top['total']-1
            and b==window_bound.exclusions(windows['counts'],windows['max_bytes'])
            and b==dict(k=11,windows=1975826,initial=572961,through_fuel=140287)
            and window_bound.storage(windows['counts'],140287)==572976,'window audit')
    require(windows['memory']==[window_bound.ledger(windows['counts'],572971,w)
                                 for w in [8,16,32,64]],'memory bound')
    raw=a['raw']
    cal=raw['fallthrough']['calgary']
    require(cal['target']==TARGET and cal['examined']==65793 and cal['excluded_through_bound']
            and cal['lower']==3 and not sum(x['unknown'] for x in cal['layers'])
            and raw['fallthrough']['one']['witness']=='91aa' and raw['fallthrough']['one']['optimal']
            and raw['strict']['contract']['target']==TARGET and raw['strict']['lower']==3
            and raw['witness']['witness']=='91aac3' and raw['witness']['optimal']
            and not raw['conservative']['raw']['optimal'],'machine results')
    require(cal['budget_exhaustion']=='open' and list(raw['fallthrough']['cycle'])==['no','cycle']
            and list(raw['fallthrough']['pending'])==['open','budget'],'cycle semantics')
    e=raw['elf']
    require(e['candidate']==top['sha'] and e['live_lengths']==[68,572971] and
            e['excluded_lengths']==[0,67] and e['remaining']==e['outside_profile']=='unresolved',
            'ELF frontier')
    if native:
        for name in ['cross','combo11']:
            check_native(a['native'][name],next(row for row in rows if row['name']==name))
    return top


def check_native(v,row):
    require(v.get('returncode',0)==0 and v.get('match',True) is True and
            v.get('files',['restore'])==['restore'],'native execution')
    require(v['sha']==row['sha'] and v['size']==row['total'] and v['bytes']==3141622 and
            v['sha_out']==TARGET and v['total_cpu']+0.00001>=v['user']+v['system']>0,'replay')


def certificate(a):
    rows,top,prior,widths=menu(a)
    # Equal widths share a price. Multiplicities and the original width
    # vector are checked above. Deduplication preserves minimum and support.
    packets=[prior['cost']['stored']-707]+[x['total']-707 for x in rows]
    return (HERE/'DiscoveryEngine.lean').read_text()+f"""
open DiscoveryEngine
def options : List Nat := {packets}
def measuredWidths : List Nat := {sorted(set(widths))}
theorem minimum :
    Cost options measuredWidths 572972 ∧
    ∀ n, Cost options measuredWidths n → 572972 ≤ n := by
  apply product options measuredWidths 572265 707
  · unfold Least
    decide
  · unfold Least
    decide
"""


def prove(a):
    t=r.clock()
    for name in PROOFS:
        src=certificate(a) if name=='DiscoveryEngine' else (HERE/(name+'.lean')).read_text()
        subprocess.run(['lean','-j1','-DwarningAsError=true','--stdin'],input=src,text=True,check=True)
    return r.elapsed(t)


def costs(a):
    items={k:a[k]['timing']['cpu_s'] for k in
           ['sample','full','original','prices','joint','widths','raw','windows','arithmetic']}
    items.update(emulation=a['emulation']['cpu_s'],proof=a['proof']['cpu_s'],
                 collection=a['collection']['cpu_s'])
    search=sum(items.values())
    primary=a['native']['combo11']['total_cpu']
    extra=a['native']['cross']['total_cpu']
    return dict(cpu_s=items,search_cpu_s=search,with_winner_cpu_s=search+primary,
                both_replays_cpu_s=primary+extra,warm_cpu_s=search+primary+extra)
