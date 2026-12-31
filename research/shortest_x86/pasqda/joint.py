"""Source-level choices for the pinned cc589 decoder."""

import re

# Independent probes plus one simultaneous change. Mixer blend is searched
# after collecting both candidate probabilities at each actual decision.
PROFILES = ('rh', 'tokens', 'history', 'sparse', 'picture', 'joint')
SK = (
    'tf?((6*p1+6*p2+3*p3+2*p4+2*p5)*10/32+9+i*19)/209:((3*p1+4*p2+3*p3+2*p4+2*p5)*13/32+7+i*14)/196'
)
SWAP = 'if(fnu<10&&(c==128||c==129))c^=1;'
MARK = 'if(tf&&(c==43'
FINAL = 'p=((p4+5*'
END = 'if(tf)p=((p4*2+2*p5+p1*7+5*p2+3*p3)*7/32+i*19)/152;'


def once(src, old, new):
    if src.count(old) != 1:
        raise ValueError('unexpected source marker ' + old)
    return src.replace(old, new)


def switches(profile):
    if type(profile) is int and 0 <= profile < 16:
        return profile
    return (0, 1, 2, 4, 8, 15)[PROFILES.index(profile)]


def change(src, profile):
    if switches(profile) & 1:
        src = once(src, MARK, SWAP + '\n' + MARK)
    if switches(profile) & 2:
        src = once(src, 'if(++fnu==2)', 'if(++fnu==1)')
    if switches(profile) & 4:
        # Skibinski's serial rather than Rhatushnyak's fixed field.
        src = once(src, 'ch(1),ch(5),4', 'ch(1),ch(5),++k')
        src = once(src, 't0.m(3);\nt1.m(3);\nt2.m(3);', 't0.m(2);\nt1.m(3);\nt2.m(3);')
    if switches(profile) & 8:
        # Retain the rolling four-row state maps. Change two byte contexts.
        src = once(src, 'ch(1),ch(2),ch(217),i++', 'ch(1),ch(2),ch(216),i++')
        src = once(src, 'ch(216),ch(432),ch(215),i++', 'ch(216),ch(217),ch(215),i++')
    return src


def probe(src, profile):
    src = change(src, profile)
    src = '#include<algorithm>\n#include<cstring>\n#include<cstdio>\n' + src.replace(
        'unsigned long U3', 'unsigned int U3'
    )
    src = once(src, 'class Por{', 'unsigned sk=2048;\nclass Por{')
    src = once(src, FINAL, 'sk=' + SK + ';\n' + FINAL)
    src = once(src, 'p=2048;', 'sk=p=2048;')
    src = once(
        src,
        'por.u();',
        'unsigned short rec[]={U1(por.g()*2+y),U1(sk),U1(fnu)};fwrite(rec,2,3,stdout);por.u();',
    )
    src = once(src, 'decode(ss);', 'decode(ss);fclose(wf);fprintf(stderr,"%d %d %d\\n",fnu,pf,sp);')
    if profile != 'rh':
        # Use the base stream as teacher. The new predictor sees only the
        # transformed prefix. Read exactly eight labels per original byte.
        a = src.index('U3 b=por.g()')
        b = src.index('zf=0,c=c*2+y;', a)
        log = src[src.index('unsigned short rec[]', a) : src.index('por.u();', a) + 8]
        src = (
            src[:a]
            + '''static unsigned next;
if(!i){
    next=0;
    for(int j=0;j<8;j++){
        unsigned short rec[3];
        if(fread(rec,2,3,stdin)!=3||rec[2]!=fnu)exit(8);
        next=2*next+(rec[0]&1);
    }
    '''
            + (
                SWAP.replace('c==', 'next==').replace('c^=', 'next^=')
                if switches(profile) & 1
                else ''
            )
            + '''
}
y=(next>>(7-i))&1;
'''
            + log
            + '\n'
            + src[b:]
        )
    return src


