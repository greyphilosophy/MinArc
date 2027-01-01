import proofs.ArithmeticRun
import proofs.ArithmeticEnd

namespace MinArc.ArithmeticCoder.X86.Linked
open Machine

def push (e : EncState) (p : Nat) (b : Bool) : EncState :=
  let s := enc_entry.run (initial e.lo e.hi p b.toNat 0 e.pending)
  if s.pc = enc_bypass.start then e else
  let t := view (prepareE (esplit e.lo e.hi p b.toNat 0 e.pending))
  let r := encLoop t.1 t.2.1 e.pending e.emitted 32
  ⟨r.1,r.2.1,r.2.2.1,r.2.2.2⟩

private def result (d : DecState) (pc out : Nat)
    (t : (Nat × Nat × Nat × Nat × Nat × Nat × Bool) × Nat × Nat × Nat × Nat) :=
  if pc = dec_bypass.start then (decide (out = 1),d)
  else (decide (t.2.2.2.2 = 1),decLoop t.1.1 t.1.2.1 d.x d.rest 32)

def pull (d : DecState) (p : Nat) : Bool × DecState :=
  let s := dec_entry.run (initial d.lo d.hi p 0 d.x 0)
  let t := prepareD (dsplit d.lo d.hi p d.x)
  result d s.pc (dec_ret.run (dec_bypass.run s)).ax (view t,t.pc,t.r12,t.bx,t.r13)

theorem push_eq (e : EncState) (p : Nat) (b : Bool) (w : e.pending+32 < W64) :
    push e p b = enc e p b := by
  have v := congrArg Prod.fst (cuts e.lo e.hi p 0 e.pending b)
  have j := (starts e.lo e.hi p b.toNat 0 e.pending).1
  dsimp only at v j
  unfold push enc
  dsimp only
  rw [j,v]
  have q : enc_bypass.start = 0x402670 := rfl
  by_cases y : p &&& 0xbfffffff = 0
  · simp only [q,y,decide_true,if_true]
  · simp only [q,y,decide_false,Bool.false_eq_true,if_false,
      show ¬(0x402592:Nat) = 0x402670 by decide]
    rw [linked_enc_loop 32 _ _ _ _ w]

private def expanded (d : DecState) (p : Nat) :=
  let b := decide (rcx d.lo d.hi p ≤ d.x)
  let t := storeCut d.lo d.hi (rcx d.lo d.hi p) b
  result d (if decide (p &&& 0xbfffffff = 0) then 0x401cf0 else 0x401c46)
    (decide (p = QUARTER)).toNat
    ((t.1,t.2,t.1,t.2,d.x,0,false),dec_head.start,mask64,0,b.toNat)

theorem pull_block (d : DecState) (p : Nat) : pull d p = expanded d p := by
  have j := (starts d.lo d.hi p 0 d.x 0).2
  have u := congrArg (fun t => t.2.2.2) (bypass_paths d.lo d.hi p 0 d.x 0)
  dsimp only at j u
  unfold pull
  dsimp only
  rw [j,u,decCuts]
  rfl

private theorem simplifyResult (d : DecState) (p : Nat) (b : Bool) (t : Nat × Nat) :
    result d (if decide (p &&& 0xbfffffff = 0) then 0x401cf0 else 0x401c46)
      (decide (p = QUARTER)).toNat
      ((t.1,t.2,t.1,t.2,d.x,0,false),dec_head.start,mask64,0,b.toNat) =
    if p &&& 0xbfffffff = 0 then (decide (p = QUARTER),d)
    else (b,traceDec t.1 t.2 d.x d.rest 32) := by
  unfold result
  dsimp only
  have q : dec_bypass.start = 0x401cf0 := rfl
  have bt (x : Bool) : decide (x.toNat = 1) = x := by cases x <;> rfl
  by_cases y : p &&& 0xbfffffff = 0
  · simp only [q,y,decide_true,if_true,bt]
  · simp only [q,y,decide_false,Bool.false_eq_true,if_false,bt,linked_dec_loop,
      show ¬(0x401c46:Nat) = 0x401cf0 by decide]

