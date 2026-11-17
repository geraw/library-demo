// 20 candidate ranking functions for the pilot screening study. Every function reads ONLY the
// precomputed per-ensemble observation record (see build_ensembles.js's output shape below) -
// never raw events - so all 20 can be evaluated on the same dataset without rerunning sampling.
//
// Expected input shape (one entry of ensembles.json's "ensembles" array):
//   { stateCoveragePct, ctdCoveragePct, perFeatureTraceCount: {featureName: 0..5, ...} }
// STATE_FEATURE_NAMES is the fixed 5-item list (order matches production ensemble-code.js).
//
// Conventions shared by every function:
//   - S(E) in [0,1]   = stateCoveragePct/100 (fraction of 5 state features reached by the union)
//   - P(E) in [0,1]   = ctdCoveragePct/100   (fraction of 72 CTD units reached by the union)
//   - c_i(E) in 0..5  = perFeatureTraceCount[i] (how many of the 5 traces reach feature i) - 0 if
//                       the feature doesn't appear in perFeatureTraceCount at all.
// All return a number in [0,100], all deterministic (no randomness, no external state), all
// monotonic non-decreasing in S, P, and every c_i (holding the others fixed) - verified by
// ranking_function_screening.test.js's dedicated monotonicity checks per function.

const STATE_FEATURE_NAMES = [
  "LOAN_BLOCKED",
  "BOOK_LOANED_WITH_ACTIVE_HOLD",
  "LOAN_AND_HOLD_SAME_PAIR",
  "BOOK_WITH_MULTIPLE_ACTIVE_HOLDS",
  "USER_LOAN_PLUS_HOLD_DIFFERENT_BOOKS"
];

function S(ensemble) { return ensemble.stateCoveragePct / 100; }
function P(ensemble) { return ensemble.ctdCoveragePct / 100; }
function c(ensemble, feature) { return (ensemble.perFeatureTraceCount && ensemble.perFeatureTraceCount[feature]) || 0; }

function weightedLinear(ensemble, wState, wCtd) {
  return 100 * (wState * S(ensemble) + wCtd * P(ensemble));
}

// MIN-k: each feature's credit saturates at k distinct traces reaching it - rewards redundancy up
// to k, then flat. k=1 would reduce to plain presence (identical to the WS family), so this family
// uses k=2..5 only, per the task's own "MIN-2/MIN-3" examples.
function minKState(ensemble, k) {
  let sum = 0;
  for (const f of STATE_FEATURE_NAMES) sum += Math.min(c(ensemble, f), k) / k;
  return sum / STATE_FEATURE_NAMES.length;
}

// Importance-weighted presence: feature counts only as hit/not-hit (0/1), weighted by a SUBJECTIVE
// importance profile (not empirically validated - no bug ground truth is used anywhere in this
// pilot). Profiles are documented inline at their call sites below.
function importanceWeightedPresence(ensemble, weights) {
  let num = 0, den = 0;
  for (const f of STATE_FEATURE_NAMES) {
    const w = weights[f];
    den += w;
    if (c(ensemble, f) >= 1) num += w;
  }
  return num / den;
}

// Hybrid: like importanceWeightedPresence, but uses the FULL per-feature trace-frequency (0..5),
// not just presence - rewards an ensemble whose traces repeatedly, independently reach a feature,
// still subject to a subjective importance profile. freqFn maps a raw count (0..5) to [0,1].
function hybridFrequencyImportance(ensemble, weights, freqFn) {
  let num = 0, den = 0;
  for (const f of STATE_FEATURE_NAMES) {
    const w = weights[f];
    den += w;
    num += w * freqFn(c(ensemble, f));
  }
  return num / den;
}
const linearFreq = (cnt) => cnt / 5;
const logFreq = (cnt) => Math.log(1 + cnt) / Math.log(1 + 5); // dampened - diminishing returns per extra trace

// --- Subjective state-importance profiles (weights are illustrative judgment calls, not derived
// from any bug-detection evidence - this pilot has none; see report Section 8 for this caveat). ---

