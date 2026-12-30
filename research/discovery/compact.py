"""Bounded compact OCSW schedule and decoder optimizer."""
import json
import os
from pathlib import Path
import resource
import subprocess
import tempfile
import time

from optimization import sfx

HERE = Path(__file__).resolve().parent
WIDTHS = [64, 256, 1024, 4096, 16384]


def prepare(source, work):
    t, wall = sfx.cpu(), time.monotonic()
    if source.is_dir():
        parts = []
        for line in (HERE.parent/'calgary.sha256').read_text().splitlines():
            h, name = line.split()
            part = (source/name).read_bytes()
            if sfx.sha(part) != h:
                raise ValueError(name)
            parts.append(part)
        raw = b''.join(parts)
    else:
        raw = source.read_bytes()
    if not 1 <= len(raw) <= (1 << 26):
        raise ValueError('invalid length')
    (work/'raw').write_bytes(raw)
    sfx.tool(work, 'g++', '-std=c++17', '-O3', '-fopenmp', '-DOPT_TRACE',
             sfx.CORE/'outcome/main.cpp', '-lz', '-o', 'fit')
    ready = sfx.cpu()
    subprocess.run(['./fit','encode','raw','ocm','adaptive','local'], cwd=work,
                   env=dict(os.environ, OMP_NUM_THREADS='2'), check=True,
                   stderr=subprocess.PIPE)
    payload, _ = sfx.compact_switch((work/'local').read_bytes(), len(raw))
    (work/'original').write_bytes(payload)
    if (work/'forecasts').stat().st_size != len(raw)*136:
        raise ValueError('short trace')
    report = dict(source=sfx.sha(raw), size=len(raw), setup=ready-t, fit=sfx.cpu()-ready,
                  fit_wall=time.monotonic()-wall,
                  fit_peak_kib=resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss)
    (work/'setup.json').write_text(json.dumps(report))


def search(work):
    t = sfx.cpu()
    n = (work/'raw').stat().st_size
    original = (work/'original').read_bytes()
    head = 11+(n+32767)//32768
    width = WIDTHS[original[head-1]]
    (work/'base').write_bytes(original[head:])
    sfx.tool(work, 'g++','-std=c++17','-O3','-DDISCOVERY_PRIOR=32',
             '-DDISCOVERY_LIMIT=16384',HERE/'compact_search.cpp','-lz','-o','scan')
    ready = sfx.cpu()
    timing = sfx.tool(work,'./scan',str(width)).decode()
    return dict(search_compile=ready-t, search_cpu=sfx.cpu()-ready,
                policies={line.split()[0]:float(line.split()[1]) for line in timing.splitlines()})


def schedule_ids():
    return [str(m)+str(i) for m in range(4) for i in range(5)] + ['4']


