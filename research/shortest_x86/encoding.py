"""Lossless x86-64 instruction strings. No candidate execution."""
from dataclasses import dataclass
from iced_x86 import Decoder, DecoderOptions, DecoderError, InstructionInfoFactory

PROFILES={'intel':0,'amd':DecoderOptions.AMD,'knc':DecoderOptions.KNC,
          'mpx':DecoderOptions.MPX}


@dataclass(frozen=True)
class Encoding:
    raw: bytes

    def __post_init__(self):
        if type(self.raw) is not bytes or not 1<=len(self.raw)<=15:
            raise ValueError('expected 1..15 bytes')

    @property
    def key(self):
        # Sentinel distinguishes leading zeros and all lengths.
        return int.from_bytes(b'\1'+self.raw,'big')

    @classmethod
    def from_key(cls,key):
        if not 9<=key.bit_length()<=121 or key.bit_length()%8!=1:
            raise ValueError('bad encoding key')
        return cls(key.to_bytes(key.bit_length()//8+1,'big')[1:])

    def inspect(self,profile='intel',ip=0):
        decoder=Decoder(64,self.raw,ip=ip,options=PROFILES[profile])
        ins=decoder.decode()
        if ins.is_invalid:
            return 'truncated' if decoder.last_error==DecoderError.NO_MORE_BYTES else 'unknown'
        if ins.len!=len(self.raw):
            return 'trailing'
        return str(ins)


def lift(code,ip):
    """Partition a known code extent, preserving even undecodable chunks."""
    factory=InstructionInfoFactory()
    records=[]
    for ins in Decoder(64,code,ip=ip):
        offset=ins.ip-ip
        enc=Encoding(code[offset:offset+ins.len])
        info=factory.info(ins)
        records.append(dict(address=ins.ip,key=hex(enc.key),length=ins.len,
            text=None if ins.is_invalid else str(ins),form=ins.code,
            family=ins.encoding,flow=ins.flow_control,
            registers=[(u.register,u.access) for u in info.used_registers()],
            memory=[(m.segment,m.base,m.index,m.scale,m.displacement,m.memory_size,m.access)
                    for m in info.used_memory()],
            flags_read=ins.rflags_read,flags_modified=ins.rflags_modified))
    if restore(records)!=code:
        raise ValueError('instruction bytes changed')
    return records


def restore(records):
    return b''.join(Encoding.from_key(int(r['key'],16)).raw for r in records)


def catalog():
    """Expose every long-mode form in the pinned table, including privileged ones."""
    from iced_x86 import Code, OpCodeInfo
    for name,index in vars(Code).items():
        if type(index) is not int:
            continue
        info=OpCodeInfo(index)
        if info.is_instruction and info.mode64:
            yield dict(id=index,name=name,family=info.encoding,table=info.table,
                       opcode=info.op_code_string,syntax=info.instruction_string)


if __name__=='__main__':
    import argparse
    import json
    cli=argparse.ArgumentParser(description=__doc__)
    action=cli.add_mutually_exclusive_group(required=True)
    action.add_argument('--catalog',action='store_true')
    action.add_argument('--hex')
    cli.add_argument('--profile',choices=PROFILES,default='intel')
    args=cli.parse_args()
    if args.catalog:
        for form in catalog():
            print(json.dumps(form))
    else:
        e=Encoding(bytes.fromhex(args.hex))
        print(json.dumps(dict(key=hex(e.key),decode=e.inspect(args.profile))))
