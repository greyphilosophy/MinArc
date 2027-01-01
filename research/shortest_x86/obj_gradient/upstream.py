"""Check Lean interfaces against pinned, unmerged MinArc source revisions."""
from pathlib import Path
import os
import subprocess
import tempfile

HERE = Path(__file__).resolve().parent
SOURCES = {
    'proofs/Primitives': None, 'proofs/Mixer': None,
    'proofs/Network': 'd79ae6771b3b49a63d9bf3555a0ad8d8a05ae2c8',
    'proofs/V3': '705102d859dedc5f666c3fea13c9e79f7e672d0c',
    'research/shortest_x86/head_search/Diagnostics': 'e34d637c59ea460e33b971c16185644daefb07bd',
    'Link': None
}


def run():
    repo=HERE.parents[2]
    with tempfile.TemporaryDirectory() as td:
        for module,rev in SOURCES.items():
            path=Path(td)/(module+'.lean')
            path.parent.mkdir(parents=True,exist_ok=True)
            if rev:
                path.write_bytes(subprocess.check_output(['git','show',rev+':'+module+'.lean'],cwd=repo))
            elif module=='Link':
                path.write_bytes((HERE/'Link.lean.in').read_bytes())
            else:
                path.write_bytes((repo/(module+'.lean')).read_bytes())
            subprocess.run(['lean','-DwarningAsError=true','-o',module+'.olean',module+'.lean'],
                           cwd=td,env=dict(os.environ,LEAN_PATH=td),check=True)


if __name__=='__main__':
    run()
