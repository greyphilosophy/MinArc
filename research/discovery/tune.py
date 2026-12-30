"""Additional complete-stream calibration prices using the same OCSW trace."""
import json
from .switching import HERE, sfx


def price(work):
    t = sfx.cpu()
    report = json.loads((work/'setup.json').read_text())
    n = report['size']
    original = (work/'original').read_bytes()
    header = original[:11+(n+32767)//32768]
    width = (64,256,1024,4096,16384)[header[-1]]
    sfx.tool(work, 'g++', '-std=c++17', '-O3', '-DSEARCH_CALIBRATION',
             HERE/'search.cpp', '-o', 'tune')
    compiled = sfx.cpu()
    stats = list(map(int, sfx.tool(work, './tune', str(width)).split()))
    encoded = sfx.cpu()
    rows = []
    for i, line in enumerate((work/'calibration').read_text().splitlines()):
        a,b,c,depth,prior,limit,cpu = line.split()
        folder = work/f'tune{i}'
        folder.mkdir()
        stream = (work/f'tuned{i}').read_bytes()
        (folder/'payload').write_bytes(header+stream)
        flags = ['-DMINARC_SWITCH_ELF'] + [
            f'-DDISCOVERY_{k}={v}u' for k,v in
            zip(('MASK','SECOND','THIRD','DEPTH','PRIOR','LIMIT'),(a,b,c,depth,prior,limit))]
        sfx.tiny(folder, n, flags)
        image = (folder/'image').read_bytes()
        tags,bits = stats[2*i:2*i+2]
        if (bits+7)//8 != len(stream):
            raise ValueError('bad ledger')
        rows.append(dict(name=folder.name, masks=list(map(int,(a,b,c))), prior=int(prior),
                         limit=int(limit), stream=len(stream), encode=float(cpu), tags=tags,
                         bits=bits, padding=len(stream)*8-bits, framing=len(header),
                         reader=len(image)-len(header)-len(stream), total=len(image),
                         sha256=sfx.sha(image)))
    if len(rows)!=28:
        raise ValueError('incomplete sweep')
    return dict(rows=rows, compiler=compiled-t, encoding=encoded-compiled, builds=sfx.cpu()-encoded)


def select(work, report, sweep, output):
    # Image length alone rules out all non-improvers. Decode any candidate
    # that could actually replace the verified six-way incumbent.
    import subprocess
    start = sfx.cpu()
    best = min(report['rows'], key=lambda row: row['total'])
    raw = (work/'raw').read_bytes()
    rows = sweep['rows']
    candidate = min(rows, key=lambda row: row['total'])
    if candidate['total'] < best['total']:
        best = candidate
    path = (work/best['name']/'image').resolve()
    image = path.read_bytes()
    if len(image) != best['total'] or sfx.sha(image) != best['sha256']:
        raise ValueError('image mismatch')
    replay = subprocess.check_output([path], cwd='/', env={})
    if replay != raw or sfx.sha(replay) != report['source']:
        raise ValueError('standalone output mismatch')
    with output.open('xb') as f:
        f.write(image)
    output.chmod(0o755)
    sweep.update(winner=best['name'], replay=sfx.cpu()-start, recovered=sfx.sha(replay))
    sweep['cpu'] = sum(sweep[k] for k in ('compiler','encoding','builds','replay'))
    return sweep


def run(source, output, jobs):
    import tempfile
    from pathlib import Path
    from .switching import prepare, finish
    if output.exists() or output.is_symlink():
        raise FileExistsError(output)
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp)
        prepare(source, work)
        report = finish(work, work/'incumbent', jobs)
        sweep = price(work)
        report['stream_checks'] = verify_streams(work, report['width'])
        report['calibration'] = select(work, report, sweep, output)
        report['final_winner'] = report['calibration']['winner']
        report['total_cpu'] = (report['cpu'] + report['calibration']['cpu']
                               + report['stream_checks']['build'] + report['stream_checks']['replay'])
        return report


def verify_streams(work, width):
    start = sfx.cpu()
    sfx.tool(work, 'g++', '-std=c++17', '-O3', HERE/'replay.cpp', '-o', 'replay')
    built = sfx.cpu()
    text = sfx.tool(work, './replay', str(width)).decode()
    timings = {key: float(seconds) for key, seconds in (line.split() for line in text.splitlines())}
    if len(timings) != 34:
        raise ValueError('incomplete trace replay')
    return dict(build=built-start, replay=sfx.cpu()-built, streams=timings)
