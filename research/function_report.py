"""Collect checked measurements after the search, replay, controls and package runs."""
import json
from pathlib import Path
import platform
import sys
import zlib

from minarc import digest
from optimization.abstraction import require


def collect(work):
    import numpy
    result = json.loads((work/"replays.json").read_text())
    result["controls"] = json.loads((work/"controls.json").read_text())
    result["environment"] = dict(machine=platform.machine(), python=platform.python_version(),
                                 numpy=numpy.__version__, zlib=zlib.ZLIB_RUNTIME_VERSION)
    require(result["total"] == min(r["total"] for r in result["menu"]), "nonminimum")
    for name in ("functions", "general"):
        bundle = json.loads((work/(name+"-zip.json")).read_text())
        require(digest(work/(name+".zip")) == bundle["sha256"] and
                bundle["total"] == (work/name).stat().st_size+result["directory"]+bundle["overhead"]
                and bundle["verified_files"] == 14, "bad package")
        result[name+"_package"] = bundle
    for row in result["menu"]:
        key = row["route"]
        codec = row.get("codec")
        if key != "literal":
            schedule = result["schedules"][key]
            require(row["total"] == row["header"]+row["payload"]+
                    schedule["function_bytes"]+schedule["index_bytes"], "price mismatch")
        if codec == "OCM1":
            replay = result["replays"][key]
            require(replay["total"] == row["total"]+result["directory"] and
                    replay["files"] == 14, "missing OCM1 replay")
        else:
            require(any(r["route"] == key and r["codec"] == codec and r["total"] == row["total"]
                        and r["files"] == 14 for r in result["controls"]), "missing replay")
    f = (work/"functions").read_bytes()
    general = (work/"general").read_bytes()
    result["same_ocm1_packet"] = f[46:] == general[88:] and f[46:50] == b"OCM1"
    result["general_with_directory"] = len(general)+result["directory"]
    result["function_cpu_s"] = round(result["search"]["cpu_s"]+result["verify"]["cpu_s"]
                                     + result.get("fold", {}).get("cpu_s", 0), 4)
    result["audit_cpu_s"] = round(sum(r["decode"]["cpu_s"] for r in result["replays"].values())
                                  + sum(r["rebuild"]["cpu_s"]+r["decode"]["cpu_s"]
                                        for r in result["controls"]), 4)
    if "by_depth" in result:
        require(len(result["by_depth"]) == result["depth"] and
                sum(result["by_depth"]) == result["functions_searched"], "depth counts")
        depths, duplicates = {}, {}
        packets = {}
        for key, plan in result["schedules"].items():
            counts = {0: result["pages"]-plan["changed"]}
            size = 0
            for entry in plan["programs"]:
                op = bytes.fromhex(entry["code"])
                require(len(op)%5 == 0 and 1 <= len(op)//5 <= result["depth"], "layer count")
                size += 1+len(op)
                d = len(op)//5
                counts[d] = counts.get(d, 0)+entry["calls"]
            require(size == plan["function_bytes"] and sum(counts.values()) == result["pages"],
                    "inconsistent codebook")
            depths[key] = counts
            wire = (work/key).read_bytes()
            start = 10+size+plan["index_bytes"]
            payload = wire[start:]
            require(payload.startswith(b"OCM1"), "wrong payload")
            if payload in packets:
                duplicates[key] = packets[payload]
            else:
                packets[payload] = key
        result.update(page_depths=depths, identical_ocm1_payloads=duplicates)
    return result


if __name__ == "__main__":
    print(json.dumps(collect(Path(sys.argv[1])), indent=2))
