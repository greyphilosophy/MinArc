"""Independent full native replay with manifest checks."""
import json
from pathlib import Path
import resource
import subprocess
import sys
import time

from .search import check, sha256


def replay(image, corpus):
    started = time.process_time()
    manifest = Path(__file__).resolve().parents[2] / 'calgary.sha256'
    files = []
    for line in manifest.read_text().splitlines():
        digest, name = line.split()
        data = (corpus / name).read_bytes()
        check(sha256(data).hexdigest() == digest)
        files.append(data)
    target = b''.join(files)
    check(len(files) == 14 and len(target) == 3141622)
    digest = sha256(image.read_bytes()).hexdigest()
    check(digest == '6276048f2113d68554a544f7d98c96d5dbeac514644613365d21c3c12b74896f')
    start = time.monotonic()
    output = subprocess.check_output([image.resolve()], env={}, stdin=subprocess.DEVNULL)
    cpu = resource.getrusage(-1)
    check(target == output)
    return dict(image=digest, output=sha256(output).hexdigest(), size=len(output),
                files=len(files), exact=True, user=cpu.ru_utime, system=cpu.ru_stime,
                wall=time.monotonic()-start, peak_KiB=cpu.ru_maxrss,
                parent=time.process_time()-started)


if __name__ == '__main__':
    print(json.dumps(replay(*map(Path, sys.argv[1:])), indent=2))
