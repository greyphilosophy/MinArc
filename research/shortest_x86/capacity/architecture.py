"""Training-free FIFO deployment bounds. Never infer stored bits from RAM."""
from itertools import product

# Archived capacity upper plan with native reconstruction, not a contest entry.
INCUMBENT = 569283
CALGARY = '3a1586fb28c0d9b767e561b604092ce73336cd3eedc5df0f29c9db1a63f0f124'
FIXED = 61369
BITS = range(4)


def floor_bytes(state, words, recurrent_bits, lexical_bits):
    """Literal fixed-width fields packed together. Zero means learned online."""
    if any(type(x) is not int or x < 0 for x in (state, words, recurrent_bits, lexical_bits)):
        raise ValueError('expected nonnegative integer dimensions and precisions')
    bits = 131584*state*recurrent_bits + 28673*words*lexical_bits
    return FIXED + (bits+7)//8


def screen(plans, target):
    if type(target) is not int or target <= 0:
        raise ValueError('invalid byte target')
    eligible, excluded = [], []
    for name,(state,words,_) in plans.items():
        for a,b in product(BITS,repeat=2):
            cost = floor_bytes(state,words,a,b)
            row = dict(name=name,state_bits=a,word_bits=b,floor=cost)
            # Strict domination preserves ties.
            (excluded if cost > target else eligible).append(row)
    return dict(target=target,eligible=eligible,excluded=excluded)


def pretraining(plans, digest, witnesses):
    if digest != CALGARY:
        raise ValueError('Calgary witness mismatch')
    local = screen(plans,INCUMBENT)
    online = [x['name'] for x in local['eligible'] if x['state_bits']==x['word_bits']==0]
    # Contest records are hypothetical targets only. They never drive execution.
    return dict(online=online,local=local,conditional_contest={
        author:dict(target=size,excluded=len(screen(plans,size)['excluded']))
        for author,size in witnesses.items()})
