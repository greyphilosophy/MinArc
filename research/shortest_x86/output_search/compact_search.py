"""Price the fixed sequence and augmented readers with matched native builds."""
import argparse
from concurrent.futures import ProcessPoolExecutor
import json
from optimality import incumbent
from pathlib import Path
import resource
import struct
import tempfile

from grammar_search import definitions
from object_search import region
from predict import HERE, SHORT, calgary, clock, command, digest, elapsed, verify

# Each family encodes twice. Both compact link variants use the same packet.
FORMS = ('reference', 'shared', 'small')


def layout(image, packet):
    """Read the RX extent from predict.ld's first segment, including ELF headers."""
    offset, = struct.unpack_from('<Q', image, 32)
    entry, count = struct.unpack_from('<HH', image, 54)
    headers = offset + entry * count
    rx_end, = struct.unpack_from('<Q', image, offset+32)
    bss, = struct.unpack_from('<Q', image, offset+entry+40)
    if not headers < rx_end-len(packet) or image[rx_end-len(packet):rx_end] != packet:
        raise ValueError('packet is not the end of the RX segment')
    return dict(headers=headers, code=rx_end-headers-len(packet),
                trailer=len(image)-rx_end, bss=bss)


def run_case(data, out, augment, compact, *, overlap=None):
    begin = clock()
    plan = (1,1) if augment else None
    flags = ['gcc','-std=c11','-Wall','-Werror','-fno-pie', f'-DSIZE={len(data)}',
             f'-DORDER={sum(1<<i for i in SHORT)}','-DMIX=3','-DEXTRA=1',
             '-DRATE=13','-DBITS=25', *definitions(plan,*region(data))]
    rows = []
    with tempfile.TemporaryDirectory(dir=out) as tmp:
        w = Path(tmp)
        if isinstance(overlap, tuple):
            base, xor, learn = overlap
            if base not in (0, *range(2,257)) or xor not in (0,1) or learn not in (0,1):
                raise ValueError("invalid Benford model")
            flags.extend([f"-DBENFORD={base}", f"-DBF_XOR={xor}", f"-DBF_LEARN={learn}"])
        elif overlap in (14,15,16):
            flags.extend([f"-DCYCLE={overlap-13}", "-DEDGE_XOR"])
        elif overlap in (11,12,13):
            flags.append(f"-DCYCLE={overlap-10}")
        elif overlap in (8,9,10):
            flags.append(f"-DDEPTH={overlap-7}")
        elif overlap:
            flags.append(f'-DOVERLAP={overlap}')
        objects = []
        if compact:
            flags.append('-DCOMPACT_GRAMMAR')
            command(w,*flags,'-c',HERE/'compact_grammar.S','-o','grammar.o')
            objects.append('grammar.o')
        command(w,*flags,'-O3','-DENCODE','-DTRACE','-no-pie',HERE/'predict.c',
                *objects,'-o','encode')
        packet = command(w,'./encode',data=data)
        trace = (w/'trace').read_bytes()
        if len(trace) != len(data)*16:
            raise ValueError('incomplete trace')
        (w/'packet').write_bytes(packet)
        command(w,'as','--64','--defsym',f'SIZE={len(data)}',HERE/'direct.S','-o','emit.o')
        setup = elapsed(begin)
        forms = FORMS[1:] if compact else FORMS[:1]
        if overlap is not None:
            forms = ('small',)
        for form in forms:
            start = clock()
            small = form == 'small'
            command(w,*flags,'-Oz' if small else '-Os','-ffreestanding',
                    '-fno-stack-protector','-c',HERE/'predict.c','-o','decode.o')
            command(w,'ld','-s',*(['-z','nosectionheader'] if small else []),
                    '-T',HERE/'predict.ld','decode.o',*objects,'emit.o','-o','image')
            image = (w/'image').read_bytes()
            if overlap is None:
                replay = verify(image,data,w)
            else:
                with tempfile.TemporaryDirectory(dir=w) as clean:
                    replay = verify(image,data,Path(clean))
            name = ('aug-' if augment else 'seq-') + form
            if overlap is not None:
                name = f'overlap-{overlap}'
                if isinstance(overlap, tuple):
                    name = f'benford-{base}-{xor}-{learn}'
            (out/(name+'.run')).write_bytes(image)
            rows.append(dict(name=name, sha=digest(image), bytes=len(image),
                             packet=len(packet), overhead=len(image)-len(packet),
                             **layout(image,packet), **replay, total=elapsed(start)))
            print(name,len(image),flush=True)
        result = dict(augment=augment, compact=compact, setup=setup, rows=rows,
                      packet_sha=digest(packet), trace_sha=digest(trace),
                      predictions=len(trace)//2, peak_KiB=[
                          resource.getrusage(i).ru_maxrss for i in (0,-1)])
        if overlap is not None:
            result['total'] = elapsed(begin)
            return result
        # The parent compares the actual bytes, not just digests.
        for name in ('trace','packet'):
            (w/name).rename(out/(rows[0]['name']+'.'+name))
        result['total'] = elapsed(begin)
        return result


def measure(data, out, jobs, begin):
    if not 0 < len(data) < 1<<24:
        raise ValueError('expected 1..16777215 bytes')
    start,size = region(data)
    out.mkdir(mode=0o700)
    keys = [(a,c) for a in (False,True) for c in (False,True)]
    with ProcessPoolExecutor(max_workers=jobs) as pool:
        tasks = [pool.submit(run_case,data,out,a,c) for a,c in keys]
        cases = [task.result() for task in tasks]
    for family in ('seq','aug'):
        for suffix in ('.trace','.packet'):
            paths = [out/(family+'-'+form+suffix) for form in FORMS[:2]]
            if paths[0].read_bytes() != paths[1].read_bytes():
                raise ValueError(f'{family} differs in {suffix}')
            for path in paths:
                path.unlink()
    best = min((r for c in cases for r in c['rows']),key=lambda r:r['bytes'])
    report = dict(target=digest(data), source=len(data), start=start, size=size,
                  jobs=jobs, tools=[command(out,t,'--version').decode().splitlines()[0]
                                    for t in ('gcc','as','ld')],
                  cases=cases, winner=best['sha'], bytes=best['bytes'],
                  peak_KiB=[resource.getrusage(i).ru_maxrss for i in (0,-1)],
                  total=elapsed(begin))
    report['optimality'] = incumbent(report)
    (out/'compact.json').write_text(json.dumps(report,indent=2)+'\n')
    return report


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('target',type=Path)
    parser.add_argument('out',type=Path)
    parser.add_argument('--jobs',type=int,choices=range(1,5),default=1)
    args=parser.parse_args()
    begin=clock()
    data=calgary(args.target) if args.target.is_dir() else args.target.read_bytes()
    measure(data,args.out.resolve(),args.jobs,begin)
