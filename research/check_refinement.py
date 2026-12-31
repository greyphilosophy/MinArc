"""Verify the 27 measured candidate sets and the generated Lean input."""
import argparse
import json
from pathlib import Path

if __package__:
    from .check_images import ROOT, MNA, STANDARD, layout, read, sha
else:
    from check_images import ROOT, MNA, STANDARD, layout, read, sha

EVIDENCE = ROOT/'evidence/image-refinement.json'
PROOF = ROOT/'proofs/ImageRefinement.lean'
MARK = '-- Recorded paired rerun'
REV = '06c5a831d614c3829ef996c57f2a752e9b298e1f'


def parts(root,cli=None):
    sizes={k:(root/k).stat().st_size for k in read(ROOT/'evidence/image-models.json')['current']['components']}
    # Compare the image change under the same pre-PR57 CLI on both sides.
    # The additional automatic selector is priced in check_image_routing.
    if cli is not None:
        sizes['minarc.py']=(cli/'minarc.py').stat().st_size
    reader=sum(sizes[f] for f in ('core/joint_read','core/restore','minarc.py','bank_codec.py'))
    return dict(components=sizes,reader=reader,install=sum(sizes.values()))


def ordinary(r):
    members={'literal':r['n']+1}
    expected=['packet']+(['online'] if r['n']>=4096 else [])+(['joint'] if r['n']>=32768 else [])
    assert sorted(r['ordinary'])==sorted(expected)
    for name,job in r['ordinary'].items():
        assert set(job['sizes'])==({name,'expert'} if name=='online' else {name})
        assert job['cpu']>0 and min(job['sizes'].values())>0
        members.update(job['sizes'])
    return members


def prices(r,side):
    members=ordinary(r)
    winner=min(members.values())
    prices={MNA+c for c in members.values()}
    offer=r[side]
    choices=[]
    assert len(offer['patches'])<=1
    for start,n,width,before,after in offer['patches']:
        plan=r['ordinary_layout']
        assert members['joint']==winner and width>=8
        spans=plan['spans']
        i=next(i for i in range(len(spans)) if sum(a for a,b in spans[:i])==start)
        assert spans[i]==[n,width]
        assert plan['groups'][sum(b>0 for a,b in spans[:i])][3]==before
        if after<before:
            assert offer['patched']==winner-before+after
            choices.append(winner-before+after)
        prices.add(MNA+winner-before+after)
    for mode,cost,extra,stream in offer['whole']:
        assert 18<=mode<=(27 if side=='base' else 30)
        assert extra>4 and stream>=4 and cost==31+extra+stream
        if cost-31<=r['n']:
            choices.append(cost)
            prices.add(MNA+cost)
    if choices:
        members['images']=min(choices)
    if offer['scheduled']:
        assert r['source'] in STANDARD and not offer['offers'] and members['joint']==winner
    else:
        assert offer['offers']==members
    assert offer['bytes']==min(prices)==MNA+min(members.values())
    assert offer['exact'] and len(offer['archive'])==64
    assert offer['encode']['cpu']>0 and offer['decode']['cpu']>0
    assert offer['restored_sha256']==r['sha256']
    if 'sha256' in offer['decode']:
        assert offer['decode']['sha256']==r['sha256']
    packet=offer['layout']
    if packet['tag']=='JX01':
        assert packet['overhead']==13+8*len(packet['spans'])+10*len(packet['groups'])
        assert offer['bytes']==MNA+packet['overhead']+sum(g[3] for g in packet['groups'])
        for _,mode,_,stored in packet['groups']:
            if mode>=18:
                assert any(m==mode and c+MNA==offer['bytes'] and s+b==stored
                           for m,c,s,b in offer['whole'])
    else:
        assert offer['bytes']==MNA+packet['member']
    return prices


def groups(rows):
    return dict(calgary=rows[:1],canterbury=rows[1:2],images=rows[2:],
                jpeg=[r for r in rows if r['source'].endswith('.jpg')],
                bmp=[r for r in rows if r['source'].endswith('.bmp')],combined=rows)


def totals(rows):
    shared=sum(j['cpu'] for r in rows for j in r['ordinary'].values())
    def count(key):
        def total(*fields):
            nums=[]
            for r in rows:
                obj=r[key]
                for f in fields:
                    obj=obj[f]
                nums.append(obj)
            return round(sum(nums),6)
        return dict(bytes=total('bytes'),image_cpu=total('encode','cpu'),
                    encode_cpu=round(shared+total('encode','cpu'),6),
                    inverse_included_cpu=total('inverse_cpu'),decode_cpu=total('decode','cpu'),
                    compare_cpu=total('compare_cpu'))
    a,b=count('base'),count('trial')
    return dict(files=len(rows),wins=sum(r['trial']['bytes']<r['base']['bytes'] for r in rows),
                raw=sum(r['n'] for r in rows),framing=MNA*len(rows),
                ordinary_cpu=round(shared,6),base=a,trial=b,saved=a['bytes']-b['bytes'])


