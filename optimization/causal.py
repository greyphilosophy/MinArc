"""Five cumulative alternatives to the structured records image."""
from .sfx import BASE, compact_switch, tiny, tool

NAMES = ('failureHistory', 'hierarchical', 'markov', 'implicitRecords', 'formatStream')


def link(work, stage, n, plan, fitted, stream, side):
    header = fitted[:11+(n+32767)//32768]
    (work/'payload').write_bytes(header+stream)
    (work/'program').write_bytes(plan)
    (work/'tile').write_bytes(side)
    tiny(work, n, ['-DMINARC_SWITCH_ELF', '-DLEVEL=3', f'-DCAUSAL={stage}',
                   f'-DRESULT_LENGTH={n}', f'-DPLAN_SIZE={len(plan)}', '-ffp-contract=off'])
    return dict(payload=len(header)+len(stream)+len(side), guidance_bytes=len(header),
                arithmetic_bytes=len(stream), side_bytes=len(side), program_bytes=len(plan))


def variants(work, body, plan, packet, outcomes):
    n = len(body)
    for mode in (4, 5):
        side = b''
        if mode == 5:
            side = tool(work, './fields', 'format', str(n), data=body)
            packet = outcomes(body.replace(b'\n', b' '), work, True)[-1]
        fitted, _ = compact_switch(packet, n)
        tool(work, 'g++', '-std=c++17', '-O3', f'-DLENGTH={n}', f'-DCAUSAL={mode}',
             BASE/'recode.cpp', '-o', 'recode')
        tool(work, './recode', data=fitted)
        for stage in (range(1, 5) if mode == 4 else [5]):
            stream = (work/f'{min(stage,4)-1}.stream').read_bytes()
            yield NAMES[stage-1], link(work, stage, n, plan, fitted, stream, side)
