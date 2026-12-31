#!/usr/bin/env bash
# Reproduce the paired wire measurements. The lab directory must be fresh.
set -euo pipefail
cd "$(dirname "$0")/.."
lab=${1:?Pass a new lab path beside the Calgary and Canterbury streams}
jobs=${2:-2}
revision=06c5a831d614c3829ef996c57f2a752e9b298e1f
mkdir "$lab"
lab=$(realpath "$lab")
mkdir "$lab"/{control,base,trial,gradient}
git archive "$revision" | tar -x -C "$lab/control"
bash research/image_fixtures.sh "$lab/sources"
bash "$lab/control/core/build.sh"
bash core/build.sh
python3 research/ordinary_images.py "$lab" "$jobs"
for src in "$lab/../Calgary" "$lab/../Canterbury" "$lab"/sources/*; do
    name=$(basename "$src")
    if [[ $name == Calgary || $name == Canterbury ]]; then
        python3 - "$lab" "$src" <<'PY'
from pathlib import Path
import hashlib,struct,sys
root,src=map(Path,sys.argv[1:])
raw=src.read_bytes()
packet=(root/'ordinary'/src.name/'joint').read_bytes()
wire=struct.pack('<4sQI32sII32s',b'MNA1',len(raw),8<<20,hashlib.sha256(raw).digest(),
                 len(raw),len(packet),hashlib.sha256(packet).digest())+packet
(root/'gradient'/src.name).write_bytes(wire)
PY
    fi
    for side in base trial; do
        python3 -m research.bench_refinement "$lab" "$src" "$side" 2>"$lab/$side-$name.log"
    done
done
python3 research/check_refinement.py --lab "$lab"
python3 research/check_image_routing.py --lab "$lab"
