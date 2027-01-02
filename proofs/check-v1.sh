#!/usr/bin/env bash
set -eu
cd -- "$(dirname -- "$0")/.."

# Subshells isolate temporary modules and ensure cleanup on either exit path.
check_models() (
build=$(mktemp -d)
trap 'rm -rf "$build"' EXIT
mkdir "$build/proofs"
export LEAN_PATH="$build"
lean -DwarningAsError=true -o "$build/Shannon.olean" proofs/Shannon.lean
lean -DwarningAsError=true proofs/ShannonTests.lean
lean -DwarningAsError=true proofs/ShannonShared.lean
lean -DwarningAsError=true proofs/ShannonAsymmetric.lean
online=research/shortest_x86/online_asym
lean -DwarningAsError=true --run "$online/Online.lean" > "$build/online.lean.out"
g++ -std=c++17 -O2 "$online/test.cpp" -o "$build/online"
"$build/online" > "$build/online.cpp.out"
diff -u "$build/online.lean.out" "$build/online.cpp.out"
python3 -m optimization.x86 online-asym audit
lean -DwarningAsError=true "$online/Prices.lean"
printf '0 1 0 3 1 0 0 1\n' | lean -DwarningAsError=true --run proofs/ShannonStride.lean > "$build/stride"
printf '3\n' | diff -u - "$build/stride"
printf '0 0\n1 0\n0 1\n' | lean -DwarningAsError=true --run proofs/ShannonDiscovery.lean > "$build/decisions"
printf '0 0 0\n1 0 0\n2 32767 13\n' | diff -u - "$build/decisions"
python3 research/shortest_x86/shannon_evidence/check.py
lean -DwarningAsError=true research/shortest_x86/shannon_evidence/Prices.lean
lean -DwarningAsError=true proofs/Portfolio.lean
(
  cd research/shortest_x86/recursive_contexts
  lean -o "$build/Joint.olean" Joint.lean
  lean -DwarningAsError=true State.lean
)
for unit in Frontier TransformBytes Expansion; do
  lean -DwarningAsError=true -o "$build/proofs/$unit.olean" "proofs/$unit.lean"
  lean -DwarningAsError=true "proofs/${unit}Tests.lean"
done
lean -DwarningAsError=true proofs/Controller.lean
for unit in TargetRank Targets; do
  lean -DwarningAsError=true -o "$build/proofs/$unit.olean" "proofs/$unit.lean"
done
lean -DwarningAsError=true proofs/TargetsTests.lean
lean -DwarningAsError=true -o "$build/proofs/SetCertificates.olean" proofs/SetCertificates.lean
lean -DwarningAsError=true -o "$build/proofs/SetCertificatesTests.olean" proofs/SetCertificatesTests.lean
lean -DwarningAsError=true -o "$build/proofs/TransformPage.olean" proofs/TransformPage.lean
python3 -c 'import sys; sys.stdout.buffer.write(bytes(i*(i+1)//2 for i in range(12)))' > "$build/page"
python3 -m optimization.frontier_audit "$build/page" --depth 2 --concrete --lean "$build/Page.lean"
lean --root="$build" -DwarningAsError=true "$build/Page.lean"
lean -DwarningAsError=true -o "$build/proofs/Witness.olean" proofs/Witness.lean
lean -DwarningAsError=true proofs/WitnessTests.lean
lean -DwarningAsError=true -o "$build/proofs/Insufficiency.olean" proofs/Insufficiency.lean
lean -DwarningAsError=true proofs/InsufficiencyTests.lean
lean -DwarningAsError=true -o "$build/proofs/Splice.olean" proofs/Splice.lean
lean -DwarningAsError=true proofs/SpliceTests.lean
lean -DwarningAsError=true proofs/SpliceReplay.lean
for unit in Alphabet Derived Training FinalFit; do
  lean -DwarningAsError=true -o "$build/proofs/$unit.olean" "proofs/$unit.lean"
  lean -DwarningAsError=true "proofs/${unit}Tests.lean"
done
lean -DwarningAsError=true proofs/FitEvidence.lean
check_schedule() {
  local result
  result=$(lean -DwarningAsError=true --run "proofs/$1Replay.lean" "evidence/alphabets/$2.txt")
  echo "$result"
  test "$result" = "$3"
}
check_schedule Alphabet Recursive "Verified 192 descriptors, 839 bits, 3141622 bytes"
check_schedule Derived Predictor "Verified 192 schedules, 1342 bits, 3141622 bytes"
python3 -m unittest optimization.test_splice
lean -DwarningAsError=true -o "$build/proofs/Primitives.olean" proofs/Primitives.lean
lean -DwarningAsError=true proofs/Capacity.lean
python3 -m unittest research.shortest_x86.applicability.test_primitive
lean -DwarningAsError=true -o "$build/proofs/Length.olean" proofs/Length.lean
lean -DwarningAsError=true proofs/LengthTests.lean
lean -DwarningAsError=true -o "$build/proofs/ChampionBudget.olean" proofs/ChampionBudget.lean
lean -DwarningAsError=true proofs/ChampionBudgetTests.lean
lean -DwarningAsError=true proofs/ChampionTrace.lean
lean -DwarningAsError=true -o "$build/proofs/Abstraction.olean" proofs/Abstraction.lean
lean -DwarningAsError=true proofs/AbstractionTests.lean
lean -DwarningAsError=true -o "$build/proofs/Vocabulary.olean" proofs/Vocabulary.lean
lean -DwarningAsError=true proofs/VocabularyTests.lean
lean -DwarningAsError=true -o "$build/proofs/Functions.olean" proofs/Functions.lean
lean -DwarningAsError=true proofs/FunctionRun.lean
lean -DwarningAsError=true proofs/FunctionsTests.lean
lean -DwarningAsError=true -o "$build/proofs/RecursiveFunctions.olean" proofs/RecursiveFunctions.lean
lean -DwarningAsError=true proofs/RecursiveFunctionsTests.lean
python3 -m unittest optimization.test_functions
python3 -m unittest optimization.test_vocabulary
python3 -m unittest optimization.test_abstraction
lean -DwarningAsError=true -o "$build/proofs/Knowledge.olean" proofs/Knowledge.lean
lean -DwarningAsError=true proofs/KnowledgeTests.lean
lean -DwarningAsError=true -o "$build/proofs/Joint.olean" proofs/Joint.lean
lean -DwarningAsError=true proofs/JointTests.lean
lean -DwarningAsError=true -o "$build/proofs/Optimize.olean" proofs/Optimize.lean
lean -DwarningAsError=true proofs/OptimizeTests.lean
lean -DwarningAsError=true -o "$build/proofs/Competition.olean" proofs/Competition.lean
lean -DwarningAsError=true proofs/CompetitionTests.lean
lean -DwarningAsError=true -o "$build/proofs/Template.olean" proofs/Template.lean
lean -DwarningAsError=true proofs/TemplateTests.lean
lean -DwarningAsError=true -o "$build/proofs/Bank.olean" proofs/Bank.lean
lean -DwarningAsError=true proofs/BankTests.lean
for unit in Segments Reconstruction; do
  lean -DwarningAsError=true -o "$build/proofs/$unit.olean" "proofs/$unit.lean"
  lean -DwarningAsError=true "proofs/${unit}Tests.lean"
done
lean -DwarningAsError=true proofs/Steiner.lean
lean -DwarningAsError=true proofs/SteinerResults.lean
lean -DwarningAsError=true proofs/CausalGenerators.lean
python3 -m unittest optimization.test_generators
python3 -m unittest optimization.test_steiner
python3 -m optimization.graph_proof > "$build/proofs/MeasuredGraph.lean"
lean --root="$build" -DwarningAsError=true "$build/proofs/MeasuredGraph.lean"
lean -DwarningAsError=true -o "$build/proofs/Switch.olean" proofs/Switch.lean
lean -DwarningAsError=true proofs/SwitchTests.lean
lean -DwarningAsError=true -o "$build/proofs/CompactSwitch.olean" proofs/CompactSwitch.lean
lean -DwarningAsError=true proofs/CalgarySwitch.lean
lean -DwarningAsError=true -o "$build/proofs/Outcome.olean" proofs/Outcome.lean
lean -DwarningAsError=true proofs/OutcomeTests.lean
python3 -m optimization.competition > "$build/proofs/RegionData.lean"
lean --root="$build" -DwarningAsError=true -o "$build/proofs/RegionData.olean" "$build/proofs/RegionData.lean"
lean -DwarningAsError=true proofs/Recorded.lean
python3 -m unittest -v optimization.test_optimizer
python3 -m optimization.history
python3 proofs/search_costs.py
lean -DwarningAsError=true -o "$build/proofs/Mixer.olean" proofs/Mixer.lean
lean -DwarningAsError=true proofs/MixerTests.lean
lean -DwarningAsError=true proofs/V3.lean
lean -DwarningAsError=true -o "$build/proofs/SFX.olean" proofs/SFX.lean
lean -DwarningAsError=true research/shortest_x86/guild/Direct.lean
lean -DwarningAsError=true proofs/SFXTests.lean
lean -DwarningAsError=true proofs/Structured.lean
(
  cd research/shortest_x86/classes
  lean -DwarningAsError=true -o "$build/TransformClasses.olean" TransformClasses.lean
  lean -DwarningAsError=true -o "$build/Intermediate.olean" Intermediate.lean
  lean -DwarningAsError=true -o "$build/Pruning.olean" Pruning.lean
  lean -DwarningAsError=true BranchSearch.lean
  lean -DwarningAsError=true Gain.lean
  lean -DwarningAsError=true Replay.lean
  lean -DwarningAsError=true gain_evidence/Ledger.lean
  python3 -m unittest test_gain
  python3 ../frontier_cli.py gain --audit
  python3 -m unittest test_classes test_intermediate test_pruning test_branch_search
  python3 ../frontier_cli.py intermediate --audit
  python3 ../frontier_cli.py intermediate --prune --audit
  python3 ../frontier_cli.py branches --audit
  python3 -m unittest test_shtuka
  python3 ../frontier_cli.py shtuka --audit
)
lean -DwarningAsError=true proofs/Causal.lean
python3 -m unittest research.gap.test_ledger
lean -DwarningAsError=true -o "$build/proofs/PayloadGap.olean" proofs/PayloadGap.lean
lean -DwarningAsError=true proofs/ArithmeticFit.lean
lean -DwarningAsError=true proofs/DecodedGradient.lean
lean -DwarningAsError=true proofs/WeightGeometry.lean
python3 -m unittest test_geometry.WeightGeometry.test_receipts test_geometry.WeightGeometry.test_search
python3 -m unittest test_gradient.GradientTests.test_prices
lean -DwarningAsError=true -o "$build/proofs/ImageModels.olean" proofs/ImageModels.lean
lean -DwarningAsError=true -o "$build/proofs/ImageRefinement.olean" proofs/ImageRefinement.lean
lean -DwarningAsError=true proofs/ImageRouting.lean
lean -DwarningAsError=true proofs/ColorChannels.lean
python3 research/check_color.py
python3 research/check_image_routing.py
python3 research/check_refinement.py
python3 research/check_images.py
python3 -m unittest test_arithmetic_fit.FitTests.test_receipts
if [ "$#" -eq 2 ]; then
  lean --run proofs/Trace.lean "$1" "$2"
else
  python3 - "$build/input" <<'PY'
from pathlib import Path
import sys
Path(sys.argv[1]).write_bytes((b"AbCd-abc 42!\n"*4 + bytes(range(256)) +
    bytes([255])*160 + b"test words and more words\n")*2)
PY
  lean --run proofs/Trace.lean "$build/input" "$build/trace"
  echo "ffecab4e819cc1653a4c4cf22c46673d13623b88e226cbc6fedf593b78db45f2  $build/trace" | sha256sum -c -
fi
python3 -c 'import json; from optimization.portfolio import check_lean; check_lean(json.load(open("evidence/portfolio.json"))["rows"])'
)

