"""Render bounded neural experts identically for tracing and standalone replay."""
from pathlib import Path
from ..suffix.models import generate as base, once

HERE = Path(__file__).resolve().parent
# Hidden width, recent points per byte, live words, similarity bin, mixer scale.
PLANS = {
    'two-strong': None,
    'state': (32, 0, 0, 256, .5),
    'recall': (32, 128, 0, 256, .5),
    'words': (32, 0, 512, 256, .5),
    'joint': (32, 128, 512, 256, .5),
    'wide-words': (32, 0, 2048, 232, 1.0),
    'wide-joint': (32, 512, 2048, 232, 1.0),
    'conditional': (32, 256, 4096, 232, 1.0),
    'medium': (32, 0, 2048, 256, .5),
    'large': (32, 0, 4096, 256, .5),
}


def generate(name):
    src, trie = base('two-strong')
    if PLANS[name] is None:
        return src, trie
    width, points, words, band, strength = PLANS[name]
    extra = 3 + bool(points) + bool(words)
    assert src.count('Channels=INPUTS+2;') == 2
    src = src.replace('Channels=INPUTS+2;', f'Channels=INPUTS+{extra};')
    macros = f"""#define WIDTH {width}
#define NEIGHBORS {points}
#define VOCAB {words}
#define BAND {band}
#define STRENGTH {strength}f
"""
    anchor = '    U forecast(const H *f){'
    src = once(src, anchor, macros + (HERE/'state.inc').read_text() + anchor)
    src = once(src, 'features[16]*=2.f;float z=0;',
               'features[16]*=2.f;consult(prefix,file);float z=0;')
    src = once(src, '        ppm.learn(y);', '        observe(y);ppm.learn(y);')
    if name == 'conditional':
        # Preserve PPM's total letter mass and condition the unknown path
        # on entering that branch, as in Words.step.
        src = once(src, '    for(U i=0;i<256;i++){\n        float base=ppm.mass[256+i];',
                   """    float letters=0;
    if(!length)for(U i=0;i<256;i++)if(letter(i))letters+=ppm.mass[256+i];
    for(U i=0;i<256;i++){
        float base=ppm.mass[256+i];
        if(!length){
            wordMass[256+i]=1.e-15f+(letter(i)?letters*wordMass[256+i]+novelty*base:base);
            continue;
        }""")
        src = once(src, '    tree(wordMass);',
                   '    if(!length)novelty/=letters+1.e-15f;\n    tree(wordMass);')
    return src, trie
