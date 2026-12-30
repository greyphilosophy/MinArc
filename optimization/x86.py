"""Public, opt-in x86 semantic search entry point, independent of archive formats."""
from pathlib import Path
import subprocess
import sys

if __name__=='__main__':
    driver=Path(__file__).resolve().parents[1]/'research'/'shortest_x86'/'unified.py'
    raise SystemExit(subprocess.call([sys.executable,driver,*sys.argv[1:]]))