def certificate(d, get_prices=prices):
    lines=[MARK,'namespace ImageRefinement','open ImageModels','set_option maxRecDepth 20000',
           'set_option maxHeartbeats 6000000','']
    for key,rs in groups(d['rows']).items():
        if key in ('jpeg','bmp'):
            continue
        size=sum(r['trial']['bytes'] for r in rs)
        name=key+'Rows'
        if key=='combined':
            lines+=['def combinedRows := calgaryRows ++ canterburyRows ++ imagesRows']
        else:
            lines+=[f'def {name} : List Price := [']
            for i,r in enumerate(rs):
                old=r['base']['bytes']
                opts=sorted(get_prices(r,'trial')-{old})
                end=']' if i+1==len(rs) else ','
                lines+=[f"  ⟨{old}, {opts}, {r['trial']['bytes']}⟩{end} -- {r['source']}"]
        lines+=[f'theorem {key}_valid : {name}.all certified = true := by decide',
                f'theorem {key}_total : selectedTotal {name} = {size} := by decide',
                f'theorem {key}_minimum : Feasible {name} {size} ∧',
                f'    ∀ n, Feasible {name} n → {size} ≤ n := by',
                f'  rw [← {key}_total]',f'  exact portfolio _ {key}_valid','']
    for key in ('images','combined'):
        t=d['totals'][key]
        for what in ('reader','install'):
            x,y=[d[k][what] for k in ('base','trial')]
            a,b=t['base']['bytes'],t['trial']['bytes']
            answer=min(x+a,y+b)
            lines+=[f'theorem {key}_{what} : deploymentCost {key}Rows {x} {y} = {answer} := by decide',
                    f'theorem {key}_{what}_minimum : deployed {key}Rows {x} {y} {answer} ∧',
                    f'    ∀ n, deployed {key}Rows {x} {y} n → {answer} ≤ n := by',
                    f'  rw [← {key}_{what}]',f'  exact deployment_minimum _ {key}_valid _ _','']
    return '\n'.join(lines+['','end ImageRefinement',''])


def check_files(lab,r):
    name=r['source']
    raw=((lab.parent if name in STANDARD else lab/'sources')/name).read_bytes()
    assert sha(raw)==r['sha256'] and len(raw)==r['n']
    root=lab/'ordinary'/name
    for k,v in ordinary(r).items():
        if k!='literal':
            data=(root/k).read_bytes()
            assert v==len(data) and r['ordinary_digests'][k]==sha(data)
    if name in STANDARD:
        assert (root/'joint').read_bytes()==(lab/'gradient'/name).read_bytes()[MNA:]
    for key in ('base','trial'):
        wire=(lab/key/name/'wire').read_bytes()
        assert sha(wire)==r[key]['archive'] and len(wire)==r[key]['bytes']
        assert layout(wire,raw)==r[key]['layout']
        assert (lab/key/name/'out').read_bytes()==raw
        log=(lab/(key+'-'+name+'.log')).read_text().splitlines()
        assert ('image declined' in log)==r[key]['declined']
        for label,field in (('image','whole'),('patch','patches')):
            offers=[list(map(int,line.split()[1:])) for line in log if line!='image declined' and line.startswith(label+' ')]
            assert offers==r[key][field]
        record=read(lab/key/name/'result.json')
        assert record['exact'] and record['archive']==sha(wire)
        assert record['sha256']==sha(raw)
        if 'sha256' in record['decode']:
            assert record['decode']['sha256']==sha(raw)


def check(d,lab=None):
    assert d['revision']==REV
    previous=read(ROOT/'evidence/image-models.json')['rows']
    assert len(d['rows'])==len(previous)==27
    for r,old in zip(d['rows'],previous):
        assert all(r[f]==old[f] for f in ('source','n','sha256'))
        a,b=r['base'],r['trial']
        assert prices(r,'base')<=prices(r,'trial')
        assert a['patches']==b['patches']
        assert a['whole']==[w for w in b['whole'] if w[0]<28]
        if a['bytes']==b['bytes']:
            assert a['archive']==b['archive']
        if r['source'] in STANDARD:
            expected=read(ROOT/'evidence/decoded-gradient.json')['corpora'][r['source']]
            assert r['ordinary_digests']['joint']==r['scheduled_member']
            assert r['scheduled_hash']==expected['selected_sha256']
        if r['source'] in d.get('direct',{}):
            cli=d['direct'][r['source']]
            assert cli['encode']['output_sha256']==b['archive']
            assert cli['decode']['output_sha256']==r['sha256']
        if lab:
            check_files(lab,r)
    assert sum(1 for r in d['rows'] for m,*_ in r['trial']['whole'] if m==28)==2
    assert all(not r['trial']['declined'] for r in d['rows'])
    assert d['totals']=={k:totals(rs) for k,rs in groups(d['rows']).items()}
    for side in ('base','trial'):
        sizes=d[side]['components']
        assert sum(sizes.values())==d[side]['install']
        assert sum(sizes[k] for k in ('core/restore','core/joint_read','minarc.py','bank_codec.py'))==d[side]['reader']
        if lab:
            assert parts(lab/'control' if side=='base' else ROOT,lab/'control')==d[side]
    assert PROOF.read_text().split(MARK)[1:]==[certificate(d).split(MARK)[1]]
    print('Verified 27 paired price sets, installation charges and Lean inputs.')


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('enable assertions')
    parser=argparse.ArgumentParser()
    parser.add_argument('--lab',type=Path)
    check(read(EVIDENCE),parser.parse_args().lab)
