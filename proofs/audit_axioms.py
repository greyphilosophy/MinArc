"""Elaborate tracked Lean sources in isolated module roots and audit kernel dependencies."""
from concurrent.futures import FIRST_COMPLETED, ThreadPoolExecutor, wait
from pathlib import Path
import hashlib
import os
import re
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]
X86 = Path("research/shortest_x86")
BRIDGE = X86 / "rattle/Bridge.lean"
GENERATED = Path("proofs/RegionData.lean")
# Bare imports in independent experiments can have identical names.
CROSS = {("six_windows","Joint"): "joint_windows", ("rowbank","Learning"): "derivative"}
GUARD = (ROOT / "proofs/axioms.inc").read_text()
PINNED = {Path(path): sha for sha,path in (line.split(maxsplit=1)
          for line in (ROOT / "proofs/native-evaluation.sha256").read_text().splitlines())}

def instrument(src, pinned=False):
    # Lean discards anonymous examples. Retain their bodies in the audit build.
    src = re.sub(r'(?m)^([ \t]*)example(?=\s)', lambda m:
        f'{m[1]}private def auditExample{m.start()}', src)
    return "import Lean.Elab.Command\nimport Lean.Util.CollectAxioms\n" + src + "\n" + GUARD.replace("PINNED_NATIVE", str(pinned).lower())

def audit(build, sources):
    # Keep #eval output isolated while retaining the project toolchain.
    (build / "lean-toolchain").write_bytes((ROOT / "lean-toolchain").read_bytes())
    # Same deterministic input as research/gln/check_mixer.py.
    fixture = (b"AbCd-abc 42!\n"*4 + bytes(range(256)) + bytes([255])*160 +
               b"test words and more words\n")*2
    (build / "fixture").write_bytes(fixture)

    fragment = X86 / "recursive_contexts/Recursive.lean"
    if fragment in sources:
        # The experiment embeds this fragment inside Joint's Stream namespace.
        if sources[fragment] not in sources[fragment.with_name("Joint.lean")]:
            raise ValueError("recursive context fragment differs from Joint")
        sources = dict(sources)
        sources[fragment] = "import Joint\n" + sources[fragment]

    def resolve(f, name):
        path = Path(name.replace(".", "/") + ".lean")
        if path in sources:
            return path
        if f.parent/path in sources:
            return f.parent/path
        if (f.parent.name,name) in CROSS:
            return X86/CROSS[f.parent.name,name]/path
        matches = [p for p in sources if p.name == path.name]
        if len(matches) != 1:
            raise ValueError(f"{f}: cannot resolve {name}: {matches}")
        return matches[0]

    deps = {f: {resolve(f,n) for n in re.findall(r"(?m)^import (\S+)", src)
                if n.split('.')[0] not in ('Init','Std','Lean')}
            for f,src in sources.items()}
    needed = set().union(*deps.values())
    def root(f):
        if f == Path("proofs/Shannon.lean"):
            return build / "proofs"  # imported as Shannon
        return build if f.parts[0] == "proofs" else build / f.parent
    def compile_one(f):
        path = build/f
        path.parent.mkdir(parents=True, exist_ok=True)
        pinned = f in PINNED
        if pinned and hashlib.sha256(sources[f].encode()).hexdigest() != PINNED[f]:
            raise ValueError(f"{f}: review changed native proof or remove exception")
        path.write_text(instrument(sources[f], pinned))
        paths = {root(f)}
        for dep in deps[f]:
            paths.update(search[dep])
        search[f] = paths
        args = ['lean','-j1','-DwarningAsError=true','--root='+str(root(f))]
        if f in needed:
            args += ['-o',str(path.with_suffix('.olean'))]
        result = subprocess.run(args+[str(path)], cwd=build, text=True,
            env=dict(os.environ, LEAN_PATH=os.pathsep.join(map(str,sorted(paths)))),
            stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        for line in result.stdout.splitlines():
            if line.startswith("compiler evaluation in "):
                print(f"{f}: {line}", flush=True)
        if result.returncode or 'MINARC_AUDITED' not in result.stdout.splitlines():
            print("FAIL",f,result.returncode,result.stdout[-4000:],flush=True)
            return False
        print("PASS",f,flush=True)
        return True

    search = {}
    schedule(deps, compile_one,
             lambda f: (f not in needed, 'decide +kernel' not in sources[f], f),
             int(os.getenv("AUDIT_JOBS", "3")))


def schedule(deps, compile_one, priority, workers):
    """Release imports only after success. Keep queued work reprioritizable."""
    pending = set(deps)
    running = {}
    done = set()
    with ThreadPoolExecutor(max_workers=workers) as executor:
        while pending or running:
            ready = sorted((f for f in pending if deps[f] <= done), key=priority)
            for f in ready[:workers - len(running)]:
                pending.remove(f)
                running[executor.submit(compile_one, f)] = f
            if not running:
                raise SystemExit(f"Blocked imports: {sorted(pending)}")
            finished, _ = wait(running, return_when=FIRST_COMPLETED)
            for future in finished:
                f = running.pop(future)
                if future.result():
                    done.add(f)
    if done != set(deps):
        raise SystemExit("audit failed")


if __name__ == '__main__':
    os.chdir(ROOT)
    files = subprocess.check_output(['git','ls-files','-z','*.lean']).decode().split('\0')[:-1]
    if BRIDGE not in map(Path, files) or GENERATED in map(Path, files):
        raise SystemExit("Review bridge or generated module inventory")
    sources = {Path(f):Path(f).read_text() for f in files if Path(f)!=BRIDGE}
    if not PINNED.keys() <= sources.keys():
        raise SystemExit("Stale native evaluation exception")
    print(f"Auditing {len(sources)} Git sources plus RegionData. Bridge runs separately.", flush=True)
    sources[GENERATED] = subprocess.check_output(['python3','-m','optimization.competition'],text=True)
    with tempfile.TemporaryDirectory() as d:
        audit(Path(d), sources)
