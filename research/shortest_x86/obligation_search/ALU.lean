import Model

namespace WideALU

-- Only AL is observable. No operation reads flags, so their values
-- cannot influence a store, branch, or exit in this grammar.
inductive Op where
  | mov (v : UInt8) | add (v : UInt8) | sub (v : UInt8)
  | xor (v : UInt8) | band (v : UInt8) | bor (v : UInt8)
  | inc | dec | neg | inv | shl | shr | rol | ror | sar

def enc : Op → UInt8 × UInt8
  | .mov v => (176,v)
  | .add v => (4,v)
  | .sub v => (44,v)
  | .xor v => (52,v)
  | .band v => (36,v)
  | .bor v => (12,v)
  | .inc => (254,192)
  | .dec => (254,200)
  | .neg => (246,216)
  | .inv => (246,208)
  | .shl => (208,224)
  | .shr => (208,232)
  | .rol => (208,192)
  | .ror => (208,200)
  | .sar => (208,248)

def decode : UInt8 × UInt8 → Option Op
  | (176,v) => some (.mov v)
  | (4,v) => some (.add v)
  | (44,v) => some (.sub v)
  | (52,v) => some (.xor v)
  | (36,v) => some (.band v)
  | (12,v) => some (.bor v)
  | (254,192) => some .inc
  | (254,200) => some .dec
  | (246,216) => some .neg
  | (246,208) => some .inv
  | (208,224) => some .shl
  | (208,232) => some .shr
  | (208,192) => some .rol
  | (208,200) => some .ror
  | (208,248) => some .sar
  | _ => none

theorem roundtrip (op : Op) : decode (enc op) = some op := by cases op <;> rfl

def step (a : UInt8) : Op → UInt8
  | .mov v => v
  | .add v => a+v
  | .sub v => a-v
  | .xor v => a ^^^ v
  | .band v => a &&& v
  | .bor v => a ||| v
  | .inc => a+1
  | .dec => a-1
  | .neg => -a
  | .inv => ~~~a
  | .shl => a <<< 1
  | .shr => a >>> 1
  | .rol => (a <<< 1) ||| (a >>> 7)
  | .ror => (a >>> 1) ||| (a <<< 7)
  | .sar => (a >>> 1) ||| (a &&& 128)

-- none is STOSB. All other instructions are two-byte AL updates.
abbrev Block := List (Option Op)

def bytes : Block → List UInt8
  | [] => []
  | none::b => 170 :: bytes b
  | some o::b => (enc o).1 :: (enc o).2 :: bytes b

def writes : Block → Nat
  | [] => 0
  | none::b => 1 + writes b
  | some _::b => writes b

def endAL : Block → UInt8 → UInt8
  | [], a => a
  | none::b, a => endAL b a
  | some o::b, a => endAL b (step a o)

def emit : Block → UInt8 → List UInt8
  | [], _ => []
  | none::b, a => a :: emit b a
  | some o::b, a => emit b (step a o)

def reps (b : Block) : Nat → UInt8 → List UInt8
  | 0, _ => []
  | n+1, a => emit b a ++ reps b n (endAL b a)

def finalAL (b : Block) : Nat → UInt8 → UInt8
  | 0, a => a
  | n+1, a => finalAL b n (endAL b a)

def loopCode (p b s : Block) := bytes p ++ bytes b ++
  [226, UInt8.ofNat (254-(bytes b).length)] ++ bytes s ++ [195]

inductive Produces (fuel : Nat) : List UInt8 → List UInt8 → Prop
  | copy (xs : List UInt8) (room : xs.length+2 ≤ fuel) :
      Produces fuel ([243,164,195]++xs) xs
  | flat (b : Block) (room : b.length+1 ≤ fuel) :
      Produces fuel (bytes b ++ [195]) (emit b 0)
  | loop (p b s : Block) (n : Nat) (xs : List UInt8)
      (disp : (bytes b).length ≤ 126) (pos : n > 0)
      (time : p.length+n*(b.length+1)+s.length+1 ≤ fuel)
      (exit : TinyProof.counter xs.length n = 0)
      (out : emit p 0 ++ reps b n (endAL p 0) ++ emit s (finalAL b n (endAL p 0)) = xs) :
      Produces fuel (loopCode p b s) xs

