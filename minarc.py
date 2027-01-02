#!/usr/bin/env python3
"""MinArc release candidate 1. Single-file CLI for trusted local data."""
import argparse, hashlib, json, os, resource, struct, subprocess, sys, tempfile, time
from pathlib import Path
from contextlib import ExitStack
from bank_codec import Bank, TAGS

SLIM = False
EDITION = "Slim" if SLIM else "General"
ROOT = Path(__file__).resolve().parent
CORE = ROOT / "core"
RAW = "159b85351e5f76e60cbe32e04c677847a9ecba3adc79addab6f4c6c7aa3744bc"
REFERENCE = "09221ab351aa6ca914654563a9d575b9f24b41fec189e41151db75adbc2ed3ae"
TREE = "2b826bbeb40bdf0fa571d2f285ed287f4c6be441cbf54d8015614441f46f3ac8"
EXPANDED = "12421feeb8149ae768597a80c258c5fc75a9e8e0d96d1fe573163d210c9dff27"
HEADER = struct.Struct("<4sQI32s")
FRAME = struct.Struct("<II32s")
MAGIC = b"MNA1"
VARIABLE = b"MNP1"
MIB = 1<<20
BANK_FLAG = 1 << 31

# Each revision inherits the preceding member types. MNP1 and MNX1 are
# independent formats, so neither participates in this ordering.
REVISIONS = (
    MAGIC, b"MNA2", b"MNA3", b"MNA4", b"MNA5",
    b"MNA6", b"MNA7", b"MNA8", b"MNA9", b"MNS1", b"MNAA", b"MNAB", b"MNAC", b"MNAD",
)
FRAMED_FORMATS = {*REVISIONS, VARIABLE, b"MNX1"}
IMPLICIT_BANK = {b"MNA3", b"MNA4", b"MNA5"}
FLAGGED_BANK = {*REVISIONS[5:], b"MNX1"}

# The encoder selects the newest required revision. The reader uses the
# same introduction points to reject newer tags in older archives.
MEMBER_REVISION = {
    b"\x04": b"MNAD",
    b"\x03": b"MNAC",
    b"\x01": b"MNAB",
    b"T": b"MNA2", b"E": b"MNA2",
    b"OCM4": b"MNA4", b"OC5A": b"MNA4", b"OCSW": b"MNA5",
    b"G": b"MNA6", b"V": b"MNA7", b"A": b"MNA8",
    b"Y": b"MNA9", b"S": b"MNS1", b"OCRA": b"MNAA", b"OCPD": b"MNAA",
}
MEMBERS = {
    magic: frozenset(tag for tag, first in MEMBER_REVISION.items()
                     if first in REVISIONS[:i + 1])
    for i, magic in enumerate(REVISIONS)
}


def digest(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f,"sha256").hexdigest()

def check(value, msg):
    if not value:
        raise ValueError(msg)

def run(exe, args, cwd, dest=None, stdin=None):
    env = dict(os.environ)
    for name in ("CHECKPOINT", "SAVE_REGIONS", "MINARC_AUDIT", "OMP_THREAD_LIMIT"):
        env.pop(name,None)
    command = [CORE / exe, *args]
    if exe.endswith(".py"):
        command.insert(0,sys.executable)
    with open(stdin or os.devnull,"rb") as fin, open(dest or os.devnull,"wb") as fout:
        r = subprocess.run(command, cwd=cwd, env=env, stdin=fin, stdout=fout, stderr=subprocess.PIPE)
    if r.returncode and not (exe=="fit" and r.returncode==75):
        raise RuntimeError(f"{exe} exited {r.returncode}  "+r.stderr[-700:].decode(errors="replace"))
    if os.getenv("MINARC_VERBOSE"):
        sys.stderr.buffer.write(r.stderr)
    return r.returncode

def image_upgrade(data, src, prior, temp, sizes):
    """Only the winning prior packet can supply a patchable regional plan."""
    if len(data)>8*MIB:
        return prior
    regional=prior[:4]==b"JX01"
    if not data.startswith((b"BM", b"\xff\xd8")):
        if not regional or not any(int.from_bytes(prior[i:i+4],"little")>=8
                                   for i in range(17,17+8*prior[12],8)):
            return prior
    seed=None
    if regional:
        seed=temp/"prior"
        seed.write_bytes(prior)
    trial=temp/"images"
    try:
        run("joint",["i",src],temp,trial,stdin=seed)
        packet=trial.read_bytes()
        if not packet:
            return prior
        check(packet[:4]==b"JX01" and int.from_bytes(packet[4:8],"little")==len(data),
              "invalid image candidate")
    except (OSError, ValueError, RuntimeError) as error:
        print(f"Skipping image candidate: {error}",file=sys.stderr)
        return prior
    sizes["images"]=len(packet)
    return packet if len(packet)<len(prior) else prior

def paq_choice(old, new):
    return new if len(new) < len(old) else old


ONLINE_MIN_BYTES = 128


def member(data, temp, online=True, retain=None, experts=True, ledger=None, joint=True):
    if len(data) <= 80:
        return b'\0'+data
    if data.count(data[:1])==len(data):
        return b'R'+data[:1]
    sizes={}
    src, out = temp/"raw", temp/"packet"
    src.write_bytes(data)
    if SLIM:
        tree = temp/"tree"
        if run("fit",[src,"1","1",tree],temp,stdin=CORE/"costs")==75:
            return b'\0'+data
        run("slim",["fit",src,tree],temp,out)
    else:
        run("pack.py",[src,out],temp)
        if retain is not None:
            os.link(out, retain)
        if online and len(data)>=ONLINE_MIN_BYTES:
            challenger=temp/"online"
            trial=temp/"expert"
            offers=[out]
            if experts:
                try:
                    run("online",["pair",src,trial],temp,challenger)
                    if not trial.is_file() or not trial.stat().st_size:
                        raise RuntimeError("missing OCX1 packet")
                    offers.extend([challenger,trial])
                except (OSError, RuntimeError) as error:
                    print(f"Skipping OCX1 candidate: {error}",file=sys.stderr)
            if len(offers)==1:
                try:
                    run("online",["c",src],temp,challenger)
                    offers.append(challenger)
                except (OSError, RuntimeError) as error:
                    print(f"Skipping OCM1 candidate: {error}",file=sys.stderr)
            if joint and experts and len(data)>=32768:
                candidate=temp/"joint"
                try:
                    run("joint",["c",src],temp,candidate)
                    with candidate.open("rb") as f:
                        check(f.read(4)==b"JX01" and int.from_bytes(f.read(4),"little")==len(data),
                              "invalid joint candidate")
                    offers.append(candidate)
                except (OSError, ValueError, RuntimeError) as error:
                    print(f"Skipping joint candidate: {error}",file=sys.stderr)
            out=min(offers,key=lambda f:f.stat().st_size)
            sizes={f.name:f.stat().st_size for f in offers}
    winner=b'\0'+data if out.stat().st_size>=len(data)+1 else out.read_bytes()
    if not SLIM and online and experts and joint:
        winner=image_upgrade(data,src,winner,temp,sizes)
    if ledger is not None and sizes:
        sizes.setdefault("packet",out.stat().st_size)
        sizes["literal"]=len(data)+1
        ledger.append(sizes)
    return winner

