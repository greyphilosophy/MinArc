import time, subprocess, resource, sys, json


def cpu():
    return sum(resource.getrusage(k)[i] for k in (0, -1) for i in (0, 1))


def run(cmd, **kw):
    t = time.monotonic()
    c = cpu()
    p = subprocess.run(cmd, **kw)
    row = dict(
        command=cmd,
        cpu=cpu() - c,
        wall=time.monotonic() - t,
        peak=resource.getrusage(-1).ru_maxrss,
        status=p.returncode,
    )
    with open("cpu.jsonl", "a") as f:
        print(json.dumps(row), file=f)
    p.check_returncode()


if __name__ == "__main__":
    run(sys.argv[1:])
