from research.shortest_x86.fisher.model import render as baseline
from research.shortest_x86.word_retention.models import once

SCORES = {
    'base': 'probWord[@]',
    'recent': 'vocab[@].stamp',
    'reuse': 'probWord[@]*vocab[@].uses',
    'age': 'probWord[@]/(wordClock-vocab[@].stamp)',
    'signed': 'probWord[@]/int(wordClock-vocab[@].stamp)',
    'learn': 'vocab[@].bias',
    'bonus': 'probWord[@]*vocab[@].uses/(wordClock-vocab[@].stamp)',
    'adapt': '(probWord[0]>.25f ? float(vocab[@].stamp) : probWord[@])',
    'credit': '(vocab[@].bias+ageBonus[ageOf(@)])',
}


def render(name):
    src, trie = baseline('base')
    score = SCORES[name]
    compare = score.replace('@', 'alt') + '<' + score.replace('@', 'id')
    return once(src, 'probWord[alt]<probWord[id]', compare), trie
