#!/usr/bin/env bash
# Use installed package samples. Fail on any missing or different image.
set -euo pipefail
root=$(cd "$(dirname "$0")/.." && pwd)
dest=${1:?pass a new destination directory}
mkdir "$dest"
examples=${EXAMPLES:-/usr/share}
sklearn=${SKLEARN_IMAGES:-$(python3 -c "import pathlib, importlib.util; print(pathlib.Path(importlib.util.find_spec('sklearn').origin).parent / 'datasets/images')")}
gimp=$examples/gimp/3.0/scripts/images
cad=$examples/opencascade/data/images
tex=$examples/texlive/texmf-dist/tex/latex
cp "$cad"/{impexp.bmp,nut.bmp,salome_interface04.jpg} "$dest/"
cp "$examples"/kicad/template/Hammond_1593K_Enclosure/meta/1593K3B.jpg "$dest/"
cp "$examples"/matplotlib/mpl-data/sample_data/grace_hopper.jpg "$dest/"
cp "$sklearn"/{china,flower}.jpg "$dest/"
cp "$tex"/{beamer2thesis/{beamer2thesis,logopolito},pdfslide/d12}.jpg "$dest/"
cp "$gimp"/{texture,texture1,texture2,texture3}.jpg "$dest/"
cp "$examples"/backgrounds/xfce/xfce-blue.jpg "$dest/"
for name in texture texture1 texture3; do
    convert "$gimp/$name.jpg" -type TrueColor "BMP3:$dest/$name.bmp"
done
convert "$tex/pdfslide/bg.jpg" -resize '151x123!' -type TrueColor "BMP3:$dest/padded.bmp"
convert "$cad/Graph.PNG" -resize '188x160!' -type TrueColor "BMP3:$dest/chart.bmp"
convert "$cad/Graph.PNG" -resize '701x501!' -monochrome -compress None "BMP3:$dest/chart1.bmp"
convert "$tex/beamer2thesis/logopolito.jpg" -resize '721x530!' -monochrome -compress None "BMP3:$dest/logo1.bmp"
convert "$gimp/texture2.jpg" -type TrueColor "BMP3:$dest/tiny.bmp"
convert "$tex/pdfslide/d12.jpg" -resize '171x98!' -type TrueColor "BMP3:$dest/slide.bmp"
convert "$cad/Graph.PNG" -resize '245x192!' -colors 128 -type Palette -compress None "BMP3:$dest/palette.bmp"
python3 - "$dest" "$root/evidence/image-models.json" <<'PY'
from pathlib import Path
import hashlib, json, sys
dest = Path(sys.argv[1])
expected = {r['source']: r['sha256'] for r in json.load(open(sys.argv[2]))['rows'][2:]}
actual = {f.name: hashlib.sha256(f.read_bytes()).hexdigest() for f in dest.iterdir()}
if expected != actual:
    raise SystemExit('Fixture mismatch: '+str(set(actual.items()) ^ set(expected.items())))
print('Matched all 25 source hashes.')
PY
