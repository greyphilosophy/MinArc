"""Search learned word grammars in recognized resource forks."""
from sequence_search import definitions as base, main as search


def definitions(plan,start,size):
    cfg=base((1,3),start,size)
    if plan is None:
        return cfg
    augment,mode=plan
    return cfg+[f'-DAUGMENT={augment}',f'-DHISTORY={16 if mode<2 else 8}',
                f'-DRELATION={mode%2}']


if __name__=='__main__':
    search(definitions,'grammar.json',__doc__)
