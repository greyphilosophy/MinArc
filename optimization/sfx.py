"""Standalone Linux x86-64 images. Never execute a supplied executable."""
import hashlib
import os
from pathlib import Path
import platform
import resource
import shutil
import struct
import subprocess
import time

ROOT = Path(__file__).resolve().parents[1]
CORE = ROOT/'core'
BASE = CORE/'sfx'
ORDERS = (0, 1, 2, 4)
NATIVE = ('OCM4', 'OC5A', 'OCSW')


def usage():
    return [resource.getrusage(w) for w in (resource.RUSAGE_SELF, resource.RUSAGE_CHILDREN)]


def cpu():
    return sum(u.ru_utime + u.ru_stime for u in usage())


def choose(prices):
    return min(range(len(prices)), key=prices.__getitem__)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def tool(work, *args, data=None):
    result = subprocess.run(args, cwd=work, input=data, stdout=subprocess.PIPE,
                            stderr=subprocess.PIPE)
    if result.returncode:
        raise RuntimeError(f'{args[0]} failed (return code {result.returncode}): ' +
                           (result.stdout+result.stderr)[-700:].decode(errors='replace'))
    return result.stdout


def strip_sections(image):
    # Our tiny ELF has no dynamic section. Only segments are read by Linux.
    buf = bytearray(image.read_bytes())
    ph = struct.unpack_from('<Q', buf, 32)[0]
    size, count = struct.unpack_from('<HH', buf, 54)
    end = ph + size*count
    for i in range(count):
        start = ph + i*size
        offset = struct.unpack_from('<Q', buf, start+8)[0]
        length = struct.unpack_from('<Q', buf, start+32)[0]
        if length:
            end = max(end, offset+length)
    buf[40:48] = bytes(8)
    buf[58:64] = bytes(6)
    image.write_bytes(buf[:end])


def image_compiler(driver):
    # Encoders run on the host. Only the final ELF targets x86-64.
    if platform.machine() == 'aarch64':
        driver = 'x86_64-linux-gnu-' + driver
        if not shutil.which(driver):
            raise ValueError(f'sfx cross-build requires {driver}')
    return driver


def tiny(work, n, flags):
    script = (BASE/'image.ld').read_text()
    if '-DLITERAL' in flags:
        script = script.replace('ram PT_LOAD FLAGS(6);', '').replace('.bss : { *(.bss*) } :ram','')
    (work/'image.ld').write_text(script)
    source = 'online.cpp' if '-DONLINE' in flags else 'reader.c'
    if '-DGENERAL_NEURAL' in flags:
        source = '../general_neural.cpp'
        flags = [*flags, '-ffp-contract=off', '-fno-exceptions', '-fno-rtti']
    libraries = []
    if '-DMINARC_SWITCH_ELF' in flags:
        source = 'switch.cpp'
        libraries = ['-lgcc']  # static popcount helper on baseline x86-64
        flags = [*flags, '-Oz', '-fno-inline-small-functions', '-fno-exceptions', '-fno-rtti']
    tool(work, image_compiler('gcc'), '-Os', '-nostdlib', '-static', '-no-pie', '-fno-pie',
         '-fno-stack-protector', '-ffreestanding', '-fno-asynchronous-unwind-tables',
         '-Wl,--build-id=none,-T,image.ld', f'-DLENGTH={n}', *flags,
         BASE/source, BASE/'packet.S', *libraries, '-o', 'image')
    strip_sections(work/'image')


def native(work, compiler='g++'):
    if not (work/'reader.o').exists():
        tool(work, compiler, '-std=c++17', '-Os', '-DMINARC_SFX', '-ffunction-sections',
             '-fdata-sections', '-c', CORE/'outcome/main.cpp', '-o', 'reader.o')
    tool(work, compiler, '-static', '-s', '-Wl,--gc-sections,--build-id=none',
         'reader.o', BASE/'packet.S', '-lz', '-o', 'image')
    strip_sections(work/'image')


