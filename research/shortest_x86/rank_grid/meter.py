import sys, resource, time, subprocess

t = time.monotonic()
subprocess.run(sys.argv[1:], check=True)
r = resource.getrusage(resource.RUSAGE_CHILDREN)
print(
    "cpu wall KiB",
    r.ru_utime + r.ru_stime,
    time.monotonic() - t,
    r.ru_maxrss,
    file=sys.stderr,
)
