import copy
import subprocess
import tempfile
import unittest
from pathlib import Path

import approximate as am


class Match(unittest.TestCase):
    def test_receipt(self):
        a = am.receipt(14)
        am.check(a)
        for change in [lambda x:x['rows'].pop(),lambda x:x['screen']['rows'].pop(),
                       lambda x:x['rows'][5].update(packed=0),
                       lambda x:x['rows'][1].update(changed=0),
                       lambda x:x.update(index=2),lambda x:x['cpu'].update(total=0),
                       lambda x:x['verified'].update(output_bytes=1)]:
            b = copy.deepcopy(a)
            change(b)
            with self.assertRaises(ValueError):
                am.check(b)

    def test_edit_votes(self):
        source = r'''
#include <cassert>
int pos=30,anchor=1,support=6,bpos=0,c0=1,ptr=1,len=0,res=6;
struct Bytes {
    unsigned char x[32]={};
    int operator[](int j){assert(j>=0 && j<pos);return x[j];}
    int operator()(int i){return (*this)[pos-i];}
}buf;
#include "approximate.h"
int main(){
    buf.x[1]=1;buf.x[2]=2;buf.x[3]=130;buf.x[4]=4;
    buf.x[28]=1;buf.x[29]=7;
    assert(matchVote(3,6)==1 && matchVote(6,6)==1);
    assert(matchVote(3,8)==-1);
    buf.x[28]=9;buf.x[29]=1;
    assert(matchVote(4,6)==0 && matchVote(6,6)==0);
    buf.x[28]=1;buf.x[29]=130;
    assert(matchVote(5,6)==0 && matchVote(6,6)==0);
    bpos=2;c0=5;
    assert(matchVote(1,6)==0);
    c0=7;
    assert(matchVote(1,6)==-1 && matchVote(2,6)==0);
    len=1;
    assert(matchVote(2,6)==-1);
    anchor=pos-3;
    assert(matchVote(6,6)==-1);
    for(unsigned p=0;p<4096;p++){
        for(int s=3;s<=11;s+=2){
            assert(adjustMatch(p,-1,s)==p);
            assert(adjustMatch(p,0,s)<=p);
            assert(adjustMatch(p,1,s)>=p && adjustMatch(p,1,s)<4096);
        }
        assert(adjustMatch(p,0,11)==p && adjustMatch(p,1,11)==p);
    }
}
'''
        with tempfile.TemporaryDirectory() as tmp:
            test = Path(tmp)/'test'
            subprocess.run(['g++','-O2','-I',am.HERE,'-xc++','-','-o',test],
                           input=source,text=True,check=True)
            subprocess.run([test],check=True,cwd=tmp)