def compact_switch(packet, n):
    # Retain the ten fitted bytes, guidance, width ID and terminated stream.
    end = 25 + (n+32767)//32768
    if (not 0 < n <= 1 << 26 or not end+7 <= len(packet) < 1 << 29 or
            packet[:4] != b'OCSW' or int.from_bytes(packet[4:8], 'little') != n or
            packet[12:14] != bytes([8,7]) or packet[24] != 4 or
            packet[end] != 31 or packet[end+1] >= 5):
        raise ValueError('unsupported switch packet')
    return packet[14:24]+packet[25:end]+packet[end+1:], ['-DMINARC_SWITCH_ELF']


def candidates(data, work, outcomes):
    n = len(data)
    yield 'literal', data, ['-DLITERAL']
    if not n:
        return
    tool(work, 'gcc', '-O3', BASE/'encode.c', '-o', 'encode')

    def encode(mode, delta=0):
        return tool(work, './encode', str(n), str(mode), str(delta), data=data)

    period = int(encode('period'))
    yield 'period', data[:period], [f'-DPERIOD={period}']
    yield 'lz', encode('lz'), ['-DLZ']
    for delta in (0, 1):
        for order in ORDERS:
            mask = (1 << (order*8))-1
            name = ('delta' if delta else 'order')+str(order)
            yield name, encode(mask, delta), [f'-DMASK={mask}u', f'-DDELTA={delta}']
    if 4096 <= n <= 1 << 26:
        (work/'raw').write_bytes(data)
        packet = tool(work, CORE/'online', 'c', 'raw')
        if packet[:4] != b'OCM1' or int.from_bytes(packet[4:8],'little') != n:
            raise ValueError('unexpected online packet')
        yield 'OCM1', packet[12:], ['-DONLINE']
    if 1 << 20 <= n <= 1 << 26:
        for name, packet in zip(NATIVE, outcomes(data, work, True), strict=True):
            if packet[:4] != name.encode():
                raise ValueError('unexpected outcome packet')
            yield name, packet, None
            if name == 'OCSW':
                yield 'compactSwitch', *compact_switch(packet, n)


def guild_flags(program):
    # Only internally selected, normalized programs reach the compiler.
    if not program or any(op not in '248sdxptqgGfF' for op in program):
        raise ValueError('invalid Guild inverse')
    from itertools import groupby
    code = []
    for planes, group in groupby(reversed(program), key=lambda op: op in '248'):
        if planes:
            # One gather with the summed rotation instead of multiple passes.
            bits = sum({'2': 1, '4': 2, '8': 3}[op] for op in group) % 13
            if bits:
                code.append(f'ungather(output+pos,{1 << bits});')
        else:
            code.extend(f'undo_guild(output+pos,{ord(op)});' for op in group)
    return ['-DGUILD=' + ''.join(code)]


def guild_candidates(data, work):
    """Retain the old nomination plus distributed and synthesized proposals."""
    from . import guild_codec as guild
    from .guild_search import windows, rank
    from .optimizer import simplify_guild

    terminals = [('guildLz', 'lz', '-DLZ'), ('guildOrder0', '0', '-DMASK=0u'),
                 ('guildOrder1', '255', '-DMASK=255u')]
    prior = list(dict.fromkeys(simplify_guild(p) for p in guild.PROGRAMS if p))
    offsets = windows(len(data), guild.WIDTH)
    samples = [data[i:i+guild.WIDTH] for i in offsets]
    transformed = {p: [guild.block(x,p) for x in samples] for p in guild.menu() if p}
    for name, mode, flag in terminals:
        def price(x):
            return len(tool(work, './encode', str(len(x)), mode, '0', data=x))
        losses = {p:[8*price(x) for x in blocks] for p,blocks in transformed.items()}
        scores = rank(losses, {p:len(p) for p in losses})
        original = min(prior, key=lambda p:(losses[p][0],len(p),p))
        for program in dict.fromkeys([original,*sorted(scores,key=scores.get)[:2]]):
            payload = tool(work, './encode', str(len(data)), mode, '0',
                           data=guild.run(data, program))
            flags = [flag, '-DDELTA=0', *guild_flags(program)]
            yield name, payload, flags, dict(program=program, sample_payload=losses[program][0]//8,
                offsets=offsets, sample_bits=losses[program], score=scores[program])


