"""Translation validation of the live arithmetic coder paths. See README.md."""
from pathlib import Path
import ctypes as C
import copy
import hashlib
import ast
import sys
import re
import subprocess
import tempfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
ENC, DEC = ('_ZN2AC4codeILb%dEEEjjj' % i for i in range(2))
EMIT, FIN, END = '_ZN2AC4emitEj', '_ZN2AC6finishEv', '_ZN2AC9check_endEv'
GET, PUT = '_ZN4Bits3getEi', '_ZN4Bits3putEji'
Q = 1 << 30
if not __debug__:
    raise RuntimeError("Checks require assertions")

def load(obj):
    raw = subprocess.check_output(['objdump','-drw','-Mintel',obj],text=True)
    funcs = {}
    current = None
    for line in raw.splitlines():
        if m := re.fullmatch(r'[0-9a-f]+ <([^>]+)>:',line):
            current = funcs.setdefault(m[1],{})
        elif current is not None and (m := re.match(r'^\s*([0-9a-f]+):\t([^\t]+)\t([^\t]+)',line)):
            pc = int(m[1],16)
            data = bytes.fromhex(m[2])
            asm = m[3].split(' <')[0].split(None,1)
            reloc = line.split('\t')[-1] if 'R_X86_64_' in line else ''
            current[pc] = (data,asm[0],asm[1] if len(asm)>1 else '',reloc)
    return funcs

# Bitvector formula constructors. All registers use 64-bit storage.
def k(n,w=64): return f'(_ bv{n%(1<<w)} {w})'
def lo(x,w=32): return f'((_ extract {w-1} 0) {x})' if w!=64 else x
def zx(x,w=32): return f'((_ zero_extend {64-w}) {x})' if w!=64 else x
def op(f,x,y): return f'({f} {x} {y})'
def eq(x,y): return op('=',x,y)
def neg(x): return f'(not {x})'
def both(*xs): return '(and '+' '.join(xs)+')'
def plus(x,y): return op('bvadd',x,y)
def sub(x,y): return op('bvsub',x,y)
def band(x,y): return op('bvand',x,y)
def bit(x): return f'(ite {x} {k(1)} {k(0)})'
def low(x): return zx(lo(x))
def times(x,y): return op('bvmul',x,y)
def shr(x,n): return op('bvlshr',x,k(n))
def lt(x,y): return op('bvult',x,y)
def inc(x): return plus(x,k(1))

Z = C.CDLL('libz3.so.4')
def ffi(name, result, *args):
    f = getattr(Z,'Z3_'+name)
    f.restype, f.argtypes = result, args
    return f
P = C.c_void_p
cfg = ffi('mk_config',P)()
ctx = ffi('mk_context',P,P)(cfg)
evaluate = ffi('eval_smtlib2_string',C.c_char_p,P,C.c_char_p)
symbols = 'l h p x b z m inputBit pos size acc octet count i value answer'.split()
decls = '\n'.join(f'(declare-const {v} (_ BitVec 64))' for v in symbols)
assert evaluate(ctx,('(set-option :timeout 15000)\n'+decls).encode()) == b''
tests = 0
def prove(name,pre,*claims):
    global tests
    query = f'(push) (assert {pre}) (assert {neg(both(*claims))}) (check-sat) (pop)'
    status = evaluate(ctx,query.encode()).strip()
    if status != b'unsat':
        raise AssertionError((name,status))
    tests += 1

aliases = {f'e{a}':('r'+a,32) for a in ('ax','bx','cx','dx','si','di','bp')}
aliases.update({f'r{j}d':(f'r{j}',32) for j in range(8,16)})
aliases.update(al=('rax',8),bl=('rbx',8),cl=('rcx',8),r13b=('r13',8))
def reg(a): return aliases.get(a,(a,64))
def address(a): return a.split('[')[1][:-1]
def width(a):
    if '[' in a: return {'DWORD':32,'QWORD':64,'BYTE':8}[a.split()[0]]
    return reg(a)[1]

