"""Optional source-inclusive size audit, with unchanged MFD1 archive bytes."""
from io import BytesIO
from pathlib import Path
import subprocess
import zipfile

BASE = '5f39b9c29d63d724f5cabd1a0623e380a9fadf85'
ROOT = Path(__file__).resolve().parents[1]
SOURCE = ['LICENSE','minarc.py','bank_codec.py','template_codec.py',
          'calgary_outcomes.py','switch_audit.py']
MODULES = ['__init__','bitpack','frontier','graph_codec','reconstruction',
           'segments','splice','targets','transforms']


def package(data, old):
    def git(*args):
        return subprocess.check_output(['git',*args],cwd=ROOT)
    paths = SOURCE + ['optimization/'+m+'.py' for m in MODULES]
    paths += git('ls-tree','-r','--name-only',BASE if old else 'HEAD','core').decode().splitlines()
    if not old:
        paths.append('optimization/sets.py')
    f = BytesIO()
    with zipfile.ZipFile(f,'w') as z:
        for path in sorted(paths):
            content = git('show',BASE+':'+path) if old else (ROOT/path).read_bytes()
            z.writestr(zipfile.ZipInfo(path),content,zipfile.ZIP_DEFLATED,compresslevel=9)
        z.writestr(zipfile.ZipInfo('archive.mfd'),data,zipfile.ZIP_STORED)
        z.writestr(zipfile.ZipInfo('restore.py'),
                   b'from pathlib import Path\nfrom calgary_outcomes import unpack\n'
                   b'for name,data in unpack(Path("archive.mfd").read_bytes()):\n'
                   b'    with open(name,"xb") as f: f.write(data)\n',zipfile.ZIP_DEFLATED,compresslevel=9)
    return f.getvalue()