def compact(src):
    # Apply the Skibinski adapter's bank traversal to Rhatushnyak's maps.
    a, b = src.index('class MiMixer{'), src.index('}mx;')
    block = src[a:b]
    init = re.findall(r'm[0-9ab]\((\d+)\)', block)
    if len(init) != 12:
        raise ValueError('mixer count')
    block = (
        block[: block.index('Mixer m0')]
        + ('Mixer bank[12]={' + ','.join(init) + '};int b0,b1;MiMixer(){z();}void z(){\n')
        + block[block.index('for(int i=0;') :]
    )
    block = (
        block[: block.index('m0.z();')]
        + 'for(auto &v:bank)v.z();\n'
        + block[block.index('}\nvoid m(') :]
    )
    order = []

    def visit(m):
        order.append(int(m[1], 16))
        return f'keys[{len(order)-1}]=c;'

    block = re.sub(r'm([0-9ab])\.p\(c\);', visit, block)
    if order != [6, 7, 0, 2, 10, 11, 3, 1, 8, 9, 4, 5]:
        raise ValueError('prediction order')
    block = once(block, 'int p(){', 'int p(){U3 keys[12];')
    block = once(
        block,
        'b0=b1=0;',
        'static const U8 seq[]={'
        + ','.join(map(str, order))
        + '};for(int r=0;r<12;r++)bank[seq[r]].p(keys[r]);b0=b1=0;',
    )
    updates = re.findall(r'm([0-9ab])\.u\(([ij])\);', block)
    if ''.join(n + v for n, v in updates) != '0i1j3i2j4i5j6i7j8i9jaibj':
        raise ValueError('update order')
    block = block[: block.index('m0.u(i)')] + '''
    static const U8 update[]={0,1,3,2,4,5,6,7,8,9,10,11};
    for(int r=0;r<12;r++)bank[update[r]].u(r&1?j:i);
    ''' + block[block.index('U3 s=b0+b1') :]
    src = src[:a] + block + src[b:]
    a, b = src.index('class CharModel{'), src.index('class MatchModel{')
    block = src[a:b]
    sizes = re.findall(r't[2-9a]\((i(?:-\d)?)\)', block)
    if len(sizes) != 9:
        raise ValueError('character bank')
    block = once(
        block,
        'CounterMap2 t2,t3,t4,t5,t6,t7,t8,t9,ta;',
        'CounterMap2 bank[9]={' + ','.join(sizes) + '};',
    )
    block = re.sub(r'CharModel\(\):i\(24\),[^{]+', 'CharModel():i(24)', block)
    for call in ('sn()', 'rc(c)'):
        block = once(
            block,
            '\n'.join(f't{j}.{call};' for j in range(2, 10)),
            f'for(int r=0;r<8;r++)bank[r].{call};',
        )
    block = (
        block[: block.index('t2.u(')]
        + 'for(int r=0;r<9;r++)bank[r].u(cxt[r+2]);\n'
        + block[block.index('}\ncp0=t+ch') :]
    )
    for j in range(9):
        block = block.replace(f't{j+2:x}.', f'bank[{j}].')
    src = src[:a] + block + src[b:]
    # Preserve update ordering across the two interpolation endpoints.
    a, b = src.index('Scxt sse[2048]'), src.index('class Mixer{')
    src = src[:a] + 'Scxt adj[5][2048][33];\n' + src[b:]
    a, b = src.index('class Por{'), src.index('FILE*rc')
    block = src[a:b].replace('c1,c2,c3,c4,c5,p', 'idx[5],p')
    block = block[: block.index('sse[k][j].c')] + '''
    for(auto &v:adj){v[k][j].c=c;v[k][j].n=m;}
    ''' + block[block.index('}\no=p;') :]
    block = block[: block.index('sse[c1][sep].u()')] + '''
    for(int j=0;j<5;j++)adj[j][idx[j]][sep].u();
    mx.u();
    if(swt)for(int j=0;j<5;j++)adj[j][idx[j]][sep+1].u();
    }
    ''' + block[block.index('mp=n=-1;') :]
    block = block[: block.index('U3 p1=sse')] + '''
    U3 v[5];
    for(int j=0;j<5;j++){
        auto *r=adj[j][idx[j]]+sep;
        v[j]=r[0].p()*(32-swt)+r[1].p()*swt;
    }
    ''' + block[block.index(FINAL) :]
    block = re.sub(
        r'\b([cp])([1-5])\b', lambda m: ('idx' if m[1] == 'c' else 'v') + f'[{int(m[2])-1}]', block
    )
    return src[:a] + block + src[b:]


