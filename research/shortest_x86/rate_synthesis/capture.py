from bench import *
t=clock()
d=P(sys.argv[1]).resolve()
for name,expected in [('signals','c704aaea42d9c0d1a942f47640ebb527c97667b6a61132ec86b13e8baee6eb0b'),('levels','38ccad621d98dc275826ac2b9ead14cfb58625bfd6eed5af7d4c2956e1cddd8a')]:
 with open(d/name,'rb') as f:require(hashlib.file_digest(f,'sha256').hexdigest()==expected)
defs='INPUTS=16 LAYERS=16 RATE=13 BANKS=7 PPM_DEPTH=12 PPM_ESCAPE=1 PPM_UPDATE=1 CACHED_PPM'
run('g++','-O3','-ffp-contract=off','-Inewer','-Isrc',*['-D'+x for x in defs.split()],'forecast.cpp','-o','forecast15')
with open(d/'signals','rb') as f,open('raw15','wb') as dst:sp.run(['./forecast15',d/'levels'],stdin=f,stdout=dst,check=True)
require(P('raw15').stat().st_size==8*18022496)
P('capture15.json').write_text(json.dumps(dict(raw=sha(P('raw15').read_bytes()),cost=elapsed(t))))