check_preliminaries() (
lean -DwarningAsError=true proofs/EnumerationBudget.lean
bash optimization/check_guild.sh
(
  cd research/shortest_x86/association
  lean -DwarningAsError=true -o Association.olean Association.lean
  LEAN_PATH=. lean -DwarningAsError=true Prices.lean
  lean -DwarningAsError=true -o Frontier.olean Frontier.lean
  LEAN_PATH=. lean -DwarningAsError=true Coverage.lean
)
python3 -m research.shortest_x86.association.audit
python3 -m unittest research.shortest_x86.association.test_association research.shortest_x86.association.test_portfolio
python3 research/shortest_x86/double_audit.py
lean -DwarningAsError=true research/shortest_x86/DoubleBase.lean
lean -DwarningAsError=true research/shortest_x86/DoublePrices.lean
python3 -m unittest optimization.test_guild_search
lean -DwarningAsError=true proofs/X86General.lean
lean -DwarningAsError=true proofs/WalshOffer.lean
python3 research/shortest_x86/output_search/rate_check.py
lean -DwarningAsError=true research/shortest_x86/output_search/AdaptiveRate.lean
lean -DwarningAsError=true research/shortest_x86/output_search/RateMinimum.lean
python3 -m unittest test_walsh.Walsh.test_codec test_walsh.Walsh.test_price test_walsh.Walsh.test_framing
(
  cd research/shortest_x86
  python3 -m unittest dequant.test_dequant dequant.test_certificate dequant.stream.test_stream dequant.structures.test_structures
  python3 -c 'from dequant.certify import prove,HERE; prove(HERE/"evidence",check_only=True)'
  python3 -c 'from dequant.stream.runner import prove,EVIDENCE; prove(EVIDENCE,frozen=True)'
  python3 frontier_cli.py structures --audit
)
)

