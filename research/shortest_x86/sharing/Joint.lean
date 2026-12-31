import Init
namespace Joint

def space : List (Nat × Nat × Nat) :=
  [(0,0,0),(0,2,128)] ++ [1,2].flatMap fun m =>
    [1,2].flatMap fun s => [128,256].map fun d => (m,s,d)

theorem unique : space.length = 10 ∧ space.Nodup := by decide

def role : List Nat := [2,6,3,15,0,1,5,12,4,11,7,9,8,14,10,13]
theorem permutation : role.length = 16 ∧ role.Nodup ∧
    role.all (· < 16) = true := by decide

def dispatch (stride : Nat) :=
  (List.range 7).map fun i => role[stride*i]!

theorem routes : dispatch 1 = [2,6,3,15,0,1,5] ∧
    dispatch 2 = [2,3,0,5,4,7,8] := by decide

theorem missRow (history : Nat) :
    23327 < 24000 + history%8 ∧ 24000 + history%8 < 24064 := by omega

-- Restoring the temporary pointer is independent of the training label.
def override {α : Type} (rows : Nat → α) (a : α) (i : Nat) :=
  if i = 0 then a else rows i

theorem restore {α : Type} (rows : Nat → α) (a : α) :
    override (override rows a) (rows 0) = rows := by
  funext i
  by_cases h : i = 0 <;> simp [override,h]

def price (m p : Nat) := 1080 + 37781 + 4573 + 18249 + m + p
end Joint
