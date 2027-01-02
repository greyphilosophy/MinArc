"""Reuse the champion's word-prefix pass, retaining vocabulary order."""
from ..orbits.characters import render
from ..word_retention.models import once

MODES = ('control', 'endpoint', 'frontier')


def generate(mode):
    if mode not in MODES:
        raise ValueError(mode)
    src, trie = render('single')
    if mode == 'control':
        return src, trie
    src = once(src, 'Vector thought;', 'Vector thought;\nU endpoint;')
    src = once(src, 'float ends=0,other=0;', 'endpoint=0;\n    float ends=0,other=0;')
    src = once(src, 'if(length==w.length)ends+=probWord[j];',
               '''if(length==w.length){
            ends+=probWord[j];
            if(!endpoint)endpoint=j;
        }''')
    src = once(src, '''U id=0;
    for(U j=1;j<=countWords;j++)
        if(length==vocab[j].length && matches(vocab[j])){id=j;break;}''',
               'U id=endpoint;')
    if mode == 'frontier':
        src = once(src, '''bool matches(const Lexeme &w){
    if(length>w.length)return false;
    for(U j=0;j<length;j++)if(w.text[j]!=spelling[j])return false;
    return true;
}''', '''unsigned short candidates[VOCAB];
U remaining;''')
        src = once(src, '''for(U j=1;j<=countWords;j++){
        auto &w=vocab[j];
        if(!matches(w))continue;''', '''U limit=length?remaining:countWords;
    remaining=0;
    for(U k=0;k<limit;k++){
        U j=length?candidates[k]:k+1;
        auto &w=vocab[j];
        if(length && w.text[length-1]!=spelling[length-1])continue;''')
        src = once(src, 'else wordMass[256+w.text[length]]+=probWord[j];',
                   '''else {
            candidates[remaining++]=j;
            wordMass[256+w.text[length]]+=probWord[j];
        }''')
    return src, trie


def variant(index):
    if type(index) is not int or not 0 <= index < 48:
        raise ValueError(index)
    src, trie = generate(MODES[index % 3])
    flags = index // 3
    if flags & 1:
        # The only correction bank addressed by single_keep is bank zero.
        src = once(src, 'correction[8][16],*active,', 'active[16],')
        src = once(src, '{active=correction[0];}', '')
    if flags & 2:
        tree = '''static void tree(float *a){
    for(int i=255;i;i--)a[i]=a[2*i]+a[2*i+1];
}'''
        src = once(src, tree, '')
        trie = tree.replace('static void tree', 'static __attribute__((noinline)) void sharedTree')+'\n'+trie
        trie = once(trie, 'for(int j=255;j;j--)mass[j]=mass[2*j]+mass[2*j+1];',
                    'sharedTree(mass);')
        for mass in ('recallMass', 'wordMass'):
            src = once(src, f'tree({mass});', f'sharedTree({mass});')
    if flags & 8:
        # No uses, timestamps or word clock change between scoring and training.
        src = once(src, "Vector thought;", "Vector thought;\nunsigned short ageIndex[VOCAB+1];")
        src = once(src, "ageBonus[ageOf(j)]);", "ageBonus[ageIndex[j]=ageOf(j)]);")
        src = once(src, "ageBonus[ageOf(j)]+=", "ageBonus[ageIndex[j]]+=")
    if flags & 4:
        # Keep the first clamp visible to the second stage.
        src = once(src, '    U forecast(const H *f){', '''    static __attribute__((noinline)) float calibrate(U p,float &z){
        z=z>8?8:z< -8?-8:z;
        Bits gain;
        gain.i=0x3f800000+int(z*8388608);
        float x=(2*p+1)*gain.f;
        return x/(x+(8191-2*p));
    }
    U forecast(const H *f){''')
        src = once(src, '''        z=z>8?8:z< -8?-8:z;
        Bits gain;
        gain.i=0x3f800000+int(z*8388608);
        float x=(2*p+1)*gain.f;
        prob=x/(x+(8191-2*p));''', '        prob=calibrate(p,z);')
        src = once(src, '''        z=z>8?8:z< -8?-8:z;
        gain.i=0x3f800000+int(z*8388608);
        x=(2*p+1)*gain.f;
        finalP=x/(x+(8191-2*p));''', '        finalP=calibrate(p,z);')
    return src, trie
