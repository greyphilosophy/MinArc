"""Four independent byte readouts and a single word projection."""
from ..five_experts.model import generate as base
from ..word_retention.models import once

MENU = ('incumbent', 'shared4096', 'shared22000')


def generate(name):
    if name == 'incumbent':
        return base('recall')
    if name not in MENU:
        raise ValueError(name)
    vocab = int(name[6:])
    src, trie = base('ensemble')
    for old, new in [
        ('#define WIDTH 64', '#define WIDTH 2048'),
        ('#define NEIGHBORS 0', '#define NEIGHBORS 32'),
        ('#define VOCAB 4096', f'#define VOCAB {vocab}'),
        ('!(i&15)', '!(i%Span)'),
        ('Vector weights;', 'WordVector weights;'),
        ('Vector contexts', 'WordVector contexts'),
        ('Vector thought;', 'WordVector thought; Vector snapshot;'),
        ('Vector grad{};', 'WordVector grad{};'),
        ('inner(w.weights,thought)', 'wordDot(w.weights,thought)'),
        ('adjust(w.weights,grad,thought,e,.125f);', 'wordAdjust(w.weights,grad,thought,e);'),
        ('1+((id-1)^(VOCAB/2))', 'id<=VOCAB/2?id+VOCAB/2:id-VOCAB/2'),
    ]:
        src = once(src, old, new)
    assert src.count('Channels=INPUTS+4;') == 2
    src = src.replace('Channels=INPUTS+4;', 'Channels=INPUTS+5;')
    src = once(src, 'struct Lexeme {', '''static_assert(Heads==4 && Span==512 && VOCAB%2==0);
static constexpr int WordDim=80;
struct WordVector { float v[WordDim]; };
static inline Vector projection[WordDim];
static float wordDot(const WordVector &x,const WordVector &y){
    float s=0;
    for(int j=0;j<WordDim;j++)s+=x.v[j]*y.v[j];
    return s;
}
static void wordAdjust(WordVector &w,WordVector &g,const WordVector &x,float e){
    for(int j=0;j<WordDim;j++){
        g.v[j]+=w.v[j]*e;
        w.v[j]+=.125f*e*x.v[j];
    }
}
struct Lexeme {''')
    src = once(src, '''void scoreWords(){
    for(int i=0;i<WIDTH;i++){
        float v=state.v[i];''', '''void scoreWords(){
    // Freeze all four states before seeing any letter of the next word.
    snapshot=state;
    for(int i=0;i<WordDim;i++){
        float v=inner(projection[i],snapshot);
        for(int h=0;h<Heads;h++)v+=.25f*snapshot.v[h*Span+i];''')
    src = once(src, '''for(int i=0;i<WIDTH;i++){
        float s=1-__builtin_fabsf(thought.v[i]);''', '''for(int i=0;i<WordDim;i++){
        float s=1-__builtin_fabsf(thought.v[i]);
        float step=.0009765625f*grad.v[i]*s*s;
        for(int j=0;j<WIDTH;j++)projection[i].v[j]+=step*snapshot.v[j];''')
    return src, trie
