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
    check(digest == '5a77454fbc09d429dddb41a12ae1cf2ba7ad481bcd09a9590675349dc1d5a689' or
          digest == '6276048f2113d68554a544f7d98c96d5dbeac514644613365d21c3c12b74896f')
    before = resource.getrusage(-1)
    start = time.monotonic()
    child = subprocess.run([image.resolve()], env={}, stdin=subprocess.DEVNULL,
                           stdout=subprocess.PIPE)
    output = child.stdout
    cpu = resource.getrusage(-1)
    exact = child.returncode == 0 and target == output
    return dict(image=digest, output=sha256(output).hexdigest(), size=len(output),
                files_expected=len(files), exact=exact, status=child.returncode,
                user=cpu.ru_utime-before.ru_utime, system=cpu.ru_stime-before.ru_stime,
                wall=time.monotonic()-start, peak_KiB=cpu.ru_maxrss,
                parent=time.process_time()-started)


if __name__ == '__main__':
    result = replay(*map(Path, sys.argv[1:]))
    print(json.dumps(result, indent=2), flush=True)
    sys.exit(0 if result["exact"] else 1)