class CPU:
    def __init__(self):
        self.r = dict(rdi=k(0),rsi='p',rdx='b')
        self.mem = {0:'l',4:'h',8:'x',16:'z',24:k(0),32:'size',48:'pos'}
        self.calls, self.guards, self.obligations = [],[],[]
        self.cmp = self.sign = None
    def addr(self,a):
        v = k(0)
        for term in address(a).replace('-', '+-').split('+'):
            name,_,factor=term.partition('*')
            x = self.r[name] if name.startswith('r') else k(int(name,0))
            v = plus(v,times(x,k(int(factor)))) if factor else plus(v,x)
        return v
    def slot(self,a):
        base,_,off = address(a).partition('+')
        j = int(off or '0',0)
        self.obligations.append(eq(self.r[base],k(0)))
        return j
    def get(self,a):
        if a.startswith('0x'): return k(int(a,16))
        if '[' in a:
            j=self.slot(a)
            if j==0 and width(a)==64:
                return op('bvor',self.mem[0],times(self.mem[4],k(1<<32)))
            assert (j,width(a)) in [(0,32),(4,32),(8,32),(16,64),(24,64),(32,64),(48,64)]
            return self.mem[j]
        r,w = reg(a)
        return zx(lo(self.r[r],w),w)
    def put(self,a,x):
        w = width(a)
        x = zx(lo(x,w),w)
        if '[' in a:
            j = self.slot(a)
            assert (j,w) in [(0,32),(4,32),(8,32),(16,64),(48,64)]
            self.mem[j]=x
        else:
            r,_=reg(a)
            if w==8: x=op('bvor',band(self.r[r],k(-256)),x)
            self.r[r]=x
    def call(self,target):
        if target=='.text+0xdc':
            # R_X86_64_PC32 with addend .text+0xdc resolves to SIZE at 0xe0.
            self.r['rax']=sub(self.r['rsi'],self.r['rdi'])
            return
        assert target.endswith('-0x4')
        name = target[:-4]
        assert name in (GET,PUT,EMIT)
        self.obligations.append(eq(self.r['rdi'],k(0 if name==EMIT else 24)))
        if name==EMIT: self.emit_pending=self.mem[16]
        self.calls.append((name,self.get('esi'),self.get('edx') if name==PUT else None))
        for r in ['rax','rcx','rdx','rdi','rsi','r8','r9','r10','r11']:
            self.r.pop(r,None)
        if name==EMIT: self.mem[16]=k(0)
        if name==GET: self.r['rax']='inputBit' if self.mode==DEC else 'answer'
        self.cmp=self.sign=None
    def step(self,ins):
        data,f,args,rel=ins
        if f in ("nop","data16"): return
        a,_,b=args.partition(',')
        if f in ('push','pop') or a=='rsp':
            assert f in ('push','pop','sub','add')
            if f=='pop': self.r.pop(a,None)
            return
        if f in ('mov','movabs'): self.put(a,self.get(b)); return
        if f=='lea': self.put(a,self.addr(b)); return
        if f=='call' or (f=='jmp' and rel):
            self.call(rel); return
        if f in ('sete','setae'):
            self.put(a,bit(self.condition('je' if f=='sete' else 'jae'))); return
        if f=='cmp':
            self.cmp=(self.get(a),self.get(b)); self.sign=None; return
        if f=='xor' and a==b: y=k(0)
        else:
            u,v=self.get(a),self.get(b)
            y={'test':band,'xor':lambda x,y:op('bvxor',x,y),'add':plus,'sub':sub,
               'and':band,'shr':lambda x,y:op('bvlshr',x,y),'imul':times}[f](u,v)
        if f!='test': self.put(a,y)
        w=width(a)
        result = zx(lo(y,w),w)
        self.cmp=(result,k(0))
        self.sign=neg(eq(band(result,k(1<<(w-1))),k(0)))
    def condition(self,f):
        if f=='js':
            assert self.sign
            return self.sign
        x,y=self.cmp
        return {'je':eq(x,y),'jne':neg(eq(x,y)),'jae':neg(lt(x,y)),'ja':lt(y,x)}[f]

