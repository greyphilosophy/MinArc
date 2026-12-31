"""Meet forward x86 facts and backward live requirements at a relocation cut.

The instruction set is the pinned loader's five-instruction startup prefix.
The only stack cell modeled is the balanced push/pop temporary.
"""
from struct import unpack_from


def decode(code):
    i = 0
    while i < len(code):
        op = code[i]
        if op == 0xfc:                # cld
            yield 'DF', 0
            i += 1
        elif op in (0xbe, 0xbf):      # mov imm32, esi/edi, zero extends
            yield ('RSI' if op == 0xbe else 'RDI'), unpack_from('<I',code,i+1)[0]
            i += 5
        elif op == 0x6a:              # push sign-extended imm8
            yield 'push', unpack_from('<b',code,i+1)[0]
            i += 2
        elif op == 0x59:
            yield 'pop', 'RCX'
            i += 1
        else:
            raise ValueError('unmodeled loader instruction')
    if i != len(code):
        raise ValueError('split instruction')


def compatible(prefix, suffix, source):
    facts = {'depth': 0}
    for key, value in decode(prefix):
        if key == 'push':
            if facts['depth']:
                return False
            facts.update(depth=1, top=value)
        elif key == 'pop':
            if facts['depth'] != 1:
                return False
            facts[value] = facts.pop('top')
            facts['depth'] = 0
        else:
            facts[key] = value
    need = dict(RSI=source, RDI=0x25548f0, RCX=32, DF=0, depth=0)
    for key, value in reversed(list(decode(suffix))):
        if key == 'pop':
            if need['depth'] != 0:
                return False
            need['depth'] = 1
            if value in need:
                need['top'] = need.pop(value)
        elif key == 'push':
            if need['depth'] != 1 or need.pop('top',value) != value:
                return False
            need['depth'] = 0
        elif need.pop(key,value) != value:
            return False
    return all(facts.get(k)==v for k,v in need.items())


def check(image, cut):
    prefix = image[184:184+cut] if cut else b''
    if cut and image[184+cut:186+cut] != bytes([235,46-cut]):
        raise ValueError('bridge')
    if not compatible(prefix,image[232:246-cut],0x4003e3-cut):
        raise ValueError('incompatible live state')