// Profile A - "hold-interaction emphasis": the three hold-centric anomalies are judged more
// suspicious than the two loan-centric ones.
const PROFILE_A = {
  LOAN_BLOCKED: 1, BOOK_LOANED_WITH_ACTIVE_HOLD: 3, LOAN_AND_HOLD_SAME_PAIR: 3,
  BOOK_WITH_MULTIPLE_ACTIVE_HOLDS: 3, USER_LOAN_PLUS_HOLD_DIFFERENT_BOOKS: 1
};
// Profile B - "cross-entity emphasis": features spanning two books/relations for one user judged
// most subtle/bug-prone.
const PROFILE_B = {
  LOAN_BLOCKED: 2, BOOK_LOANED_WITH_ACTIVE_HOLD: 1, LOAN_AND_HOLD_SAME_PAIR: 2,
  BOOK_WITH_MULTIPLE_ACTIVE_HOLDS: 1, USER_LOAN_PLUS_HOLD_DIFFERENT_BOOKS: 4
};
// Profile C - "moderate skew": a softened version of Profile A (same direction, smaller spread).
const PROFILE_C = {
  LOAN_BLOCKED: 1, BOOK_LOANED_WITH_ACTIVE_HOLD: 2, LOAN_AND_HOLD_SAME_PAIR: 2,
  BOOK_WITH_MULTIPLE_ACTIVE_HOLDS: 2, USER_LOAN_PLUS_HOLD_DIFFERENT_BOOKS: 1
};
// Profile D - "strong skew": near-exclusive focus on the two same-pair / multi-hold anomalies.
const PROFILE_D = {
  LOAN_BLOCKED: 1, BOOK_LOANED_WITH_ACTIVE_HOLD: 1, LOAN_AND_HOLD_SAME_PAIR: 5,
  BOOK_WITH_MULTIPLE_ACTIVE_HOLDS: 5, USER_LOAN_PLUS_HOLD_DIFFERENT_BOOKS: 1
};

// --- Nonlinear combinations of S(E) and P(E). All three are Pythagorean means (harmonic <=
// geometric <= quadratic for the same two inputs) - a deliberate methodological ladder from
// "punish the weaker dimension hardest" to "reward the stronger dimension most". ---
function geometricMean(ensemble) { return Math.sqrt(S(ensemble) * P(ensemble)); }
function harmonicMean(ensemble) {
  const s = S(ensemble), p = P(ensemble);
  if (s === 0 && p === 0) return 0; // explicit zero-handling: avoid 0/0
  return (2 * s * p) / (s + p);
}
function quadraticMean(ensemble) {
  const s = S(ensemble), p = P(ensemble);
  return Math.sqrt((s * s + p * p) / 2);
}

