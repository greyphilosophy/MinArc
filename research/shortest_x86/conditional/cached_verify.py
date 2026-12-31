from optimizer import *
import sys

image = Path(sys.argv[1]).resolve()
data = image.read_bytes()
require(
    digest(data) == "cd6e5571ed94b9395717674e2a4e2c84950e7f962b5ca5c86d1a4ad19dba8b7a"
)
require(Path("tape").read_bytes() in data and Path("main0").read_bytes() in data)
raw = Path(sys.argv[2]).read_bytes()
require(digest(raw) == RAW)
t = time.monotonic()
with open("cached.out", "wb") as f:
    subprocess.run([str(image)], env={}, stdin=subprocess.DEVNULL, stdout=f, check=True)
out = Path("cached.out").read_bytes()
require(out == raw)
start = 0
files = {}
for n, row in zip(
    [
        111261,
        768771,
        610856,
        102400,
        377109,
        21504,
        246814,
        53161,
        82199,
        513216,
        39611,
        71646,
        49379,
        93695,
    ],
    Path("calgary.sha256").read_text().splitlines(),
    strict=True,
):
    h, name = row.split()
    require(digest(out[start : start + n]) == h)
    files[name] = h
    start += n
require(start == len(raw))
z = resource.getrusage(-1)
Path("cached.json").write_text(
    json.dumps(
        dict(
            reader=digest(data),
            decoded=digest(out),
            length=start,
            files=files,
            wall=time.monotonic() - t,
            cpu=z.ru_utime + z.ru_stime,
            peak_kib=z.ru_maxrss,
        ),
        indent=2,
    )
)
