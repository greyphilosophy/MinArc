import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parent


class SFX(unittest.TestCase):
    def invoke(self, *args, ok=True):
        p = subprocess.run([sys.executable, ROOT/'minarc.py', 'sfx', *args],
                           capture_output=True, cwd=self.tmp)
        self.assertEqual(p.returncode == 0, ok, p.stderr[-600:])
        if ok:
            return json.loads(p.stdout)

    def setUp(self):
        td = tempfile.TemporaryDirectory()
        self.addCleanup(td.cleanup)
        self.tmp = Path(td.name)

    def test_selection(self):
        from optimization.sfx import choose
        self.assertEqual(choose([5, 6]), 0)
        self.assertEqual(choose([5, 5]), 0)
        self.assertEqual(choose([5, 4]), 1)
        with self.assertRaises(ValueError):
            choose([])

    def test_standalone(self):
        for i, data in enumerate([b'', b'a', b'xyz'*1400 + b'xy',
                                  hashlib.shake_256(b'test').digest(1024),
                                  (bytes(range(80))+b'abc')*70+b'z']):
            with self.subTest(i=i):
                src, exe = self.tmp/'input', self.tmp/f'out {i}'
                src.write_bytes(data)
                r = self.invoke(src, exe)
                src.unlink()
                self.assertEqual(exe.read_bytes()[:4], b'\x7fELF')
                self.assertEqual(subprocess.check_output([exe], cwd='/', env={}), data)
                self.assertEqual(exe.stat().st_size, min(c['bytes'] for c in r['candidates']))
                self.assertEqual(r['output_sha256'], hashlib.sha256(exe.read_bytes()).hexdigest())
                self.assertEqual(sum(c['name']==r['winner'] for c in r['candidates']), 1)
                if i==2:
                    self.assertEqual(r['winner'], 'period')
                if i==3:
                    self.assertEqual(r['winner'], 'literal')

    def test_verify(self):
        src, exe = self.tmp/'in', self.tmp/'out'
        src.write_bytes(b'Hello world!'*200)
        self.invoke(src, exe)
        self.invoke(src, exe, ok=False)
        self.invoke(src, exe, '--verify')
        exe.write_bytes(b'wrong')
        self.invoke(src, exe, '--verify', ok=False)
        self.assertEqual(exe.read_bytes(), b'wrong')

    def test_lean(self):
        src, exe = self.tmp/'input', self.tmp/'image'
        src.write_bytes(b'certificate'*430)
        result = self.invoke(src, exe, '--lean')
        self.assertTrue(result['lean_checked'])
        self.assertEqual(len(result['candidates']), 12)
        self.assertTrue(all(c['bytes']==c['reader']+c['payload'] for c in result['candidates']))

    def test_native_readers(self):
        from optimization import sfx
        import minarc
        data = b'abc123 one two three\n'*200
        for packet in minarc.outcomes(data,self.tmp,True):
            (self.tmp/'payload').write_bytes(packet)
            sfx.native(self.tmp)
            self.assertEqual(subprocess.check_output([self.tmp/'image'],env={}), data)

    def test_shortest_parse(self):
        # Independent exhaustive oracle, including copies with length > distance.
        from optimization import sfx
        sfx.tool(self.tmp, 'gcc', '-O2', sfx.BASE/'encode.c', '-o', 'encode')
        for x in [b'a'*140, b'abababa', b'abcabcbcacac', bytes(range(129))]:
            costs = [0]
            for end in range(1,len(x)+1):
                best = min(costs[end-k]+1+k for k in range(1,min(end,128)+1))
                for k in range(3,min(end,130)+1):
                    at = end-k
                    if x.find(x[at:end],0,end-1)>=0:
                        best = min(best, costs[at]+3)
                costs.append(best)
            encoded = sfx.tool(self.tmp,'./encode',str(len(x)),'lz','0',data=x)
            self.assertEqual(len(encoded), costs[-1])

    def test_compact_switch(self):
        from optimization import sfx
        import minarc
        data = bytes(range(256))*65+b'end'
        packet = minarc.outcomes(data,self.tmp,True)[-1]
        stream, flags = sfx.compact_switch(packet,len(data))
        self.assertEqual(len(stream)+16,len(packet))
        (self.tmp/'payload').write_bytes(stream)
        sfx.tiny(self.tmp,len(data),flags)
        exe = self.tmp/'image'
        self.assertLess(exe.stat().st_size-len(stream), 32768)
        self.assertEqual(subprocess.check_output([exe],env={},cwd='/'),data)
        for at in (0,4,12,13,24,25+(len(data)+32767)//32768,26+(len(data)+32767)//32768):
            broken = bytearray(packet)
            broken[at]=255
            with self.assertRaises(ValueError):
                sfx.compact_switch(broken,len(data))

    def test_regions(self):
        src, exe, lengths = self.tmp/'in', self.tmp/'out', self.tmp/'sizes'
        src.write_bytes(b'a'*64+b'xyz'*56)
        lengths.write_text('[64,169]')
        self.invoke(src, exe, '--regions', lengths, ok=False)
        lengths.write_text('[64,168]')
        r = self.invoke(src, exe, '--regions', lengths, '--lean')
        self.assertEqual(len(r['candidates']), 16)
        self.assertTrue(r['lean_checked'])
        self.assertEqual(r['output_bytes'], min(c['bytes'] for c in r['candidates']))
        self.assertEqual(subprocess.check_output([exe], cwd='/', env={}), src.read_bytes())

    def test_causal(self):
        src, exe = self.tmp/'in', self.tmp/'out'
        src.write_bytes((b'one two\nthree four  \n'+bytes(range(38)))*24)
        r = self.invoke(src, exe, '--causal', '--lean')
        self.assertEqual(len(r['candidates']), 21)
        self.assertEqual(r['profile'], 'linux-x86_64-causal-v4')
        self.assertTrue(r['lean_checked'])
        self.assertGreater(r['candidates'][-1]['side_bytes'], 4)
        self.assertEqual(subprocess.check_output([exe], cwd='/', env={}), src.read_bytes())

    def test_guild_default(self):
        import random
        rng = random.Random(73021)
        columns = [(rng.randbytes(p)*64)[:1024] for p in (17,23,31,37,43,47,53,59)]
        raw = bytes(x for row in zip(*columns) for x in row) + b'tail'
        src, exe = self.tmp/'in', self.tmp/'out'
        src.write_bytes(raw)
        report = self.invoke(src, exe, '--lean')
        rows = report['candidates']
        self.assertEqual([r['name'] for r in rows[-3:]],
                         ['guildLz', 'guildOrder0', 'guildOrder1'])
        self.assertLess(exe.stat().st_size, min(r['bytes'] for r in rows[:-3]))
        self.assertTrue(all(r['bytes'] == r['reader']+r['payload'] for r in rows))
        self.assertEqual(self.invoke(src, exe, '--verify')['output_sha256'],
                         report['output_sha256'])
        src.unlink()
        self.assertEqual(subprocess.check_output([exe], cwd='/', env={}), raw)

    def test_guild_inverse_programs(self):
        from optimization import guild_codec as guild, sfx
        from optimization.optimizer import simplify_guild
        raw = hashlib.shake_256(b'Guild replay').digest(2*8192 + 33)
        sfx.tool(self.tmp, 'gcc', '-O3', sfx.BASE/'encode.c', '-o', 'encode')
        programs = {simplify_guild(p) for p in guild.PROGRAMS if p}
        programs.update('2'*n for n in range(1, 14))
        for program in sorted(programs):
            with self.subTest(program=program):
                encoded = guild.run(raw, program)
                packet = sfx.tool(self.tmp, './encode', str(len(raw)), '0', '0', data=encoded)
                (self.tmp/'payload').write_bytes(packet)
                sfx.tiny(self.tmp, len(raw), ['-DMASK=0', '-DDELTA=0', *sfx.guild_flags(program)])
                self.assertEqual(sfx.tool(self.tmp, './image'), raw)
        with self.assertRaises(ValueError):
            sfx.guild_flags('!')

    def test_guild_retains_old_winner(self):
        src, exe = self.tmp/'input', self.tmp/'out'
        src.write_bytes(b'xy'*4096)
        report = self.invoke(src, exe)
        self.assertEqual(report['winner'], 'period')
        self.assertEqual(report['output_sha256'], report['candidates'][1]['sha256'])