check_research() (
build=$(mktemp -d)
trap 'rm -rf "$build"' EXIT
mkdir "$build/proofs"
export LEAN_PATH="$build"
lean -DwarningAsError=true research/shortest_x86/context_rank/ContextRank.lean
python3 research/shortest_x86/context_rank/check.py

lean -DwarningAsError=true research/shortest_x86/conditional/Conditional.lean
lean -DwarningAsError=true research/shortest_x86/conditional/Measured.lean
python3 research/shortest_x86/conditional/test_receipt.py
python3 research/shortest_x86/frontier_cli.py conditional

lean -DwarningAsError=true research/shortest_x86/positional/Positional.lean
lean -DwarningAsError=true research/shortest_x86/positional/Joint.lean
(cd research/shortest_x86 && python3 -m unittest positional.test_search positional.test_joint)

(
  cd research/shortest_x86/derivative
  lean -DwarningAsError=true -o "$build/Learning.olean" Learning.lean
  LEAN_PATH="$build" lean -DwarningAsError=true ../rowbank/Rows.lean
  LEAN_PATH="$build" lean -DwarningAsError=true ../rowbank/Ledger.lean
  LEAN_PATH="$build" lean -DwarningAsError=true Ledger.lean
)
(
  cd research/shortest_x86/champions
  lean -DwarningAsError=true -o "$build/Champions.olean" Champions.lean
  LEAN_PATH="$build" lean -DwarningAsError=true Ledger.lean
)
python3 -m unittest research.shortest_x86.champions.test_universe
python3 -m research.shortest_x86.champions.audit

python3 -m unittest research.shortest_x86.derivative.test_search
lean -DwarningAsError=true research/shortest_x86/recurrence/Recurrence.lean
lean -DwarningAsError=true research/shortest_x86/recurrence/Prices.lean
python3 -m unittest research.shortest_x86.recurrence.test_search
python3 -m optimization.x86 recurrence audit
lean -DwarningAsError=true research/shortest_x86/recurrence/calibration/Screening.lean
lean -DwarningAsError=true research/shortest_x86/recurrence/calibration/Prices.lean
python3 -m unittest research.shortest_x86.recurrence.calibration.test_calibration
python3 -m optimization.x86 calibration audit
lean -DwarningAsError=true research/shortest_x86/applicability/Applicability.lean
lean -DwarningAsError=true research/shortest_x86/applicability/Prices.lean
python3 -m unittest research.shortest_x86.applicability.test_policy
python3 -m optimization.x86 applicability audit
(
  cd research/shortest_x86/rowbank/compact
  lean -DwarningAsError=true -o "$build/Layout.olean" Layout.lean
  LEAN_PATH="$build" lean -DwarningAsError=true Ledger.lean
)
python3 -m unittest research.shortest_x86.rowbank.test_compact
python3 research/shortest_x86/frontier_cli.py row-layout audit
python3 -m unittest research.shortest_x86.rowbank.test_search
python3 research/shortest_x86/frontier_cli.py rowbank audit
python3 research/shortest_x86/frontier_cli.py derivative-mixer audit
lean -DwarningAsError=true research/shortest_x86/synthesis/Joint.lean
(cd research/shortest_x86 && python3 -m unittest test_weighted_joint)

(
  cd research/shortest_x86/sharing
  lean -DwarningAsError=true -o "$build/Experts.olean" Experts.lean
  LEAN_PATH="$build" lean -DwarningAsError=true ExpertLedger.lean
  lean -DwarningAsError=true -o "$build/Shared.olean" Shared.lean
  lean -DwarningAsError=true Specialization.lean
  lean -DwarningAsError=true Packed.lean
  LEAN_PATH="$build" lean -DwarningAsError=true Ledger.lean
)
python3 -m unittest research.shortest_x86.sharing.test_experts
python3 research/shortest_x86/frontier_cli.py causal-experts audit
python3 -m unittest research.shortest_x86.sharing.test_shared
python3 -m unittest research.shortest_x86.sharing.test_packed
python3 research/shortest_x86/frontier_cli.py shared-corrections audit
(
  cd research/shortest_x86/architecture
  lean -DwarningAsError=true Sharing.lean
  python3 -m unittest test_sharing
  python3 ../frontier_cli.py sharing
)

lean -DwarningAsError=true research/shortest_x86/sharing/Factor.lean
python3 -m unittest research.shortest_x86.sharing.test_factor
python3 research/shortest_x86/frontier_cli.py factor99
(
  cd research/shortest_x86/tempering
  lean -DwarningAsError=true -o "$build/Tempering.olean" Tempering.lean
  lean -DwarningAsError=true Minimum.lean
)
python3 -m unittest research.shortest_x86.tempering.test_tempering
(
  cd research/shortest_x86/suffix
  lean -DwarningAsError=true -o "$build/Suffix.olean" Suffix.lean
  LEAN_PATH="$build" lean -DwarningAsError=true Prices.lean
)
python3 -m unittest research.shortest_x86.suffix.test_suffix
python3 research/shortest_x86/frontier_cli.py suffix audit
(
  cd research/shortest_x86/guild
  lean -DwarningAsError=true Archive.lean
  LEAN_PATH="$build" lean -DwarningAsError=true Minimum.lean
)
python3 -m unittest research.shortest_x86.guild.test_search
python3 -m optimization.x86 guild audit
(
  cd research/shortest_x86/followers
  lean -DwarningAsError=true -o "$build/Followers.olean" Followers.lean
  LEAN_PATH="$build" lean -DwarningAsError=true Prices.lean
)
python3 -m unittest research.shortest_x86.followers.test_followers
python3 research/shortest_x86/frontier_cli.py followers audit
(
  cd research/shortest_x86/successors
  lean -DwarningAsError=true Successors.lean
  lean -DwarningAsError=true Prices.lean
)
python3 -m unittest research.shortest_x86.successors.test_successors
python3 -m optimization.x86 successors audit
(
  cd research/shortest_x86/admission
  lean -DwarningAsError=true Admission.lean
  lean -DwarningAsError=true Prices.lean
)
python3 -m unittest research.shortest_x86.admission.test_policy
python3 -m optimization.x86 admission audit
(
  cd research/shortest_x86/word_retention
  lean -DwarningAsError=true -o "$build/WordRetention.olean" WordRetention.lean
  LEAN_PATH="$build" lean -DwarningAsError=true Prices.lean
)
python3 -m unittest research.shortest_x86.word_retention.test_word_retention
python3 research/shortest_x86/frontier_cli.py word-retention audit
(
  cd research/shortest_x86/width_tiers
  lean -DwarningAsError=true -o "$build/WidthTiers.olean" WidthTiers.lean
  LEAN_PATH="$build" lean -DwarningAsError=true Prices.lean
  LEAN_PATH="$build" lean -DwarningAsError=true Recall.lean
  LEAN_PATH="$build" lean -DwarningAsError=true Depth.lean
)
python3 -m unittest research.shortest_x86.width_tiers.test_width_tiers
python3 research/shortest_x86/frontier_cli.py width-tiers audit
python3 research/shortest_x86/frontier_cli.py width-recall audit
python3 research/shortest_x86/frontier_cli.py recall-depth audit
(
  cd research/shortest_x86/inheritance
  lean -DwarningAsError=true -o "$build/Inheritance.olean" Inheritance.lean
  LEAN_PATH="$build" lean -DwarningAsError=true Prices.lean
)
python3 -m unittest research.shortest_x86.inheritance.test_model
python3 -m optimization.x86 inheritance audit
(
  cd research/shortest_x86/inheritance
  export LEAN_PATH="$build"
  lean -DwarningAsError=true -o "$build/Transitions.olean" Transitions.lean
  lean -DwarningAsError=true TransitionPrices.lean
  lean -DwarningAsError=true -o "$build/Selective.olean" Selective.lean
  lean -DwarningAsError=true SelectivePrices.lean
  lean -DwarningAsError=true -o "$build/WeightReuse.olean" WeightReuse.lean
  lean -DwarningAsError=true ReusePrices.lean
)
python3 -m unittest research.shortest_x86.inheritance.test_transitions
python3 -m optimization.x86 transitions audit
python3 -m unittest research.shortest_x86.inheritance.test_selective
python3 -m optimization.x86 selective audit
python3 -m unittest research.shortest_x86.inheritance.test_weight_reuse
python3 -m optimization.x86 weight-reuse audit
lean -DwarningAsError=true research/shortest_x86/fisher/Calibration.lean
lean -DwarningAsError=true research/shortest_x86/fisher/FisherPrices.lean
python3 -m unittest research.shortest_x86.fisher.test_model
python3 -m optimization.x86 apm-fisher audit
lean -DwarningAsError=true research/shortest_x86/regional/RegionalPrices.lean
python3 -m unittest research.shortest_x86.regional.test_regional
python3 -m optimization.x86 regional-mixer audit
lean -DwarningAsError=true research/shortest_x86/evidence/LearningEvidence.lean
lean -DwarningAsError=true research/shortest_x86/evidence/Disagreement.lean
lean -DwarningAsError=true research/shortest_x86/evidence/Fixed.lean
lean -DwarningAsError=true research/shortest_x86/evidence/EvidencePrices.lean
python3 -m unittest research.shortest_x86.evidence.test_evidence
python3 -m optimization.x86 evidence-mixer audit
(
  cd research/shortest_x86/split
  lean -DwarningAsError=true -o "$build/Gap.olean" Gap.lean
  LEAN_PATH="$build" lean -DwarningAsError=true SplitPrices.lean
)
python3 -m unittest research.shortest_x86.split.test_split
python3 -m optimization.x86 calgary-split
(
  cd research/shortest_x86/orbits
  export LEAN_PATH="$build"
  lean -DwarningAsError=true -o "$build/Orbits.olean" Orbits.lean
  lean -DwarningAsError=true -o "$build/OrbitGrid.olean" OrbitGrid.lean
  lean -DwarningAsError=true -o "$build/JointPrices.olean" JointPrices.lean
  lean -DwarningAsError=true Character.lean
  lean -DwarningAsError=true FilterPrices.lean
  lean -DwarningAsError=true -o "$build/Second.olean" Second.lean
  lean -DwarningAsError=true SecondPrices.lean
  lean -DwarningAsError=true -o "$build/Warm.olean" Warm.lean
  lean -DwarningAsError=true WarmPrices.lean
)
python3 -m unittest research.shortest_x86.orbits.test_filters
python3 -m unittest research.shortest_x86.orbits.test_second
python3 -m unittest research.shortest_x86.orbits.test_warm
python3 -m research.shortest_x86.orbits.warm
python3 research/shortest_x86/frontier_cli.py orbit-filters audit
python3 -m unittest research.shortest_x86.orbits.test_joint
python3 research/shortest_x86/frontier_cli.py orbit-grid audit
lean -DwarningAsError=true research/shortest_x86/orbits/Prices.lean
python3 -m unittest research.shortest_x86.orbits.test_orbits
python3 research/shortest_x86/frontier_cli.py orbits audit
(
  cd research/shortest_x86/five_experts
  lean -DwarningAsError=true -o "$build/FiveExperts.olean" FiveExperts.lean
  LEAN_PATH="$build" lean -DwarningAsError=true Prices.lean
)
python3 -m unittest research.shortest_x86.five_experts.test_five
python3 research/shortest_x86/frontier_cli.py five-experts audit
(
  cd research/shortest_x86/vocabulary
  lean -DwarningAsError=true -o "$build/Vocabulary.olean" Vocabulary.lean
  LEAN_PATH="$build" lean -DwarningAsError=true Prices.lean
)
python3 -m unittest research.shortest_x86.vocabulary.test_vocabulary
python3 research/shortest_x86/frontier_cli.py vocabulary audit
lean -DwarningAsError=true research/shortest_x86/learning/Learning.lean
lean -DwarningAsError=true research/shortest_x86/learning/Prices.lean
python3 -m unittest research.shortest_x86.learning.test_learning
python3 research/shortest_x86/frontier_cli.py learning audit
lean -DwarningAsError=true research/shortest_x86/final_loss/FinalLoss.lean
lean -DwarningAsError=true research/shortest_x86/final_loss/Prices.lean
python3 -m unittest research.shortest_x86.final_loss.test_loss
python3 research/shortest_x86/frontier_cli.py final-loss
lean -DwarningAsError=true research/shortest_x86/tier_sharing/SharedTiers.lean
lean -DwarningAsError=true research/shortest_x86/tier_sharing/FullTiers.lean
python3 -m unittest research.shortest_x86.tier_sharing.test_full
python3 research/shortest_x86/frontier_cli.py tier-sharing audit
lean -DwarningAsError=true research/shortest_x86/tier_sharing/Direct.lean
lean -DwarningAsError=true research/shortest_x86/tier_sharing/DirectPrices.lean
python3 -m unittest research.shortest_x86.tier_sharing.test_direct
python3 research/shortest_x86/frontier_cli.py tier-direct audit
lean -DwarningAsError=true research/shortest_x86/four_heads/FourHeads.lean
lean -DwarningAsError=true research/shortest_x86/four_heads/Prices.lean
python3 -m unittest research.shortest_x86.four_heads.test_model
python3 research/shortest_x86/frontier_cli.py four-heads audit
lean -DwarningAsError=true research/shortest_x86/head_search/HeadSearch.lean
lean -DwarningAsError=true research/shortest_x86/head_search/Twelve.lean
lean -DwarningAsError=true research/shortest_x86/head_search/Diagnostics.lean
lean -DwarningAsError=true research/shortest_x86/head_search/Joint.lean
lean -DwarningAsError=true research/shortest_x86/head_search/Compact.lean
lean -DwarningAsError=true research/shortest_x86/head_search/TierWidths.lean
python3 -m unittest research.shortest_x86.head_search.test_tiers
python3 -m unittest research.shortest_x86.head_search.test_wide
python3 -m unittest research.shortest_x86.head_search.test_joint
python3 -m unittest research.shortest_x86.head_search.test_diagnostics
python3 -m unittest research.shortest_x86.head_search.test_twelve
python3 -m unittest research.shortest_x86.head_search.test_search
python3 research/shortest_x86/frontier_cli.py head-search audit
lean -DwarningAsError=true research/shortest_x86/fold_loss/Fold.lean
lean -DwarningAsError=true research/shortest_x86/fold_loss/Prices.lean
python3 -m unittest research.shortest_x86.fold_loss.test_fold
python3 research/shortest_x86/frontier_cli.py fold-loss
)

# Local callers retain the trace interface. CI also runs the synthesis checks
# in a fresh process without the research worker's LEAN_PATH.
if [[ $# == 1 && $1 == --ci ]]; then
  (
    check_preliminaries
    check_research
    bash proofs/check-synthesis.sh
  ) &
  research=$!
  (check_models) &
  models=$!
  status=0
  for worker in models research; do
    if wait "${!worker}"; then
      echo "Conformance worker $worker passed"
    else
      echo "Conformance worker $worker failed" >&2
      status=1
    fi
  done
  exit "$status"
fi
check_preliminaries
check_models "$@"
check_research