def numerical_candidates(data, work):
    from . import numerical as num
    from .guild_search import windows

    models = {}
    for i in windows(len(data), num.SAMPLE):
        # SAMPLE is divisible by all word sizes, preserving byte alignment.
        layout, weights, refined = num.nominate(data[i:i+num.SAMPLE])
        models.setdefault((layout,weights), (i,refined))
    for (layout,weights),(offset,refined) in models.items():
        side = b''.join(struct.pack('<ii', *pair) for pair in weights)
        for fold in (False, True):
            errors, compact = num.residual(data, layout, weights, check_compact=True, fold=fold)
            stream = side + errors
            prefix = 'numericalFold' if fold else 'numerical'
            for suffix, mode, flag in [('Lz', 'lz', '-DLZ'), ('Order0', '0', '-DMASK=0u'),
                                       ('Order1', '255', '-DMASK=255u')]:
                coded = tool(work, './encode', str(len(stream)), mode, '0', data=stream)
                flags = [flag, '-DDELTA=0', *num.flags(layout, compact, fold)]
                audit = dict(layout=vars(layout), refined=refined, coefficient_bytes_raw=len(side),
                             compact=compact, folded=fold, fit_offset=offset)
                yield prefix + suffix, coded, flags, audit


def finalists(data, work, search):
    """Stream provisional builds to disk. Keep the first smallest per route."""
    offers, winners = {}, {}
    for name, payload, flags, audit in search(data, work):
        (work/'payload').write_bytes(payload)
        tiny(work, len(data), flags)
        image = work/'image'
        size = image.stat().st_size
        row = dict(bytes=size, reader=size-len(payload), payload=len(payload), **audit)
        offers.setdefault(name, []).append(row)
        if name not in winners or size < winners[name]['bytes']:
            winners[name] = row
            image.replace(work/name)
    for name, winner in winners.items():
        (work/name).replace(work/'image')
        yield name, {k:v for k,v in winner.items() if k not in ('bytes','reader')}, offers[name]


def statement(n, rows, index, structured=False, causal=False, guild=False, *, guild_only=False):
    check = 'checkCausal' if causal else 'checkStructured' if structured else 'check'
    base = 'causalRoutes' if causal else 'structuredRoutes' if structured else 'routes'
    if guild:
        check = 'checkNumerical MinArc.SFX.' + base
    if not guild_only and any(r['name']=='neuralMatch' for r in rows):
        rank = rows[-1]['rank']
        check = f'checkGeneral MinArc.SFX.{base} {rank}'
    if guild_only:
        check = 'checkNumerical (fun _ => [])'
    entries = ', '.join(f'⟨.{r["name"]}, {r["reader"]}, {r["payload"]}⟩' for r in rows)
    claims = []
    for row in rows:
        if 'offers' in row:
            totals = ', '.join(f"{o['reader']} + {o['payload']}" for o in row['offers'])
            nbytes = row['bytes']
            claims.append(f'example : {nbytes} ∈ ([{totals}] : List Nat) ∧ '
                          f'([{totals}] : List Nat).all (fun x => decide ({nbytes} ≤ x)) = true := by decide')
    return '\n'.join([*claims, (f'example : MinArc.SFX.{check} {n} [{entries}] {index} '
            f'{rows[index]["bytes"]} = true := by decide')])


