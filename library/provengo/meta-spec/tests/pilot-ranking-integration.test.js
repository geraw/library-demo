// Retired. This file integration-tested seven pilot ranking functions (ws1BalancedRankingFunction,
// mink2/3/5RankingFunction, iw2ProfileBRankingFunction, hy2ProfileBLinearRankingFunction,
// hy3ProfileALogRankingFunction) that were never the production winner and have been removed from
// ../ensemble-code.js under the single-winner decision (G2 / restR50BestMotifSubsetRankingFunction
// is the sole active ranking implementation). They are intentionally not restored.
//
// The pure-formula reference implementations these pilots were checked against still exist,
// unmodified, as historical research under ./ranking_function_screening/ranking_functions.js.
//
// Run with: node pilot-ranking-integration.test.js
console.log("0 passed, 0 failed (retired - see header comment)");
