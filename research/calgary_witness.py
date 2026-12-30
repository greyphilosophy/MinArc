"""Reproduce the 511909 comparison. Accept trusted local inputs only."""
from pathlib import Path
import hashlib, json, subprocess as sp, sys, tempfile
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
import calgary_outcomes as co

ORDER='book1 book2 paper1 paper2 news bib trans progc progp progl obj1 obj2 geo pic'.split()
CHAMP='341b193bb986db06e0fdd78001362c09d5511cc7a1aee378f8907e9d937c7b02'
BASE='549065a18463e20dbf37f83eb9531f2ce3e52650629df2e2bbc7328fab2305bb'
def digest(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def require(ok):
    if not ok: raise ValueError('witness verification failed')
def run(root,*args):
    sp.run(args,cwd=root,check=True)

def decoder():
    # Assemble just the one-member outcome reader. Preserve all MFD/MNA5 bytes.
    base=ROOT/'core'
    main=(base/'outcome/main.cpp').read_text().split('// Joint logistic fit')[0]
    for name in ['../codec.h','experts.h','refine.h','adapt.h','count.h','switch.h']:
        src=(base/'outcome'/name).read_text().replace('#pragma once','')
        if name=='switch.h':
            src=src[:src.index('struct Grid')]+src[src.index('struct Reader'):]
        main=main.replace('#include "'+name+'"',src)
    # Keep the original OCSW-only source identical, without optional OCRA code.
    import re
    main=main.replace('#define MINARC_ALPHA\n#include "alphabet.h"\n','')
    for header in ('derived.h','derived_grid.h'):
        main=main.replace(f'#include "{header}"\n','')
    main=main.replace('#include "alpha_grid.h"\n','')
    main=re.sub(r'#ifdef MINARC_ALPHA\n([^#]*)#else\n([^#]*)#endif\n', r'\2',main)
    main=re.sub(r'#ifdef MINARC_ALPHA\n[^#]*#endif\n','',main)
    main=main.replace('#include <zlib.h>','')
    return '/*\n'+(ROOT/'LICENSE').read_text()+'*/\n'+main+r"""
int main(int argc,char**argv)try{
 if(argc!=2)return 1;
 ifstream f(argv[1],ios::binary);
 auto need=[](bool x){if(!x)throw runtime_error("bad package");};
 auto check=[](const B *p,U n){U x=~0u;while(n--){x^=*p++;
 for(int k=8;k--;)x=(x>>1)^(0xedb88320u&-(x&1));}return ~x;};
 need(rd(f)==0x3144464d && f.get()==14 && f.get()==0);
 map<string,U> names;vector<string> order;W total=0;
 for(int j=0;j<14;j++){
   int l=f.get();need(l>0);string s(l,' ');f.read(s.data(),l);
   for(unsigned char c:s)need(isalnum(c));
   need(!names.count(s));total+=names[s]=rd(f);order.push_back(s);
 }
 need(total>0 && total<=block);
 U directory=f.tellg();f.seekg(0);vector<B> manifest(directory);
 f.read((char*)manifest.data(),directory);need(rd(f)==check(manifest.data(),directory));
 need(rd(f)==0x35414e4d && rd(f)==total && !rd(f) && rd(f)>=total);
 f.ignore(32);need(rd(f)==total);U size=rd(f);f.ignore(32);
 need(size<=block+1 && rd(f)==0x5753434f && rd(f)==total);
 U crc=rd(f);initialize();cfg.read(f,total);mask=cfg.m;
 options=f.get();U id=f.get();
 need(mask==NUMERIC && cfg.flags==7 && options==31 && id<std::size(widths));
 reader.width=widths[id];AC a;
 a.b.v.assign(istreambuf_iterator<char>(f),{});
 need(a.b.v.size()+27+(total+32767)/32768==size);
 vector<B> data(total+pad);process<true>(data,a);reader.finish(a);
 need(check(data.data()+pad,total)==crc);U at=pad;
 for(auto&s:order){auto file=fopen(s.c_str(),"wbx");need(file);
 U n=names[s];need(fwrite(data.data()+at,1,n,file)==n && !fclose(file));at+=n;}
 return 0;
}catch(...){return 1;}
"""

def five_reader(core):
    """Adapt the user's original Five study reader to the same one-file envelope."""
    import re
    def expand(name):
        txt=(core/name).read_text().replace('#pragma once','')
        return re.sub(r'#include "([A-Za-z_0-9]+[.]h)"',lambda m:expand(m[1]),txt)
    txt=expand('eight.cpp').replace('#include <zlib.h>','')
    head,main=txt.split('int main(int argc,char**argv)try{')
    common=decoder().split('int main(int argc,char**argv)try{')[1]
    envelope=common.split(' need(size<=block+1')[0].replace('0x35414e4d','0x31414e4d')
    read=main[main.index('    options=31;'):main.index('    cout.write')]
    read=read[:read.index('        ifstream in')]+"""
        string bytesIn(istreambuf_iterator<char>(f),{});
        need(bytesIn.size()==size);
        istringstream in(bytesIn);
"""+read[read.index('        char sig'):].replace('crc32(0,copy.data()+pad,n)','check(copy.data()+pad,n)')
    return head+'int main(int argc,char**argv)try{'+envelope+"""
    argc=3;
""" +read+"""
    need(n==total);U at=pad;
    for(auto&s:order){auto file=fopen(s.c_str(),"wbx");need(file);
    U n=names[s];need(fwrite(result.data()+at,1,n,file)==n && !fclose(file));at+=n;}
    return 0;
}catch(...){return 1;}
"""

def folder(entries,pkt):
    raw=b''.join(d for _,d in entries)
    return (co.table(entries)+co.minarc.HEADER.pack(b'MNA5',len(raw),8<<20,co.sha(raw))+
            co.minarc.FRAME.pack(len(raw),len(pkt),co.sha(pkt))+pkt)

def verify(dst,entries):
    for name,data in entries: require((dst/name).read_bytes()==data)

def package(dst,archive,zpaq,entries,five=None):
    src=dst/'src';src.mkdir()
    (src/'c.C').write_text(five_reader(five) if five else decoder())
    extra=' -ffp-contract=off' if five else ''
    (src/'r').write_text(f'set -e\ng++ -std=c++17 -O3{extra} c.C -o b\n./b d\n')
    (src/'d').write_bytes(archive)
    target=dst/'minarc.zpaq'
    run(src,zpaq,'a',target,'c.C','r','d','-method','50','-threads','1')
    clean=dst/'check';clean.mkdir()
    run(clean,zpaq,'x',target,'-threads','1')
    for name in ('c.C','r','d'):require(digest(clean/name)==digest(src/name))
    run(clean,'bash','r')
    verify(clean,entries)
    return dict(archive=target.stat().st_size,sha256=digest(target),
                components={p.name:p.stat().st_size for p in src.iterdir()})

def main():
    action,corpus,input_file,zpaq,dest=sys.argv[1:]
    data={p.name:p.read_bytes() for p in Path(corpus).iterdir()}
    require(set(data)==set(ORDER) and co.sha(b''.join(data[k] for k in sorted(data))).hex()==co.CORPUS)
    dst=Path(dest).resolve();dst.mkdir()
    src=Path(input_file).resolve()
    zpaq=str(Path(zpaq).resolve())
    if action=='champion':
        require(digest(src)==CHAMP)
        run(dst,zpaq,'x',src,'-threads','1')
        run(dst,'bash','r')
        verify(dst,data.items())
        print('Champion matches all 14 files')
        return
    if action=='five':
        archive=src/'archives/calgary-f42.mfd'
        require(digest(archive)=='439089eefae59e8cf89a0ee13e7d6d39b8363391703c9551e4ea71d0e2e18b3c')
        result=package(dst,archive.read_bytes(),zpaq,data.items(),src/'core')
        (dst/'report.json').write_text(json.dumps(result,indent=2)+'\n')
        print(result)
        return
    require(digest(src)==BASE)
    if action=='baseline':
        archive=src.read_bytes()
    elif action=='order':
        entries=[(k,data[k]) for k in ORDER]
        (dst/'raw').write_bytes(b''.join(v for _,v in entries))
        run(dst,ROOT/'core/outcomes','encode','raw','ocm','adaptive','local')
        archive=folder(entries,(dst/'local').read_bytes())
    else: raise ValueError('choose baseline, order or champion')
    result=package(dst,archive,zpaq,data.items())
    result['folder_bytes']=len(archive)
    result['folder_sha256']=co.sha(archive).hex()
    (dst/'report.json').write_text(json.dumps(result,indent=2)+'\n')
    print(result)

if __name__=='__main__': main()