theorem lengths (b : Block) (a : UInt8) :
    (emit b a).length = writes b ∧ writes b ≤ b.length ∧
    (bytes b).length + writes b = 2*b.length := by
  induction b generalizing a with
  | nil => exact ⟨rfl,by decide,by decide⟩
  | cons o b ih =>
    cases o with
    | none =>
      have := ih a
      simp only [emit,bytes,writes,List.length_cons]; omega
    | some o =>
      have := ih (step a o)
      simp only [emit,bytes,writes,List.length_cons]; omega

theorem repLength (b : Block) (n : Nat) (a : UInt8) :
    (reps b n a).length = n*writes b := by
  induction n generalizing a with
  | zero => simp [reps]
  | succ n ih => simp [reps,ih,(lengths b a).1,Nat.succ_mul,Nat.add_comm]

theorem unchanged (b : Block) (h : b.length = writes b) (a : UInt8) :
    endAL b a = a ∧ ∀ v ∈ emit b a, v = a := by
  induction b with
  | nil => simp [endAL,emit]
  | cons o b ih =>
    have := lengths b a
    cases o with
    | some o => simp only [writes,List.length_cons] at h; omega
    | none =>
      simp only [writes,List.length_cons] at h
      obtain ⟨u,v⟩ := ih (by omega)
      exact ⟨u,fun x hx => (List.mem_cons.mp hx).elim id (v x)⟩

theorem fixed (b : Block) (h : b.length = writes b) (n : Nat) (a : UInt8) :
    ∀ v ∈ reps b n a, v = a := by
  induction n with
  | zero => simp [reps]
  | succ n ih =>
    obtain ⟨u,v⟩ := unchanged b h a
    rw [reps,u]
    exact fun x hx => (List.mem_append.mp hx).elim (v x) (ih x)

-- A proposal is a relation that must cover every single-update orbit.
def Covers (R : UInt8 → UInt8 → Prop) :=
  ∀ op : Op, R (step 0 op) (step (step 0 op) op)

def Window (R : UInt8 → UInt8 → Prop) (x y z : UInt8) :=
  (x = 0 ∧ R y z) ∨ R x y ∨ x = y

theorem shortBody (R : UInt8 → UInt8 → Prop) (cover : Covers R)
    (b : Block) (one : writes b = 1) (short : b.length = 2)
    (n : Nat) (x y z : UInt8) (rest : List UInt8)
    (h : reps b (n+3) 0 = x::y::z::rest) : Window R x y z := by
  match b with
  | [none,some o] =>
    simp [reps,emit,endAL] at h
    obtain ⟨rfl,rfl,rfl,_⟩ := h
    exact .inl ⟨rfl,cover o⟩
  | [some o,none] =>
    simp [reps,emit,endAL] at h
    obtain ⟨rfl,rfl,rfl,_⟩ := h
    exact .inr (.inl (cover o))
  | [none,none] | [some _,some _] => simp [writes] at one
  | [] | [_] | _::_::_::_ => simp at short

-- At the only store AL equals the observed byte. The suffix and
-- next iteration's prefix are deterministic functions of that byte.
def Functional (xs : List UInt8) : Prop :=
  ∃ f : UInt8 → UInt8, ∀ (i : Nat) (x y : UInt8),
    xs[i]? = some x → xs[i+1]? = some y → f x = y

theorem factor (b : Block) (one : writes b = 1) :
    ∃ read post : UInt8 → UInt8, ∀ a,
      emit b a = [read a] ∧ endAL b a = post (read a) := by
  induction b with
  | nil => simp [writes] at one
  | cons o b ih =>
    cases o with
    | none =>
      simp only [writes] at one
      refine ⟨id,endAL b,fun a => ⟨?_,rfl⟩⟩
      have h : emit b a = [] := List.eq_nil_of_length_eq_zero (by
        rw [(lengths b a).1]; omega)
      simp [emit,h]
    | some o =>
      obtain ⟨r,p,h⟩ := ih one
      exact ⟨fun a => r (step a o),p,fun a => h (step a o)⟩

