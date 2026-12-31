from measure import *


def project():
    run("skip.compile", ["g++", "-O3", SEED / "skip.cpp", "-o", "skip"])
    with open("corpus/obj2", "rb") as f, open("omit", "wb") as o:
        run("skip", ["./skip"], stdin=f, stdout=o)
    run(
        "project.compile",
        [
            "g++",
            "-O3",
            "-march=native",
            "-ffp-contract=off",
            ROOT / "project.cpp",
            "-o",
            "project",
        ],
    )
    with open("project.txt", "w") as f:
        run("project", ["./project", "cache/signals", "cache/levels"], stdout=f)


if __name__ == "__main__":
    project()
