"""Reproduce the installed-reader Calgary audit with a fresh work directory."""
import json
import platform
from pathlib import Path
import resource
import subprocess
import sys
import time

from calgary_outcomes import table, CORPUS
from minarc import ROOT, digest
from optimization.insufficiency import files
from optimization.abstraction import encode, require


def usage():
    rows = [resource.getrusage(scope) for scope in (resource.RUSAGE_SELF, resource.RUSAGE_CHILDREN)]
    return sum(r.ru_utime+r.ru_stime for r in rows), max(r.ru_maxrss for r in rows)


def control(work, name):
    start = time.monotonic()
    cpu = usage()[0]
    data = (work/"input").read_bytes()
    if name == "typed":
        # Pass reverse and one literal to the same prefixThen template used
        # by the higher-order example. No out-of-band original bytes.
        decl = {"name": "backwards", "body": ["reverse"]}
        template = json.loads((ROOT/"examples/higher_order.json").read_text())["declare"][1]
        plan = dict(declare=[decl, template], seed=list(data[-2::-1]),
                    main=[["apply", "prefixThen", data[-1], "backwards"]])
    else:
        plan = dict(main=[], seed=list(data))
    tmp = work/(name+"-build")
    tmp.mkdir()
    blob, report = encode(plan, tmp, data)
    (work/name).write_bytes(blob)
    total, peak = usage()
    print(json.dumps(dict(cpu_s=round(total-cpu, 4), wall_s=round(time.monotonic()-start, 4),
                          peak_process_KiB=peak, abstraction=report, output_bytes=len(blob))))


def audit(folder, work):
    entries = files(folder)
    raw = b"".join(x for _, x in entries)
    header = table(entries)
    require(len(header) == 143 and digest(work/"input") == CORPUS, "manifest mismatch")
    report = dict(files=len(entries), raw=len(raw), sha256=CORPUS, directory=len(header),
                  cpu=platform.machine(), lean=subprocess.check_output(["lean", "--version"],
                                                                       text=True).strip())
    for name in ("literal", "typed", "optimized", "general"):
        enc = json.loads((work/(name+".json")).read_text())
        dec = json.loads((work/(name+"-dec.json")).read_text())
        restored = (work/(name+"-out")).read_bytes()
        archive = work/name
        require(restored == raw, "restore mismatch")
        require(len(restored) == dec["output_bytes"] and dec["output_sha256"] == CORPUS
                and enc["output_bytes"] == archive.stat().st_size == dec["input_bytes"],
                "size mismatch")
        offset = 0
        for filename, original in entries:
            end = offset+len(original)
            require(restored[offset:end] == original, filename)
            offset = end
        package = work/(name+".mfd")
        package.write_bytes(header+archive.read_bytes())
        report[name] = dict(total=package.stat().st_size, sha256=digest(package),
                            verified_files=len(entries), encode=enc, decode=dec)
    menu = report["optimized"]["encode"]["abstraction"]
    for row in menu["menu"]:
        cost = sum(row.get(k, 0) for k in ("header", "dictionary", "calls", "arguments",
                                          "extra_index", "literals", "escapes"))
        require(row["total"] == cost, "bad bill")
    require(min(r["total"] for r in menu["menu"]) == menu["total"] ==
            menu["menu"][menu["winner"]]["total"], "incorrect winner")
    for name in ("optimized", "general"):
        bundle = json.loads((work/(name+"-zip.json")).read_text())
        require(digest(work/(name+".zip")) == bundle["sha256"] and
                report[name]["total"]+bundle["overhead"] == bundle["total"] and
                bundle["verified_files"] == len(entries), "invalid package")
        report[name]["source_package"] = bundle
    combined = json.loads((work/"combined.json").read_text())
    choice = combined.pop("abstraction")
    require(choice["menu"] == menu["menu"] and
            choice["prior"] == report["general"]["encode"]["output_bytes"] and
            choice["selected"] == (menu["total"] < choice["prior"]), "selector mismatch")
    chosen = "optimized" if choice["selected"] else "general"
    require((work/"combined").read_bytes() == (work/chosen).read_bytes(), "wrong archive")
    report["combined"] = dict(encode=combined, same_archive_as=chosen)
    print(json.dumps(report, indent=2))


def run(folder, work):
    work.mkdir()
    (work/"input").write_bytes(b"".join(x for _, x in files(folder)))
    for name in ("literal", "typed", "optimized", "general"):
        target = work/name
        if name in ("literal", "typed"):
            cmd = ["-m", "research.benchmark_vocabulary", "control", str(work), name]
        elif name == "optimized":
            cmd = ["minarc.py", "abstract", work/"input", target, "--discover"]
        else:
            cmd = ["minarc.py", "compress", work/"input", target, "-j", "1"]
        with (work/(name+".json")).open("w") as out:
            subprocess.run([sys.executable, *cmd], stdout=out, check=True)
        with (work/(name+"-dec.json")).open("w") as out:
            subprocess.run([sys.executable, "minarc.py", "decompress", target,
                            work/(name+"-out"), "-j", "1"], stdout=out, check=True)
    with (work/"combined.json").open("w") as out:
        subprocess.run([sys.executable, "minarc.py", "compress", work/"input", work/"combined",
                        "--discover", "-j", "1"], stdout=out, check=True)
    for name in ("optimized", "general"):
        with (work/(name+"-zip.json")).open("w") as out:
            subprocess.run([sys.executable, "-m", "research.vocabulary_package", folder,
                            work, name], stdout=out, check=True)
    audit(folder, work)


if __name__ == "__main__":
    if sys.argv[1] == "control":
        control(Path(sys.argv[2]).resolve(), sys.argv[3])
    else:
        run(Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve())
