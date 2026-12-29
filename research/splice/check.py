"""Check a reference replay and a joined replay without trusting the output payload."""
from ks import *
def compare(raw,book,a,b):
    flat=book.replace(b'+\n',b'').replace(b'\n',b' ')
    changed=recode(raw,a/'bits.csv')
    orig=reverse(changed,b)
    require(raw==orig and (a/'flat').read_bytes()==(b/'flat').read_bytes()==flat[:9216])
    checked=['bits.csv','weights0.bin','weights9216.bin']+[f'stage{i}.bin' for i in range(7)]
    for name in checked:require((a/name).read_bytes()==(b/name).read_bytes())
    head=(a/'stage5.bin').read_bytes()[:-4]
    require(raw.startswith(head))
    x,y,lo,hi,code=map(int,(b/'join.txt').read_text().split())
    require(raw[y:]==changed[1+x+(changed[0]-144):])
    alpha=set(b' ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789"\'(),-.:;<>?')
    segments=[flat[i:i+8192] for i in range(0,len(flat),8192)]
    return dict(raw_sha256=sha(raw),raw_bytes=len(raw),modified_sha256=sha(changed),modified_bytes=len(changed),
        original_prefix=y,alternate_prefix=x,flag_bytes=1,join_bytes=changed[0]-144,
        suffix=len(raw)-y,restored_every_payload_byte=True,verified_text_bytes=9216,
        normalized_sha256=sha(flat[:9216]),continuation_checked=1024,
        probability_trace_sha256=sha((a/'bits.csv').read_bytes()),weight_sha256=sha((a/'weights9216.bin').read_bytes()),
        identical_files=checked,original_range=[lo,hi],original_code=code,alphabet_size=len(alpha),
        eligible_blocks=sum(set(block)<=alpha for block in segments),blocks=len(segments),
        first_exception=next(i for i,c in enumerate(flat) if c not in alpha))