def build(src, target, work, outcomes, verify=False, lean=False, regions=None, causal=False, *, prune=False):
    if platform.system() != 'Linux' or platform.machine() not in ('x86_64', 'aarch64'):
        raise ValueError('sfx requires Linux x86-64 or an ARM64 Linux cross-build host')
    if not verify and os.path.lexists(target):
        raise ValueError('destination exists')
    if src.stat().st_size > 1 << 30:
        raise ValueError('sfx v2 accepts at most 1 GiB')
    start, initial = time.monotonic(), cpu()
    data = src.read_bytes()
    if verify and (not target.is_file() or not os.access(target, os.X_OK)):
        raise ValueError('expected a runnable regular file')
    image, best = work/'image', work/'best'
    rows = []
    profile = 'linux-x86_64-static-v2'
    if causal and regions is None:
        regions = [len(data)]
    if regions is not None:
        from . import structured
        structured.split(data, regions)
        profile = 'linux-x86_64-causal-v4' if causal else 'linux-x86_64-structured-v3'

    def trial(name, costs):
        image.chmod(0o700)
        # Optional for research callers. A measured image that cannot
        # improve a replayed incumbent needs no execution to rule it out.
        if prune and rows and image.stat().st_size >= best.stat().st_size:
            size = image.stat().st_size
            rows.append(dict(name=name, bytes=size, reader=size-costs["payload"], **costs,
                             sha256=sha(image.read_bytes()),
                             skipped_at_bytes=best.stat().st_size))
            return
        before, charged = time.monotonic(), cpu()
        try:
            restored = tool(work, './image', data=b'')
        except RuntimeError as exc:
            raise RuntimeError(f'{name} replay failed, {exc}') from exc
        if restored != data:
            raise ValueError(f'{name} failed exact recovery')
        elapsed, decode_cpu = time.monotonic()-before, cpu()-charged
        size = image.stat().st_size
        rows.append(dict(name=name, bytes=size, reader=size-costs["payload"], **costs,
                         sha256=sha(image.read_bytes()),
                         decode_wall_s=round(elapsed,6), decode_cpu_s=round(decode_cpu,6)))
        if choose([r['bytes'] for r in rows]) == len(rows)-1:
            image.replace(best)

    for name, payload, flags in candidates(data, work, outcomes):
        (work/'payload').write_bytes(payload)
        if flags is None:
            native(work, image_compiler('g++'))
        else:
            tiny(work, len(data), flags)
        trial(name, dict(payload=len(payload)))
    if regions is not None:
        for name, costs in structured.variants(data, regions, work, outcomes, causal):
            trial(name, costs)
    guild = 8192 <= len(data) <= 1 << 26
    if guild:
        profile += '-guild-numerical'
        for search in (guild_candidates, numerical_candidates):
            for name, costs, offers in finalists(data, work, search):
                trial(name, dict(offers=offers, **costs))
    from . import general_neural
    if general_neural.eligible(len(data)):
        profile += '-neural'
        for model, name, payload in general_neural.offers(data, regions):
            (work/'payload').write_bytes(payload)
            tiny(work, len(data), ['-DGENERAL_NEURAL', f'-DPROFILE={model}'])
            costs = dict(payload=len(payload))
            if model >= 2:
                # The routing IDs are contiguous starting at zero.
                costs.update(rank=max(payload[:256])+1, width=8 << (model-2),
                             plan_bytes=257+4*payload[256])
            trial(name, costs)
    i = choose([r['bytes'] for r in rows])
    winner = rows[i]
    claim = statement(len(data), rows, i, regions is not None, causal, guild)
    if lean:
        source = (ROOT/'proofs/SFX.lean').read_text()+'\n'+claim+'\n'
        tool(ROOT, 'lean', '-DwarningAsError=true', '--stdin', data=source.encode())
    if verify:
        if target.stat().st_size != winner["bytes"] or best.read_bytes() != target.read_bytes():
            raise ValueError('executable differs from rebuilt minimum')
    else:
        os.link(best, target)
    return dict(profile=profile, **({} if regions is None else dict(regions=regions)), input_bytes=len(data), input_sha256=sha(data),
                output_bytes=winner['bytes'], output_sha256=winner['sha256'], winner=winner['name'],
                candidates=rows, lean_checked=lean, claim=claim, verified_existing=verify,
                wall_s=round(time.monotonic()-start,6), cpu_s=round(cpu()-initial,6),
                peak_process_KiB=max(u.ru_maxrss for u in usage()))