const RANKING_FUNCTIONS = [
  // --- Family 1: Weighted State + CTD (5) ---
  {
    id: "WS1_balanced", family: "WeightedStateCtd", name: "Balanced 50/50",
    formula: "100*(0.5*S + 0.5*P)", params: { wState: 0.5, wCtd: 0.5 },
    hypothesis: "State and CTD coverage are equally informative screening signals; mirrors the current production weights (combinedCoverageFunctionV3) as the natural baseline.",
    fn: (e) => weightedLinear(e, 0.5, 0.5)
  },
  {
    id: "WS2_state60", family: "WeightedStateCtd", name: "State-leaning 60/40",
    formula: "100*(0.6*S + 0.4*P)", params: { wState: 0.6, wCtd: 0.4 },
    hypothesis: "A mild tilt toward state coverage better reflects that suspicious business states, not raw parameter variety, are the primary bug-proxy of interest.",
    fn: (e) => weightedLinear(e, 0.6, 0.4)
  },
  {
    id: "WS3_state70", family: "WeightedStateCtd", name: "State-priority 70/30",
    formula: "100*(0.7*S + 0.3*P)", params: { wState: 0.7, wCtd: 0.3 },
    hypothesis: "Matches the task's own 'state-priority' example; tests whether a stronger state tilt changes which ensembles rank highest versus the balanced baseline.",
    fn: (e) => weightedLinear(e, 0.7, 0.3)
  },
  {
    id: "WS4_state80", family: "WeightedStateCtd", name: "Strong state-priority 80/20",
    formula: "100*(0.8*S + 0.2*P)", params: { wState: 0.8, wCtd: 0.2 },
    hypothesis: "Tests the advisor's stated preference for prioritizing suspicious states at a near-dominant weight, with CTD reduced to a minor tiebreaking signal.",
    fn: (e) => weightedLinear(e, 0.8, 0.2)
  },
  {
    id: "WS5_ctd70", family: "WeightedStateCtd", name: "CTD-priority 30/70 (contrast)",
    formula: "100*(0.3*S + 0.7*P)", params: { wState: 0.3, wCtd: 0.7 },
    hypothesis: "Deliberate contrast candidate: if parameter-class diversity were the dominant signal instead, would ranking look meaningfully different from the state-leaning candidates? Included to bound the family, not because it matches the advisor's stated preference.",
    fn: (e) => weightedLinear(e, 0.3, 0.7)
  },

  // --- Family 2: MIN-k State + CTD (4) ---
  {
    id: "MINK2", family: "MinKStateCtd", name: "MIN-2 state redundancy, 50/50",
    formula: "100*(0.5*(1/5)*sum_i min(c_i,2)/2 + 0.5*P)", params: { k: 2, wState: 0.5, wCtd: 0.5 },
    hypothesis: "A feature reached by only 1 of 5 traces is a weaker signal than one reached by 2+; MIN-2 requires modest redundancy before full credit, testing whether that changes the ranking versus plain presence.",
    fn: (e) => 100 * (0.5 * minKState(e, 2) + 0.5 * P(e))
  },
  {
    id: "MINK3", family: "MinKStateCtd", name: "MIN-3 state redundancy, 50/50",
    formula: "100*(0.5*(1/5)*sum_i min(c_i,3)/3 + 0.5*P)", params: { k: 3, wState: 0.5, wCtd: 0.5 },
    hypothesis: "Raises the redundancy bar further than MIN-2 (majority of the 5 traces must reach a feature for full credit) - tests sensitivity to the saturation threshold.",
    fn: (e) => 100 * (0.5 * minKState(e, 3) + 0.5 * P(e))
  },
  {
    id: "MINK4", family: "MinKStateCtd", name: "MIN-4 state redundancy, 50/50",
    formula: "100*(0.5*(1/5)*sum_i min(c_i,4)/4 + 0.5*P)", params: { k: 4, wState: 0.5, wCtd: 0.5 },
    hypothesis: "Near-unanimous redundancy requirement; tests whether pushing the threshold this high starves the score (most ensembles may fail to saturate any feature).",
    fn: (e) => 100 * (0.5 * minKState(e, 4) + 0.5 * P(e))
  },
  {
    id: "MINK5", family: "MinKStateCtd", name: "MIN-5 state redundancy (unanimous), 50/50",
    formula: "100*(0.5*(1/5)*sum_i min(c_i,5)/5 + 0.5*P)", params: { k: 5, wState: 0.5, wCtd: 0.5 },
    hypothesis: "Strictest variant: full credit for a feature only if ALL 5 traces reach it. Expected to be the most conservative/lowest-scoring family member, useful as a lower anchor for the family's behavior.",
    fn: (e) => 100 * (0.5 * minKState(e, 5) + 0.5 * P(e))
  },

  // --- Family 3: Importance-Weighted States + CTD (4) ---
  {
    id: "IW1_profileA", family: "ImportanceWeighted", name: "Hold-interaction emphasis, 70/30",
    formula: "100*(0.7*importanceWeightedPresence(ProfileA) + 0.3*P)", params: { profile: "A", wState: 0.7, wCtd: 0.3 },
    hypothesis: "If hold/loan co-occurrence anomalies are judged the most suspicious business states, weighting them higher should surface a different top-ranked set than uniform state weighting.",
    fn: (e) => 100 * (0.7 * importanceWeightedPresence(e, PROFILE_A) + 0.3 * P(e))
  },
  {
    id: "IW2_profileB", family: "ImportanceWeighted", name: "Cross-entity emphasis, 70/30",
    formula: "100*(0.7*importanceWeightedPresence(ProfileB) + 0.3*P)", params: { profile: "B", wState: 0.7, wCtd: 0.3 },
    hypothesis: "Tests an alternative, equally plausible subjective judgment (cross-book/user relations matter more than hold timing) against Profile A's results.",
    fn: (e) => 100 * (0.7 * importanceWeightedPresence(e, PROFILE_B) + 0.3 * P(e))
  },
  {
    id: "IW3_profileC_moderate", family: "ImportanceWeighted", name: "Moderate skew (softened A), 70/30",
    formula: "100*(0.7*importanceWeightedPresence(ProfileC) + 0.3*P)", params: { profile: "C", wState: 0.7, wCtd: 0.3 },
    hypothesis: "Tests whether a milder version of Profile A's skew still reorders ensembles meaningfully, or whether only strong skews matter at this dataset's scale.",
    fn: (e) => 100 * (0.7 * importanceWeightedPresence(e, PROFILE_C) + 0.3 * P(e))
  },
  {
    id: "IW4_profileD_strong", family: "ImportanceWeighted", name: "Strong skew, state-dominant 80/20",
    formula: "100*(0.8*importanceWeightedPresence(ProfileD) + 0.2*P)", params: { profile: "D", wState: 0.8, wCtd: 0.2 },
    hypothesis: "Near-exclusive focus on two anomaly features at a high overall state weight - the most aggressive single-purpose candidate in this family, testing whether it collapses to a near-binary ranking.",
    fn: (e) => 100 * (0.8 * importanceWeightedPresence(e, PROFILE_D) + 0.2 * P(e))
  },

  // --- Family 4: Hybrid State Frequency + Importance + CTD (4) ---
  {
    id: "HY1_profileA_linear", family: "HybridFrequencyImportance", name: "Profile A, linear frequency, 60/40",
    formula: "100*(0.6*hybrid(ProfileA, linearFreq) + 0.4*P)", params: { profile: "A", freq: "linear", wState: 0.6, wCtd: 0.4 },
    hypothesis: "Combines Profile A's importance judgment with full frequency credit (not just presence); tests whether rewarding redundancy ON TOP of importance surfaces ensembles the plain IW1 candidate misses.",
    fn: (e) => 100 * (0.6 * hybridFrequencyImportance(e, PROFILE_A, linearFreq) + 0.4 * P(e))
  },
  {
    id: "HY2_profileB_linear", family: "HybridFrequencyImportance", name: "Profile B, linear frequency, 60/40",
    formula: "100*(0.6*hybrid(ProfileB, linearFreq) + 0.4*P)", params: { profile: "B", freq: "linear", wState: 0.6, wCtd: 0.4 },
    hypothesis: "Same frequency treatment as HY1 under the alternative Profile B importance judgment - isolates how much the choice of profile (vs. the frequency mechanism) drives ranking differences.",
    fn: (e) => 100 * (0.6 * hybridFrequencyImportance(e, PROFILE_B, linearFreq) + 0.4 * P(e))
  },
  {
    id: "HY3_profileA_log", family: "HybridFrequencyImportance", name: "Profile A, log-dampened frequency, 50/50",
    formula: "100*(0.5*hybrid(ProfileA, logFreq) + 0.5*P)", params: { profile: "A", freq: "log", wState: 0.5, wCtd: 0.5 },
    hypothesis: "Diminishing returns per extra trace reaching a feature (log(1+c)/log(6)) - tests whether dampening redundancy credit (vs. HY1's linear credit) changes which ensembles rank highest.",
    fn: (e) => 100 * (0.5 * hybridFrequencyImportance(e, PROFILE_A, logFreq) + 0.5 * P(e))
  },
  {
    id: "HY4_profileC_linear_statepriority", family: "HybridFrequencyImportance", name: "Profile C, linear frequency, 70/30",
    formula: "100*(0.7*hybrid(ProfileC, linearFreq) + 0.3*P)", params: { profile: "C", freq: "linear", wState: 0.7, wCtd: 0.3 },
    hypothesis: "Moderate importance skew plus full frequency credit at a state-priority weight - a less extreme hybrid than HY1/HY2, testing the family's behavior at the advisor-preferred 70/30 split.",
    fn: (e) => 100 * (0.7 * hybridFrequencyImportance(e, PROFILE_C, linearFreq) + 0.3 * P(e))
  },

  // --- Family 5: Nonlinear State + CTD (3) ---
  {
    id: "NL1_geometric", family: "NonlinearStateCtd", name: "Geometric mean of S and P",
    formula: "100*sqrt(S*P)", params: {},
    hypothesis: "Penalizes ensembles that are lopsided (high on one dimension, near-zero on the other) more harshly than any linear weighting can - tests whether lopsided ensembles are common in this dataset.",
    fn: (e) => 100 * geometricMean(e)
  },
  {
    id: "NL2_harmonic", family: "NonlinearStateCtd", name: "Harmonic mean of S and P",
    formula: "100*(2*S*P)/(S+P), defined as 0 when S=P=0", params: {},
    hypothesis: "Harmonic mean is dominated by the SMALLER of the two dimensions even more strongly than the geometric mean - the strictest 'weakest link' candidate in the whole pilot.",
    fn: (e) => 100 * harmonicMean(e)
  },
  {
    id: "NL3_quadratic", family: "NonlinearStateCtd", name: "Quadratic (root-mean-square) mean of S and P",
    formula: "100*sqrt((S^2+P^2)/2)", params: {},
    hypothesis: "The convex counterpart to NL1/NL2: rewards the STRONGER dimension more than a linear average would, rather than punishing the weaker one - tests the opposite nonlinear bias from NL1/NL2.",
    fn: (e) => 100 * quadraticMean(e)
  }
];

if (RANKING_FUNCTIONS.length !== 20) {
  throw new Error("expected exactly 20 ranking functions, got " + RANKING_FUNCTIONS.length);
}

module.exports = { RANKING_FUNCTIONS, STATE_FEATURE_NAMES, S, P, c, PROFILE_A, PROFILE_B, PROFILE_C, PROFILE_D };
