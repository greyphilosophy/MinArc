"""Reference state machine. Integer affine cells share only identical transitions
and initial state. The production wire is a bounded bank of confidence rules.
"""
from dataclasses import dataclass

def update(kind, denominator=1, numerator=1):
    # floor((a*state+b*input)/d) + c*input
    if denominator < 1:
        raise ValueError('invalid scale')
    return {'count': (1,0,1,1),
            'average': (denominator-1,1,denominator,0),
            'gradient': (1,0,1,denominator),
            'momentum': (numerator,0,denominator,1)}[kind]

def monitor():
    return update('average',32),update('average',512)

class Machine:
    def __init__(self, rules):
        self.rules=list(dict.fromkeys(rules))
        self.outputs=[self.rules.index(r) for r in rules]
        self.state=[0]*len(self.rules)
        self.cooldown=0

    def step(self,x):
        for i,(a,b,d,c) in enumerate(self.rules):
            self.state[i]=(a*self.state[i]+b*x)//d+c*x
        return [self.state[i] for i in self.outputs]

    def trigger(self):
        if self.cooldown:
            self.cooldown-=1
        elif 100*(self.state[self.outputs[0]]-self.state[self.outputs[1]])>185*65536:
            self.cooldown=4096
            return True
        return False

def compile_rules(rules):
    return Machine(list(rules))

@dataclass
class Program:
    terms: list

    def save(self):
        if not 1<=len(self.terms)<=4 or any(len(t)!=4 or not 0<=t[0]<8 for t in self.terms):
            raise ValueError('invalid program')
        return bytes([len(self.terms)])+b''.join(map(bytes,self.terms))

    @classmethod
    def load(cls,data):
        if not data or len(data)!=1+4*data[0]:
            raise ValueError('invalid length')
        p=cls([tuple(data[i:i+4]) for i in range(1,len(data),4)])
        if p.save()!=data:
            raise ValueError('invalid wire')
        return p
