from build import *
from check import check
import concurrent.futures as futures


def plans():
    a = np.loadtxt("project.txt")
    g = a[:, 0]
    h = a[:, 1:]
    need(np.allclose(h, h.T) and min(np.linalg.eigvalsh(h)) > 0, "curvature")
    for name, basis in [
        ("diagonal", np.eye(4)[:, :2]),
        ("joint", np.eye(4)[:, :2]),
        ("causal", np.eye(4)),
        ("shared", np.eye(4)[:, :3]),
        ("high", np.array([[1, 0, 0], [0, 1, 0], [0, 0, 1], [0, 0, -1]])),
    ]:
        H = basis.T @ h @ basis
        if name == "diagonal":
            H = np.diag(np.diag(H))
        step = basis @ np.linalg.solve(H, -basis.T @ g)
        q = np.rint(step * 32).astype(int)
        z = q / 32
        rates = [24 + q[0], 64 + q[1], 24 + q[0] + q[2] + q[3], 64 + q[1] + q[2] - q[3]]
        yield dict(
            name=name,
            rates=list(map(int, rates)),
            step=step.tolist(),
            predicted_bytes=float(-(g @ z + 0.5 * z @ h @ z) / 8),
        )


def expert(rates):
    l, h, m, n = rates
    need(min(rates) > 0 and max(rates) <= 128, "rates")
    s = (RS / "out/tiematrix2/expert.h").read_text()

    def expr(a, b):
        return f"({a}+((groups[k]>>j)&1u)*{b-a})"

    term = expr(l, h)
    if (l, h) != (m, n):
        if m - l == n - h:
            term = f"({term}+(fails&1u)*{m-l})"
        else:
            term = f"((fails&1u)?{expr(m,n)}:{term})"
    return link.replace_one(s, "(6+((groups[k]>>j)&1u)*10)", term).replace(
        "128*(1<<RATE)", "512*(1<<RATE)"
    )


def trial(p):
    d = P(p["name"])
    d.mkdir()
    (d / "expert.h").write_text(expert(p["rates"]))
    forecast(d)
    build(d)
    check(d)
    (d / "raw15").unlink()
    (d / "trace").unlink()


if __name__ == "__main__":
    plans0 = list(plans())
    P("plans.json").write_text(json.dumps(plans0, indent=2))
    with futures.ProcessPoolExecutor(3) as pool:
        list(pool.map(trial, plans0))
