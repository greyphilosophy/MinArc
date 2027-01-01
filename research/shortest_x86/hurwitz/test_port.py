import unittest
from . import neural
from optimization import hurwitz as codec


class Port(unittest.TestCase):
    def test_selector(self):
        old=b'12345'
        self.assertIs(codec.select(old,[b'abcde',b'longer']),old)
        self.assertEqual(codec.select(old,[b'1234',b'123']),b'123')

    def test_roundtrip(self):
        raw=bytes(range(256))*3+b'word words '*128+b'\0'*280
        for mode in codec.MODES:
            packet=codec.encode(raw,mode)
            self.assertEqual(codec.decode(packet,len(raw)),raw)
            for bad in (packet[:-1],packet+b'x',packet[:1]+b'\0'+packet[2:]):
                with self.assertRaises(ValueError):
                    codec.decode(bad,len(raw))

    def test_port(self):
        for mode in neural.MODES:
            header=neural.header(mode)
            self.assertIn('predict15',header)
            self.assertIn('learn15',header)

    def test_general_archive(self):
        import minarc
        from pathlib import Path
        from tempfile import TemporaryDirectory
        with TemporaryDirectory() as tmp:
            w=Path(tmp)
            src,old,new,dst=[w/x for x in ('source','old','new','decoded')]
            src.write_bytes(b'abc'*25)
            minarc.pack(src,old,w,minarc.MIB,())
            self.assertEqual(minarc.pack(src,new,w,minarc.MIB,(),hurwitz=True),'MNAC')
            self.assertLess(new.stat().st_size,old.stat().st_size)
            minarc.recover(new,dst,w,())
            self.assertEqual(dst.read_bytes(),src.read_bytes())
            new.write_bytes(b'MNAB'+new.read_bytes()[4:])
            with self.assertRaisesRegex(ValueError,'Hurwitz revision'):
                minarc.recover(new,dst,w,())

    def test_evidence(self):
        import json
        from . import native
        from .search import HERE, tables
        import minarc
        self.assertEqual(minarc.HEADER.size,48)
        self.assertEqual(minarc.FRAME.size,40)
        self.assertEqual((minarc.CORE/'hurwitz/tables.h').read_text(),tables())
        rows=json.loads((HERE/'neural.json').read_text())['rows']
        self.assertEqual([r['mode'] for r in rows],[0,*neural.MODES])
        self.assertEqual(neural.MODES,codec.MODES)
        self.assertEqual(rows[0]['sha'],neural.CONTROL)
        self.assertEqual(rows[3]['sha'],native.PIN)
        proof=''.join((HERE/'Port.lean').read_text().split())
        terms=[]
        for row in rows:
            self.assertEqual(row['fixed'],61369)
            self.assertEqual(row['total'],61369+row['main']+row['packed'])
            self.assertEqual(sum(g['coded'] for g in row['groups']),18014432)
            terms.append("({mode},{main},{packed})".format(**row))
        self.assertIn('['+','.join(terms)+']',proof)

    def test_compiled_neural(self):
        from tempfile import TemporaryDirectory
        from pathlib import Path
        import subprocess
        with TemporaryDirectory() as tmp:
            exe=Path(tmp)/'check'
            for mode in neural.MODES:
                src=neural.header(mode)+"""
int main(){
    for(unsigned i=0;i<16384;++i){
        unsigned p=(i*1237)&32767;
        if(i%3==0) p=0; else if(i%3==1) p=32767;
        unsigned adjusted=bf::predict15(p);
        if(adjusted>32767 || ((p==0 || p==32767) && adjusted!=p)) return 2;
        bf::learn15((i^(i>>4))&1);
    }
    return bf::index_!=2048 || bf::node_!=1;
}
"""
                subprocess.run(['g++','-O2','-x','c++','-','-o',exe],input=src.encode(),check=True)
                subprocess.run([exe],check=True)
