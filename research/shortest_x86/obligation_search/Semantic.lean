import ALU
import Std.Tactic.BVDecide

namespace WideALU

-- A fixed operation has one law throughout its orbit. These laws forget
-- the immediate, initial AL, store phase, prologue and epilogue.
inductive Law where
  | delta | period | stable | shl | shr | rol | ror | sar

def law : Op → Law
  | .add _ | .sub _ | .inc | .dec => .delta
  | .xor _ | .neg | .inv => .period
  | .mov _ | .band _ | .bor _ => .stable
  | .shl => .shl
  | .shr => .shr
  | .rol => .rol
  | .ror => .ror
  | .sar => .sar

def fits (l : Law) (x y z : UInt8) : Bool :=
  match l with
  | .delta => y-x == z-y
  | .period => x == z
  | .stable => y == z
  | .shl => y == step x .shl && z == step y .shl
  | .shr => y == step x .shr && z == step y .shr
  | .rol => y == step x .rol && z == step y .rol
  | .ror => y == step x .ror && z == step y .ror
  | .sar => y == step x .sar && z == step y .sar

theorem coversStep (o : Op) (x : UInt8) :
    fits (law o) x (step x o) (step (step x o) o) = true := by
  cases o <;> simp [law,fits,step] <;> bv_decide

def Consistent (xs : List UInt8) (l : Law) :=
  ∀ (i : Nat) (x y z : UInt8), xs[i]? = some x → xs[i+1]? = some y → xs[i+2]? = some z →
    fits l x y z = true

theorem orbit (b : Block) (o : Op) (r : UInt8 → UInt8)
    (read : ∀ a, emit b a = [r a])
    (move : ∀ a, r (endAL b a) = step (r a) o)
    (n : Nat) (a : UInt8) : Consistent (reps b n a) (law o) := by
  induction n generalizing a with
  | zero => simp [Consistent,reps]
  | succ n ih =>
    intro i x y z u v w
    rw [reps,read,List.singleton_append] at u v w
    cases i with
    | succ i => exact ih _ i x y z (by simpa using u) (by simpa using v) (by simpa using w)
    | zero =>
      cases n with
      | zero => simp [reps] at v
      | succ n =>
        cases n with
        | zero => simp [reps,read] at w
        | succ n =>
          simp [reps,read,move] at u v w
          rw [← u,← v,← w]
          exact coversStep _ _

theorem shortLaw (b : Block) (one : writes b = 1) (short : b.length ≤ 2)
    (n : Nat) (a : UInt8) : ∃ l, Consistent (reps b n a) l := by
  match b with
  | [none] => exact ⟨_,orbit _ (.add 0) id (fun _ => rfl) (by simp [endAL,step]) n a⟩
  | [none,some o] => exact ⟨_,orbit _ o id (fun _ => rfl) (fun _ => rfl) n a⟩
  | [some o,none] => exact ⟨_,orbit _ o (fun x => step x o) (fun _ => rfl) (fun _ => rfl) n a⟩
  | [none,none] | [some _,some _] | [] | [some _] => simp [writes] at one
  | _::_::_::_ => simp at short

-- If the target refutes all laws, every cheaper-than-literal producer
-- must use at least two updates per iteration.
theorem semanticShape (xs code : List UInt8) (fuel : Nat)
    (hn : xs.length < TinyProof.modulus) (bounded : fuel < TinyProof.modulus)
    (run : Produces fuel code xs) :
    xs.length+3 ≤ code.length ∨ (Functional xs ∧
      ((∃ l, Consistent xs l) ∨ (8 ≤ code.length ∧ xs.length*4+1 ≤ fuel))) := by
  cases run with
  | copy data room => left; simp
  | flat b time =>
    have l := lengths b 0
    simp only [List.length_append,List.length_cons,List.length_nil]
    by_cases same : b.length = writes b
    · have all := (unchanged b same 0).2
      refine .inr ⟨⟨fun _ => 0, ?_⟩,.inl ⟨.stable,?_⟩⟩
      · intro i x y _ v
        exact (all _ (List.mem_of_getElem? v)).symm
      intro i x y z _ v w
      rw [all _ (List.mem_of_getElem? v),all _ (List.mem_of_getElem? w)]
      rfl
    left; omega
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
    · left; omega
    have left : emit p 0 = [] := List.eq_nil_of_length_eq_zero (by omega)
    have right : emit s (finalAL b xs.length (endAL p 0)) = [] :=
      List.eq_nil_of_length_eq_zero (by omega)
    rw [left,right,List.nil_append,List.append_nil] at out
    have det := functional b active.1 xs.length (endAL p 0)
    rw [out] at det
    refine .inr ⟨det,?_⟩
    by_cases short : b.length ≤ 2
    · obtain ⟨l,h⟩ := shortLaw b active.1 short xs.length (endAL p 0)
      rw [out] at h
      exact .inl ⟨l,h⟩
    have ticks := Nat.mul_le_mul_left xs.length (show 4 ≤ b.length+1 by omega)
    right; omega

end WideALU

namespace WideALU

-- No assumptions on the initialization or number of AL updates.
theorem collisionFloor (xs code : List UInt8) (fuel i j : Nat) (x y z : UInt8)
    (hn : xs.length < TinyProof.modulus) (bounded : fuel < TinyProof.modulus)
    (p : xs[i]? = some x) (q : xs[i+1]? = some y)
    (s : xs[j]? = some x) (t : xs[j+1]? = some z) (bad : y ≠ z)
    (run : Produces fuel code xs) : xs.length + 3 ≤ code.length := by
  rcases semanticShape xs code fuel hn bounded run with lit | ⟨⟨g,h⟩,_⟩
  · exact lit
  · exact (bad ((h i _ _ p q).symm.trans (h j _ _ s t))).elim

end WideALU
