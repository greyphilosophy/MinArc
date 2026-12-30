"""Lazy partition of every shorter file under the static-entry ELF64 contract.

Contract: little-endian ELF64, EM_X86_64, ET_EXEC or ET_DYN, no PT_INTERP,
4 KiB pages and page-aligned load bias with no address wrap. The entire
56-byte-stride program table is present, nonempty and at most 64 KiB.
The initial entry lies on a file page of an executable PT_LOAD with
congruent offsets and 0 < filesz <= memsz and all its bytes in the file.

This is a necessary format filter for that profile only. Linux extensions,
interpreter handoff, noncanonical identification bytes and BSS-only entry
are outside this contract. Section fields, e_ehsize, version, p_align,
header overlap and file type beyond the listed predicates are not tested.
No OS loading, validity, fuel or output claim is inferred from survival.
"""
import hashlib

MAGIC=b'\x7fELF\x02\x01'
STRIDE=56
MAX_COUNT=65536//STRIDE
FLOOR=68


def _u(data,i,width):
    # Missing high bytes read as zero. No blanket sizeof(Ehdr) cutoff.
    return int.from_bytes(data[i:i+width],'little')


def projected(n):
    """For n>=68, exact number of accepted fixed-field assignments.

    Multiply by 256**(n-22) to count complete files passing this first
    stage. No independence assumption is made about overlapping PT_LOADs.
    """
    if n<FLOOR:raise ValueError('use short-file partition')
    m=min(MAX_COUNT,n//STRIDE)
    return 2*m*(n+1-28*(m+1))


def classify(data):
    """First failed constraint, or a structurally unresolved full word."""
    n=len(data)
    if not data.startswith(MAGIC) or _u(data,16,2) not in (2,3) or _u(data,18,2)!=62:
        return 'identification'
    off=_u(data,32,8)
    count=_u(data,56,2)
    if (_u(data,54,2)!=STRIDE or not 1<=count<=MAX_COUNT or off+STRIDE*count>n):
        return 'program-table'
    entry=_u(data,24,8)
    mapped=False
    for p in range(off,off+STRIDE*count,STRIDE):
        kind=_u(data,p,4)
        if kind==3:return 'interpreter'
        if kind!=1 or not (_u(data,p+4,4)&1):continue
        pos=_u(data,p+8,8)
        va=_u(data,p+16,8)
        size=_u(data,p+32,8)
        mem=_u(data,p+40,8)
        if not (0<size<=mem and pos+size<=n and va+mem<=2**64):continue
        if pos%4096!=va%4096:continue
        mapped |= va//4096<=entry//4096<=(va+size-1)//4096
    return 'unresolved' if mapped else 'no-entry-page'


def overlap():
    """A deliberately nonstandard 68-byte structural witness, never executed."""
    b=bytearray(FLOOR)
    b[:6]=MAGIC
    # Header overlaps the only LOAD at offset 12, including flags, file
    # offset, virtual address, memory extent and entry on page prefix.
    for index,value in [(12,1),(16,3),(18,62),(20,12),(28,12),(32,12),
                        (44,1),(54,56),(56,1)]:
        b[index]=value
    return bytes(b)


def demo(elf:bytes):
    n=len(elf)
    if not FLOOR<n<=572972:raise ValueError('unsupported certificate bound')
    if classify(elf)!='unresolved' or classify(overlap())!='unresolved':
        raise ValueError('missing retained witness')
    # For every n in the range below, scale the fixed-field coefficient
    # by 2^145. There are exactly 2^176 assignments before filtering.
    upper=projected(n-1)
    if upper >= 2**31:raise ValueError('invalid coefficient')
    return dict(profile='x86-64-le-static-file-entry-v1',
                candidate=hashlib.sha256(elf).hexdigest(),candidate_bytes=n,
                excluded_lengths=[0,FLOOR-1],live_lengths=[FLOOR,n-1],
                fixed_field_bytes=22,projection='2*m*(n+1-28*(m+1))*256^(n-22)',
                m='min(1170,floor(n/56))',maximum_coefficient=upper,
                upper_fraction_exclusive='2^-145',live_prefix_hex=overlap().hex(),
                remaining='unresolved',outside_profile='unresolved')


if __name__=='__main__':
    import json,sys
    from pathlib import Path
    print(json.dumps(demo(Path(sys.argv[1]).read_bytes()),indent=2))