def walk(code,mode,cpu,start,stops):
    cpu.mode=mode
    todo=[(start,cpu,0)]
    paths=[]
    while todo:
        pc,s,n=todo.pop()
        if n and pc in stops:
            paths.append((pc,s)); continue
        assert n<100
        ins=code[mode][pc]
        raw,f,a,rel=ins
        after=pc+len(raw)
        if f=='ret' or (f=='jmp' and rel):
            if rel: s.step(ins)
            paths.append(('ret',s)); continue
        if f.startswith('j'):
            target=int(a,16)
            if f=='jmp':
                todo.append((target,s,n+1)); continue
            pred=s.condition(f)
            t=copy.deepcopy(s)
            t.guards.append(pred)
            s.guards.append(neg(pred))
            todo.append((target,t,n+1))
        else: s.step(ins)
        todo.append((after,s,n+1))
    return paths

def check(code):
    bounds=both(*(eq(low(v),v) for v in ['l','h','x','m']),neg(lt('h','l')),
                neg(lt(k(Q),'p')),lt('b',k(2)),lt('inputBit',k(2)))
    bypass=op('or',eq('p',k(0)),eq('p',k(Q)))
    isOne=eq('p',k(Q))
    for mode,head,cmp,offset in [(ENC,0xb9,0x3a,0x1c),(DEC,0xaa,0x3f,0x21)]:
        dec=mode==DEC
        base='rbx' if dec else 'r12'
        mask='r12' if dec else 'rbx'
        saved='r13' if dec else 'rbp'
        paths=walk(code,mode,CPU(),0,{cmp,0x106} if not dec else {cmp})
        assert len(paths)==(2 if dec else 3)
        for end,s in paths:
            cond=both(*s.guards)
            if end!=cmp:
                valid=eq('b',bit(isOne))
                expected=bypass if dec else both(bypass,valid if end=='ret' else neg(valid))
                claims=[eq(cond,expected),*s.obligations]
                if end=='ret': claims.append(op('=>',cond,eq(s.get('eax'),bit(isOne))))
                assert s.mem==CPU().mem and not s.calls
                prove(mode+' bypass',bounds,*claims)
                continue
            prove(mode+' interior',bounds,eq(cond,neg(bypass)),*s.obligations)
            assert s.mem==CPU().mem and not s.calls
            # Algebraically identical to the decoded common block in Lean.
            mid=low(plus(shr(times(sub(inc('h'),'l'),low(sub(k(Q),'p'))),30),'l'))
            prove(mode+' midpoint',bounds,eq(s.r['rax'],'l'),eq(s.r['rdx'],'h'),
                  eq(s.r['rcx'],mid),eq(s.r[base],k(0)))
            s.r['rcx']='m'
            s.guards=[]
            branches=walk(code,mode,s,cmp,{head})
            assert len(branches)==2
            choice=neg(lt('x','m')) if dec else eq('b',k(1))
            for stop,t in branches:
                assert stop==head and not t.calls
                lowbit=t.mem[0]=='l'
                l,h=('l',sub('m',k(1))) if lowbit else ('m','h')
                prove(mode+' narrow',both(bounds,lt('l','m'),neg(lt('h','m')),both(*t.guards)),
                      neg(choice) if lowbit else choice,eq(t.r['rax'],l),eq(t.r['rdx'],h),
                      eq(t.mem[0],l),eq(t.mem[4],h),eq(t.mem[8],'x'),eq(t.mem[16],'z'),
                      eq(t.r[saved],bit(choice)),eq(t.r[base],k(0)),
                      eq(t.r[mask],k(0x4000000040000000)),*t.obligations)
        s=CPU()
        s.r={base:k(0),mask:k(0x4000000040000000),saved:'b','rax':'l','rdx':'h'}
        paths=walk(code,mode,s,head,{head})
        assert len(paths)==3
        sign=neg(eq(band(op('bvxor','l','h'),k(1<<31)),k(0)))
        e3=both(eq(band('l',k(Q)),k(Q)),eq(band('h',k(Q)),k(0)))
        for stop,t in paths:
            claims=list(t.obligations)
            if stop=='ret':
                assert not t.calls and t.mem==CPU().mem
                prove(mode+' stop',bounds,eq(both(*t.guards),both(sign,neg(e3))),eq(t.get('eax'),'b'),*claims)
                continue
            assert stop==head
            delayed=len(t.guards)==2
            def toggle(v): return op('bvxor',v,k(Q)) if delayed else v
            low2=low(times(toggle('l'),k(2)))
            high2=low(inc(times(toggle('h'),k(2))))
            xx=low(plus(times(toggle('x'),k(2)),'inputBit')) if dec else toggle('x')
            zz='z' if dec else inc('z') if delayed else k(0)
            claims.extend([eq(t.mem[0],low2),eq(t.mem[4],high2),eq(t.mem[8],xx),eq(t.mem[16],zz),
                           eq(t.r['rax'],low2),eq(t.r['rdx'],high2),eq(t.r[base],k(0)),
                           eq(t.r[saved],'b'),eq(t.r[mask],k(0x4000000040000000)),
                           eq(both(*t.guards),both(sign,e3) if delayed else neg(sign))])
            if dec or not delayed:
                assert len(t.calls)==1 and t.calls[0][0]==(GET if dec else EMIT)
                if not dec: claims.append(eq(t.emit_pending,"z"))
                claims.append(eq(t.calls[0][1],k(1) if dec else shr('l',31)))
            else: assert not t.calls
            prove(mode+' back edge',bounds,*claims)
    finish=walk(code,FIN,CPU(),0,set())
    assert len(finish)==1
    end,s=finish[0]
    assert end=='ret' and [c[0] for c in s.calls]==[EMIT,PUT]
    prove('finish',bounds,eq(s.emit_pending,inc("z")),eq(s.calls[0][1],shr('l',30)),eq(s.calls[1][1],k(0)),
          eq(s.calls[1][2],k(32)),*s.obligations)
    paths=walk(code,END,CPU(),0,{0x42})
    assert len(paths)==3
    rest=sub(times('size',k(8)),'pos')
    valid=both(neg(lt(rest,k(2))),neg(lt(k(9),rest)))
    for end,s in paths:
        assert end in (0x42,'ret')
        if s.calls:
            assert len(s.calls)==1 and s.calls[0][0]==GET
            cond=both(valid,eq(low('answer'),k(0)) if end=='ret' else neg(eq(low('answer'),k(0))))
            s.obligations.append(eq(s.calls[0][1],low(rest)))
        else:
            assert end==0x42
            cond=neg(valid)
        prove('check_end',bounds,eq(both(*s.guards),cond),*s.obligations)

