"""Run both General commands and audit the framed Calgary archives."""
from collections import Counter
from io import BytesIO
from time import process_time
from zipfile import ZipFile
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import platform
import struct
import subprocess
import sys
import zlib

import minarc
from calgary_outcomes import CORPUS, sha, table
from . import sets, targets
from .bench_targets import files, FRAME, OPTIONS
from .set_package import package

FLAGS = OPTIONS + ['--targets']


def check(ok):
    if not ok:
        raise ValueError("Calgary set audit failed")


def directory(blob):
    tag,count = struct.unpack_from('<4sH',blob)
    check(tag==b'MFD1' and count==14)
    pos = 6
    entries = []
    for _ in range(count):
        length = blob[pos]
        name = blob[pos+1:pos+1+length].decode('ascii')
        pos += length+1
        size, = struct.unpack_from('<I',blob,pos)
        pos += 4
        entries.append((name,size))
    check(zlib.crc32(blob[:pos])==struct.unpack_from('<I',blob,pos)[0])
    return entries,blob[pos+4:]


def summarize(root,entries):
    header = table(entries)
    data = b''.join(y for _,y in entries)
    check(len(header)==143 and (root/'input').read_bytes()==data)
    report = dict(python=platform.python_version(), machine=platform.machine(),
                  directory_bytes=len(header), common_flags=FLAGS, trial_extra=['--sets'],
                  header_bytes=minarc.HEADER.size, frame_bytes=minarc.FRAME.size)
    for name in ('base','trial'):
        stream = (root/name).read_bytes()
        archive = header+stream
        index,content = directory(archive)
        check(content==stream)
        with (root/(name+'out')).open('rb') as f:
            recovered = [(key,f.read(n)) for key,n in index]
            check(not f.read() and recovered==entries)
        enc,dec = [json.loads((root/(name+suffix+'.json')).read_text())
                   for suffix in ('','out')]
        check(sha(content).hex()==enc['output_sha256'] and dec['output_sha256']==CORPUS)
        check(len(content)==enc['output_bytes']==dec['input_bytes'])
        bundle = package(archive,name=="base")
        report[name] = dict(encode=enc,decode=dec,archive_bytes=len(archive),
                            source_zip_bytes=len(bundle),source_zip_sha256=sha(bundle).hex(),
                            archive_sha256=sha(archive).hex(),exact_files=len(recovered))
    before = (root/'base').read_bytes()[FRAME:]
    after = (root/'trial').read_bytes()[FRAME:]
    native = targets.decode(before,len(data))
    check(native[:4]==b'OCSW' and sets.decode(after,len(data))==native)
    x = native[25:25+(len(data)+32767)//32768]
    stats = Counter()
    d,path = sets.plan(x,4,stats)
    pkt = sets.encode(x,True,(d,path))
    suffix = native[:25]+native[25+len(x):]
    check(after==pkt+suffix and before.endswith(suffix))
    start = 0
    records = []
    for j,desc in path:
        end = min(len(x),j*4)
        digits = 4*(end-start)
        rank = sets.width(sets.size(digits,desc))
        records.append(dict(start=start,end=end,description=list(desc),
                            histogram=sets.counts(x[start:end]),rank_bytes=rank,
                            record_bytes=1+len(desc)+rank))
        start = end
    check(2+sum(r['record_bytes'] for r in records)==len(pkt))
    report['certificate'] = dict(original_bytes=len(x),prior_packet_bytes=len(before)-len(suffix),
        packet_bytes=len(pkt),tag_flags_bytes=2,records=records,potentials=d,
        segment_edges=stats['checked_edges'],unchanged_suffix_bytes=len(suffix),
        native_sha256=sha(native).hex(),guide_sha256=sha(x).hex())
    return report


def raw_audit(data):
    stats = Counter()
    start = process_time()
    result = sets.plan(data,32,stats)
    packet = sets.encode(data,False,result)
    middle = process_time()
    out = sets.decode(packet,len(data))
    end = process_time()
    check(out==data)
    return dict(encode_cpu_s=middle-start,decode_cpu_s=end-middle,stats=stats,
                member_bytes=len(packet),sha256=sha(packet).hex(),source_sha256=sha(out).hex())


def verify_packages(root,entries,report):
    for name in ('base','trial'):
        dest = root/(name+'zip')
        bundle = package(table(entries)+(root/name).read_bytes(),name=='base')
        check(sha(bundle).hex()==report[name]['source_zip_sha256'])
        with ZipFile(BytesIO(bundle)) as z:
            z.extractall(dest)
        subprocess.run(['bash','core/build.sh'],cwd=dest,check=True)
        subprocess.run([sys.executable,'restore.py'],cwd=dest,check=True)
        check(files(dest)==entries)
        report[name]['source_zip_exact_files'] = len(entries)


def main(folder):
    entries = files(folder)
    with TemporaryDirectory() as td:
        root = Path(td)
        src = root/'input'
        src.write_bytes(b''.join(x for _,x in entries))
        for name,extra in [('base',[]),('trial',['--sets'])]:
            arc = root/name
            for job,args in [(name,['compress',src,arc,*FLAGS,*extra]),
                             (name+'out',['decompress',arc,root/(name+'out'),'-j','1'])]:
                with (root/(job+'.json')).open('wb') as f:
                    subprocess.run([sys.executable,minarc.__file__,*args],stdout=f,check=True)
        report = summarize(root,entries)
        report['raw_audit'] = raw_audit(src.read_bytes())
        verify_packages(root,entries,report)
        print(json.dumps(report,indent=2))


if __name__=='__main__':
    main(Path(sys.argv[1]))
