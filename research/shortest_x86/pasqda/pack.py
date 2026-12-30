import re

def pack(s):
    decl='Counter::E Counter::t[]='
    before,rest=s.split(decl)
    table,after=rest.split(';',1)
    rows=[r.split(',') for r in re.findall(r'{([^{}]+)}',table)]
    codes={'au':0,'bu':1,'cu':2,'du':3}
    data=[]
    for r in rows:
        a,b,c,d,e,f=map(int,r[:6])
        x=codes[r[6].strip()]
        y=codes[r[7].strip()]
        if not (0<=a<1024 and 0<=b<1024):
            raise ValueError('count overflow')
        data.extend([a&255,b&255,c,d,e,f,(a>>8)|((b>>8)<<2)|(x<<4)|(y<<6)])
    if len(data)!=1792 or any(not 0<=b<=255 for b in data):
        raise ValueError('counter layout')
    before=before.replace('static E t[];', 'public: static E t[];')
    s=before+'Counter::E Counter::t[256]; static const U8 packed[]={'+','.join(map(str,data))+'};'+after
    left,rest=s.split('char* di[225]=')
    words,right=rest.split(';',1)
    ws=re.findall(r'"([^"]*)"',words)
    if len(ws)!=223 or not all(w.isalpha() for w in ws):
        raise ValueError('dictionary layout')
    return left+'char* di[225]; static char words[]="'+'\\0'.join(ws)+'";'+right+'''
static void unpack(){
    const U32 probs[]={au,bu,cu,du};
    const U8*p=packed;
    for(auto &r:Counter::t){
        int h=p[6];
        r.n0=p[0]+256*(h&3); r.n1=p[1]+256*((h>>2)&3);
        r.s00=p[2];r.s01=p[3];r.s10=p[4];r.s11=p[5];
        r.p0=probs[(h>>4)&3];r.p1=probs[h>>6];p+=7;
    }
    char*q=words;
    for(int i=1;i<=223;i++){di[i]=q;while(*q++);}
}
'''