class IO(CPU):
    def __init__(self):
        super().__init__()
        self.r=dict(rdi=k(24),rsi='count',rdx='count',rsp=k(0))
        self.byte='octet'
        self.pushed=False
    def slot(self,a):
        base,_,off=address(a).partition('+')
        self.obligations.append(eq(self.r[base],k(24)))
        return 24+int(off or '0',0)
    def get(self,a):
        if a=='BYTE PTR [rdx]':
            self.obligations.append(eq(self.r['rdx'],k(100)))
            return self.byte
        return super().get(a)
    def put(self,a,x):
        if a=='BYTE PTR [rdx]':
            self.obligations.append(eq(self.r['rdx'],k(100)))
            self.byte=zx(lo(x,8),8)
        elif a=='BYTE PTR [rsp+0xf]':
            self.tmp=x
        else: super().put(a,x)
    def call(self,target):
        if target=='.text+0xdc':
            super().call(target)
        elif target=='_ZNSt6vectorIhSaIhEEixEm.isra.0-0x4':
            self.r['rax']=plus(self.r['rdi'],self.r['rsi'])
        elif target in ('_ZNSt6vectorIhSaIhEE4backEv-0x4','_ZNSt6vectorIhSaIhEE9push_backEOh-0x4'):
            self.obligations.append(eq(self.r['rdi'],k(24)))
            if '9push' in target:
                self.obligations.append(eq(self.r['rsi'],k(15)))
                self.byte=self.tmp
                self.pushed=True
            for r in ['rax','rcx','rdx','rdi','rsi','r8','r9','r10','r11']:
                self.r.pop(r,None)
            if '4back' in target: self.r['rax']=k(100)
        else: raise ValueError(target)
        self.cmp=self.sign=None
    def step(self,ins):
        raw,f,args,rel=ins
        a,_,b=args.partition(',')
        if f in ('data16','nop'): return
        if f=='movzx':
            assert b=='BYTE PTR [rax]'
            self.obligations.append(eq(self.r['rax'],shr('pos',3)))
            self.put(a,'octet')
        elif f=='not': self.put(a,f'(bvnot {self.get(a)})')
        elif f in ('or','shl','sar'):
            u,v=self.get(a),self.get(b)
            if f=='sar':
                # Input is a zero-extended unsigned byte.
                self.obligations.append(lt(u,k(256)))
            self.put(a,op(dict(sar='bvlshr',shl='bvshl',**{'or':'bvor'})[f],u,v))
        else:
            if f=='sub' and a=='r14d': self.borrow=lt(self.get(a),self.get(b))
            super().step(ins)
    def condition(self,f):
        return self.borrow if f=='jb' else super().condition(f)

