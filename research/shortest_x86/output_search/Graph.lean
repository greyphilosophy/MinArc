import Init

namespace IndependentGraph

def update (cap lim floor divisor n : Nat) (observed : Bool) :=
  if observed then min cap (n+1)
  else if n > lim then floor + n/divisor else n

theorem transition (n : Nat) (b : Bool) (h : n ≤ 255) :
    update 255 5 4 4 n b ≤ 255 ∧ update 63 3 2 4 n b ≤ 255 ∧
    update 255 2 1 2 n b ≤ 255 := by
  cases b <;> simp only [update] <;> repeat first | omega | split

-- Composition of causal context expressions.
def Causal {X Y : Type} (f : List X → Y) (n : Nat) :=
  ∀ a b, List.take n a = List.take n b → f a = f b

theorem compose {X Y Z W : Type} {f : List X → Y} {g : List X → Z}
    {n : Nat} (a : Causal f n) (b : Causal g n) (op : Y → Z → W) :
    Causal (fun xs => op (f xs) (g xs)) n := by
  intro x y h
  dsimp
  rw [a x y h,b x y h]

-- A shared pure expression feeds two features and one learned row.
theorem share {A B C D E : Type} (f : A → B) (g : B → C)
    (h : B → D) (k : B → E) (x : A) :
    (let s := f x; (g s,h s,k s)) = (g (f x),h (f x),k (f x)) := rfl

-- A route and rate jointly select an update. Unrouted rows stay intact.
def train (w : Nat → Int) (row shift : Nat) (gradient : Int) (i : Nat) :=
  if i = row then max (-32767) (min 32767 (w i + gradient.tdiv (2^shift))) else w i

theorem localized (w : Nat → Int) (r s : Nat) (g : Int) :
    (∀ i, i ≠ r → train w r s g i = w i) ∧
    -32767 ≤ train w r s g r ∧ train w r s g r ≤ 32767 := by
  constructor
  · intro i h
    simp [train,h]
  · simp [train]; omega

-- Aligned pointwise loss differences telescope to the aggregate gap.
theorem gap (pairs : List (Int × Int)) :
    (pairs.map (fun p => p.1-p.2)).sum =
      (pairs.map Prod.fst).sum - (pairs.map Prod.snd).sum := by
  induction pairs with
  | nil => simp
  | cons p ps ih => simp only [List.map_cons,List.sum_cons,ih]; omega

end IndependentGraph
