"""Optional codec interoperability tests. Only the synthetic fixture generator uses Pillow."""
from io import BytesIO
from pathlib import Path
import random
import subprocess
import tempfile
from PIL import Image


def matrix(progressive=True):
    root=Path(__file__).resolve().parents[1]/'core'
    count=0
    with tempfile.TemporaryDirectory() as td:
        src,pkt=Path(td)/'input',Path(td)/'packet'
        for sampling in [-1,0,1,2]:
            mode='L' if sampling==-1 else 'RGB'
            for w,h in [(47,31),(124,69),(169,144)]:
                rng=random.Random(42)
                buf=rng.randbytes(w*h*len(mode))
                for restarts in (0,7):
                    with BytesIO() as io:
                        Image.frombytes(mode,(w,h),buf).save(io,'JPEG',progressive=progressive,quality=83,
                            subsampling=sampling,restart_marker_blocks=restarts,comment=b'keep bytes')
                        raw=io.getvalue()
                    marker=b'\xff\xc2' if progressive else b'\xff\xc0'
                    assert marker in raw and (not restarts or b'\xff\xdd' in raw)
                    src.write_bytes(raw)
                    output=subprocess.run([root/'joint','i',src],input=b'',capture_output=True,check=True)
                    expected=[28] if progressive else [25,26,27]
                    if sampling==0 and progressive:
                        expected.extend([34,35])
                    if sampling>=0 and not progressive:
                        expected.extend([31,32,33])
                    prices=[int(line.split()[1]) for line in output.stderr.splitlines()
                            if line.startswith(b'image ')]
                    assert prices==expected, (mode,w,h,restarts,output.stderr)
                    # The encoder checks the inverse even when a short noisy
                    # input expands and only its ordinary packet is eligible.
                    if output.stdout:
                        pkt.write_bytes(output.stdout)
                        dec=subprocess.run([root/'joint_read','d',pkt],capture_output=True,check=True)
                        assert dec.stdout==raw
                        count+=1
                    print(mode,sampling,w,h,restarts,len(raw),len(output.stdout),flush=True)
    print('24 scan inverses,',count,'eligible native round trips')


if __name__=='__main__':
    matrix(False)
    matrix(True)