def io_checks(code):
    # One iteration in each unbounded loop, including both exits.
    ones=lt('b',k(2))
    s=CPU()
    s.r['rsi']='b'
    paths=walk(code,EMIT,s,0,{0x30})
    assert len(paths)==2
    for end,t in paths:
        assert len(t.calls)==1 and t.calls[0][0]==PUT
        claims=[eq(t.calls[0][1],'b'),eq(t.calls[0][2],k(1)),eq(t.mem[16],'z')]
        if end==0x30:
            claims.extend([eq(t.r['rbp'],op('bvxor','b',k(1))),eq(t.r['r12'],k(24)),eq(t.r['rbx'],k(0))])
        prove('emit first',ones,eq(both(*t.guards),eq('z',k(0)) if end=='ret' else neg(eq('z',k(0)))),*claims,*t.obligations)
    s=CPU()
    s.r=dict(rbp=op('bvxor','b',k(1)),r12=k(24),rbx=k(0))
    paths=walk(code,EMIT,s,0x30,{0x30})
    assert len(paths)==2
    for end,t in paths:
        assert len(t.calls)==1 and t.calls[0][0]==PUT
        prove('emit pending',both(ones,lt(k(0),'z')),eq(t.calls[0][1],sub(k(1),'b')),
              eq(t.calls[0][2],k(1)),eq(t.mem[16],sub('z',k(1))),
              eq(both(*t.guards),eq('z',k(1)) if end=='ret' else neg(eq('z',k(1)))),*t.obligations)
    counts=both(lt(k(0),'count'),lt('count',k(33)))
    limits=both(lt('octet',k(256)),lt('pos',k(-1)),lt('size',k(1<<61)))
    s=IO()
    paths=walk(code,GET,s,0,{0x40})
    assert len(paths)==2
    for end,t in paths:
        if end=='ret':
            prove('get positive',counts,neg(both(*t.guards))); continue
        prove('get setup',counts,both(*t.guards),eq(t.r['r9'],k(24)),eq(t.r['rax'],k(0)),
              eq(t.r['rdx'],'pos'),eq(t.r['r11'],plus('pos','count')),eq(t.r['r10'],times('size',k(8))),
              eq(t.r['rdi'],k(0)),*t.obligations)
    s=IO()
    s.r=dict(r9=k(24),rax='acc',rdx='pos',r11=plus('pos','count'),r10=times('size',k(8)),rdi=k(0))
    paths=walk(code,GET,s,0x40,{0x40,0x83})
    assert len(paths)==3
    avail=lt('pos',times('size',k(8)))
    offset=sub(k(7),band('pos',k(7)))
    for end,t in paths:
        if end==0x83:
            prove('short',limits,eq(both(*t.guards),neg(avail))); continue
        done=eq('count',k(1))
        wanted=low(plus(times('acc',k(2)),band(op('bvlshr','octet',offset),k(1))))
        prove('read bit',both(limits,counts),eq(both(*t.guards),both(avail,done if end=='ret' else neg(done))),
              eq(t.mem[48],inc('pos')),eq(t.r['rax'],wanted),eq(t.r['rdx'],inc('pos')),*t.obligations)
    # Invariant of a partial byte: all as-yet unwritten low bits are zero.
    # Show that OR inserts the selected bit, preserves the previous prefix,
    # and leaves the remaining padding zero for the next induction step.
    one = op('bvshl',k(1),offset)
    mask = sub(one,k(1))
    unused = sub(plus(one,one),k(1))
    selected = band(op('bvlshr','value','i'),k(1))
    updated = op('bvor','octet',op('bvshl',selected,offset))
    prove('packed byte invariant',
          both(limits,lt('i',k(32)),eq(band('octet',unused),k(0))),
          eq(band(op('bvlshr',updated,offset),k(1)),selected),
          eq(band(updated,mask),k(0)),
          eq(band(updated,f'(bvnot {unused})'),'octet'))
    # The leading n-1 bits of a read fit in 31 bits for n <= 32.
    prove('accumulator no wrap',both(lt('acc',k(1<<31)),lt('inputBit',k(2))),
          eq(low(plus(times('acc',k(2)),'inputBit')),plus(times('acc',k(2)),'inputBit')))
    s=IO()
    s.r['rsi']='value'
    paths=walk(code,PUT,s,0,{0x62})
    assert len(paths)==2
    for end,t in paths:
        if end=='ret':
            prove('put positive',counts,neg(both(*t.guards))); continue
        prove('put setup',counts,both(*t.guards),eq(t.r['r14'],sub('count',k(1))),
              eq(t.r['rbx'],'pos'),eq(t.r['r12'],k(15)),eq(t.r['r13'],k(24)),
              eq(t.r['rbp'],low('value')),*t.obligations)
    s=IO()
    s.r=dict(r14='i',rbx='pos',r12=k(15),r13=k(24),rbp=low('value'),rsp=k(0))
    paths=walk(code,PUT,s,0x62,{0x62})
    assert len(paths)==4
    for end,t in paths:
        aligned=eq(band('pos',k(7)),k(0))
        done=eq('i',k(0))
        expected=both(aligned if t.pushed else neg(aligned),done if end=='ret' else neg(done))
        written=op('bvshl',band(op('bvlshr','value','i'),k(1)),offset)
        claims=[eq(t.byte,op('bvor',k(0) if t.pushed else 'octet',written)),eq(t.mem[48],inc('pos'))]
        if end!= 'ret':
            claims.extend([eq(t.r['rbx'],inc('pos')),eq(t.r['r14'],low(sub('i',k(1))))])
        prove('write bit',both(limits,lt('i',k(32))),eq(both(*t.guards),expected),*claims,*t.obligations)

