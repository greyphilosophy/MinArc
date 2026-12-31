"""Exhaustive adjacent-byte differential test and concrete cost replay."""
from bench import ROOT, NAMES, sfx, tempfile, Path, json, sys

here = ROOT/'research/gln'
with tempfile.TemporaryDirectory() as tmp:
    w = Path(tmp)
    t = sfx.cpu()
    d2, e4, tables = sfx.tool(w, 'lean', '--run', here/'Gln.lean').split(b'\n', 2)
    if len(tables) != 65536*len(NAMES) or tables[:65536] != bytes(range(256))*256:
        raise ValueError('bad identity or length')
    for i in range(1, len(NAMES)):
        flags = [f'-DGLN_ROUTE={i}']
        if i in (4, 5):
            flags.append('-DGLN_COEFF=' + (d2 if i == 4 else e4).decode())
        sfx.tool(w, 'g++', '-Os', *flags, here/'Check.cpp', '-o', 'check')
        sfx.tool(w, './check', data=tables[65536*i:65536*(i+1)])
    print('All adjacent pairs passed', sfx.cpu()-t, flush=True)
    if len(sys.argv) == 2:
        record = json.loads(Path(sys.argv[1]).read_text())
        rows = record['rows']
        if [r['name'] for r in rows] != NAMES:
            raise ValueError('candidate list mismatch')
        if NAMES[sfx.choose([r['total'] for r in rows])] != record['winner']:
            raise ValueError('wrong winner')
        terms = []
        for i, r in enumerate(rows):
            if any(type(r[k]) is not int or r[k] < 0 for k in ('payload', 'overhead', 'total')):
                raise ValueError('expected natural byte counts')
            if r['payload'] + r['overhead'] != r['total'] or r['recovered_sha256'] != record['sha256']:
                raise ValueError('inconsistent record')
            terms.append(f"⟨routes[{i}]!, {r['payload']}, {r['overhead']}⟩")
        code = (here/'Gln.lean').read_text().split('open Gln in')[0]
        code += '\nopen Gln\ninstance : Inhabited Route := ⟨rename identity⟩\n'
        code += f"def first : Offer := {terms[0]}\ndef rest : List Offer := [{','.join(terms[1:])}]\n"
        j = NAMES.index(record['winner'])
        code += f"example : cost (best first rest) = {rows[j]['total']} := by decide\n"
        code += "example : ∀ x ∈ first::rest, cost (best first rest) ≤ cost x := minimum first rest\n"
        (w/'Prices.lean').write_text(code)
        sfx.tool(w, 'lean', 'Prices.lean')
        print('Price replay passed, cumulative CPU', sfx.cpu()-t)