CC589 = '9dc508de08708b1a9983fa068c5fb8987c8b8a14d5fa733ef96c92a1142e4e29'
MIXES = ('rh', 'quarter', 'half', 'sk', 'text')
members = [
    ('b', 17, 620, 2, 'b143ff112bca13040731e431df69f85e7cbf87451116bbfeaa50fdb6e5259dcb'),
    ('c', 637, 1747, 3, '33706afc986f62c542a3850d4f5757e8502b174094b0e045870ff695b0331a20'),
    ('d.c', 1766, 7528, 16, '94433c3092d465f7f8f2a1f311270dd8a1782dfb8db9987eb05fcb1b0d0e4d0a'),
]


def extract(raw, folder):
    import io
    import pyppmd
    import zipfile
    from hashlib import sha256

    if sha256(raw).hexdigest() != CC589:
        raise ValueError('expected May 2006 cc589.zip')
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        prog = z.read('PROG.PMD')
        data = z.read('C.DAT')
    for name, start, end, order, sha in members:
        dec = pyppmd.Ppmd8Decoder(order, 32 << 20, 0)
        content = dec.decode(prog[start:end], 100000)
        if not dec.eof or dec.unused_data or sha256(content).hexdigest() != sha:
            raise ValueError(name)
        (folder / name).write_bytes(content)
    (folder / '1').write_bytes(data)
    return data.split(b'\x1a', 1)[1]


def adapt(folder, profile, mix, small):
    src = change((folder / 'd.c').read_text(), profile)
    h = (folder / '1').read_bytes().split(b'\x1a', 1)[0]
    files = [(f, int(n)) for n, f in (line.split() for line in h.splitlines())]
    table = ','.join('{%d,%d}' % (n, sum(k for name, k in files if name < f)) for f, n in files)
    src = (
        src[src.index('#define du') : src.index('int main(')]
        .replace('using namespace std;', '')
        .replace('unsigned long U3', 'unsigned int U3')
    )
    src = (
        '#include "pre.h"\n#define min(a,b) ((a)<(b)?(a):(b))\n#define max(a,b) ((a)>(b)?(a):(b))\nstatic int toupper(int x){return x>=97&&x<=122?x-32:x;}\n'
        + src
    )
    words = re.findall(r'"([^"]*)"', (folder / 'b').read_text())
    if len(words) != 224 or not all(w.isalpha() for w in words):
        raise ValueError('dictionary')
    data = []
    for i, row in enumerate(re.findall(r'{(.*?)}', (folder / 'c').read_text())):
        a, b, x, y, *p = row.split(',')
        a, b, x, y = map(int, (a, b, x, y))
        data.extend([a % 256, b % 256, x, y])
        if i >= 214:
            j, k = ['abcd'.index(v[0]) for v in p]
            data.append(a // 256 + 4 * (b // 256) + 16 * j + 64 * k)
        elif a >= 256 or b >= 256:
            raise ValueError('high bits')
    src = once(
        src,
        'char*dx[256]={\n#include"b"\n};',
        'char*dx[256];static char words[]="' + '\\0'.join(words) + '";',
    )
    src = once(
        src,
        'S t[]={\n#include"c"\n};',
        'S t[256];static const U8 packed[]={' + ','.join(map(str, data)) + '};',
    )
    suffix = {
        'rh': '',
        'quarter': 'p=(3*p+(' + SK + '))/4;',
        'half': 'p=(p+(' + SK + '))/2;',
        'sk': 'p=' + SK + ';',
        'text': 'if(tf)p=' + SK + ';',
    }[mix]
    src = once(src, END, END + suffix)
    if small:
        src = compact(src)
    return src + '\nstatic const int table[][2]={' + table + '};\n#include "run.h"\n'