SIZE='_ZNKSt6vectorIhSaIhEE4sizeEv.isra.0'
INDEX='_ZNSt6vectorIhSaIhEEixEm.isra.0'

def image(code,name):
    buf=bytearray()
    for pc,(raw,*_) in code[name].items():
        assert pc==min(code[name])+len(buf)
        buf.extend(raw)
    return bytes(buf)

def manifest(code):
    lines=[]
    for name in [ENC,DEC,FIN,END,EMIT,GET,PUT,SIZE,INDEX]:
        blob=image(code,name)
        lines.append(f'{name} {len(blob)} {hashlib.sha256(blob).hexdigest()}')
        for pc,(_,_,_,target) in code[name].items():
            if target: lines.append(f'  {pc:x} {target}')
    return '\n'.join(lines)+'\n'

def binding(code):
    assert manifest(code)==(HERE/'object.txt').read_text(), 'Object or relocation drift'
    lean=(ROOT/'proofs/ArithmeticX86.lean').read_text()
    common=bytes(ast.literal_eval(lean.split('def common : List Nat :=')[1].split('def rcx')[0].strip()))
    assert len(common)==30
    for name,start in [(ENC,0x1c),(DEC,0x21)]:
        assert image(code,name)[start:start+30]==common
    assert image(code,SIZE).startswith(bytes.fromhex('4889f04829f8c3'))
    assert image(code,INDEX).startswith(bytes.fromhex('488d0437c3'))

