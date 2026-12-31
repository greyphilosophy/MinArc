"""Add left-context classes to the age/use-count predictor."""
from ..vocabulary.models import generate as base, once

MENU = ('cross4096', 'affinity', 'shared', 'exact')


def generate(name):
    if name not in MENU:
        raise ValueError(name)
    src, trie = base('cross4096')
    if name == MENU[0]:
        return src, trie
    # Keep zero-initialization on eviction. Install the predecessor only
    # after scoring and updating all words with the previous assignments.
    src = once(src, 'U length, stamp, uses;', 'U length, stamp, uses, group;')
    key = 'previousWord' if name == 'exact' else '(contextKey(0)&63)'
    src = once(src, '++vocab[id].uses;', f'++vocab[id].uses;vocab[id].group={key};')
    if name == 'affinity':
        src = once(src, 'void scoreWords(){', 'float affinity[64][64];\nvoid scoreWords(){')
        src = once(src, 'w.bias+ageBonus', 'w.bias+affinity[contextKey(0)&63][w.group]+ageBonus')
        src = once(src, 'w.bias+=', 'affinity[contextKey(0)&63][w.group]+=.03125f*e;\n        w.bias+=')
    else:
        # Reuse both the scoring and gradient paths of the existing table.
        src = once(src, 'ageBonus[1024]', 'ageBonus[2048]')
        src = once(src, 'return 32*age+', f'return 1024*({key}==vocab[j].group)+32*age+')
    return src, trie


RELINK = {'first': 'affinity', 'row': 'affinity', 'front': 'exact', 'split': 'exact'}


def render(name):
    if name not in RELINK:
        return generate(name)
    src, trie = generate(RELINK[name])
    if name in ('first', 'front'):
        # Field order is invisible to the learner and no struct is serialized.
        src = once(src, 'uses, group;', 'uses;')
        src = once(src, 'unsigned char text[24];', 'U group; unsigned char text[24];')
    elif name == 'row':
        # previousWord only changes after both scoring and learning.
        src = once(src, 'void scoreWords(){', 'float *row;\nvoid scoreWords(){row=affinity[contextKey(0)&63];')
        src = src.replace('affinity[contextKey(0)&63][w.group]', 'row[w.group]')
    elif name == 'split':
        # Swap the two disjoint 1024-entry banks for live slots.
        # Unknown is always index 0 and no live slot uses index 0 or 1024.
        src = once(src, 'previousWord==vocab[j].group', 'previousWord!=vocab[j].group')
    return src, trie
