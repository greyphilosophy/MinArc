import subprocess
import tempfile
import unittest
from pathlib import Path

from ..suffix.screen import HERE
from . import audit
from .storage import measure
from .model import MENU, PARTS, generate


class FiveTests(unittest.TestCase):
    def test_menu(self):
        self.assertEqual(list(MENU.values()),[(),*((x,) for x in PARTS),PARTS])
        rows = audit.candidates(audit.read('grid'))
        self.assertEqual(len(rows),28)
        self.assertEqual(audit.verify(),min(rows,key=lambda x:x['total']))
        self.assertTrue(all(x>0 for x in audit.ledger().values()))

    def test_storage(self):
        self.assertEqual(measure()["sizes"],audit.read("storage")["sizes"])

    def test_bad_evidence(self):
        for key,value in [('packed',0),('key',0),('total',1)]:
            g = audit.read('grid')
            g['joint']['repack']['rows'][1][key] = value
            with self.assertRaises(ValueError):
                audit.candidates(g)
        g = audit.read('grid')
        g['seed']['repack']['sources'][0] = '0'*64
        with self.assertRaises(ValueError):
            audit.candidates(g)

    def test_joint(self):
        # Directly exercise the generated lexical, byte and memory updates.
        src,trie = generate('joint')
        harness = (HERE/'probe.cpp').read_text().split('int main(')[0]+r"""
int main(){
    static Expert e{};
    static_assert(Expert::Heads==4 && Expert::Span==16);
    static_assert(Expert::Channels==21);
    e.thought.v[0]=.5f;
    e.observeWord('a'); e.observeWord(' ');
    assert(e.vocab[1].weights.v[0]==.125f);
    e.state.v[0]=.75f;
    e.retrieve();
    assert(e.query.x[0]>=126 && !e.recent[0][0].time);
    e.bitNode=128;
    e.position=65535;
    e.outputs[128].v[0]=.5f;
    for(int j=0;j<8;j++)e.past[j].v[0]=.25f;
    e.keys[0][0]=777;
    e.observe(1);
    assert(e.recent[0][0].next==1 && e.recent[0][0].time==65536);
    assert(e.second[128].v[0]==.25f*.25f/64);
    assert(e.inputRows[777].v[0]>0);
    assert(e.past[7].v[0]==.75f && e.delta.v[0]==0);
    for(int i=1;i<4;i++)assert(e.state.v[i*16]!=e.state.v[0]);
}
"""
        with tempfile.TemporaryDirectory() as d:
            w = Path(d)
            (w/'adaptive_expert.h').write_text(src)
            (w/'backoff.h').write_text(trie)
            (w/'check.cpp').write_text(harness)
            subprocess.run(['g++','-O2','check.cpp','-o','check'],cwd=w,check=True)
            subprocess.run([w/'check'],cwd=w,check=True)
