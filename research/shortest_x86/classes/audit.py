"""Recompute class minima and prices without executing any corpus binaries."""
import json
from transform_classes import HERE,load_inputs,require,minima

TARGET='3a1586fb28c0d9b767e561b604092ce73336cd3eedc5df0f29c9db1a63f0f124'
BEST='b06d03dbc1fabfc8c3477220b129314d9d7ed7587daf9e2dda94345f23dc8316'

def audit(data):
    bases=load_inputs()
    rows=data['rows']
    # Observed class and input sizes correspond to TransformClasses.bases.
    groups=[0,1,2,3,4,5,1,7,8,9,10,11,12,8,14,15]
    expected=[]
    for base,group in zip(bases,groups):
        i=base['id']
        require(base['output']==TARGET)
        loader=1102 if i<15 else 1098
        zeros=0 if i<15 else 4
        require(base['size']==loader+base['packed']+base['main']+base['side']+37781+18275-zeros)
        for trim in ([0,4] if i<15 else [0]):
            for mask in range(8):
                expected.append([i,group,mask,trim,base['size']-trim-mask.bit_count()])
    require(len(rows)==len(expected)==248)
    for row,prefix in zip(rows,expected):
        require(row[:-1]==prefix and len(row[-1])==64 and len(bytes.fromhex(row[-1]))==32)
        if row[2:4]==[0,0]:require(row[-1]==bases[row[0]]['sha'])
    selected=sorted(minima((r[1],r[4]) for r in rows).values())
    require(data['selected']==selected and len(selected)==14)
    for j in selected:
        require(j==min((i for i,r in enumerate(rows) if r[1]==rows[j][1]),key=lambda i:rows[i][4]))
    winner=min(selected,key=lambda j:rows[j][4])
    require(winner==data['winner'] and rows[winner][4:]==[571534,BEST])
    cached=json.loads((HERE/'cached.json').read_text())
    require(cached['inner']==bases[15]['inner'] and cached['size']==3141622 and cached['output']==TARGET)
    return [rows[j][:5] for j in selected]

if __name__=='__main__':
    print(audit(json.loads((HERE/'results.json').read_text())))
