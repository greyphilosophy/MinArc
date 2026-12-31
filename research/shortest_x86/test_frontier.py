import copy
import json
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

import frontier as f


class Frontier(unittest.TestCase):
    def test_prices(self):
        old=f.prior()
        for stage in range(1,11):
            data=f.receipt(stage)
            f.validate_replay(data)
            self.assertEqual(len(f.validate_price(data,old,stage)),len(f.keys(stage)))
            self.assertLessEqual(data['winner']['total'],old['winner']['total'])
            old=data

    def test_grid_tampering(self):
        data=f.receipt(2)
        old=f.receipt(1)
        for action in [
            lambda d: d['rows'].pop(),
            lambda d: d['rows'].reverse(),
            lambda d: d['rows'][0].update(sha256='00'*32),
            lambda d: d['rows'][1]['key'].reverse(),
            lambda d: d['rows'][1]['price'].update(bootstrap=0),
            lambda d: d['rows'][1].update(main=-1),
            lambda d: d.update(signals='00'*32),
            lambda d: d.update(index=0),
            lambda d: d['prepare']['input'].update(trace='00'*32),
        ]:
            bad=copy.deepcopy(data)
            action(bad)
            with self.assertRaises(ValueError):
                f.validate_price(bad,old,2)

    def test_packet_reuse(self):
        headers=bytes(f.EXTRA)
        packet=headers+b'geo'+b'main'+bytes(5702)+b'pic'
        image=b'reader'+packet[f.EXTRA:]
        row=dict(geo=3,main=4,pic=3,total=len(image),sha256=f.r.digest(image),
                 packet=f.r.digest(packet))
        self.assertEqual(f.split_incumbent(image,row,headers),(headers+b'geo',b'main',b'pic'))
        with self.assertRaises(ValueError):
            f.split_incumbent(image+b'x',row,headers)
        with self.assertRaises(ValueError):
            f.split_incumbent(image,row,headers[:-1]+b'x')

    def test_fixed_inner(self):
        data=f.receipt(8)
        data['rows'][2]['inner']='0'*64
        with self.assertRaises(ValueError):
            f.validate_price(data,f.receipt(7),8)

    def test_replay_tampering(self):
        for field in ('total','sha256','output_sha256','output_bytes'):
            data=f.receipt(1)
            data['winner'][field]=0
            with self.assertRaises(ValueError):
                f.validate_replay(data)
        data=f.receipt(1)
        data['cpu']['total']=0
        with self.assertRaises(ValueError):
            f.validate_replay(data)

    def test_capture(self):
        data=json.loads((f.HERE/'signals.json').read_text())
        self.assertEqual(data['signals'],f.SIGNALS)
        self.assertEqual(data['input']['trace'],f.r.TRACE)
        self.assertEqual(data['verified']['output_sha256'],f.prior()['winner']['output_sha256'])
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            (root/'base').mkdir()
            (root/'base'/'signals').write_bytes(b'truncated')
            with self.assertRaises(ValueError):
                f.verify_signals(root/'search')

    def test_rivals(self):
        rows=json.loads((f.HERE/'rivals.json').read_text())
        self.assertEqual(rows[0]['elf'],574462)
        for row in rows[1:]:
            for which in ('elf','archive'):
                self.assertEqual(row[which],row[which+'_remainder']+row['shared_suffix'])

    @unittest.skipUnless(shutil.which('g++'),'requires g++')
    def test_readers(self):
        # A byte-by-byte trie invariant and a nonuniform synthetic picture
        # exercise both the high and low ends of the orientation loops.
        code=r"""
#include <initializer_list>
#include <cassert>
#include <cstring>
#define PPM_DEPTH 4
#define PPM_ESCAPE 1
#define PPM_UPDATE 1
#include "backoff.h"
#define RASTER_DIRECTION 3
#define RASTER_MODE 2
#define MINARC_MULTISCALE
#define MINARC_WIDE_RASTER
#define PATCH_ROWS 8
#define PATCH_CHAIN 256
#define PATCH_UNIT 3
#include "patch.h"
#include "../../core/sfx/raster.h"
int main(){
    backoff::Model m{};
    assert(m.forecast()==2048);
    for(unsigned i=0;i<1024;i++){
        for(int k=7;k>=0;k--){
            assert(m.forecast()<4096);
            m.learn((i>>k)&1);
        }
        assert(m.prefix==1 && m.used<=(i+1)*5);
    }
    unsigned char data[864],copy[864];
    for(int i=0;i<864;i++)data[i]=copy[i]=i*17+i/11;
    raster::orient(data,864,216);
    assert(std::memcmp(data,copy,864));
    raster::orient(data,864,216);
    assert(!std::memcmp(data,copy,864));
    auto window=[](unsigned lag){return lag&65535;};
    int vote,gap;
    assert(!patch::predict(window,1728,0,0,0,vote,gap));
    assert(patch::predict(window,1728,1,1,1,vote,gap));
    assert(vote==0 && gap==0);
    patch::learn(1);
    assert(patch::predict(window,1728,1,1,1,vote,gap));
    assert(vote>0 && gap>0);
}
"""
        with tempfile.TemporaryDirectory() as tmp:
            exe=Path(tmp)/'test'
            subprocess.run(['g++','-std=gnu++17','-O2','-I',f.HERE,'-x','c++','-','-o',exe],
                           input=code,text=True,check=True)
            subprocess.run([exe],check=True)

    @unittest.skipUnless(shutil.which('lean'),'requires Lean')
    def test_proof(self):
        f.prove(f.receipt(10))


if __name__=='__main__':
    unittest.main()
