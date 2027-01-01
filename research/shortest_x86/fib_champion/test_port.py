import unittest
from .port import select


class FibChampion(unittest.TestCase):
    def test_retain(self):
        for n in (99,100,101):
            self.assertEqual(select([100,n]), (min(100,n),int(n<100)))

    def test_vote(self):
        import subprocess
        import tempfile
        from pathlib import Path
        from .port import HERE
        src = """
#include <cassert>
#include "../joint_windows/router.h"
#include "vote.h"
template<bool product> void check(){
    FibVote<2,true,product> v{};
    assert(v.predict(100)==100);
    v.learn(1,false);
    assert(v.predict(100)==125);
    v.learn(1,true);
    assert(v.predict(100)==125);
    v.learn(0,true);
    assert(v.predict(100)==100);
    v.learn(0,false);
    assert(v.predict(100)==100);
    FibVote<2,false,product> sharp{};
    for(unsigned i=0;i<32768;i++){
        sharp.switchNext=true;
        unsigned q=sharp.predict(i);
        assert(q<32768 && (i<16384?q<=i:q>=i));
    }
}
int main(){check<true>();check<false>();}
"""
        with tempfile.TemporaryDirectory() as td:
            exe = Path(td)/'votes'
            subprocess.run(['g++','-I',HERE,'-x','c++','-','-o',exe],
                           input=src,text=True,check=True)
            subprocess.run([exe],check=True)

    def test_ledger(self):
        import json
        from .port import HERE, check
        read = lambda: json.loads((HERE/'results.json').read_text())
        report = check(read())
        self.assertLessEqual(report['minimum'],569173)
        for edit in (lambda d:d['rows'].pop(),
                     lambda d:d['rows'][0].update(packed=1),
                     lambda d:d['rows'].reverse(),
                     lambda d:d['native'].update(exact=False),
                     lambda d:d['control'].update(status=-9)):
            data = read()
            edit(data)
            with self.assertRaises(ValueError):
                check(data)