def outcomes(data, temp, switching=False, alphabets=False, derived=False):
    """Complete packets from one causal OCM4 fit."""
    with tempfile.TemporaryDirectory(dir=temp) as td:
        root=Path(td)
        src,ocm,adaptive=(root/file for file in ("input","ocm4","adaptive5"))
        src.write_bytes(data)
        paths = [ocm,adaptive]
        if switching:
            paths.append(root/"local")
        if alphabets:
            check(switching,"alphabet coding requires switching")
            paths.append(root/"alphabet")
        if derived:
            check(alphabets,"derived coding requires recursive alphabets")
            paths.append(root/"derived")
        run("outcomes",["encode",src,*paths],root)
        return tuple(path.read_bytes() for path in paths)

def read_outcome(data,temp):
    with tempfile.TemporaryDirectory(dir=temp) as td:
        root=Path(td)
        packet,raw=root/"packet",root/"raw"
        packet.write_bytes(data)
        run("outcomes",["decode",packet],root,raw)
        return raw.read_bytes()

SPATIAL_MODES = (4, 5, 6, 7, 9, 21, 33, 37, 45, 41, 53, 49, 65, 66, 68, 72, 80, 95, 97, 98, 99, 101, 110, 111, 112, 113, 114, 115, 120, 121, 122, 123, 124)


def spatial_improves(candidate, incumbent):
    # Both packets occupy the same fixed-size member framing.
    return len(candidate) < len(incumbent)


