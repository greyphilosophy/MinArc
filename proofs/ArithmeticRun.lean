import proofs.ArithmeticPaths
import proofs.ArithmeticHelpers

namespace MinArc.ArithmeticCoder.X86.Linked
open Machine

/-- Return, normal back edge or E3 back edge, selected by the linked PCs. -/
def route (head cross normal ret : Nat) : Option Bool :=
  if head = normal then some false else if cross = ret then none else some true

def eRoute (l h z : Nat) :=
  let s := enc_head.run (en l h 0 z 0)
  route s.pc (enc_cross.run s).pc enc_emit.start enc_ret.start

def dRoute (l h x a : Nat) :=
  let s := dec_head.run (dn l h x a 0)
  route s.pc (dec_cross.run s).pc dec_normal.start dec_ret.start

def control (l h : Nat) : Option Bool :=
  if sign l h then if under l h then some true else none else some false

theorem routes (l h z x a : Nat) :
    eRoute l h z = control l h ∧ dRoute l h x a = control l h := by
  have g := guards l h x z a 0
  have e := congrArg Prod.fst (guards l h 0 z a 0).1
  have d := congrArg Prod.snd g.1
  have ec := congrArg Prod.fst (guards l h 0 z a 0).2
  have dc := congrArg Prod.snd g.2
  dsimp only at e d ec dc
  unfold eRoute dRoute control
  dsimp only
  rw [e,d,ec,dc]
  cases sign l h <;> cases under l h <;> decide

def emitCalls : List Event → List Bool
  | [] => []
  | e::_ => issue (decide (e.arg ≠ 0)) e.pending

def eNext (l h z : Nat) (delay : Bool) :=
  let t := eround (en l h 0 z 0) delay
  let r := view (enc_scale.run t)
  (r.1,r.2.1,r.2.2.2.2.2.1,emitCalls t.calls)

def dNext (l h x a : Nat) (delay : Bool) :=
  let t := dround (dn l h x a 0) delay
  let r := view (dec_scale.run t)
  (r.1,r.2.1,r.2.2.2.2.1)

theorem edgeE (l h z : Nat) (delay : Bool) (hz : z+1 < W64) :
    eNext l h z delay =
      (shift (flip l delay) 0,shift (flip h delay) 1,
       if delay then z+1 else 0,
       if delay then [] else emit (decide (l/HALF ≠ 0)) z) := by
  have v := congrArg Prod.fst (escale l h 0 z 0 delay)
  have c := congrArg (fun t => t.2.2.2.2.2.1) (ebranch l h 0 z 0 delay)
  dsimp only at v c
  unfold eNext
  dsimp only
  rw [v,c,no_wrap z hz]
  cases delay
  · exact congrArg (fun bs => (shift l 0,shift h 1,0,bs)) (issue_eq (decide (l/HALF ≠ 0)) z (by omega))
  · rfl

theorem edgeD (l h x a : Nat) (delay : Bool) :
    dNext l h x a delay =
      (shift (flip l delay) 0,shift (flip h delay) 1,(flip x delay*2+a)%W32) := by
  have v := congrArg (fun t => t.2.1) (dscale l h x a 0 delay)
  dsimp only at v
  unfold dNext
  dsimp only
  rw [v,Nat.add_comm a]

def encLoop (l h z : Nat) (bs : List Bool) : Nat → Nat × Nat × Nat × List Bool
  | 0 => (l,h,z,bs)
  | n+1 =>
    match eRoute l h z with
    | none => (l,h,z,bs)
    | some delay =>
      let r := eNext l h z delay
      encLoop r.1 r.2.1 r.2.2.1 (bs ++ r.2.2.2) n

def decLoop (l h x : Nat) (bs : List Bool) : Nat → DecState
  | 0 => ⟨l,h,x,bs⟩
  | n+1 =>
    let (b,tail) := nextBit bs
    match dRoute l h x b.toNat with
    | none => ⟨l,h,x,bs⟩
    | some delay =>
      let r := dNext l h x b.toNat delay
      decLoop r.1 r.2.1 r.2.2 tail n

theorem linked_enc_loop (n l h z : Nat) (bs : List Bool) (w : z+n < W64) :
    encLoop l h z bs n = traceEnc l h z bs n := by
  induction n generalizing l h z bs with
  | zero => rfl
  | succ n ih =>
    rw [encLoop,traceEnc,(routes l h z 0 0).1]
    have hz : z+1 < W64 := by omega
    unfold control jsBranch sign under mask64
    by_cases s : (l ^^^ h).testBit 31 = true
    · by_cases m : (l ||| (h <<< 32)) &&& 0x4000000040000000 = QUARTER
      · simp only [s,m,decide_true,if_true,edgeE l h z true hz,flip,List.append_nil]
        exact ih _ _ (z+1) _ (by omega)
      · simp [s,m]
    · by_cases q : l/HALF = 0
      · simp only [s,if_false,edgeE l h z false hz,flip,Bool.false_eq_true,q,if_true]
        exact ih _ _ 0 _ (by omega)
      · simp only [s,if_false,edgeE l h z false hz,flip,Bool.false_eq_true,q,decide_eq_true q]
        exact ih _ _ 0 _ (by omega)

theorem linked_dec_loop (n l h x : Nat) (bs : List Bool) :
    decLoop l h x bs n = traceDec l h x bs n := by
  induction n generalizing l h x bs with
  | zero => rfl
  | succ n ih =>
    rw [decLoop,traceDec]
    cases e : nextBit bs with
    | mk b tail =>
      simp only [(routes l h 0 x b.toNat).2]
      unfold control jsBranch sign under mask64
      by_cases s : (l ^^^ h).testBit 31 = true
      · by_cases m : (l ||| (h <<< 32)) &&& 0x4000000040000000 = QUARTER
        · simp only [s,m,if_true,decide_true,edgeD,flip]
          exact ih _ _ _ _
        · simp [s,m]
      · by_cases q : l/HALF = 0 <;> simp only [s,if_false,edgeD,flip,Bool.false_eq_true,q,if_true] <;> exact ih _ _ _ _

end MinArc.ArithmeticCoder.X86.Linked
