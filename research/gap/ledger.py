"""Produce the file ledger and its concrete Lean witness from decoder traces."""
import json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
REF=json.loads((ROOT/'evidence/causal-sfx.json').read_text())
SIZES=dict(zip(REF['file_order'],REF['regions'],strict=True))

def require(condition):
    if not condition: raise ValueError('inconsistent trace')

def minarc(lines,order,size):
    require(len(lines)==16 and sorted(order)==sorted(SIZES))
    require(lines[-1]=='verified '+REF['input_sha256'])
    pos=bits=tags=blocks=0
    cpu=0.
    rows={}
    for name,line in zip(order,lines[:-2],strict=True):
        end,read,tag,n,t=line.split()
        end,read,tag,n=map(int,(end,read,tag,n))
        # The read cursor includes the previous blocks' closures, plus
        # 32 lookahead bits already removed by the C++ probe.
        net=read-tag-2*(n-1)
        require(end-pos==SIZES[name] and net>=bits and tag>=tags and n>=blocks and float(t)>=cpu)
        rows[name]=dict(bits=net-bits,cpu_s=round(float(t)-cpu,6))
        pos,bits,tags,blocks,cpu=end,net,tag,n,float(t)
    end,used,available=lines[-2].split()
    require(end=='end' and int(used)==int(available)==(size-107)*8)
    pad=int(available)-bits-tags-2*blocks-32
    require(0<=pad<8)
    return rows,[856,tags,blocks,32,pad]

def champ(lines,order):
    it=iter(lines)
    offset=decisions=0
    cpu=0.
    def part(expected):
        nonlocal offset,decisions,cpu
        label,end,count,t,wall,rss=next(it,"").split()
        require(label==expected)
        n=int(end)-offset
        d=int(count)-decisions
        dt=float(t)-cpu
        require(min(n,d,dt)>=0)
        offset,decisions,cpu=int(end),int(count),float(t)
        return dict(bytes=n,decisions=d,cpu_s=round(dt,6))
    init=part('init')
    require(offset==4)
    rows={}
    for name in order:
        start=offset
        r={}
        if name=='geo':r['header']=part('samples')
        r['primary']=part('primary')
        r['post']=part(name)
        r['bits']=8*(offset-start)
        rows[name]=r
    require(next(it,None) is None and offset<=498866)
    return rows,[32,0,0,8*(498866-offset),0]

def analyze(raw):
    alt=raw['ablation']
    require(alt["recovered"] == REF["input_sha256"])
    names=alt['order']
    m,mf=minarc(raw['original'],REF['coding_order'],616052)
    a,af=minarc(raw['alternate'],names,alt['payload'])
    c,cf=champ(raw['champion'],names)
    rows=[]
    for name in names:
        x,y,z=m[name]['bits'],a[name]['bits'],c[name]['bits']
        rows.append(dict(name=name,raw=SIZES[name],original=m[name],alternate=a[name],champion=c[name],
                         gap_bits=x-z,order_bits=x-y,remainder_bits=y-z))
    def charge(f):
        return sum(f)+f[2]
    shared=charge(mf)-charge(cf)
    require(sum(r['gap_bits'] for r in rows)+shared==117186*8)
    return dict(rows=rows,frames=[mf,af,cf],shared_gap_bits=shared)

def lean(raw,result):
    def literal(items):
        return '⟨'+', '.join(map(str,items))+'⟩'
    src=['import proofs.PayloadGap','open MinArc.PayloadGap','namespace CalgaryGap',
         'def rows : List Region := [']
    items=[literal([json.dumps(r['name']),r['raw'],r['original']['bits'],
                   r['alternate']['bits'],r['champion']['bits']]) for r in result['rows']]
    src.append('  '+',\n  '.join(items)+']')
    for name,f in zip(['m','a','c'],result['frames']):
        src.append(f'def {name} : Frame := {literal(f)}')
    amt=raw['ablation']['payload']
    src.extend(['example : (rows.map Region.name).Nodup := by decide',
                'example : rows.length = 14 ∧ (rows.map Region.raw).sum = 3141622 := by decide',
                'theorem left : billed m Region.original rows = 616052*8 := by decide',
                f'theorem changed : billed a Region.reordered rows = {amt}*8 := by decide',
                'theorem right : billed c Region.champion rows = 498866*8 := by decide',
                'theorem gap : total excess rows + (charge m - charge c) = 117186*8 := by',
                '  rw [← ledger, left, right]',
                '  decide',
                'example : total orderEffect rows + (charge m - charge a) +',
                '    (total remainderGap rows + (charge a - charge c)) = 117186*8 := by',
                '  have h := gap',
                '  rw [separate] at h',
                '  omega',
                'example : (616052 + 11588 : Int) - (498866 + 42370 + 197 - 29524) = 115731 := by decide',
                'end CalgaryGap'])
    return '\n'.join(src)+'\n'

if __name__=='__main__':
    path=ROOT/'evidence/payload-gap.json'
    proof=ROOT/'proofs/CalgaryGap.lean'
    if len(sys.argv)==2:
        w=Path(sys.argv[1])
        raw=dict(**json.loads((ROOT/'evidence/order-trace.json').read_text()),
                 champion=[x.split('charge ',1)[1] for x in (w/'reference.log').read_text().splitlines()
                           if 'charge ' in x and x.split('charge ',1)[1].split()[0] in
                           set(SIZES)|{'init','samples','primary'}])
        result=analyze(raw)
        path.write_text(json.dumps(dict(champion_trace=raw["champion"],**result),indent=2)+'\n')
        proof.write_text(lean(raw,result))
    else:
        stored=json.loads(path.read_text())
        raw=dict(**json.loads((ROOT/'evidence/order-trace.json').read_text()), champion=stored.pop('champion_trace'))
        require(analyze(raw)==stored and lean(raw,stored)==proof.read_text())
