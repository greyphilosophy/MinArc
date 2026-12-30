"""Replay the six fixed sample comparisons on a local, unpacked enwik9."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile

import minarc
from template_codec import adaptive, encode


def run(*args):
    return json.loads(subprocess.check_output([sys.executable, minarc.__file__, *args]))


def sample(data, offset):
    with tempfile.TemporaryDirectory() as folder:
        src, prior, new, restored = (Path(folder)/name for name in ('in','old','new','out'))
        src.write_bytes(data)
        base = run('compress', src, prior)
        old_test = run('test', prior)
        result = run('compress', src, new, '--residual')
        dec = run('decompress', new, restored)
        if (restored.read_bytes() != data or new.stat().st_size > prior.stat().st_size
                or old_test['output_sha256'] != hashlib.sha256(data).hexdigest()):
            raise ValueError('round trip or size regression')
        overhead = minarc.HEADER.size + minarc.FRAME.size + 1
        return dict(offset=offset, sha256=dec['output_sha256'],
                    general=base['output_bytes'], residual=result['output_bytes'],
                    winner=new.read_bytes()[overhead-1:overhead].hex(),
                    tree=overhead+len(encode(data)),
                    uncalibrated_estimate=overhead+len(adaptive(data,len(data),'baseline')),
                    general_encode_cpu=base['cpu_s'], general_test_cpu=old_test['cpu_s'],
                    encode_cpu=result['cpu_s'], decode_cpu=dec['cpu_s'])


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source', type=Path)
    source = parser.parse_args().source
    if minarc.digest(source) != minarc.RAW:
        parser.error('expected the original enwik9')
    with source.open('rb') as f:
        for index in (0,500,999,100,350,750):
            offset = index*1_000_000
            f.seek(offset)
            print(json.dumps(sample(f.read(262144), offset)), flush=True)