def pack(src,out,temp,chunk,cache,residual=False,use_bank=False,stats=None,reconstruct=False,
         frontier_depth=None,frontier_limit=None,splice=False,targets=False,sets=False,online=True,retain=None,experts=True,ledger=None,joint=True,x86_search=False,automatic=False,steiner=False,paq=False,causal=False,alphabets=False,derived=False,forest=False,spatial=False,guild=False,hurwitz=False,auto_hurwitz=True,apm=False):
    if causal:
        from collections import Counter
        from optimization import generators, graph_codec
        gen=dict(prior_bytes=HEADER.size,selected_bytes=HEADER.size,candidate_bytes=HEADER.size,
                 uses=Counter(),pages=0,edges=0,wins=0,cpu_ns=0,promoted=0,legacy_bytes=HEADER.size)
        if stats is not None:
            stats['generators']=gen
    if automatic:
        from optimization import automatic as router
        audit=router.ledger(HEADER.size)
        if stats is not None:
            stats['auto']=audit
    if x86_search:
        from optimization import x86_general
        x86_general.kernels()
        search_stats=x86_general.ledger(HEADER.size)
        if stats is not None:
            stats['x86_search']=search_stats
    alphabets = alphabets or derived
    use_bank = use_bank or alphabets
    if sets:
        from collections import Counter
        set_stats=Counter(prior_bytes=HEADER.size,selected_bytes=HEADER.size)
        if stats is not None:
            stats['sets']=set_stats
    if targets:
        from optimization import targets as families
        target_stats=families.ledger(HEADER.size)
        if stats is not None:
            stats['targets']=target_stats
    required = {MAGIC}
    if frontier_depth is not None:
        from optimization import frontier
        bounds=frontier.ledger(frontier_depth,frontier_limit,HEADER.size)
        if stats is not None:
            stats['frontier']=bounds
    bank_used=False
    metrics=None
    if reconstruct or steiner:
        from optimization import graph_codec
        metrics=dict(prior_bytes=HEADER.size, candidate_bytes=HEADER.size,
                     wins=0, pages=[0,0,0], trees=0, subset_dp=0,
                     graph_seeds=0, pair_savings_in_graph=0)
        if steiner:
            metrics.update(pages=[0]*4,plans=[],cpu_ns=0)
        if stats is not None:
            stats['reconstruction']=metrics
    size=src.stat().st_size
    if SLIM and size==10**9 and digest(src)==RAW:
        tree=CORE/"enwik9.asp"
        check(digest(tree)==TREE,"incorrect enwik9 model")
        run("slim",["fixed",src,tree,*cache],temp,out)
        check(digest(out)==REFERENCE,"fixed encoder does not match reference")
        return "enwik9 FJX2"
    check(not cache,"--cache requires unmodified enwik9")
    sha=hashlib.sha256()
    total=0
    with src.open("rb") as f, out.open("wb") as dst, ExitStack() as stack:
        bank=stack.enter_context(Bank()) if use_bank else None
        if bank and stats is not None:
            stats.update(prior_bytes=HEADER.size, previous_bank_bytes=HEADER.size, unswitched_bytes=HEADER.size,
                         paths=["carry","depth1","depth2","tally","recent","lifetime",
                                "ocm4","adaptive5","switch"],
                         path_bytes=[HEADER.size]*(len(TAGS)+3), wins=[0]*(len(TAGS)+4))
            if alphabets:
                for path in (["recursive","derived"] if derived else ["recursive"]):
                    stats["paths"].append(path)
                    stats["path_bytes"].append(HEADER.size)
                    stats["wins"].append(0)
        dst.write(bytes(HEADER.size))
        while data:=f.read(chunk):
            sha.update(data)
            total+=len(data)
            rows=len(ledger) if ledger is not None else 0
            with tempfile.TemporaryDirectory(dir=temp) as td:
                if retain is not None or not experts or ledger is not None or not joint:
                    buf=member(data,Path(td),online,retain if size<=chunk else None,experts,ledger,joint)
                else:
                    buf=member(data,Path(td)) if online else member(data,Path(td),online=False)
            if residual or bank:
                from template_codec import choose
                selected=choose(data,buf)
                if len(selected)<len(buf):
                    required.add(MEMBER_REVISION[b"T"])
                    buf=selected
            if bank:
                candidate,sizes=bank.encode(data)
                ocm,adaptive,local,*extra=outcomes(data,temp,True,alphabets,derived)
                # Old packets win ties. The native magic already identifies
                # each new path. No separate selector or history is sent.
                choices=(buf,candidate,ocm,adaptive,local,*extra)
                choice=min(range(len(choices)), key=lambda j:len(choices[j]))
                if stats is not None:
                    stats['prior_bytes']+=FRAME.size+len(buf)
                    stats['previous_bank_bytes']+=FRAME.size+min(len(buf),len(candidate))
                    stats['unswitched_bytes']+=FRAME.size+min(map(len,choices[:4]))
                    costs=(*sizes,len(ocm),len(adaptive),len(local),*map(len,extra))
                    for j,cost in enumerate(costs):
                        stats['path_bytes'][j]+=FRAME.size+cost
                    winner=(-1,candidate[0]-128,len(TAGS),len(TAGS)+1,len(TAGS)+2,len(TAGS)+3,len(TAGS)+4)[choice]
                    stats['wins'][winner]+=1
                if choice == 1:
                    required.add(b"MNA3")
                elif choice >= 2:
                    signature = (b"OCM4", b"OC5A", b"OCSW", b"OCRA", b"OCPD")[choice - 2]
                    required.add(MEMBER_REVISION[signature])
                buf=choices[choice]
            if reconstruct and not steiner:
                graph=graph_codec.encode(data,metrics)
                metrics['prior_bytes']+=FRAME.size+len(buf)
                metrics['candidate_bytes']+=FRAME.size+len(graph)
                if len(graph)<len(buf):
                    check(graph_codec.decode(graph,len(data))==data,"reconstruction replay failed")
                    required.add(MEMBER_REVISION[b"G"])
                    metrics['wins']+=1
                    buf=graph
            if splice:
                from optimization.splice import choose as splice_choose
                buf=splice_choose(data,buf)
            if targets:
                buf=families.choose(data,buf,target_stats,FRAME.size)
            if sets:
                from optimization.sets import choose as choose_sets
                buf=choose_sets(data,buf,set_stats,FRAME.size)
            if frontier_depth is not None:
                selected=frontier.choose(data,buf,bounds,FRAME.size)
                if len(selected)<len(buf):
                    required.add(MEMBER_REVISION[b"V"])
                    buf=selected
            if x86_search:
                selected=x86_general.choose(data,buf,search_stats,FRAME.size)
                if len(selected)<len(buf):
                    required.add(MEMBER_REVISION[b"V"])
                    buf=selected
            if automatic:
                selected=router.choose(data,buf,audit,FRAME.size)
                if len(selected)<len(buf):
                    buf=selected
                    if ledger is not None and len(ledger)>rows:
                        ledger[-1]['auto_'+chr(buf[0])]=len(buf)
                    if buf[:1] in (b"V", b"Y", b"A"):
                        required.add(MEMBER_REVISION[buf[:1]])
            if steiner:
                started=time.process_time_ns()
                graph=graph_codec.encode(data,metrics,shared=True)
                metrics['prior_bytes']+=FRAME.size+len(buf)
                metrics['candidate_bytes']+=FRAME.size+len(graph)
                check(graph_codec.decode(graph,len(data))==data,"Steiner member replay failed")
                if len(graph)<len(buf):
                    required.add(MEMBER_REVISION[b"G"])
                    metrics['wins']+=1
                    buf=graph
                metrics['cpu_ns']+=time.process_time_ns()-started
            if causal:
                started=time.process_time_ns()
                candidate=generators.encode(data,gen)
                gen['legacy_bytes']+=FRAME.size+1
                gen['prior_bytes']+=FRAME.size+len(buf)
                gen['candidate_bytes']+=FRAME.size+len(candidate)
                check(graph_codec.decode(candidate,len(data))==data,"generator replay failed")
                if len(candidate)<len(buf):
                    required.add(MEMBER_REVISION[b"G"])
                    gen['wins']+=1
                    buf=candidate
                    if ledger is not None and len(ledger)>rows:
                        ledger[-1]['generators']=len(buf)
                gen['selected_bytes']+=FRAME.size+len(buf)
                gen['cpu_ns']+=time.process_time_ns()-started
            if sets and buf[:1]==b'S':
                required.add(MEMBER_REVISION[b"S"])
            if targets and buf[:1]==b'Y':
                required.add(MEMBER_REVISION[b"Y"])
            if splice and buf[:1]==b'A':
                required.add(MEMBER_REVISION[b"A"])
            if bank and buf[0] in TAGS:
                bank_used=True
            if paq and 4096 <= len(data) <= 64*MIB:
                old_size = len(buf)
                with tempfile.TemporaryDirectory(dir=temp) as td:
                    source, trial = Path(td)/"source", Path(td)/"trial"
                    source.write_bytes(data)
                    run("online", ["paq", source], td, trial)
                    packet = trial.read_bytes()
                    check(len(packet)>=17 and packet[:4]==b"OCP1" and
                          int.from_bytes(packet[4:8],"little")==len(data), "invalid OCP1")
                    buf = paq_choice(buf, packet)
                    if ledger is not None and len(ledger)>rows:
                        ledger[-1]["paq"]=len(packet)
                from optimization import paq_filters
                for packet in paq_filters.offers(data):
                    buf = paq_choice(buf, packet)
                    if ledger is not None and len(ledger)>rows:
                        ledger[-1]["filter_"+str(packet[4])]=len(packet)
                if stats is not None:
                    stats["paq_saved"] = stats.get("paq_saved", 0) + old_size - len(buf)
            if apm and ONLINE_MIN_BYTES <= len(data) <= 64*MIB:
                old_size = len(buf)
                with tempfile.TemporaryDirectory(dir=temp) as td:
                    source, trial = Path(td)/"source", Path(td)/"trial"
                    source.write_bytes(data)
                    run("online", ["apm", source], td, trial)
                    packet = trial.read_bytes()
                    check(len(packet)>=17 and packet[:4]==b"OCA1" and
                          int.from_bytes(packet[4:8],"little")==len(data), "invalid OCA1")
                    if len(packet) < len(buf):
                        with tempfile.TemporaryDirectory(dir=temp) as rt:
                            replay = decode_member(packet, len(data), size, b"MNA1", (), Path(rt))
                        check(replay == data, "OCA1 replay mismatch")
                        buf = packet
                    if ledger is not None and len(ledger)>rows:
                        ledger[-1]["apm"]=len(packet)
                if stats is not None:
                    stats["apm_saved"] = stats.get("apm_saved", 0) + old_size - len(buf)
            if forest and 4096 <= len(data) <= 64*MIB:
                from optimization import format_tree
                old_size = len(buf)
                with tempfile.TemporaryDirectory(dir=temp) as td:
                    source, trial = Path(td)/"source", Path(td)/"trial"
                    source.write_bytes(data)
                    run("online", ["forest", source], td, trial)
                    native = trial.read_bytes()
                check(len(native)>=17 and native[:4]==b"OCF2" and
                      int.from_bytes(native[4:8],"little")==len(data), "invalid OCF2")
                tree = format_tree.encode(data)
                winner = min(buf, native, tree, key=len)
                if winner is not buf:
                    with tempfile.TemporaryDirectory(dir=temp) as td:
                        replay = decode_member(winner, len(data), size, b"MNA1", (), Path(td))
                    check(replay == data, "forest replay mismatch")
                    buf = winner
                if ledger is not None and len(ledger)>rows:
                    ledger[-1].update(forest=len(native),format_tree=len(tree))
                if stats is not None:
                    stats["forest_saved"] = stats.get("forest_saved", 0) + old_size - len(buf)
            if spatial and 4096 <= len(data) <= 8*MIB:
                old_size = len(buf)
                with tempfile.TemporaryDirectory(dir=temp) as td:
                    root = Path(td)
                    source, trial = root/"source", root/"trial"
                    source.write_bytes(data)
                    run("spatial", ["detect", source], root, trial)
                    if int(trial.read_text()):
                        from optimization.spatial_routes import candidates
                        for candidate in candidates(data):
                            if spatial_improves(candidate, buf):
                                check(decode_member(candidate,len(data),size,MAGIC,(),root)==data,
                                      "spatial route replay mismatch")
                                buf = candidate
                        for mode in SPATIAL_MODES:
                            run("spatial", ["c", source, str(mode)], root, trial)
                            candidate = trial.read_bytes()
                            if spatial_improves(candidate, buf):
                                check(decode_member(candidate,len(data),size,MAGIC,(),root)==data,
                                      "spatial replay mismatch")
                                buf = candidate
                if stats is not None:
                    stats["spatial_saved"] = stats.get("spatial_saved",0)+old_size-len(buf)
            if guild:
                from optimization import guild_codec
                selected = guild_codec.choose(data, buf)
                if stats is not None:
                    stats["guild_saved"] = stats.get("guild_saved", 0) + len(buf) - len(selected)
                if selected is not buf:
                    required.add(MEMBER_REVISION[b"\x01"])
                    buf = selected
            if hurwitz or (automatic and auto_hurwitz):
                from optimization import hurwitz as hz
                if hurwitz:
                    selected=hz.choose(data,buf)
                else:
                    selected,detail=hz.screen(data,buf)
                    if stats is not None:
                        stats.setdefault("hurwitz_screen",[]).append(detail)
                if stats is not None:
                    stats["hurwitz_saved"]=stats.get("hurwitz_saved",0)+len(buf)-len(selected)
                if selected is not buf:
                    required.add(MEMBER_REVISION[hz.TAG])
                    if ledger is not None and len(ledger)>rows:
                        ledger[-1]['hurwitz_'+str(selected[1])]=len(selected)
                    buf=selected
            if automatic and not SLIM:
                from optimization import general_neural as neural
                if neural.eligible(len(data)) and len(buf)>6:
                    selected,prices=neural.choose(data,buf)
                    if stats is not None:
                        stats.setdefault("neural_prices",[]).append(prices)
                        stats["neural_saved"]=stats.get("neural_saved",0)+len(buf)-len(selected)
                    if ledger is not None and len(ledger)>rows:
                        ledger[-1].update(prices)
                    if selected is not buf:
                        required.add(MEMBER_REVISION[neural.TAG])
                        buf=selected
            dst.write(FRAME.pack(len(data),len(buf),hashlib.sha256(buf).digest()))
            dst.write(buf)
        check(total==size,"input size changed")
        dst.seek(0)
        magic = max(required, key=REVISIONS.index)
        if magic in FLAGGED_BANK and bank_used:
            chunk |= BANK_FLAG
        dst.write(HEADER.pack(magic,total,chunk,sha.digest()))
    return magic.decode("ascii")