theorem functional (b : Block) (one : writes b = 1) (n : Nat) (a : UInt8) :
    Functional (reps b n a) := by
  obtain ⟨r,p,h⟩ := factor b one
  refine ⟨fun x => r (p x),?_⟩
  induction n generalizing a with
  | zero => simp [reps]
  | succ n ih =>
    intro i x y u v
    rw [reps,(h a).1,List.singleton_append] at u v
    cases i with
    | succ i =>
      exact ih (endAL b a) i x y (by simpa using u) (by simpa using v)
    | zero =>
      cases n with
      | zero => simp [reps] at v
      | succ n =>
        simp only [reps,(h (endAL b a)).1,List.singleton_append] at v
        simp at u v
        rw [← u,← v,(h a).2]

theorem bounds (R : UInt8 → UInt8 → Prop) (cover : Covers R)
    (xs code : List UInt8) (fuel : Nat)
    (space : xs.length+2 ≤ fuel) (bounded : fuel < TinyProof.modulus)
    (run : Produces fuel code xs) :
    min (xs.length+1) 4 ≤ code.length ∧
    ((∃ v ∈ xs, v ≠ 0) → min (xs.length+3) 6 ≤ code.length) ∧
    (∀ x y z rest, xs = x::y::z::rest → x ≠ y →
      xs.length+3 ≤ code.length ∨
        (xs.length*3+1 ≤ fuel ∧ Functional xs ∧ (8 ≤ code.length ∨ Window R x y z))) := by
  have hn : xs.length < TinyProof.modulus := by omega
  cases run with
  | copy data room =>
    simp only [List.length_append,List.length_cons,List.length_nil]
    refine ⟨by omega,fun _ => by omega,?_⟩
    intro x y z rest _ _
    left; omega
  | flat b time =>
    have l := lengths b 0
    simp only [List.length_append,List.length_cons,List.length_nil]
    refine ⟨by omega,?_,?_⟩
    · rintro ⟨v,h,nz⟩
      by_cases same : b.length = writes b
      · exact (nz ((unchanged b same 0).2 v h)).elim
      omega
    · intro x y z rest out ne
      left
      by_cases same : b.length = writes b
      · have all := (unchanged b same 0).2
        rw [out] at all
        exact (ne ((all x (by simp)).trans (all y (by simp)).symm)).elim
      omega
  | loop p b s n xs disp pos tm exit out =>
    have low := Nat.mul_le_mul_left n (show 1 ≤ b.length+1 by omega)
    rw [Nat.mul_one] at low
    have eq := TinyProof.fall _ n hn pos (by omega) exit
    subst n
    have len := congrArg List.length out
    simp only [List.length_append,repLength,(lengths _ _).1] at len
    have lp := lengths p 0
    have lb := lengths b 0
    have ls := lengths s (finalAL b xs.length (endAL p 0))
    simp only [loopCode,List.length_append,List.length_cons,List.length_nil]
    rcases TinyProof.partition _ _ _ _ pos len with empty | active
    · refine ⟨by omega,fun _ => by omega,?_⟩
      intro x y z rest _ _
      left; omega
    have left : emit p 0 = [] := List.eq_nil_of_length_eq_zero (by omega)
    have right : emit s (finalAL b xs.length (endAL p 0)) = [] :=
      List.eq_nil_of_length_eq_zero (by omega)
    rw [left,right,List.nil_append,List.append_nil] at out
    refine ⟨by omega,?_,?_⟩
    · rintro ⟨v,h,nz⟩
      by_cases zero : p.length = 0 ∧ b.length = 1
      · have all := fixed b (by omega) xs.length (endAL p 0)
        rw [out,(unchanged p (by omega) 0).1] at all
        exact (nz (all v h)).elim
      omega
    · intro x y z rest shape ne
      have long : 2 ≤ b.length := by
        by_cases same : b.length = writes b
        · have all := fixed b same xs.length (endAL p 0)
          rw [out,shape] at all
          exact (ne ((all x (by simp)).trans (all y (by simp)).symm)).elim
        omega
      have ticks := Nat.mul_le_mul_left xs.length (show 3 ≤ b.length+1 by omega)
      have det := functional b active.1 xs.length (endAL p 0)
      rw [out] at det
      refine .inr ⟨by omega,det,?_⟩
      by_cases small : p.length = 0 ∧ b.length = 2
      · right
        rw [(unchanged p (by omega) 0).1,shape] at out
        simp only [List.length_cons] at out
        exact shortBody R cover b active.1 small.2 rest.length x y z rest out
      left; omega

end WideALU
