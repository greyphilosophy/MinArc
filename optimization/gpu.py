"""Train by log loss, fit discrete row gates by MDL, select by actual bytes."""
import math
import struct
import time
import zlib

from .neural_range import PREFIX, ROW, TAG, code, decode, parse_model


def histogram(data):
    counts = [[0]*256 for _ in range(256)]
    prev = 0
    for x in data:
        counts[prev][x] += 1
        prev = x
    return counts


def lower_bound(counts, size):
    """Conservative stream bytes for any static previous-byte distribution."""
    bits = 0
    for row in counts:
        while len(row)>1:
            parents = []
            for a,b in zip(row[::2],row[1::2]):
                # C(a+b,a) >= C(2m,m) >= 2^(2m)/(2m+1), m=min(a,b).
                twice = 2*min(a,b)
                bits += twice - ((twice+1).bit_length()-1)
                parents.append(a+b)
            row = parents
    groups = (size+3145727)//3145728
    return max(0,(bits+30-2*groups+7)//8)


def network(xp, tensor, counts, steps):
    """Full-batch Adam on the sufficient statistics for a byte transition MLP."""
    import random
    rng = random.Random(198)
    def init(n,m):
        return tensor([[rng.uniform(-.1,.1) for _ in range(m)] for _ in range(n)])
    # One-hot first layer is an embedding lookup. Initial logits are small.
    w,v = init(256,64),init(64,256)
    target = tensor(counts)
    target /= target.sum()
    mass = target.sum(1)[:,None]
    mw = mv = sw = sv = 0
    def forward():
        h = xp.tanh(w)
        z = h @ v
        p = xp.exp(z-xp.amax(z,1)[:,None])
        return h,p/p.sum(1)[:,None]
    def update(param,g,m,s,rate):
        m = .9*m+.1*g
        s = .999*s+.001*g*g
        param -= rate*m/(xp.sqrt(s)+1e-8)
        return m,s
    for step in range(1,steps+1):
        h,p = forward()
        err = mass*p-target
        grad = (err @ v.T)*(1-h*h)
        rate = .05*math.sqrt(1-.999**step)/(1-.9**step)
        mv,sv = update(v,h.T @ err,mv,sv,rate)
        mw,sw = update(w,grad,mw,sw,rate)
        if step in (64,256,1024,steps):
            yield step,forward()[1].tolist()


def train(torch,device,counts,steps):
    if torch is None:
        import numpy as np
        yield from network(np,lambda a:np.asarray(a,dtype=np.float32),counts,steps)
    else:
        with torch.no_grad():
            yield from network(torch,lambda a:torch.tensor(a,device=device,dtype=torch.float32),
                               counts,steps)


def quantize(probs,scale):
    return [1+int(p*scale) for p in probs]


def store(weights):
    block = zlib.compress(ROW.pack(*weights),6)
    return struct.pack('<H',len(block))+block


def bits(counts,weights):
    total = sum(weights)
    return math.fsum(c*math.log2(total/w) for c,w in zip(counts,weights) if c)


def fit(counts,probs):
    """Independent switches, common fixed mask and shared fallback row."""
    totals = [sum(col) for col in zip(*counts)]
    n = sum(totals)
    shared = quantize([x/n for x in totals],65534)
    model = bytearray(store(shared))
    mask = 0
    ideal = 0.
    for i,(row,p) in enumerate(zip(counts,probs,strict=True)):
        if not sum(row):
            continue
        best = loss = bits(row,shared)
        chosen = None
        for scale in (255,4095,65534):
            weights = quantize(p,scale)
            raw = store(weights)
            cost = bits(row,weights)
            if cost+8*len(raw)<best:
                best,loss,chosen = cost+8*len(raw),cost,raw
        if chosen:
            model.extend(chosen)
            mask |= 1<<i
        ideal += loss
    return mask.to_bytes(32,'little')+model,ideal,mask.bit_count()


def search(data,steps,torch=None,device=None,counts=None):
    start = time.monotonic()
    if counts is None:
        counts = histogram(data)
    trials = []
    winner = None
    training = 0.
    checkpoint = time.monotonic()
    for step,probs in train(torch,device,counts,steps):
        training += time.monotonic()-checkpoint
        if not all(math.isfinite(p) and 0<=p<=1 for row in probs for p in row):
            raise RuntimeError('invalid neural probabilities')
        model,loss,active = fit(counts,probs)
        stream = code(parse_model(model),data)
        packet = PREFIX.pack(TAG,len(model),zlib.crc32(data))+model+stream
        trials.append(dict(steps=step,rows=active,model_bytes=len(model),
                           ideal_bits=loss,stream_bytes=len(stream),packet_bytes=len(packet)))
        if winner is None or len(packet)<len(winner):
            winner = packet
            selected = step
        checkpoint = time.monotonic()
    if winner is None:
        raise ValueError('no training checkpoints')
    if decode(winner,len(data))!=data:
        raise ValueError('neural member failed replay')
    return winner,dict(trials=trials,checkpoint=selected,training_wall_s=training,
                       search_wall_s=time.monotonic()-start)


def device():
    import torch
    if not torch.cuda.is_available():
        raise RuntimeError('no accessible CUDA device')
    return torch, torch.device('cuda',torch.cuda.current_device())


class Trainer:
    def __init__(self, steps=256, strict=False, reference=False):
        self.reference = reference
        self.strict = strict or reference
        self.steps = steps
        self.report = dict(backend='cpu',steps_per_chunk=steps,trained=0,screened=0,init_wall_s=0.,
                           saved_bytes=0,chunks=[])
        self.active = None
        if self.strict:
            self.initialize()

    def initialize(self):
        start = time.monotonic()
        try:
            if self.reference:
                import numpy
                self.torch,self.device = None,None
                self.report["backend"]="numpy"
                self.active = True
                return
            self.torch,self.device = device()
            name = self.torch.cuda.get_device_name(self.device)
            self.report.update(backend='cuda',device=name)
            self.active = True
        except (ImportError,OSError,RuntimeError,AssertionError) as exc:
            self.disable(exc)
        finally:
            self.report['init_wall_s'] = time.monotonic()-start

    def disable(self, exc):
        reason = f'NumPy training unavailable: {exc}' if self.reference else f'CUDA training unavailable: {exc}'
        if self.strict:
            raise RuntimeError(reason) from exc
        self.active = False
        self.report.update(fallback=reason,backend='mixed' if self.report['trained'] else 'cpu')

    def offer(self, data, incumbent):
        if self.active is False:
            return incumbent
        start = time.monotonic()
        counts = histogram(data)
        if not self.strict:
            floor = lower_bound(counts,len(data))
            if floor+PREFIX.size>=len(incumbent):
                self.report['screened'] += 1
                self.report['chunks'].append(dict(input_bytes=len(data),prior_bytes=len(incumbent),
                    stream_floor=floor,selected=False,offer_wall_s=time.monotonic()-start))
                return incumbent
        if self.active is None:
            self.initialize()
            if not self.active:
                return incumbent
        try:
            packet,detail = search(data,self.steps,self.torch,self.device,counts)
        except (RuntimeError,OSError,AssertionError) as exc:
            self.disable(exc)
            return incumbent
        win = len(packet)<len(incumbent) and len(packet)<=len(data)+1
        self.report['trained'] += 1
        if win:
            self.report['saved_bytes'] += len(incumbent)-len(packet)
        self.report['chunks'].append(dict(input_bytes=len(data),prior_bytes=len(incumbent),
            packet_bytes=len(packet),selected=win,offer_wall_s=time.monotonic()-start,**detail))
        return packet if win else incumbent
