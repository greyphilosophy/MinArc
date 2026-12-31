"""Exact per-byte future profile, minimal externally stopped generator and recursive predictor."""
import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import resource
import struct
import subprocess
import tempfile
import time

from ..recursive_contexts.futures import synthesize

HERE = Path(__file__).resolve().parent


def compile_tool(exe):
    subprocess.run(['g++','-O3','-std=c++17','-Wall','-Wextra','-Werror',
                    HERE/'profile.cpp','-o',exe],check=True)


def rows(buf):
    magic,n = struct.unpack_from('<4sI',buf)
    if magic!=b'FUT1' or not n or len(buf)!=8+6*n:
        raise ValueError('invalid profile')
    counts = [0]*256
    last = 0
    for k,(expired,end) in enumerate(struct.iter_unpack('<BI',memoryview(buf)[8:8+5*n])):
        if not last <= end <= n:
            raise ValueError('invalid class range')
        if k:
            counts[expired] -= 1
            if counts[expired] < 0:
                raise ValueError('invalid expiration')
        for a in buf[8+5*n+last:8+5*n+end]:
            counts[a] += 1
        last = end
        yield tuple(counts)
    if last != n:
        raise ValueError('incomplete profile')


def generator(data, m, back):
    """Check the longest repeated suffix using independent substring search."""
    n = len(data)
    if not 0 <= back < m <= n or data[back:back+n-m]!=data[m:]:
        raise ValueError('invalid back edge')
    # Every longer match implies a previous occurrence of this suffix.
    if data.find(data[m-1:]) != m-1:
        raise ValueError('nonminimal machine')
    states = data[:m]
    q = 0
    for value in data:
        if states[q]!=value:
            raise ValueError('generator mismatch')
        q = q+1 if q+1<m else back
    return struct.pack('<4sIII',b'GEN1',n,m,back)+states


def measure(data, out, exe):
    if not 0 < len(data) < 1<<24:
        raise ValueError('expected 1..16777215 bytes')
    path = out/'profile.bin'
    result = json.loads(subprocess.check_output([exe,path],input=data))
    m = result['states']
    machine = generator(data,m,result['back'])
    (out/'generator.bin').write_bytes(machine)
    symbol, multiplicity = Counter(data[:m]).most_common(1)[0]
    result.update(length=len(data),sha256=sha256(data).hexdigest(),
                  widths=len(data)-1,profile_sha256=sha256(path.read_bytes()).hexdigest(),
                  peak_hidden_bits=(result['peak']-1).bit_length(),
                  state_bits=(m-1).bit_length(),generator_bytes=len(machine),
                  hidden_states=multiplicity,hidden_byte=symbol,
                  hidden_bits=(multiplicity-1).bit_length())
    return result


def corpus(path):
    if path.is_file():
        return path.read_bytes()
    parts = []
    for line in (HERE.parents[1]/'calgary.sha256').read_text().splitlines():
        expected,name = line.split()
        data = (path/name).read_bytes()
        if sha256(data).hexdigest()!=expected:
            raise ValueError(name)
        parts.append(data)
    if len(parts)!=14 or sum(map(len,parts))!=3141622:
        raise ValueError('incomplete corpus')
    return b''.join(parts)


def clock():
    return time.monotonic(),time.process_time(),resource.getrusage(resource.RUSAGE_CHILDREN)


def run(target, out):
    wall,parent,children = clock()
    data = corpus(target)
    out.mkdir(mode=0o700)
    with tempfile.TemporaryDirectory() as tmp:
        exe = Path(tmp)/'profile'
        compile_tool(exe)
        result = measure(data,out,exe)
    summary, model = synthesize(data)
    (out/'predictor.json').write_text(json.dumps(model,separators=(',',':')))
    result['predictor'] = summary
    now,cpu,usage = clock()
    result['cost'] = dict(wall=now-wall,parent_cpu=cpu-parent,
        child_cpu=usage.ru_utime+usage.ru_stime-children.ru_utime-children.ru_stime,
        child_peak_KiB=usage.ru_maxrss,parent_peak_KiB=resource.getrusage(0).ru_maxrss)
    (out/'summary.json').write_text(json.dumps(result,indent=2)+'\n')
    return result


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('target',type=Path)
    parser.add_argument('out',type=Path)
    args = parser.parse_args(argv)
    print(json.dumps(run(args.target,args.out)))


if __name__=='__main__':
    main()
