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
    return result


if __name__ == "__main__":
    print(json.dumps(collect(Path(sys.argv[1])), indent=2))
