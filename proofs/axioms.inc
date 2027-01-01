open Lean in
run_cmd do
  let env ← getEnv
  -- Compiler-only unsafe specializations are not logical declarations.
  -- Still traverse every dependency of every safe declaration.
  let roots := env.constants.map₂.toList.filterMap fun (n,i) =>
    if i.isUnsafe then none else some n
  let (_, state) := ((roots.forM CollectAxioms.collect).run env).run {}
  for dep in state.axioms do
    unless [``propext, ``Quot.sound, ``Classical.choice, ``Lean.ofReduceBool].contains dep do
      throwError "unexpected axiom {dep}"
  -- Each imported project module is checked separately. Only admit local
  -- compiler reflection for the standard bv_decide checker or pinned files.
  if state.axioms.contains ``Lean.ofReduceBool then
    for n in roots do
      let some i := env.find? n | throwError "missing declaration {n}"
      if i.getUsedConstantsAsSet.contains ``Lean.ofReduceBool then
        IO.println s!"compiler evaluation in {n}"
        unless PINNED_NATIVE do
          let some v := i.value? | throwError "unexpected reflection in {n}"
          let some fn := v.getAppArgs[0]? | throwError "unexpected reflection in {n}"
          let some verifierExpr := (env.find? (fn.constName?.getD .anonymous)).bind ConstantInfo.value? |
            throwError "unapproved compiler evaluation in {n}"
          unless v.isAppOfArity ``Lean.ofReduceBool 3 &&
                 verifierExpr.isAppOfArity `Std.Tactic.BVDecide.Reflect.verifyBVExpr 2 do
            throwError "unapproved compiler evaluation in {n}"
  IO.println "MINARC_AUDITED"
