from bench import *
t=clock()
cache=P(sys.argv[1]).resolve()
defs='INPUTS=16 LAYERS=16 RATE=13 BANKS=7 PPM_DEPTH=12 PPM_ESCAPE=1 PPM_UPDATE=1 CACHED_PPM'
run('g++','-O3','-ffp-contract=off','-Inewer',*['-D'+x for x in defs.split()],'tangent.cpp','-o','tangent')
with open(cache/'signals','rb') as f:v=float(sp.check_output(['./tangent',cache/'levels'],stdin=f))
g=json.loads(P('gradient.json').read_text())['gradient']
w=sum(g[r][k]*((r*19+k*23+r*k)%13-6) for r in range(16) for k in range(17))
print(v,w,abs(v-w))
require(abs(v-w)<1e-6)
P('check_gradient.json').write_text(json.dumps(dict(forward=v,reverse=w,difference=abs(v-w),timing=elapsed(t))))
