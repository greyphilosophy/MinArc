"""Generate matching patch predictors for the host and freestanding reader."""

from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parent.parent
SEED = ROOT / "curvature/seed"
SRC = ROOT / "rate_synthesis/src"
OPTIONS = [
    (3, 20, 1),
    (3, 19, 1),
    (3, 21, 1),
    (2, 20, 1),
    (4, 20, 1),
    (3, 20, 2),
    (3, 19, 2),
    (3, 21, 2),
]


def prepare(d, option):
    unit, shift, scale = option
    patch = (SRC / "patch.h").read_text().replace(">>20;", f">>{shift};")
    patch = patch.replace(
        "gap=(int)nearest[0]-(int)nearest[1];",
        (
            f"gap=((int)nearest[0]-(int)nearest[1])*{scale};"
            if scale != 1
            else "gap=(int)nearest[0]-(int)nearest[1];"
        ),
    )
    (d / "patch.h").write_text(patch)
    return (
        (SEED / "decoder.cpp").read_text().replace("PATCH_UNIT 3", f"PATCH_UNIT {unit}")
    )


def encode(d, pic, option):
    d.mkdir(exist_ok=True)
    header = prepare(d, option).split('#include "patch.h"')[0]
    (d / "pic.cpp").write_text(header + """
#include <cstdio>
#include <initializer_list>
#define PACK_FIELDS
#define MINARC_MULTISCALE
#include "patch.h"
#include "raster.h"
static unsigned char p[513216];
int main(){
 if(fread(p,1,sizeof p,stdin)!=sizeof p)return 1;
 raster::run(p,sizeof p,216,nullptr);
}
""")
    subprocess.run(
        ["g++", "-O3", "-fwrapv", "-I", SEED, "pic.cpp", "-o", "pic"], cwd=d, check=True
    )
    out = subprocess.check_output(["./pic"], cwd=d, input=pic)
    (d / "stream").write_bytes(out)
    return len(out)
