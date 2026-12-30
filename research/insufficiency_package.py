"""Bundle a one-member INS1 experiment with its reader, then rebuild and replay."""
import json
from pathlib import Path
import sys
import calgary_witness as witness
from optimization.insufficiency import envelope, files, layouts, transform


def reader():
    source = witness.decoder()
    old = '''need(rd(f)==0x35414e4d && rd(f)==total && !rd(f) && rd(f)>=total);
 f.ignore(32);need(rd(f)==total);'''
    new = '''need(rd(f)==0x31534e49 && rd(f)==total && !rd(f) && rd(f)==1);
 f.ignore(32);int m=f.get(),idx=-1,w=0;need(m==0||m==1);
 if(m){idx=f.get();w=f.get();int hi=f.get();need(idx>=0&&idx<14&&w>=0&&hi>=0);
 w+=hi*256;need(w>0&&names[order[idx]]%w==0);}
 need(rd(f)==total);'''
    block = 'U n=names[s];need(fwrite'
    reverse = '''U n=names[s];if(idx>=0&&s==order[idx]){
 for(U r=0;r<n/w/2;r++)for(int j=0;j<w;j++)
 swap(data[at+r*w+j],data[at+n-(r+1)*w+j]);}
 need(fwrite'''
    if source.count(old)!=1 or source.count(block)!=1:
        raise RuntimeError('unexpected outcome reader')
    return source.replace(old,new).replace(block,reverse)


def build(folder,work,key,zpaq,dest):
    entries = files(folder)
    _,layout,params = next(v for v in layouts(entries) if v[0]==key)
    x = b''.join(y for _,y in transform(layout,params))
    witness.require((work/key/"input").read_bytes()==x)
    native = (work/key/"local").read_bytes()
    archive = envelope(layout,params,[native])
    dest.mkdir()
    src = dest/'src'
    src.mkdir()
    (src/'c.C').write_text(reader())
    (src/'r').write_text('set -e\ng++ -std=c++17 -O3 c.C -o b\n./b d\n')
    (src/'d').write_bytes(archive)
    target = dest/'ins.zpaq'
    witness.run(src,zpaq,'a',target,'c.C','r','d','-method','50','-threads','1')
    check = dest/'check'
    check.mkdir()
    witness.run(check,zpaq,'x',target,'-threads','1')
    for name in ('c.C','r','d'):
        witness.require(witness.digest(check/name)==witness.digest(src/name))
    witness.run(check,'bash','r')
    witness.verify(check,entries)
    report = dict(layout=key,archive_bytes=target.stat().st_size,sha256=witness.digest(target),
                  exact_files=len(entries),reader_sha256=witness.digest(src/'c.C'),
                  components={k:(src/k).stat().st_size for k in ('c.C','r','d')})
    (dest/'report.json').write_text(json.dumps(report,indent=2)+'\n')


if __name__=='__main__':
    folder,work,key,zpaq,dest = sys.argv[1:]
    build(Path(folder),Path(work),key,Path(zpaq).resolve(),Path(dest).resolve())
