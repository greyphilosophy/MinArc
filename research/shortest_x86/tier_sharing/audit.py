"""Offline regression checks. Generate the numerical tail of SharedTiers.lean."""
import csv
from pathlib import Path
import subprocess
import tempfile

HERE = Path(__file__).resolve().parent


def certificate():
    with (HERE/'prices.csv').open() as f:
        rows = list(csv.DictReader(f))
    assert len(rows) == 25
    lines = []
    for i, row in enumerate(rows):
        assert int(row['id']) == i
        offsets = [int(row[k]) for k in ('hot', 'warm', 'cold')]
        assert 62865 + sum(offsets) == int(row['packet'])
        assert int(row['reader']) == 1803496
        assert int(row['packet']) + int(row['reader']) == int(row['total'])
        lines.append('  | ' + str(i) + ' => (' + ', '.join(map(str, offsets)) + ')')
    return '\n'.join(lines)


def regression():
    lean = (HERE/'SharedTiers.lean').read_text()
    assert certificate() in lean
    with tempfile.TemporaryDirectory() as temp:
        d = Path(temp)
        for ranks in ([], [0, 127, 128, 1151, 1152, 22263, 0, 1152]*16):
            raw = b''.join(x.to_bytes(2, 'little') for x in ranks)
            (d/'raw').write_bytes(raw)
            for i in range(25):
                subprocess.run([HERE/'enc','raw','stream',str(i)], cwd=d, check=True)
                subprocess.run([HERE/'dec','stream','out'], cwd=d, check=True)
                assert (d/'out').read_bytes() == raw
        packet = (d/'stream').read_bytes()
        for bad in (packet[:-1], packet+b'x', packet[:4]+b'X'+packet[5:]):
            (d/'stream').write_bytes(bad)
            r = subprocess.run([HERE/'dec','stream','out'], cwd=d, stderr=subprocess.PIPE)
            assert r.returncode == 1


if __name__ == '__main__':
    regression()