def linked_image(obj,code):
    exe=obj.with_suffix('.run')
    subprocess.run(['g++','-no-pie',obj,'-o',exe],check=True)
    linked=load(exe)
    assert min(code[SIZE])==0xe0
    # All normal instructions must be identical, except for the resolved
    # displacement of a direct call or tail jump. Check the destination too.
    for name in [ENC,DEC,FIN,END,EMIT,GET,PUT,SIZE,INDEX]:
        start=min(linked[name])
        cutoff={END:0x42,GET:0x83,SIZE:7,ENC:0x106}.get(name,1<<30)
        for off,(raw,f,_,rel) in code[name].items():
            off-=min(code[name])
            if off>=cutoff: continue
            addr=start+off
            linked_raw=linked[name][addr][0]
            if not rel:
                assert raw==linked_raw
                continue
            assert f in ('call','jmp') and raw[0]==linked_raw[0] and len(raw)==len(linked_raw)==5
            target=SIZE if rel=='.text+0xdc' else rel.removesuffix('-0x4')
            assert addr+5+int.from_bytes(linked_raw[1:],'little',signed=True)==min(linked[target])
    targets={addr+5+int.from_bytes(raw[1:],'little',signed=True)
             for addr,(raw,f,_,_) in linked['main'].items() if f=='call' and raw[0]==0xe8}
    assert all(min(linked[n]) in targets for n in (ENC,DEC,FIN,END))
    import random
    sys.path.insert(0,str(ROOT))
    from test_arithmetic_coder import lean_encode_bits
    rng=random.Random(224)
    for n in [0,1,2,7,8,9,31,32,33,511,4096,16384]:
        seq=[]
        for _ in range(n):
            p=rng.choice([0,1,Q//2,Q-1,Q,rng.randrange(1,Q)])
            seq.append((p,int(p==Q) if p in (0,Q) else rng.randrange(2)))
        data=''.join(f'{p} {b}\n' for p,b in seq).encode()
        assert subprocess.check_output([exe],input=data)==lean_encode_bits(seq)
    print('Linked instruction bytes, call targets and 12 round trips passed')

def mutation_tests(obj,code):
    # Re-disassemble real patched object copies. Deliberately skip the hash
    # gate to ensure semantic checks themselves find counterexamples.
    for name,pc,old,new,checker in [
            (ENC,0x34,30,29,check),(DEC,0x72,64,32,check),(GET,0x5d,7,3,io_checks)]:
        raw=obj.read_bytes()
        blob=image(code,name)
        assert raw.count(blob)==1
        offset=raw.index(blob)+pc+len(code[name][pc][0])-1
        assert raw[offset]==old
        mutant=obj.with_name('mutant.o')
        mutant.write_bytes(raw[:offset]+bytes([new])+raw[offset+1:])
        edited=load(mutant)
        assert manifest(edited)!=manifest(code)
        try:
            checker(edited)
        except AssertionError as exc:
            if not exc.args or exc.args[0][1]!=b'sat': raise
            print('Counterexample found:',name,hex(pc),exc.args[0][0])
        else: raise AssertionError('mutation survived')

if __name__=='__main__':
    with tempfile.TemporaryDirectory() as tmp:
        obj=Path(tmp)/'coder.o'
        subprocess.run(['g++','-std=c++17','-O2','-fno-inline','-I',ROOT,'-c',HERE/'coder.cpp','-o',obj],check=True)
        code=load(obj)
        binding(code)
        linked_image(obj,code)
        io_checks(code)
        check(code)
        print(tests,'UNSAT checks')
        if '--mutations' in sys.argv: mutation_tests(obj,code)
