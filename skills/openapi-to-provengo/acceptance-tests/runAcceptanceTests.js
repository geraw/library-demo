const { evaluateQualityGate } = require('./qualityGate');
const { fixtures } = require('./fixtures');

let passCount = 0;
let failCount = 0;

for (const fixture of fixtures) {
  const report = evaluateQualityGate(fixture);
  const exp = fixture.expected;
  const checks = [];

  checks.push(['finalStatus', report.finalStatus === exp.finalStatus, `expected ${exp.finalStatus}, got ${report.finalStatus}`]);

  if (exp.failingAxis) {
    const axisOk = report.axes[exp.failingAxis] === false;
    checks.push([`axis:${exp.failingAxis}`, axisOk, `expected axis '${exp.failingAxis}' to be false, got ${report.axes[exp.failingAxis]}`]);
  }
  if (exp.loopStatus) {
    checks.push(['loopStatus', report.correctionLoopStatus === exp.loopStatus, `expected ${exp.loopStatus}, got ${report.correctionLoopStatus}`]);
  }
  if (exp.gamingViolationExpected) {
    checks.push(['gamingViolation', report.gamingViolations.length > 0, 'expected at least one gaming violation, got none']);
  }
  if (exp.evidentiaryViolationExpected) {
    checks.push(['evidentiaryViolation', report.evidentiaryViolations.length > 0, 'expected at least one evidentiary violation, got none']);
  }

  const caseOk = checks.every(([, ok]) => ok);
  caseOk ? passCount++ : failCount++;

  console.log(`\n=== ${fixture.caseId} ===`);
  console.log(`  ${fixture.description}`);
  console.log(`  Result: ${caseOk ? 'PASS' : 'FAIL'}`);
  for (const [name, ok, msg] of checks) {
    console.log(`    [${ok ? 'ok' : 'XX'}] ${name}${ok ? '' : ' -- ' + msg}`);
  }
  console.log(`    axes: ${JSON.stringify(report.axes)}`);
  if (report.mandatoryUnresolved.length) console.log(`    mandatoryUnresolved: ${report.mandatoryUnresolved.join(', ')}`);
  if (report.optionalDeferred.length) console.log(`    optionalDeferred (disclosed, non-blocking): ${report.optionalDeferred.join(', ')}`);
  if (report.undisclosedGaps.length) console.log(`    undocumented gaps flagged: ${report.undisclosedGaps.join(', ')}`);
  if (report.gamingViolations.length) console.log(`    gamingViolations: ${JSON.stringify(report.gamingViolations)}`);
  if (report.evidentiaryViolations.length) console.log(`    evidentiaryViolations: ${JSON.stringify(report.evidentiaryViolations)}`);
  console.log(`    nextSteps:`);
  for (const step of report.nextSteps) console.log(`      - ${step}`);
}

console.log(`\n\n=== SUMMARY: ${passCount} passed, ${failCount} failed, ${fixtures.length} total ===`);
process.exit(failCount > 0 ? 1 : 0);
