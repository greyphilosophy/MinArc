"""Test reversible wrappers on the winning OCSW arithmetic suffix."""
import bz2, lzma, zlib, json, sys
from pathlib import Path
from calgary_witness import digest, require, BASE
def test(path):
    require(digest(path)==BASE)
    blob=path.read_bytes()
    common,tail=blob[:354],blob[354:]
    result={}
    for i,codec in enumerate((zlib,bz2,lzma),1):
        pkt=common+bytes([i])+codec.compress(tail)
        require(pkt[:354]+codec.decompress(pkt[355:])==blob)
        result[codec.__name__]=dict(bytes=len(pkt),delta=len(pkt)-len(blob))
    return result
if __name__=='__main__': print(json.dumps(test(Path(sys.argv[1])),indent=2))
