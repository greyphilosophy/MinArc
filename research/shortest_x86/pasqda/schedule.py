"""Lower repeated predictor calls in the hash-pinned PAsQDa source."""
import re


def replace_block(src,start,stop,fn):
    a=src.index(start)
    b=src.index(stop,a+len(start))
    return src[:a]+fn(' '.join(src[a:b].split()))+' '+src[b:]


def values(xs):
    return '{'+','.join(map(str,xs))+'}'


def context_program(body,picture=False):
    # Columns are hash slots. Zero terminates the row. Token 255 takes
    # the next serial byte. All other tokens select a shared feature.
    features=[]
    rows=[]
    for name,args in re.findall(r't([0-9a-w])\.u\(hh\((.*?)\)\);',body):
        if int(name,36)!=len(rows):
            raise ValueError('nonsequential context')
        row=[]
        for field in args.split(','):
            field=field.strip()
            if field in ('i++','++k'):
                row.append(255)
            else:
                if field.endswith('&j'):
                    field=field[:-1]+str(63 >> (2*((len(rows)-18)//5)))
                if field not in features:
                    features.append(field)
                row.append(features.index(field)+1)
        if not 1<=len(row)<=4 or len(features)>=255:
            raise ValueError('hash operand width')
        rows.append(row+[0]*(4-len(row)))
    if picture and body.count('j/=4;')!=2:
        raise ValueError('picture mask schedule')
    return features,rows


def contexts(body):
    cls=re.search(r'class (\w+)',body)[1]
    pic=cls=='PicModel'
    n={'PicModel':33,'SparseModel':11,'SparseModel2':5}[cls]
    size=re.search(r'SIZE=(\d+)',body)[1]
    features,rows=context_program(body,pic)
    if len(rows)!=n:
        raise ValueError('unexpected map count')
    decls=re.findall(r'CounterMap([23]) ([^;]+);',body)
    ids={}
    fields=''
    for kind,seq in decls:
        members=seq.split(',')
        for idx,t in enumerate(members):
            ids[int(t[1:],36)]=(kind,idx)
        fields+=f'CounterMap{kind} bank{kind}[{len(members)}];'
    actions=re.findall(r't([0-9a-w])\.(w|ad|m)\((\d*)\);',body)
    if [int(t,36) for t,_,_ in actions]!=list(range(n)):
        raise ValueError('unexpected activation order')
    weights=[0 if op=='w' else 255 if op=='ad' else int(k) for _,op,k in actions]
    intro=body.split('if(!bp){')[1].split('t0.u(')[0]
    if pic:
        intro=''
    key='0' if pic or cls=='SparseModel2' else 'k+1'
    reset='' if pic else 'void z(){for(auto &v:bank3)v.z();}'
    # Constructor sizes are identical within each bank. Construct in
    # declaration order, then visit in source call order, not storage order.
    for kind,seq in decls:
        count=len(seq.split(','))
        fields=fields.replace(f'bank{kind}[{count}];',
                    f'bank{kind}[{count}]='+values([size]*count)+';')
    def visit(expr):
        if not pic:
            return expr.replace('MAP','bank3[r]')
        table=[int(ids[i][1])+(128 if ids[i][0]=='2' else 0) for i in range(n)]
        return ('static const U8 order[]='+values(table)+'; int q=order[r]; if(q>=128){'+
                expr.replace('MAP','bank2[q-128]')+'}else{'+expr.replace('MAP','bank3[q]')+'}')
    return (f'class {cls}{{ {fields} public: {reset} void ml(){{ if(!bp){{'+intro+
            f'U8 serial={key}; const U8 f[]='+values(['0']+['U8('+x+')' for x in features])+
            '; static const U8 plan[][4]='+values([values(r) for r in rows])+';'+
            f'for(int r=0;r<{n};++r){{ U32 h=hh.fold(plan[r],f,serial);'+visit('MAP.u(h);')+
            '}} static const U8 op[]='+values(weights)+';'+
            f'for(int r=0;r<{n};++r){{ int x=op[r];'+visit('if(x==255)MAP.ad();else MAP.w();')+
            'if(x && x!=255)mx.m(x);}}};')


def mixers(body):
    pred=[]
    def predict(m):
        pred.append(int(m[1],16))
        return 'slot['+str(len(pred)-1)+']=c;'
    body=re.sub(r'm([0-9ab])\.p\(c\);',predict,body)
    updates=re.findall(r'm([0-9ab])\.u\(y,15,([ij])\);',body)
    if (sorted(pred)!=list(range(12)) or
            sorted(int(r,16) for r,_ in updates)!=list(range(12))):
        raise ValueError('mixer schedule')
    if pred != [6,7,0,2,10,11,3,1,8,9,4,5] or [int(r,16) for r,_ in updates] != [0,1,3,2,4,5,6,7,8,9,10,11]:
        raise ValueError('unexpected order for Predictor.lean')
    body=body.replace('int p(){','int p(){ int slot[12];')
    body=body.replace('b0=0,b1=0;', 'static const U8 order[]='+values(pred)+
                      ';for(int r=0;r<12;r++)bank[order[r]].p(slot[r]); b0=0,b1=0;')
    sizes=re.findall(r'm[0-9ab]\((\d+)\)',body)
    if len(sizes)!=12 or [k for _,k in updates]!=list('ij'*6):
        raise ValueError('mixer initializer')
    body=body[:body.index('Mixer m0')]+('Mixer bank[12]='+values(sizes)+
          '; int b0,b1; public: MultiMixer(){z();} void z(){if(restrt)for(auto &m:bank)m.z(); ')+body[body.index('for(int i=0;'):]
    return (body[:body.index('m0.u(y,')]+
            'static const U8 update[]='+values([int(r,16) for r,_ in updates])+
            '; for(int r=0;r<12;r++)bank[update[r]].u(y,15,(r&1)?j:i); '+
            body[body.index('U32 s=b0+b1;'):])


def characters(body):
    sizes=re.findall(r't[2-9a]\((\d+)\)',body)
    if len(sizes)!=9:
        raise ValueError('character map size')
    body=re.sub(r'CounterMap2 t2,[^;]+;', 'CounterMap2 bank[9]='+values(sizes)+';',body)
    body=re.sub(r'CharModel\(\):[^{]+','CharModel()',body)
    for op in ('z()','sn()','rc(dc)'):
        body=replace_calls(body,0,9,op)
    body=body[:body.index('t2.u(')]+'for(int j=0;j<9;j++)bank[j].u(cxt[j+2]); '+body[body.index('} cp0=t0+ch'):]
    body=replace_calls(body,0,4,'w()')
    body=replace_calls(body,6,9,'ad()')
    return body.replace('t6.ad()','bank[4].ad()').replace('t7.w()','bank[5].w()')


def replace_calls(body,start,stop,op):
    pattern=r'\s*'.join('t'+format(r+2,'x')+r'\.\s*'+re.escape(op)+';' for r in range(start,stop))
    out,n=re.subn(pattern,f'for(int r={start};r<{stop};r++)bank[r].{op};',body)
    if n!=1:
        raise ValueError(op)
    return out


def lower(src):
    src=src.replace('class Hash{','''class Hash{ public:
    U32 fold(const U8* plan,const U8* f,U8& serial){
        U32 sum=0;
        for(int j=0;j<4 && plan[j];j++){
            int key=plan[j];
            sum+=t[j][key==255?serial++:f[key]];
        }
        return sum;
    }
    private:''')
    for a,b,fn in [('MultiMixer','CounterMap1',mixers),('CharModel','MatchModel',characters),
                   ('SparseModel','SparseModel2',contexts),('SparseModel2','AnalogModel',contexts),
                   ('PicModel','WordModel',contexts)]:
        src=replace_block(src,'class '+a+'{','class '+b+'{',fn)
    return src


def calibration(body):
    body='SSEContext adjust[5][2048][33]; '+body[body.index('PicModel*'):]
    body=body.replace('wt,ssep,c1,c2,c3,c4,c5,nextp','wt,ssep,idx[5],nextp')
    body=replace_block(body,'sse[k][j].c','} oldp=p;',
        lambda _: 'for(auto &bank:adjust){bank[k][j].c=c;bank[k][j].n=m;}')
    body=replace_block(body,'if(n>0){ sse','ch.u(y);',lambda _: '''
    if(n>0){
        for(int side=0;side<=int(wt!=0);++side)
            for(int j=0;j<5;j++)adjust[j][idx[j]][ssep+side].u(y);
    }''')
    body=replace_block(body,'U32 p1=sse','if(tf) nextp=',lambda _: '''
    U32 prob[5];
    for(int j=0;j<5;j++){
        auto *v=adjust[j][idx[j]]+ssep;
        prob[j]=v[0].p()*(32-wt)+v[1].p()*wt;
    }''')
    return re.sub(r'\b([cp])([1-5])\b',
                  lambda m:('idx' if m[1]=='c' else 'prob')+f'[{int(m[2])-1}]',body)


def banks(body):
    # Maintain declaration order even when a constructor lists maps out of order.
    cls=re.search(r'class (\w+)',body)[1]
    decl=re.search(r'CounterMap3 (t[0-9a-c],t[^;]+);',body)
    names=decl[1].split(',')
    init=re.search(cls+r'\(\):([^{]+)',body)
    widths=dict(re.findall(r'(t[0-9a-c])\(([^)]+)\)',init[1]))
    widths_in_order=[widths[t] for t in names]
    keep='t0('+widths['t0']+')' if cls=='WordModel' else ''
    body=body.replace(init[0],cls+'()'+(':'+keep if keep else ''))
    body=body.replace(decl[0],f'CounterMap3 maps[{len(names)}]='+values(widths_in_order)+';')
    body=re.sub(' '.join(re.escape(t)+r'\.\s*z\(\);' for t in names),
                'for(auto &v:maps)v.z();',body)
    for j,t in enumerate(names):
        body=re.sub(r'\b'+t+r'\.',f'maps[{j}].',body)
    if cls=='WordModel':
        def weights(m):
            steps=re.findall(r'maps\[(\d+)\]\.m\((\d+)\);',m[0])
            base=int(steps[0][0])
            if [int(a) for a,_ in steps]!=list(range(base,base+len(steps))):
                raise ValueError('word schedule')
            return ('{static const U8 weights[]='+values([v for _,v in steps])+
                    '; for(int j=0;j<int(sizeof weights);j++)maps[j+'+str(base)+'].m(weights[j]);}')
        body=re.sub(r'(?:maps\[\d+\]\.m\(\d+\);\s*){2,}',weights,body)
        body=body.replace(' '.join(f'maps[{j}].w();' for j in range(6)),
                          'for(int j=0;j<6;j++)maps[j].w();')
    return body


def scheduled(src):
    src=lower(src)
    for a,b in [('class RecordModel{','class SparseModel{'),
                    ('class AnalogModel{','class PicModel{'),
                    ('class WordModel{','SSEContext sse[2048]')]:
        src=replace_block(src,a,b,banks)
    return replace_block(src,'SSEContext sse[2048]','typedef enum {COMPRESS',calibration)
