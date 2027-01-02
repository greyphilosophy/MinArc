"""Full Calgary on the four-rate neural reader. See ChampionVocabulary.md."""
import json
from pathlib import Path
import sys

from ..fisher import audit, model
from ..suffix import bench
from ..width_tiers import repack
from ..champions.native import verify_pinned
from ..word_retention.models import once
from .replenish import MENU, UPDATE

HERE = Path(__file__).resolve().parent


def render(name):
    if name not in MENU:
        raise ValueError(name)
    src, trie = model.render('base')
    if name == 'identity':
        return src, trie
    window = 16 if name == 'adaptive16' else 8
    fields = f"""
    static constexpr U WINDOW={window};
    inline static U tags[1<<17], context, phraseNovelty;
    inline static unsigned char nextByte[1<<17], strength[1<<17], ring[WINDOW];
    U index, level, candidate;
    bool match;
    """
    src = once(src, 'U fails=0', fields+'U fails=0')
    # bitNode is the binary prefix with its leading sentinel. Cache the
    # previous phrase's continuation at the root before seeing the byte.
    bias = """
        if(bitNode==1){
            index=(context*2654435761u)>>15;
            level=strength[index];
            candidate=nextByte[index];
            match=tags[index]==context && level;
        }
        if(match){
            U bit=__builtin_clz(bitNode)-24;
            if(((256+candidate)>>(bit+1))==bitNode)
                z+=((candidate>>bit)&1?0.25f:-0.25f)*level;
        }
    """
    line = 'active=correction[fails&7];'
    src = once(src, line, bias+line)
    update = UPDATE.replace('novelty', 'phraseNovelty').replace('node-256', 'c').replace('guess', 'candidate')
    update = update.replace('pos%WINDOW', 'position%WINDOW')
    src = once(src, '++position;', update+'++position;')
    return '#define ADAPT '+str(int(name.startswith('adaptive')))+'\n'+src, trie


def measure(out, seed, cal, signals, name):
    out.mkdir(parents=True, exist_ok=True)
    bench.run(out/name, seed, cal, signals, [name], render)
    repack.run(out/(name+'-keys'), out/name, name, render)
    best = min(audit.read(out/(name+'-keys')/'repack.json')['rows'], key=lambda x:x['total'])
    verify_pinned(out/(name+'-keys')/'winner.run', cal, out/(name+'.json'),
                  best['total'], best['sha'])


def check(data):
    rows = audit.validate(data['grid'], MENU, render)
    audit.receipts(data, rows, MENU)
    return audit.certificate(rows, MENU, 'ChampionVocabPrices')


if __name__ == '__main__':
    args = sys.argv[1:]
    if args == ['audit']:
        audit.r.check(check(audit.read(HERE/'champion_vocab.json')) ==
                      (HERE/'ChampionVocabPrices.lean').read_text())
    elif len(args) == 2 and args[0] == 'finish':
        out = Path(args[1])
        data = dict(grid=audit.collect(out, MENU))
        for name in MENU:
            data[name] = audit.read(out/(name+'.json'))
        (out/'ChampionVocabPrices.lean').write_text(check(data))
        (out/'champion_vocab.json').write_text(json.dumps(data, indent=2)+'\n')
    elif len(args) == 5:
        measure(*(Path(s).resolve() for s in args[:4]), args[4])
    else:
        sys.exit('OUT SEED CAL SIGNALS MODE | finish OUT | audit')