theorem pull_eq (d : DecState) (p : Nat) : pull d p = dec d p := by
  rw [pull_block]
  let b := decide (rcx d.lo d.hi p ≤ d.x)
  exact simplifyResult d p b (storeCut d.lo d.hi (rcx d.lo d.hi p) b)

def produce (s : EncState) : List (Nat × Bool) → EncState
  | [] => s
  | (p,b)::xs => produce (push s p b) xs

def consume (d : DecState) : List Nat → List Bool × DecState
  | [] => ([],d)
  | p::ps =>
    let t := pull d p
    let r := consume t.2 ps
    (t.1::r.1,r.2)

theorem produce_eq (xs : List (Nat × Bool)) (s : EncState)
    (i : Inv s.lo s.hi) (v : ∀ a ∈ xs, ValidPair a)
    (w : s.pending + s.emitted.length + 32*xs.length + 41 < W64) :
    produce s xs = encode s xs := by
  induction xs generalizing s with
  | nil => rfl
  | cons a xs ih =>
    obtain ⟨p,b⟩ := a
    have hp := (v (p,b) (by simp)).1
    simp only [List.length_cons] at w
    rw [produce,encode,push_eq _ _ _ (by omega)]
    have same := (enc_eq s p b i hp).trans (write_ok s p b i hp).symm
    apply ih
    · rw [enc_eq s p b i hp]
      exact encStep_preserves_inv s p b i hp
    · exact fun a h => v a (by simp [h])
    · rw [same]
      have t := write_budget s p b
      dsimp only at t
      omega

theorem consume_eq (ps : List Nat) (s : DecState) : consume s ps = decode s ps := by
  induction ps generalizing s with
  | nil => rfl
  | cons p ps ih => simp only [consume,decode,pull_eq,ih]

def close (e : EncState) :=
  let events := (finish_body.run {lo := e.lo,pending := e.pending}).calls
  let tail := events.head?.map Event.count |>.getD 0
  bytes (e.emitted ++ emitCalls events.tail ++ List.replicate tail false)

theorem close_eq (e : EncState) (i : Inv e.lo e.hi) (w : e.pending+1 < W64) :
    close e = closeBytes e := by
  have c := congrArg (fun t => t.2.2) (finish_code e.lo e.pending)
  dsimp only at c
  unfold close closeBytes
  dsimp only
  rw [c,no_wrap _ w]
  have u : (e.lo/2^30 ≠ 0) ↔ e.lo/QUARTER = 1 := by
    have h := i.1
    unfold QUARTER
    omega
  simp only [List.tail_cons,emitCalls,issue_eq _ _ w,u,List.head?_cons,Option.map_some,Option.getD_some]
  rfl

def replay (image : Nat → Nat) (xs : List (Nat × Bool)) :=
  if validate image then
    let data := close (produce EncState.init xs)
    let d := DecState.init (unpack data)
    let r := consume d (xs.map Prod.fst)
    some (data,r.1,terminal data.length r.2.rest)
  else none

theorem certificate (image : Nat → Nat) (ok : Accepted image)
    (xs : List (Nat × Bool)) (v : ∀ a ∈ xs, ValidPair a)
    (w : 32*xs.length + 41 < W64) :
    replay image xs = some (wire xs,xs.map Prod.snd,true) := by
  have eq := produce_eq xs EncState.init inv_init v (by simpa [EncState.init] using w)
  have i : Inv (encode EncState.init xs).lo (encode EncState.init xs).hi := by
    rw [encode_eq xs EncState.init inv_init v,send_ok xs EncState.init inv_init v]
    exact encodeAll_preserves_inv xs _ inv_init (fun a h => (v a h).1)
  have z : (encode EncState.init xs).pending+1 < W64 := by
    rw [encode_eq xs EncState.init inv_init v]
    exact (fits xs w).1
  obtain ⟨a,b,c⟩ := projected_roundtrip xs v
  simp only [replay,(validate_iff image).mpr ok,if_true,eq,close_eq _ i z,unpack_ok,consume_eq]
  have large := (safe_input xs v).1
  rw [block_length] at large
  rw [b,a]
  rw [a] at c
  rw [terminal_ok _ _ large (capacity xs w) c]

end MinArc.ArithmeticCoder.X86.Linked
