"""Optional CUDA training. The reader only consumes integer predictions."""
import struct
import time
import zlib

TAG = b'\x04'
TABLE = 65536
PREFIX = struct.Struct('<cI')


def inflate(blob, size):
    d = zlib.decompressobj()
    try:
        raw = d.decompress(blob, size+1)
    except zlib.error as exc:
        raise ValueError('invalid neural deflate stream') from exc
    if len(raw)!=size or not d.eof or d.unused_data or d.unconsumed_tail:
        raise ValueError('invalid neural stream length')
    return raw


def transform(data, table, inverse=False):
    out = bytearray(len(data))
    context = 0
    for i, byte in enumerate(data):
        value = byte ^ table[context]
        out[i] = value
        context = ((context & 255)<<8) | (value if inverse else byte)
    return bytes(out)


def encode(data, table):
    if len(table)!=TABLE:
        raise ValueError('invalid neural table')
    model = zlib.compress(table, 6)
    return PREFIX.pack(TAG,len(model))+model+zlib.compress(transform(data,table),6)


def decode(packet, size):
    if len(packet)<=PREFIX.size:
        raise ValueError('truncated neural header')
    tag,n = PREFIX.unpack_from(packet)
    end = PREFIX.size+n
    if tag!=TAG or not n or end>=len(packet):
        raise ValueError('invalid neural header')
    table = inflate(packet[PREFIX.size:end],TABLE)
    return transform(inflate(packet[end:],size),table,True)


def optimize(xp, features, data, batches, w, v):
    """Mini-batch SGD for 8 Bernoulli outputs. The last input is a bias."""
    for i in batches:
        x = features[data[i-2]*256+data[i-1]]
        target = (features[data[i],:8]+1)*.5
        hidden = xp.tanh(x @ w)
        logits = hidden @ v
        error = 1/(1+xp.exp(-logits))-target
        grad = (error @ v.T)*(1-hidden*hidden)
        rate = .15/len(i)
        v -= rate*(hidden.T @ error)
        w -= rate*(x.T @ grad)
    return xp.tanh(features @ w) @ v


def train(torch, device, data, steps):
    # Context 0 is used at the start. Sample all positions with replacement.
    gen = torch.Generator(device=device).manual_seed(198)
    with torch.no_grad():
        x = torch.frombuffer(bytearray(b'\0\0'+data),dtype=torch.uint8).to(device)
        # Promote the gathered bytes only, so a 64 MiB chunk stays compact.
        bits = torch.arange(16,device=device)
        ids = torch.arange(TABLE,device=device)
        features = (((ids[:,None] >> bits)&1).float()*2-1)
        features = torch.cat((features,torch.ones((TABLE,1),device=device)),dim=1)
        w = torch.randn((17,64),generator=gen,device=device)*.15
        v = torch.randn((64,8),generator=gen,device=device)*.05
        class Bytes:
            def __getitem__(self,index):
                return x[index].long()
        batches = (torch.randint(2,len(x),(2048,),generator=gen,device=device)
                   for _ in range(steps))
        scores = optimize(torch,features,Bytes(),batches,w,v)
        if not torch.isfinite(scores).all().item():
            raise RuntimeError('nonfinite neural scores')
        table = ((scores>0).long() << bits[:8]).sum(dim=1).byte()
        return bytes(table.cpu().tolist())


def device():
    import torch
    if not torch.cuda.is_available():
        raise RuntimeError('no accessible CUDA device')
    return torch, torch.device('cuda',torch.cuda.current_device())


class Trainer:
    def __init__(self, steps=256, strict=False):
        self.strict = strict
        self.steps = steps
        self.report = dict(backend='cpu',steps_per_chunk=steps,trained=0,
                           saved_bytes=0,chunks=[])
        self.active = False
        try:
            self.torch,self.device = device()
            name = self.torch.cuda.get_device_name(self.device)
            self.report.update(backend='cuda',device=name)
            self.active = True
        except (ImportError,OSError,RuntimeError,AssertionError) as exc:
            self.disable(exc)

    def disable(self, exc):
        reason = f'CUDA training unavailable: {exc}'
        if self.strict:
            raise RuntimeError(reason) from exc
        self.active = False
        self.report.update(fallback=reason,backend='mixed' if self.report['trained'] else 'cpu')

    def offer(self, data, incumbent):
        if not self.active:
            return incumbent
        start = time.monotonic()
        try:
            table = train(self.torch,self.device,data,self.steps)
        except (RuntimeError,OSError,AssertionError) as exc:
            self.disable(exc)
            return incumbent
        elapsed = time.monotonic()-start
        packet = encode(data,table)
        win = len(packet)<len(incumbent) and len(packet)<=len(data)+1
        if win and decode(packet,len(data))!=data:
            raise ValueError('neural candidate failed reconstruction')
        self.report['trained'] += 1
        if win:
            self.report['saved_bytes'] += len(incumbent)-len(packet)
        self.report['chunks'].append(dict(input_bytes=len(data),prior_bytes=len(incumbent),
            packet_bytes=len(packet),model_bytes=PREFIX.unpack_from(packet)[1],
            selected=win,training_wall_s=round(elapsed,6),offer_wall_s=round(time.monotonic()-start,6)))
        return packet if win else incumbent