def packet(work, sid):
    n = (work/'raw').stat().st_size
    header = bytearray((work/'original').read_bytes()[:11+(n+32767)//32768])
    if sid != '4':
        header[-1] = int(sid[-1])
    return bytes(header)+(work/('s'+sid)).read_bytes()


def link(work):
    t = sfx.cpu()
    n = (work/'raw').stat().st_size
    (work/'image.ld').write_bytes((sfx.BASE/'image.ld').read_bytes())
    metadata = {}
    for sid in schedule_ids():
        data = packet(work,sid)
        (work/'payload').write_bytes(data)
        sfx.tool(work,'gcc','-c',sfx.BASE/'packet.S','-o','p'+sid+'.o')
        metadata[sid] = dict(payload=len(data), stream=(work/('s'+sid)).stat().st_size)
    packets = sfx.cpu()
    flags = ['-DMINARC_SWITCH_ELF','-DDISCOVERY_MASK=21u','-DDISCOVERY_SECOND=11u',
             '-DDISCOVERY_THIRD=19u','-DDISCOVERY_DEPTH=1u',
             '-DDISCOVERY_PRIOR=32u','-DDISCOVERY_LIMIT=16384u']
    (work/'payload').write_bytes(packet(work,'4'))
    sfx.tiny(work,n,flags)
    old = (work/'image').read_bytes()
    rows = [dict(sid='4',key=-1,profile=-1,total=len(old),reader=len(old)-metadata['4']['payload'])]
    best = old
    (work/'control').write_bytes(old)
    profile_cpu = []
    for m in range(5):
        for k in range(5):
            for profile, opt in enumerate([[],['-fno-guess-branch-probability']]):
                start = sfx.cpu()
                sfx.tool(work,'gcc','-Os','-nostdlib','-static','-no-pie','-fno-pie',
                         '-fno-stack-protector','-ffreestanding','-fno-asynchronous-unwind-tables',
                         f'-DLENGTH={n}','-DMINARC_SWITCH_ELF',f'-DOPT_BANK={m}',f'-DOPT_KEY={k}',
                         '-Oz','-fno-inline-small-functions','-fno-exceptions','-fno-rtti',*opt,
                         '-c',sfx.BASE/'switch.cpp','-o','reader.o')
                built = sfx.cpu()
                for sid in schedule_ids():
                    if int(sid[0]) != m:
                        continue
                    sfx.tool(work,'gcc','-nostdlib','-static','-no-pie','-fno-pie',
                             '-Wl,--build-id=none,-T,image.ld','reader.o','p'+sid+'.o',
                             '-lgcc','-o','image')
                    sfx.strip_sections(work/'image')
                    image = (work/'image').read_bytes()
                    if not image.endswith(packet(work,sid)):
                        raise ValueError('linker payload ordering')
                    rows.append(dict(sid=sid,key=k,profile=profile,total=len(image),
                                     reader=len(image)-metadata[sid]['payload']))
                    if len(image)<len(best):
                        best = image
                profile_cpu.append([built-start,sfx.cpu()-built])
    (work/'winner').write_bytes(best)
    (work/'winner').chmod(0o755)
    report = dict(schedules=metadata, rows=rows, control=sfx.sha(old), image=sfx.sha(best),
                  packet_cpu=packets-t, compiler=sum(x[0] for x in profile_cpu),
                  linker=sum(x[1] for x in profile_cpu), link_cpu=sfx.cpu()-t)
    (work/'prices.json').write_text(json.dumps(report))
    return report


def extract(work):
    t = sfx.cpu()
    decoded = subprocess.check_output([work/'winner'], cwd='/', env={})
    if decoded != (work/'raw').read_bytes():
        raise ValueError('standalone recovery failed')
    return dict(extract_cpu=sfx.cpu()-t,recovered=sfx.sha(decoded),
                peak_child_kib=resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss)


def verify(work):
    t = sfx.cpu()
    sfx.tool(work,'g++','-std=c++17','-O3','-no-pie','-fno-pie',
             HERE/'compact_replay.cpp','-lz','-o','check')
    built = sfx.cpu()
    n = (work/'raw').stat().st_size
    grid = (work/'original').read_bytes()[10+(n+32767)//32768]
    lines = sfx.tool(work,'./check',str(grid)).decode().splitlines()
    checked = {i: dict(bits=int(b),tags=int(t)) for i,b,t in map(str.split,lines)}
    if sorted(checked) != schedule_ids():
        raise ValueError('incomplete replay')
    return dict(check_build=built-t, replay=sfx.cpu()-built, checks=checked)


def certificate(report):
    # All rows for each stream in key-major/profile-minor order.
    groups = []
    for sid in schedule_ids():
        bits = report['checks'][sid]['bits']
        sizes = [row['reader'] for row in report['rows'] if row['sid']==sid]
        groups.append(f'({bits}, {sizes})')
    config = 11+(report['size']+32767)//32768
    target = min(r['total'] for r in report['rows'])
    return ('\nnamespace Measured\nopen Compact\n'
            'def prices : List (Nat × List Nat) := [\n  '+',\n  '.join(groups)+']\n'
            'def images := prices.flatMap fun r => r.2.map fun n => price r.1 n '
            +str(config)+'\nset_option maxRecDepth 16384 in\n'
            'set_option maxHeartbeats 4000000 in\n'
            f'theorem minimum : images.length = 211 ∧ {target} ∈ images ∧ '
            f'(∀ n ∈ images, {target} ≤ n) := by decide\nend Measured\n')


def certify(work, report):
    start = sfx.cpu()
    source = (HERE/'Compact.lean').read_text()+certificate(report)
    (work/'Check.lean').write_text(source)
    results = sfx.tool(work,'lean','-DwarningAsError=true','--run','Check.lean').decode()
    cells = {}
    for line in results.splitlines():
        sid, bits, count = line.split()
        width = WIDTHS[int(sid[1])]
        if (int(bits)!=report['checks'][sid]['bits'] or
                int(count)!=(report['size']+width-1)//width):
            raise ValueError('invalid schedule '+sid)
        cells[sid] = dict(rows=int(count), bits=int(bits),
                          sha256=sfx.sha((work/('c'+sid)).read_bytes()))
    if sorted(cells)!=schedule_ids()[:-1]:
        raise ValueError('incomplete schedule check')
    choices = {(s,k,p) for s in schedule_ids() for k in range(5) for p in range(2)}
    choices.add(('4',-1,-1))
    if {(r['sid'],r['key'],r['profile']) for r in report['rows']} != choices:
        raise ValueError('missing build')
    for r in report['rows']:
        sid = r['sid']
        size = (report['checks'][sid]['bits']+39)//8 + 11+(report['size']+32767)//32768
        if size+r['reader']!=r['total']:
            raise ValueError('invalid price')
    return dict(bounds=cells, proof_cpu=sfx.cpu()-start)


def run(source, output, jobs):
    if output.exists() or output.is_symlink():
        raise FileExistsError(output)
    start, wall = sfx.cpu(), time.monotonic()
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp).resolve()
        prepare(source,work)
        report = json.loads((work/'setup.json').read_text())
        report.update(search(work))
        report.update(link(work))
        report.update(verify(work))
        report.update(certify(work,report))
        report.update(extract(work))
        best = min(report['rows'],key=lambda r:r['total'])
        data = (work/'winner').read_bytes()
        if len(data)!=best['total'] or sfx.sha(data)!=report['image']:
            raise ValueError('winner mismatch')
        with output.open('xb') as out:
            out.write(data)
        output.chmod(0o755)
    report.update(winner=best, cpu=sfx.cpu()-start, wall=time.monotonic()-wall)
    return report
