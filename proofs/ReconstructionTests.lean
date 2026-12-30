import proofs.Reconstruction

namespace MinArc.Reconstruction.Examples

-- The cheapest incoming edges form a cycle. Paying to seed block 1
-- allows a reverse reference to recover block 0.
def seeds : List (Action 2) := [⟨0, [], 13, 0⟩, ⟨1, [], 9, 1⟩]
def refs : List (Action 2) := [⟨0, [1], 2, 2⟩, ⟨1, [0], 3, 3⟩]
def edges := seeds ++ refs
def tree : List (Action 2) := [⟨1, [], 9, 1⟩, ⟨0, [1], 2, 2⟩]
def cuts : List (Cut 2) := [⟨0, [], 2⟩, ⟨1, [], 3⟩, ⟨0, [1], 6⟩]

example : Optimal edges tree := by
  apply cutsSound (cuts := cuts)
  decide +kernel

example : valid edges empty refs = false := by decide +kernel
example : valid edges empty (tree ++ tree) = false := by decide +kernel
example : checkCuts edges tree [⟨0, [], 11⟩] = false := by decide +kernel

-- A third block can use both parents after they have been recovered.
def menu : List (Action 3) :=
  [⟨0, [], 13, 0⟩, ⟨1, [], 9, 1⟩, ⟨0, [1], 2, 2⟩, ⟨1, [0], 3, 3⟩,
   ⟨2, [], 20, 4⟩, ⟨2, [0,1], 1, 5⟩]
def plan : List (Action 3) := [⟨1, [], 9, 1⟩, ⟨0, [1], 2, 2⟩, ⟨2, [0,1], 1, 5⟩]
def table : Table 3 :=
  [([],0), ([0],13), ([1],9), ([0,1],11), ([2],20), ([0,2],33), ([1,2],29),
   ([0,1,2],12)]

example : Optimal menu plan := by
  apply tableSound (table := table)
  decide +kernel

example : checkTable menu plan (table.take 7) = false := by decide +kernel
example : checkTable menu plan (table.take 7 ++ [([0,1,2],13)]) = false := by decide +kernel
example : valid menu empty [⟨1, [], 9, 1⟩, ⟨2, [0,1], 1, 5⟩, ⟨0, [1], 2, 2⟩] = false :=
  by decide +kernel

example : archive choose [⟨1465,[81]⟩] = 173 := by decide +kernel
example : choose ⟨10,[7]⟩ = 10 := by decide +kernel
#print axioms nonRegression
#print axioms exactReconstruction
#print axioms xorReconstruction
#print axioms prunedOptimal
#print axioms certifiedOptimal
#print axioms tableSound
#print axioms cutsSound
end MinArc.Reconstruction.Examples
