from synth import *
def generate():
    g=json.loads(P('gradient.json').read_text())
    def r(h):return derive('r'+str(h),'context',h,g['rows'])
    def c(h):return derive('c'+str(h),'feature',h,g['cols'])
    return [dict(name='rows20',row=r(20)),dict(name='both32',row=r(32),col=c(64)),
            dict(name='columns48',col=c(48)),dict(name='prune',row=r(14),prune=True),
            dict(name='both20',row=r(20),col=c(48)),dict(name='rows40',row=r(40))]
if __name__=='__main__':batch('learned',generate())
