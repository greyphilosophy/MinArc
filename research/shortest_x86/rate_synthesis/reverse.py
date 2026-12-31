from bench import *
t=clock()
d=P(sys.argv[1]).resolve()
require(sha(P('raw15').read_bytes())==json.loads(P('capture15.json').read_text())['raw'])
run('g++','-O3','-march=native','-ffp-contract=off','reverse.cpp','-o','reverse')
g=[[float(x) for x in line.split()] for line in run('./reverse',d/'signals',d/'levels').decode().splitlines()]
require(len(g)==16 and all(len(k)==17 for k in g))
data=dict(gradient=g,rows=list(map(sum,g)),cols=list(map(sum,zip(*g))),timing=elapsed(t))
P('gradient.json').write_text(json.dumps(data,indent=1))
print(data['rows'],data['cols'],data['timing'])
