"""Run a stage and record child CPU, elapsed time and resident high water."""
import json
import os
from pathlib import Path
import resource
import subprocess
import sys
import time


def measured(cmd, log, **kwargs):
    before = resource.getrusage(resource.RUSAGE_CHILDREN)
    t = time.monotonic()
    result = subprocess.run(cmd, check=True, **kwargs)
    elapsed = time.monotonic()-t
    after = resource.getrusage(resource.RUSAGE_CHILDREN)
    Path(log).write_text(json.dumps(dict(cpu=after.ru_utime-before.ru_utime+
                                        after.ru_stime-before.ru_stime,
                                        wall=elapsed, peak_kib=after.ru_maxrss)))
    return result


if __name__ == '__main__':
    measured(sys.argv[2:], sys.argv[1])
