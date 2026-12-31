"""Independently reprice every normalized General Guild offer on one member."""
import json
import resource
import sys
import zlib
from pathlib import Path
from optimization import guild_codec as gc
from minarc import HEADER, FRAME
from .standalone import corpus, r


def measure(cal,folder):
    start=r.clock()
    data=corpus(cal)
    receipt=json.loads((folder/'encode.json').read_text())
    wire=(folder/'arc').read_bytes()
    r.check(receipt['guild_saved']==0 and len(wire)==receipt['output_bytes'])
    r.check(r.sha256(wire).hexdigest()==receipt['output_sha256'])
    frame=HEADER.size+FRAME.size
    r.check(len(wire)==frame+min(receipt['member_offers'][0].values()))
    prices={}
    for program in gc.menu():
        body=zlib.compress(gc.run(data,program))
        prices[program]=len(body)+len(program)+2+frame
    r.check(min(prices.values())>=len(wire))
    return dict(prices=prices,frame=frame,encode=receipt,zlib=zlib.ZLIB_RUNTIME_VERSION,
                extra_reprice=r.elapsed(start),peak_kib=resource.getrusage(0).ru_maxrss)


def certificate(d):
    rows=[d['encode']['output_bytes'], *d['prices'].values()]
    return f"""namespace GuildArchive

def prices : List Nat := {rows}

theorem minimum : prices.length = {len(rows)} ∧ {min(rows)} ∈ prices ∧
    prices.all (fun p => decide ({min(rows)} ≤ p)) = true := by decide

end GuildArchive
"""


if __name__=='__main__':
    cal,folder=map(Path,sys.argv[1:])
    report=measure(cal,folder)
    (folder/'archive.json').write_text(json.dumps(report,indent=2)+'\n')
    (folder/'Archive.lean').write_text(certificate(report))
