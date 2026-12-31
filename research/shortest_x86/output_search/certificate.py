"""Check the bounded Calgary competition. Never execute input files."""
import json
from pathlib import Path
import sys

from audit import require
from search import CUTS, HERE, CONTROL

TARGET = '3a1586fb28c0d9b767e561b604092ce73336cd3eedc5df0f29c9db1a63f0f124'
WINNER = '1d6a307f00901b4407b217afe4e609aa2dbfbd824837aaa1c8297273afed4a5e'


def check(first, second, oracle, replay, proof):
    require(first['target']==second['target']==TARGET and first['size']==3141622,'target')
    direct, mutations, layouts = first['direct'], second['rows'], first['layouts']
    require([r['mask'] for r in direct]==list(range(4)), 'feature coverage')
    require([r['cut'] for r in layouts]==list(CUTS), 'layout coverage')
    require(layouts[0]['sha']==CONTROL and layouts[-1]['sha']==WINNER,'layout identity')
    require(len(mutations)==13 and len(second['steps'])==16, 'search extent')
    require({tuple(r['state']) for r in mutations} ==
            {tuple(s['proposal']) for s in second['steps']}, 'proposal coverage')
    require([r['packet'] for r in direct+mutations]==oracle['prices'], 'path costs')
    tight = ''.join(proof.split())
    for name, group in [('direct',direct), ('mutated',mutations)]:
        terms = []
        for r in group:
            require(r['output']==TARGET and r['bytes']==r['packet']+r['overhead'], 'price/replay')
            terms.append(f"{r['packet']}+{r['overhead']}")
        require('def'+name+':ListNat:=['+','.join(terms)+']' in tight,'Lean table')
    require('defcuts:ListNat:=['+','.join(map(str,CUTS))+']' in tight,'Lean cuts')
    require(all(r['bytes']==571314-r['cut'] for r in layouts),'cut costs')
    require(len({r['sha'] for r in direct+mutations+layouts})==22,'distinct images')
    winner = min(direct+mutations,key=lambda r:r['bytes'])
    require(second['winner']==winner['sha'] and second['bytes']==winner['bytes']==1473840,
            'independent winner')
    require(first['winner']==replay['winner']==WINNER and
            first['bytes']==min(r['bytes'] for r in direct+mutations+layouts)==571300,
            'portfolio winner')
    require(replay['exact'] is True and replay['status']==0 and
            replay['bytes']==3141622 and replay['output']==TARGET,'portfolio replay')
    meters = [first['selection'],second['total'],oracle['total'],replay['total']]
    return {k:sum(m[k] for m in meters) for k in ('user','system','wall')}


if __name__ == '__main__':
    folder = Path(sys.argv[1]) if len(sys.argv)>1 else HERE
    ledgers = [json.loads((folder/(name+'.json')).read_text())
               for name in ('result','mutations','audit','replay')]
    print(check(*ledgers,(HERE/'Search.lean').read_text()))
