"""Offline residual diagnostics. Only past observations enter the reader."""
import struct

WAVE=(8,7,6,3,0,-3,-6,-7,-8,-7,-6,-3,0,3,6,7)


def project(path,raster):
    scale=65536 if raster else 32768
    data=path.read_bytes()
    phase=[0]*16
    if len(data)%4 or len(data)<64:
        raise ValueError('incomplete common period')
    tail=len(data)%64//4
    data=data[:len(data)//64*64]
    for t,(p,_,y) in enumerate(struct.iter_unpack('<HBB',data)):
        phase[t%16]+=scale*y-p
    result=[]
    for period in (4,8,16):
        columns=[[WAVE[(16*i//period+j)%16] for i in range(16)] for j in (0,4)]
        a,b=[sum(x*y for x,y in zip(phase,col)) for col in columns]
        norm=sum(x*x for x in columns[0])*(len(data)//64)
        result.append(dict(period=period,cosine=a,quadrature=b,norm=norm))
    return dict(omitted_bits=tail,bits=len(data)//4,scale=scale,modes=result)
