import Six
namespace Compact
open Joint Six

-- The packed reader defines which edge bytes are implicit. No side dictionary.
def restore (low high body : Nat) := low*body + high
theorem roundTrip (low high m : Nat) (lo : high ≤ m)
    (fits : (m-high)%low = 0) :
    restore low high ((m-high)/low) = m := by
  unfold restore
  have := Nat.mod_add_div (m-high) low
  omega

-- Discard the byte borrowed from the adjacent packet field.
theorem dropLast (body next : Nat) (fits : body < 2^56) :
    (body + next*2^56)%2^56 = body := by omega
theorem dropBoth (body prev next : Nat) (p : prev < 256) (b : body < 2^48) :
    ((prev + 256*body + next*2^56)%2^56)/256 = body := by omega

-- Swap vote 5 into slot 3 and drop the old slot 3.
def project (k : Nat) := k%8 + 8*(k/32%2) + 16*(k/16%2)
def liftKey (k : Nat) := k%8 + 32*(k/8%2) + 16*(k/16%2)
theorem projection : ∀ k : Fin 64, project k.val < 32 ∧
    (liftKey (project k.val) = k.val ∨ liftKey (project k.val)+8 = k.val) := by decide
theorem transport (pick : Nat → Bool) (same : ∀ j : Fin 32,
    pick (liftKey j.val) = pick (liftKey j.val+8)) (k : Fin 64) :
    pick (liftKey (project k.val)) = pick k.val := by
  obtain ⟨h,e|e⟩ := projection k
  · rw [e]
  · exact (same ⟨_,h⟩).trans (congrArg pick e)

-- Certify that every other combination already loses on payload.
def exclude (v : Grid) (k : Fin 4096) (q : Nat) :=
  v.set (k.val/64) ((v[k.val/64]?.getD []).set (k.val%64) q)

theorem other (v : Grid) (k i : Fin 4096) (q : Nat)
    (good : covered (exclude v k (q+1)) q = true) (ne : i ≠ k) :
    q < entry v i := by
  have h := coverage _ _ good i
  unfold entry exclude at *
  by_cases row : k.val/64 = i.val/64
  · have col : k.val%64 ≠ i.val%64 := by omega
    rw [row,List.getElem?_set,if_pos rfl] at h
    split at h
    · simpa only [Option.getD_some,List.getElem?_set_ne col] using h
    · simp at h
  · rwa [List.getElem?_set_ne row] at h

-- Charge only the regret over each cell minimum. Never visit an over-budget tail.
def viable : List Cell → Nat → List (List Bool)
  | [], _ => [[]]
  | x::xs, left =>
    (if x.a-x.b ≤ left then (viable xs (left-(x.a-x.b))).map (false :: ·) else []) ++
    (if x.b-x.a ≤ left then (viable xs (left-(x.b-x.a))).map (true :: ·) else [])

def choices (xs : List Cell) (pick : Nat → Bool) := xs.map fun x => pick x.key
theorem survives (xs : List Cell) (pick : Nat → Bool) (left : Nat)
    (h : bill xs pick ≤ oracle xs + left) : choices xs pick ∈ viable xs left := by
  induction xs generalizing left with
  | nil => simp [viable,choices]
  | cons x xs ih =>
    have lower : oracle xs ≤ bill xs pick := by
      clear h ih
      induction xs with
      | nil => simp [oracle,bill]
      | cons y ys rest =>
        simp only [oracle,bill,List.map_cons,List.sum_cons] at *
        apply Nat.add_le_add _ rest
        unfold charge
        split <;> omega
    change charge pick x + bill xs pick ≤ min x.a x.b + oracle xs + left at h
    change pick x.key :: choices xs pick ∈ viable (x::xs) left
    unfold charge at h
    rw [viable,List.mem_append]
    cases c : pick x.key
    · simp only [c,Bool.false_eq_true,if_false] at h
      left
      rw [if_pos (by omega)]
      exact List.mem_map.mpr ⟨_,ih _ (by omega),rfl⟩
    · simp only [c,if_true] at h
      right
      rw [if_pos (by omega)]
      exact List.mem_map.mpr ⟨_,ih _ (by omega),rfl⟩

theorem support (xs : List Cell) (pick : Nat → Bool) (n cap : Nat)
    (tr : Stream xs pick n) (ok : n ≤ cap) :
    choices xs pick ∈ viable xs (cap*unitB - oracle xs) := by
  obtain ⟨w,paid,t,b,p⟩ := tr
  have loss := QuantEnvelope.transcriptBound _ _ _ _ n t b p
  rw [Nat.mul_assoc] at loss
  have bound : bill xs pick ≤ n*unitB := loss
  apply survives
  unfold unitB at *
  omega
end Compact
