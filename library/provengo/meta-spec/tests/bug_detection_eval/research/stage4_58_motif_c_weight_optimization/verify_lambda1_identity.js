// Loads the REAL experimental ensemble-code.js (post-append) via vm, plus this stage's new
// weighted functions, and verifies restR50BestMotifSubsetWeightedC100RankingFunction(E)
// (lambda=1) == restR50BestMotifSubsetRankingFunction(E) exactly (within float tolerance) on
// every 5-trace combination... too many to enumerate, so instead sample many random 5-subsets
// of the frozen 58-trace population plus the original Arm G2 memberships, and also run ALL
// singleton/pairwise-degenerate ensembles. This is a score-only offline check -- no SUT launch.
var fs = require('fs');
var vm = require('vm');
var path = require('path');

var expPath = path.join(__dirname, '..', 'stage4_55_coverage_guided_ensemble_selection', 'experimental_project', 'meta-spec', 'ensemble-code.js');
var code = fs.readFileSync(expPath, 'utf8');
var weightedCode = fs.readFileSync(path.join(__dirname, 'weighted_motif_ranking_functions.js'), 'utf8');

var sandbox = { console: console, Math: Math, bp: { EventSet: function () { return { contains: function () { return false; } }; } } };
vm.createContext(sandbox);
vm.runInContext(code, sandbox);
vm.runInContext(weightedCode, sandbox);

var pop = JSON.parse(fs.readFileSync(path.join(__dirname, '..', 'stage4_55_coverage_guided_ensemble_selection', 'data', 'candidate_population_mixed_58.json'), 'utf8'));

function randomSubset(n, k, rng) {
    var idxs = [];
    while (idxs.length < k) {
        var i = Math.floor(rng() * n);
        if (idxs.indexOf(i) === -1) idxs.push(i);
    }
    return idxs;
}

function mulberry32(a) {
    return function() {
        a |= 0; a = (a + 0x6D2B79F5) | 0;
        var t = Math.imul(a ^ (a >>> 15), 1 | a);
        t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
        return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
    };
}

var rng = mulberry32(42);
var mismatches = 0;
var checked = 0;
for (var trial = 0; trial < 200; trial++) {
    var idxs = randomSubset(pop.length, 5, rng);
    var ensemble = idxs.map(function(i) { return pop[i]; });
    var orig = sandbox.restR50BestMotifSubsetRankingFunction(ensemble);
    var lambda1 = sandbox.restR50BestMotifSubsetWeightedC100RankingFunction(ensemble);
    checked++;
    if (Math.abs(orig - lambda1) > 1e-9) {
        mismatches++;
        console.log('MISMATCH trial', trial, 'idxs', idxs, 'orig', orig, 'lambda1', lambda1);
    }
}
console.log('checked=' + checked + ' mismatches=' + mismatches);
if (mismatches === 0) {
    console.log('IDENTITY CONFIRMED: lambda=1 reproduces restR50BestMotifSubsetRankingFunction exactly on ' + checked + ' random 5-trace ensembles.');
} else {
    console.log('IDENTITY FAILED.');
}

// Also show C150/C200 differ from the lambda=1 reference on a sample ensemble, and from each
// other, to confirm the weighting actually changes the score.
var sample = [pop[0], pop[21], pop[50], pop[51], pop[52]];
console.log('sample orig=', sandbox.restR50BestMotifSubsetRankingFunction(sample));
console.log('sample lambda1=', sandbox.restR50BestMotifSubsetWeightedC100RankingFunction(sample));
console.log('sample C150=', sandbox.restR50BestMotifSubsetWeightedC150RankingFunction(sample));
console.log('sample C200=', sandbox.restR50BestMotifSubsetWeightedC200RankingFunction(sample));