def uncode(src,temp,out,cache=()):
    if SLIM:
        with src.open("rb") as f:
            check(f.read(4) in (b"FJX0",b"FJX2"),"this member requires MinArc General")
        run("slim",["decode",src,*cache],temp,out)
    else:
        with src.open("rb") as f:
            signature=f.read(4)
        if signature==b"JX01":
            run("joint_read",["d",src],temp,out)
        elif signature in (b"OCM1",b"OCX1",b"OCP1",b"OCF2",b"OCA1"):
            run("online" if (CORE/"online").is_file() else "joint_read",["d",src],temp,out)
        else:
            run("restore",[src],temp,out)

def decode_member(data, n, size, magic, members, temp):
    """Decode a checksummed frame that does not consume bank history."""
    tag = data[:1]
    if tag == b"\0":
        return data[1:]
    if tag == b"\x02" and not SLIM and magic in REVISIONS:
        from optimization.spatial_routes import decode
        return decode(data, n)
    if data[:4] == b"SPB1" and not SLIM:
        check(len(data)>=22 and int.from_bytes(data[4:8],"little")==n, "invalid SPB1")
        packet, restored = temp/"spatial.packet", temp/"spatial.raw"
        packet.write_bytes(data)
        run("spatial", ["d",packet],temp,restored)
        return restored.read_bytes()
    if magic == b"MNX1":
        from optimization.layout import recover as restore_layout
        check(n == size, "expected one layout member")
        return restore_layout(data, n, lambda pkt: read_outcome(pkt, temp))
    if magic in FLAGGED_BANK and data[0] in TAGS:
        raise ValueError("missing bank flag")
    if data[:4] == b"OFT1" and not SLIM:
        from optimization import format_tree
        return format_tree.restore(data, n)
    if data[:4] == b"OCF1" and not SLIM:
        from optimization import paq_filters
        return paq_filters.restore(data, n)
    if tag == b"\x04":
        check(not SLIM and tag in members, "invalid neural revision")
        from optimization.general_neural import decode
        return decode(data,n)
    if tag == b"\x03":
        check(not SLIM and tag in members, "invalid Hurwitz revision")
        from optimization.hurwitz import decode
        return decode(data,n)
    if tag == b"R":
        check(len(data) == 2, "invalid repeat")
        return data[1:] * n
    if tag in members:
        if tag == b"\x01":
            from optimization.guild_codec import decode
            return decode(data, n)
        if tag == b"S":
            from optimization.sets import decode
            result = decode(data, n)
            return read_outcome(result, temp) if data[1] else result
        if tag == b"Y":
            from optimization.targets import decode
            result = decode(data, n)
            return read_outcome(result, temp) if data[1] & 2 else result
        if tag == b"A":
            from optimization.splice import decode
            return decode(data, n)
        if tag == b"V":
            from optimization.transforms import decode
            return decode(data, n)
        if tag == b"G":
            from optimization.graph_codec import decode
            return decode(data, n)
        if tag in (b"T", b"E"):
            from template_codec import decode, adaptive
            if tag == b"T":
                return decode(data[1:], n)
            return adaptive(data[1:], n, "decode")

    declared = int.from_bytes(data[4:8], "little")
    if len(data) >= 4 and data[:4] in members:
        check(len(data) >= 31 and declared == n, "invalid outcome header")
        return read_outcome(data, temp)

    check(len(data) >= 12 and declared == n, "invalid model header")
    packet, raw = temp / "packet", temp / "raw"
    packet.write_bytes(data)
    uncode(packet, temp, raw)
    return raw.read_bytes()


