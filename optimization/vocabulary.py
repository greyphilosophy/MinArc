"""Opt-in search over disjoint token spans and priced tiered MAB1 calls."""
from collections import Counter
import hashlib
import re

LIMIT = 1 << 24
PREFIX = bytes([0, 1, 0, 22])
WORDS = re.compile(rb"[a-zA-Z0-9_]{2,31}[^a-zA-Z0-9_]?|[^a-zA-Z0-9_]{2,8}")
BYTE = [bytes([i]) for i in range(256)]


def template(word, mode):
    if mode == 1:
        return word[:-1]
    if mode == 2:
        return word[1:]
    return word


def rank(counts, modes):
    # Greedy marginal gains on this partition. A word can be assigned once.
    proposals = []
    for mode in modes:
        totals = Counter()
        for word, n in counts.items():
            totals[template(word, mode)] += n
        for body, n in totals.items():
            gain = n*(len(body)-1) - len(body)-3
            if gain > 0:
                proposals.append((-gain, mode, body))
    proposals.sort()
    return proposals


def search(raw):
    if len(raw) > LIMIT:
        raise ValueError("vocabulary search exceeds MAB1 expansion limit")
    # Empty main, zero declarations, literal tail.
    best = bytes(3) + raw
    rows = [dict(route="literal", total=36+len(best), header=39, dictionary=0,
                 arguments=0, calls=0, escapes=0, literals=len(raw))]
    winner = 0
    freq = Counter(raw)
    counts = Counter(WORDS.findall(raw))
    for route, modes in (("constant", (0,)), ("mixed", (0, 1, 2)),
                         ("residual", (0, 1, 2))):
        proposals = rank(counts, modes)
        if route == "residual":
            proposals.sort(key=lambda p: p[1] != 0)
        # Reprice overlaps with earlier definitions on the original spans.
        available = set(counts)
        groups = {}
        for word in counts:
            for mode in modes:
                groups.setdefault((mode, template(word, mode)), []).append(word)
        entries, lookup = [], {}
        for _, mode, body in proposals:
            words = [w for w in groups[mode, body] if w in available]
            hits = sum(counts[w] for w in words)
            width = 1 if len(entries) < 128 else 2
            if hits*(len(body)-width) <= len(body)+2:
                continue
            slot = len(entries)
            entries.append(bytes([mode, len(body)])+body)
            for w in words:
                available.remove(w)
                lookup[w] = slot, w[-1:] if mode == 1 else w[:1] if mode else b""
            if len(entries) == 32768:
                break
        for k in sorted({min(size, len(entries)) for size in
                         (64, 512, 4096, 8192, 16384, 24576, 32768)} - {0}):
            # Assign cheap calls by actual uses. Choose escape and page tags
            # by frequency among the bytes that still have to be literal.
            uses = [0]*k
            remaining = freq.copy()
            for w, (slot, _) in lookup.items():
                if slot < k:
                    uses[slot] += counts[w]
                    for x in w:
                        remaining[x] -= counts[w]
            order = sorted(range(256), key=lambda b: (remaining[b], b))
            esc = BYTE[order[0]]
            permutation = sorted(range(k), key=lambda i: -uses[i])
            slots = {old: new for new, old in enumerate(permutation)}
            # A direct call saves one index byte. Every tag costs one
            # declaration byte and escapes every occurrence as a literal.
            def penalty(d):
                n = d + (k-d+255)//256
                return n+sum(remaining[x] for x in order[:n+1])-sum(
                    uses[i] for i in permutation[:d])
            direct = min((d for d in range(min(k, 255)+1)
                          if d+(k-d+255)//256 <= 255), key=penalty)
            tags = bytes(order[1:1+direct+(k-direct+255)//256])
            reserved = set(tags+esc)
            active = {}
            calls = args = literals_removed = extended = 0
            for w, (slot, arg) in lookup.items():
                if slot >= k:
                    continue
                slot = slots[slot]
                count = counts[w]
                if slot < direct:
                    code = BYTE[tags[slot]]
                else:
                    page, offset = divmod(slot-direct, 256)
                    code = bytes([tags[direct+page], offset])
                    extended += count
                active[w] = code+arg
                calls += count
                args += count*len(arg)
                literals_removed += len(w)*count
            literals = len(raw)-literals_removed
            stream = bytearray()
            escaped = [esc+b if i in reserved else b for i, b in enumerate(BYTE)]
            pos = 0
            for match in WORDS.finditer(raw):
                op = active.get(match[0])
                if op is None:
                    continue
                for x in raw[pos:match.start()]:
                    stream.extend(escaped[x])
                stream.extend(op)
                pos = match.end()
            for x in raw[pos:]:
                stream.extend(escaped[x])
            dictionary = tags + b"".join(entries[i] for i in permutation)
            wire = PREFIX + k.to_bytes(2, "little") + BYTE[direct] + esc + dictionary + stream
            if len(stream) != calls+extended+args+literals+sum(remaining[i] for i in reserved):
                raise ValueError("MAB1 stream accounting mismatch")
            rows.append(dict(route=route, total=36+len(wire), entries=k, direct=direct,
                             header=44, dictionary=len(dictionary), calls=calls,
                             arguments=args, literals=literals, extra_index=extended,
                             escapes=len(stream)-calls-extended-args-literals))
            if len(wire) < len(best):
                winner, best = len(rows)-1, wire
    return best, dict(total=36+len(best), winner=winner, menu=rows,
                      target_sha256=hashlib.sha256(raw).hexdigest())
