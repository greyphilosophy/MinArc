"""Additional sharing in the long20 reader, starting from mask 43."""
from .model import variant as base, once


def variant(i):
    if type(i) is not int or not 0 <= i < 16:
        raise ValueError(i)
    s, t = base(43)
    # observe() precedes ppm.learn(), so the old prefix is still live.
    if i & 1:
        s = once(s,'bitNode, ','').replace('    bitNode=node;','').replace('bitNode','ppm.prefix')
    # Capture the logit before doubling channel 16 for the mixer.
    if i & 2:
        s = once(s,'consult(U node,U file)','consult(U node,U file,float baseline)')
        s = once(s,'float baseline=features[0]+features[16]*.5f;','')
        s = once(s,'{float z=features[0]+(1.0f)*features[16];features[17]=(__builtin_fabsf(z)*features[15])*.25f;}','float baseline=features[0]+features[16];features[17]=(__builtin_fabsf(baseline)*features[15])*.25f;')
        s = once(s,'consult(prefix,file);','consult(prefix,file,baseline);')
    # Preserve summation order within each column even if rows alias.
    if i & 4:
        a = s.index('        for(int j=0;j<LAYERS;j++){',s.index('void learn(U y)'))
        b = s.index('#if PPM_DEPTH',a)
        s = s[:a] + '''#if POLICY & 16
#error requires uniform row zero policy
#endif
        for(int k=0;k<Channels;k++){
            float rate=((103617>>k)&1)?0.140625f:0.359375f;
            float a=e*2.125f*rate*features[k],b=e*5.875f*rate*features[k];
            for(int j=0;j<LAYERS;j++)rows[j][k]+=((50100>>j)&1)?a:b;
        }
'''+s[b:]
    # previousWord and olderWord change after the gradient update.
    if i & 8:
        s = once(s,'Vector thought;','Vector thought; Vector *ctx[3];')
        s = s.replace('contexts[j][contextKey(j)].v[i]','ctx[j]->v[i]')
        s = once(s,'void scoreWords(){','void scoreWords(){for(U j=0;j<3;j++)ctx[j]=&contexts[j][contextKey(j)];')
    return s, t


def screen(work, seed):
    """Use the private work directory populated by shared_prediction.bench."""
    import json
    import shutil
    from pathlib import Path
    from . import bench as b

    b.r.check(b.digest(seed) == b.SEED and b.digest(work/'long20') == b.STREAM)
    tail = b.r.handoff(seed.read_bytes())[-558116:]
    packet = tail[:42267] + bytes(493002) + tail[-22826:]
    expected = json.loads(Path(__file__).with_name('reuse.json').read_text())
    out = work/'reuse'
    out.mkdir()
    for name in ('composition.h', 'fork.h', 'image.ld', 'learned.inc', 'side'):
        shutil.copyfile(work/name, out/name)
    (out/'reader').write_text(b.edit((work/'original').read_text(), 1))
    shutil.copyfile(work/'long20', out/'main')
    best = None
    for index in range(16):
        src, trie = variant(index)
        (out/'backoff.h').write_text(trie)
        elf, row = b.price(out, packet, src)
        b.r.check(dict(row, index=index) == expected[index])
        if best is None or row['total'] < best:
            best = row['total']
            winner = elf
    print(best, b.verify(winner))


if __name__ == '__main__':
    import argparse
    from pathlib import Path

    parser = argparse.ArgumentParser(description=screen.__doc__)
    parser.add_argument('work', type=Path)
    parser.add_argument('seed', type=Path)
    args = parser.parse_args()
    screen(args.work.resolve(), args.seed.resolve())
