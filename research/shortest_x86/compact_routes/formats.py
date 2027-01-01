"""Byte-aligned omissions. Each format is implicit in its own priced reader."""
from dataclasses import dataclass
from ..joint_windows.reader import once


@dataclass(frozen=True)
class Format:
    name: str
    low: int = 0
    high: int = 0
    six: bool = True

    @property
    def width(self):
        return 8-self.low-self.high if self.six else 4

    def encode(self,mask):
        data=mask.to_bytes(8 if self.six else 4,'little')
        body=data[self.low:self.low+self.width]
        if self.decode(body)!=mask:
            raise ValueError('policy outside compressed family')
        return body

    def decode(self,body):
        if len(body)!=self.width:
            raise ValueError('invalid policy size')
        return int.from_bytes(bytes(self.low)+body+b'\xff'*self.high,'little')

    def specialize(self,src):
        if self.six:
            return src
        # Replace group 3 with the new short/long group. Bit 4 stays in place.
        return once(src,'{12288,16384,32768,65536}', '{1,4,98304,458752}')

    def load(self,offset):
        if not self.six:
            return f'__builtin_memcpy(&policy,packet+{offset},4);'
        # Read the adjacent configuration/payload bytes, then discard them.
        if self.high:
            return (f'__builtin_memcpy(&policy,packet+{offset-self.low},8);'
                    f' policy=~((~policy<<8)>>8);'+
                    (' policy&=~255ull;' if self.low else ''))
        return f'__builtin_memcpy(&policy,packet+{offset},8); policy<<=8;'


FORMATS=(Format('zero',1),Format('ones',0,1),Format('edges',1,1),Format('fold',six=False))


def fold(index,mask):
    # The omitted bit must be irrelevant. Exchange bits 3 and 5, then project.
    def lift(k):
        return (k&23)|((k&8)<<2)
    if any(((mask>>lift(k))^(mask>>(lift(k)|8)))&1 for k in range(32)):
        raise ValueError('policy depends on omitted vote')
    return (index&831)|((index>>10)<<6),sum(((mask>>lift(k))&1)<<k for k in range(32))