def recover(src,out,temp,cache):
    with src.open("rb") as f:
        head=f.read(HEADER.size)
        magic=head[:4]
        if magic == b"MNW1" and not SLIM:
            from optimization import walsh
            check(len(head)==HEADER.size,"short Walsh header")
            out.write_bytes(walsh.restore(head,f))
            return "MNW1"
        if magic == b"MAB1" and not SLIM:
            from optimization import abstraction
            return abstraction.recover(src,out,temp)
        if magic not in FRAMED_FORMATS:
            check(head[:4]==b"FJX2" and src.stat().st_size==167465290 and digest(src)==REFERENCE,
                  "expected MNA1 or the exact enwik9 reference archive")
            uncode(src,temp,out,cache)
            check(out.stat().st_size==10**9 and digest(out)==RAW,"enwik9 verification failed")
            return "enwik9 FJX2"
        check(not cache,"--cache requires the enwik9 reference archive")
        check(len(head)==HEADER.size,"short header")
        _,size,chunk,expected=HEADER.unpack(head)
        members = MEMBERS.get(magic, ())
        needs_bank = magic in IMPLICIT_BANK
        if magic in FLAGGED_BANK:
            needs_bank=bool(chunk & BANK_FLAG)
            chunk &= ~BANK_FLAG
        # Only prototype MNA2 partitions used the 1 GiB span.
        variable = magic == VARIABLE or (magic == b"MNA2" and chunk == 1024*MIB)
        if variable:
            check(1<=chunk<=1024*MIB,"invalid span limit")
        else:
            check(MIB<=chunk<=64*MIB and chunk%MIB==0,"invalid chunk size")
        sha=hashlib.sha256()
        with out.open("wb") as dst, ExitStack() as stack:
            bank=stack.enter_context(Bank()) if needs_bank else None
            remaining=size
            while remaining:
                raw=f.read(FRAME.size)
                check(len(raw)==FRAME.size,"truncated frame")
                n,m,key=FRAME.unpack(raw)
                valid=0<n<=min(chunk,remaining) if variable else n==min(chunk,remaining)
                check(valid and 1<=m<=n+1,"bad frame dimensions")
                data=f.read(m)
                check(len(data)==m and hashlib.sha256(data).digest()==key,"member checksum failed")
                carried = data[0] in TAGS and bank is not None
                if carried:
                    restored = bank.decode(data, n)
                else:
                    restored = decode_member(data, n, size, magic, members, temp)
                check(len(restored)==n,"wrong member length")
                if bank and not carried and remaining>n:
                    bank.observe(restored)
                sha.update(restored)
                dst.write(restored)
                remaining-=n
            check(not f.read(1),"trailing data")
            check(sha.digest()==expected,"output checksum failed")
    return magic.decode("ascii")

