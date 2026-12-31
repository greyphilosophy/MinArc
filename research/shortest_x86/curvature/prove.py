from measure import *


def prove(name):
    run(
        name,
        ["lean", "-j1", "-DwarningAsError=true", "-o", name + ".olean", name + ".lean"],
        ROOT,
    )


if __name__ == "__main__":
    os.environ["LEAN_PATH"] = str(ROOT)
    for n in sys.argv[1:]:
        prove(n)
