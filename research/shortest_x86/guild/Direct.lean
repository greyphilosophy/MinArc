import proofs.SFX
example : 1269960 ∈ ([467 + 1269494, 484 + 1269494, 466 + 1269494] : List Nat) ∧ ([467 + 1269494, 484 + 1269494, 466 + 1269494] : List Nat).all (fun x => decide (1269960 ≤ x)) = true := by decide
example : 1699775 ∈ ([603 + 1699172, 650 + 1701241, 603 + 1700650] : List Nat) ∧ ([603 + 1699172, 650 + 1701241, 603 + 1700650] : List Nat).all (fun x => decide (1699775 ≤ x)) = true := by decide
example : 1361761 ∈ ([596 + 1361165, 595 + 1361304, 606 + 1361307] : List Nat) ∧ ([596 + 1361165, 595 + 1361304, 606 + 1361307] : List Nat).all (fun x => decide (1361761 ≤ x)) = true := by decide
example : 1640943 ∈ ([506 + 1640437, 936 + 2231500, 584 + 2641997] : List Nat) ∧ ([506 + 1640437, 936 + 2231500, 584 + 2641997] : List Nat).all (fun x => decide (1640943 ≤ x)) = true := by decide
example : 1703256 ∈ ([614 + 2388623, 1040 + 1702216, 691 + 2475369] : List Nat) ∧ ([614 + 2388623, 1040 + 1702216, 691 + 2475369] : List Nat).all (fun x => decide (1703256 ≤ x)) = true := by decide
example : 1666180 ∈ ([637 + 1926135, 1061 + 1665119, 714 + 2447741] : List Nat) ∧ ([637 + 1926135, 1061 + 1665119, 714 + 2447741] : List Nat).all (fun x => decide (1666180 ≤ x)) = true := by decide
example : 1640954 ∈ ([517 + 1640437, 947 + 2251436, 595 + 2641997] : List Nat) ∧ ([517 + 1640437, 947 + 2251436, 595 + 2641997] : List Nat).all (fun x => decide (1640954 ≤ x)) = true := by decide
example : 1739864 ∈ ([625 + 2391125, 1051 + 1738813, 702 + 2478505] : List Nat) ∧ ([625 + 2391125, 1051 + 1738813, 702 + 2478505] : List Nat).all (fun x => decide (1739864 ≤ x)) = true := by decide
example : 1702279 ∈ ([648 + 1934636, 1072 + 1701207, 725 + 2454929] : List Nat) ∧ ([648 + 1934636, 1072 + 1701207, 725 + 2454929] : List Nat).all (fun x => decide (1702279 ≤ x)) = true := by decide
example : MinArc.SFX.checkNumerical (fun _ => []) 3141622 [⟨.guildLz, 466, 1269494⟩, ⟨.guildOrder0, 603, 1699172⟩, ⟨.guildOrder1, 596, 1361165⟩, ⟨.numericalLz, 506, 1640437⟩, ⟨.numericalOrder0, 1040, 1702216⟩, ⟨.numericalOrder1, 1061, 1665119⟩, ⟨.numericalFoldLz, 517, 1640437⟩, ⟨.numericalFoldOrder0, 1051, 1738813⟩, ⟨.numericalFoldOrder1, 1072, 1701207⟩] 0 1269960 = true := by decide