def main():
    start=time.monotonic()
    parser=argparse.ArgumentParser(description=f"MinArc {EDITION} • local, trusted files")
    parser.add_argument("--version",action="version",version=f"MinArc {EDITION} 1.0-rc1")
    commands=parser.add_subparsers(dest="mode",required=True)
    if not SLIM:
        gln=commands.add_parser("gln",help="compare GLn standalone builds")
        gln.add_argument("source",type=Path)
        gln.add_argument("destination",type=Path)
        profiles=gln.add_mutually_exclusive_group()
        profiles.add_argument("--decoder",action="store_true",help="price six decoder profiles per compact OCSW subset")
        profiles.add_argument("--switch",action="store_true",help="search all 32 compact OCSW subsets")
        gln.add_argument("--replay-all",action="store_true",help="also run every standalone switching image")
        profiles.add_argument("--mixer",action="store_true",help="add causal contexts to the raw-byte mixer")
        gln.add_argument("--jobs",type=int,choices=range(1,8),default=1,help="parallel search trials")
        sfx=commands.add_parser("sfx",help="smallest tested standalone Linux x86-64 ELF")
        sfx.add_argument("source",type=Path)
        sfx.add_argument("destination",type=Path)
        sfx.add_argument("--verify",action="store_true",help="rebuild and compare an existing executable")
        sfx.add_argument("--portfolio",action="store_true",help="compare seven single-member prediction and alphabet readers")
        sfx.add_argument("--causal",action="store_true",help="include all structured and causal predictor builds")
        sfx.add_argument("--regions",type=Path,help="JSON array of byte lengths for structured SFX search")
        sfx.add_argument("--lean",action="store_true",help="check the measured minimum in Lean")
        abstract=commands.add_parser("abstract",help="assemble and run a trusted reusable MAB1 plan")
        abstract.add_argument("source",type=Path)
        abstract.add_argument("destination",type=Path)
        discovery=abstract.add_mutually_exclusive_group()
        discovery.add_argument("--functions",action="store_true",help="synthesize reversible prediction functions")
        discovery.add_argument("--discover",action="store_true",help="infer a vocabulary from raw input")
        abstract.add_argument("--function-depth",type=int,metavar="1..32",
                              help="maximum recursive function layers (default 8)")
        abstract.set_defaults(threads=1)
        audit=commands.add_parser("insufficiency",help="audit five finite Calgary restrictions")
        audit.add_argument("folder",type=Path)
        audit.add_argument("champion",type=Path)
        audit.add_argument("--keep",type=Path,help="retain raw controls in a new directory")
    for name in ("compress","decompress","test"):
        p=commands.add_parser(name)
        p.add_argument("source",type=Path)
        if name!="test":
            p.add_argument("destination",type=Path)
        p.add_argument("-j","--threads",type=int,default=4,choices=range(1,17),metavar="1..16")
        if SLIM:
            p.add_argument("--cache",type=Path,help="verified expanded model for exact enwik9 only")
        if name=="compress":
            p.add_argument("--general-only",action="store_true",help="disable all online candidates for compatibility")
            if not SLIM:
                p.add_argument("--spatial",action="store_true",
                               help="compare inferred bilevel layouts (requires SPB1 reader)")
                p.add_argument("--forest",action="store_true",
                               help="try gated forest and recursive formats (OCF2/OFT1)")
                p.add_argument("--generators",action="store_true",
                               help="compare causal shared predictors (G page mode 4)")
                p.add_argument("--paq",action="store_true",
                               help="offer structural models and filters (requires OCP1/OCF1 reader)")
                p.add_argument("--apm",action="store_true",
                               help="offer 3-stage APM/SSE + leaky diagonal Fisher candidate (requires OCA1 reader)")
                hz=p.add_mutually_exclusive_group()
                hz.add_argument("--hurwitz",action="store_true",
                                help="try all seven Hurwitz models up to 8 MiB (MNAC)")
                hz.add_argument("--no-hurwitz",action="store_true",
                                help="skip Hurwitz while keeping other automatic searches")
                p.add_argument("--guild",action="store_true",
                               help="try verified 8 KiB Guild rewrites and zlib (may emit MNAB)")
                p.add_argument("--steiner",action="store_true",
                               help="compare shared-predictor and legacy reconstruction pages (MNA6)")
                p.add_argument("--no-auto",action="store_true",
                               help="skip automatic screening of optional member codecs")
                p.add_argument("--walsh",action="store_true",
                               help="compare a complete MNW1 arithmetic archive on inputs up to 8 MiB")
                p.add_argument("--x86-search",action="store_true",
                               help="search verified x86 kernels for portable V members (optional dependencies)")
                p.add_argument("--no-joint",action="store_true",
                               help="retain OCX1 but skip the regional joint search")
                p.add_argument("--no-experts",action="store_true",
                               help="keep OCM1 but disable OCX1 and the joint search")
                p.add_argument("--global-tree",action="store_true",
                               help="also fit one Joint 2 tree across chunks (up to 1 GiB)")
                p.add_argument("--feedback",action="store_true",
                               help="include global tree and reprice eligible adaptive predictions")
                choices=p.add_mutually_exclusive_group()
                p.add_argument("--function-depth",type=int,metavar="1..32",
                               help="maximum recursive function layers (default 8)")
                choices.add_argument("--functions",action="store_true",help="compare synthesized MAB1 predictors")
                choices.add_argument("--discover",action="store_true",help="compare inferred MAB1 vocabularies")
                choices.add_argument("--abstract",type=Path,metavar="PLAN.json",
                               help="compare a trusted reusable MAB1 program against the incumbent")
                p.add_argument("--expand",type=Path,metavar="PLAN.json",
                               help="search reversible region programs for a single chunk")
            p.add_argument("--sets",action="store_true",
                           help="certify indexed set partitions (may emit MNS1)")
            p.add_argument("--targets",action="store_true",
                           help="try indexed target families and shared transforms (may emit MNA9)")
            p.add_argument("--alphabets",action="store_true",help="compare recursive supports with the bank")
            p.add_argument("--derived-alphabets",action="store_true",help="also compare history-derived supports")
            p.add_argument("--splice",action="store_true",
                           help="compare a packed alphabet prefix and raw suffix (may emit MNA8)")
            p.add_argument("--frontier",type=int,choices=range(4),metavar="0..3",
                           help="compare bounded transform programs of at most this depth (may emit MNA7)")
            p.add_argument("--frontier-limit",type=int,metavar="N",
                           help="cap full transform evaluations per 4096-byte page, identity free")
            p.add_argument("--reconstruct",action="store_true",
                           help="compare exact page plans and segmented recurrences (may emit MNA6)")
            p.add_argument("--bank",action="store_true",
                           help="include residual modes, persistent predictors, OCM4, Adaptive5 and local switching (up to MNA5)")
            p.add_argument("--residual",action="store_true",
                           help="also test shared errors and midpoint splits (may emit MNA2)")
            p.add_argument("--chunk-mib",type=int,default=8,choices=range(1,65),metavar="1..64",
                           help="MNA1 member size, default 8 MiB")
    if SLIM:
        p=commands.add_parser("prepare",help="expand the optional enwik9 cache once")
        p.add_argument("destination",type=Path)
        p.set_defaults(source=CORE/"enwik9.asp",threads=1)
        p=commands.add_parser("probe",help="compare the first 128 KiB of every region in both directions")
        p.add_argument("source",type=Path,help="enwik9 reference .min")
        p.add_argument("original",type=Path,help="original enwik9")
        p.add_argument("--cache",type=Path)
        p.add_argument("-j","--threads",type=int,default=4,choices=range(1,17),metavar="1..16")
    args=parser.parse_args()
    if getattr(args,"forest",False) and (args.general_only or args.no_experts):
        parser.error("--forest requires online experts")
    if getattr(args,"paq",False) and (args.general_only or args.no_experts):
        parser.error("--paq requires online experts")
    if getattr(args,"apm",False) and (args.general_only or args.no_experts):
        parser.error("--apm requires online experts")
    if getattr(args,"function_depth",None) is not None:
        check(args.functions and 1<=args.function_depth<=32,
              "--function-depth requires --functions and a depth of 1..32")
    if args.mode=="gln":
        if args.decoder:
            from research.gln.decoder import run as decoder_run
            print(json.dumps(decoder_run(args.source,args.destination,args.jobs,args.replay_all),indent=2))
            return
        if args.switch:
            from research.gln.switch_search import run as switch_run
            print(json.dumps(switch_run(args.source,args.destination,args.jobs,args.replay_all),indent=2))
            return
        if args.replay_all:
            parser.error("--replay-all requires --switch or --decoder")
        if args.mixer:
            from research.gln.mixer import run as mix_run
            print(json.dumps(mix_run(args.source,args.destination,args.jobs),indent=2))
            return
        if args.jobs != 1:
            parser.error("--jobs requires --mixer, --switch or --decoder")
        from research.gln.bench import run
        with tempfile.TemporaryDirectory() as td:
            print(json.dumps(run(args.source,args.destination,Path(td).resolve()),indent=2))
        return
    if args.mode=="sfx":
        from optimization.sfx import build
        regions=None
        if args.regions is not None:
            regions=json.loads(args.regions.read_text())
            if not isinstance(regions,list):
                raise ValueError("expected a JSON array of region lengths")
        target=args.destination.absolute()
        if not args.source.is_file():
            raise ValueError("expected a regular input file")
        with tempfile.TemporaryDirectory(dir=None if args.verify else target.parent) as td:
            if args.portfolio:
                check(not args.causal,"use --regions with --portfolio, or use --causal separately")
                from optimization.portfolio import build as compete
                result=compete(args.source,target,Path(td).resolve(),outcomes,args.verify,args.lean,regions)
            else:
                result=build(args.source,target,Path(td).resolve(),outcomes,args.verify,args.lean,regions,args.causal)
            print(json.dumps(result))
        return
    if args.mode=="insufficiency":
        from optimization.insufficiency import main as audit_main
        return audit_main(args.folder,args.champion,args.keep)
    if getattr(args,"frontier_limit",None) is not None:
        check(args.frontier is not None and args.frontier_limit>=0,
              "--frontier-limit needs --frontier and a nonnegative value")
    os.environ["OMP_NUM_THREADS"]=str(args.threads)
    os.environ["OMP_STACKSIZE"]="32M"
    src=args.source.resolve(strict=True)
    check(src.is_file(),"expected a regular input file")
    cache=[]
    if getattr(args,"cache",None):
        entry=args.cache.resolve(strict=True)
        check(entry.is_file() and entry.stat().st_size==21689868 and digest(entry)==EXPANDED,"wrong cache")
        cache=["--cache",entry]
    recipe=None
    walsh_report=None
    if getattr(args,"expand",None):
        from optimization import layout
        check(0<src.stat().st_size<=args.chunk_mib*MIB,"layout needs a nonempty single chunk")
        recipe=json.loads(args.expand.read_text())
        layout.programs(layout.generate(recipe),src.stat().st_size)
    target=args.destination.absolute() if hasattr(args,"destination") else None
    if target:
        check(not os.path.lexists(target),"destination exists")
    stats={}
    flex_report=None
    online_rows=[]
    with tempfile.TemporaryDirectory(dir=target.parent if target else None) as td:
        temp=Path(td).resolve()
        out=temp/"result"
        if args.mode=="probe":
            source=args.original.resolve(strict=True)
            check(digest(src)==REFERENCE and digest(source)==RAW,"wrong reference or original")
            run("slim",["probe",src,source,"131072",*cache],temp)
            print(json.dumps(dict(regions=15,matched_prefix_bytes=15*131072,
                                  wall_s=round(time.monotonic()-start,4))))
            return
        abstraction_report=None
        if args.mode=="abstract":
            from optimization import abstraction
            if args.functions:
                from optimization import functions
                blob,abstraction_report=functions.discover(src.read_bytes(),temp,args.function_depth or functions.DEFAULT_DEPTH)
            elif args.discover:
                blob,abstraction_report=abstraction.discover(src.read_bytes(),temp)
            else:
                blob,abstraction_report=abstraction.encode(json.loads(src.read_text()),temp)
            out.write_bytes(blob)
            fmt="MAB1"
        elif args.mode=="prepare":
            check(digest(src)==TREE,"incorrect enwik9 model")
            run("slim",["prepare",src],temp,out)
            check(digest(out)==EXPANDED,"expanded cache checksum failed")
            fmt="enwik9 expanded tree"
        elif args.mode=="compress":
            flex=not SLIM and (args.global_tree or args.feedback)
            automatic=not SLIM and not (
                args.no_auto or args.general_only or args.no_experts or args.no_joint or flex
                or args.residual or args.bank or args.generators or args.alphabets or args.derived_alphabets or args.reconstruct or args.frontier is not None
                or args.splice or args.targets or args.sets or args.x86_search or args.expand
                or args.abstract or args.discover or args.functions)
            fmt=pack(src,out,temp,args.chunk_mib*MIB,cache,args.residual,args.bank,stats,args.reconstruct,
                     args.frontier,args.frontier_limit,args.splice,args.targets,args.sets,online=not args.general_only,
                     alphabets=not SLIM and args.alphabets,derived=not SLIM and args.derived_alphabets,
                     retain=temp/"whole" if flex else None,
                     experts=not SLIM and not args.no_experts,ledger=online_rows,
                     joint=not SLIM and not args.no_joint,x86_search=not SLIM and args.x86_search,automatic=automatic,steiner=not SLIM and args.steiner,
                     paq=not SLIM and args.paq,apm=not SLIM and args.apm,causal=not SLIM and args.generators,forest=not SLIM and args.forest,
                     spatial=not SLIM and args.spatial,guild=not SLIM and args.guild,hurwitz=not SLIM and args.hurwitz,
                     auto_hurwitz=not SLIM and not args.no_hurwitz)
            if recipe is not None:
                raw=src.read_bytes()
                def evaluate(wire):
                    return layout.offer(raw,wire,lambda x: outcomes(x,temp,True))
                blob,layout_report=layout.upgrade(raw,out.read_bytes(),recipe,evaluate)
                if layout_report['winner']>=0:
                    out.write_bytes(blob)
                    fmt="MNX1"
            if getattr(args,"abstract",None) or getattr(args,"discover",False) or getattr(args,"functions",False):
                from optimization import abstraction
                if args.functions:
                    from optimization import functions
                    blob,abstraction_report=functions.discover(src.read_bytes(),temp,args.function_depth or functions.DEFAULT_DEPTH)
                elif args.discover:
                    blob,abstraction_report=abstraction.discover(src.read_bytes(),temp)
                else:
                    blob,abstraction_report=abstraction.encode(json.loads(args.abstract.read_text()),
                                                               temp,src.read_bytes())
                prior=out.stat().st_size
                abstraction_report.update(prior=prior,selected=len(blob)<prior)
                if len(blob)<prior:
                    out.write_bytes(blob)
                    fmt="MAB1"
            if flex:
                from optimization.flex_feedback import compete
                flex_report=compete(src,out,temp,args.feedback,recover)
                if flex_report["winner"]!="incumbent":
                    fmt="MNP1"
            if getattr(args,"walsh",False):
                from optimization import walsh
                if 0 < src.stat().st_size <= walsh.LIMIT:
                    blob,walsh_report=walsh.offer(src.read_bytes(),out.stat().st_size)
                    if blob is not None:
                        out.write_bytes(blob)
                        fmt="MNW1"
        else:
            fmt=recover(src,out,temp,cache)
        report=dict(edition=EDITION,operation=args.mode,format=fmt,input_bytes=src.stat().st_size,
                    output_bytes=out.stat().st_size,output_sha256=digest(out))
        if online_rows:
            report["member_offers"]=online_rows
        incumbent=report['output_bytes']
        if walsh_report is not None:
            report['walsh']=walsh_report
            check(walsh_report['selected_bytes']==incumbent,"Walsh price mismatch")
            incumbent=walsh_report['prior_bytes']
        if flex_report is not None:
            report["flex"]=flex_report
            incumbent=flex_report['prior_bytes']
        if abstraction_report is not None:
            report['abstraction']=abstraction_report
            incumbent=abstraction_report.get('prior',incumbent)
        if recipe is not None:
            report['expansion']=layout_report
            check(layout_report['selected_bytes']==incumbent,"layout price mismatch")
            incumbent=layout_report['prior_bytes']
        if "neural_saved" in stats:
            report["neural_prices"]=stats.pop("neural_prices")
            report["neural_saved"]=stats.pop("neural_saved")
            incumbent+=report["neural_saved"]
        if "hurwitz_screen" in stats:
            report["hurwitz_screen"]=stats.pop("hurwitz_screen")
        if "hurwitz_saved" in stats:
            report["hurwitz_saved"]=stats.pop("hurwitz_saved")
            incumbent+=report["hurwitz_saved"]
        if "guild_saved" in stats:
            report["guild_saved"] = stats.pop("guild_saved")
            incumbent += report["guild_saved"]
        if "spatial_saved" in stats:
            report["spatial_saved"] = stats.pop("spatial_saved")
            incumbent += report["spatial_saved"]
        if "forest_saved" in stats:
            report["forest_saved"] = stats.pop("forest_saved")
            incumbent += report["forest_saved"]
        if "apm_saved" in stats:
            report["apm_saved"] = stats.pop("apm_saved")
            incumbent += report["apm_saved"]
        if "paq_saved" in stats:
            report["paq_saved"] = stats.pop("paq_saved")
            incumbent += report["paq_saved"]
        if 'generators' in stats:
            report['generators']=stats.pop('generators')
            check(report['generators']['selected_bytes']==incumbent,"generator price mismatch")
            incumbent=report['generators']['prior_bytes']
        if 'reconstruction' in stats and 'plans' in stats['reconstruction']:
            stats['reconstruction']['selected_bytes']=incumbent
            incumbent=stats['reconstruction']['prior_bytes']
        if 'auto' in stats:
            report['auto']=stats.pop('auto')
            check(report['auto']['selected_bytes']==incumbent,"automatic price mismatch")
            incumbent=report['auto']['prior_bytes']
        if 'x86_search' in stats:
            report['x86_search']=stats.pop('x86_search')
            check(report['x86_search']['selected_bytes']==incumbent,"x86 price mismatch")
            incumbent=report['x86_search']['prior_bytes']
        if 'sets' in stats:
            report['sets']=stats.pop('sets')
            expected=stats.get('frontier',{}).get('prior_bytes',incumbent)
            check(report['sets']['selected_bytes']==expected,"set price mismatch")
        if 'targets' in stats:
            report['targets']=stats.pop('targets')
            expected=stats.get('frontier',{}).get('prior_bytes',incumbent)
            check(report['targets']['selected_bytes']==report.get('sets',{}).get('prior_bytes',expected),"target price mismatch")
        if 'frontier' in stats:
            report['frontier']=stats.pop('frontier')
            check(report['frontier']['upper']==incumbent,"frontier price mismatch")
        if 'reconstruction' in stats:
            report['reconstruction']=stats.pop('reconstruction')
        if stats:
            report["bank"]=stats
        if target:
            os.link(out,target)
    parent,child=[resource.getrusage(who) for who in (resource.RUSAGE_SELF,resource.RUSAGE_CHILDREN)]
    report.update(wall_s=round(time.monotonic()-start,4),
                  cpu_s=round(sum(a.ru_utime+a.ru_stime for a in (parent,child)),4),
                  peak_process_KiB=max(parent.ru_maxrss,child.ru_maxrss))
    print(json.dumps(report))

if __name__=="__main__":
    try:
        main()
    except (OSError,ValueError,RuntimeError) as e:
        sys.exit(f"MinArc {EDITION} • {e}")
