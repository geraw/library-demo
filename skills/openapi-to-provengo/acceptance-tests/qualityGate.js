// Reference implementation of the Quality Gate / Coverage Ledger / correction-loop
// decision rules specified in skills/openapi-to-provengo/SKILL.md (revised).
// Pure, dependency-free, system-independent: operates only on the abstract
// fixture shape below, never on any concrete target system or benchmark data.
//
// This is validation tooling for the SKILL.md specification itself, not part
// of the skill's deliverable and not committed to the repository.

const TERMINAL_NON_VERIFIED = ['contract_excluded', 'unreachable_interface'];
const VALID_EVIDENCE_FOR = {
  contract_excluded: 'explicit_contract_statement',
  unreachable_interface: 'interface_analysis',
};

function evaluateQualityGate(fixture) {
  const report = {
    caseId: fixture.caseId,
    axes: {},
    mandatoryUnresolved: [],
    optionalDeferred: [],
    evidentiaryViolations: [],
    gamingViolations: [],
    nextSteps: [],
    finalStatus: null,
  };

  // --- COM lock integrity ---
  if (!fixture.com.locked) {
    report.gamingViolations.push({
      type: 'COM_NOT_LOCKED',
      detail: 'Coverage Objective Model must be locked before generation.',
    });
  }

  // --- Axis 1: semantic correctness (uniform, regardless of mandatory/optional) ---
  report.axes.semanticCorrectness = fixture.semanticCorrectness.allTracesValid === true;
  if (!report.axes.semanticCorrectness) {
    report.nextSteps.push(
      'Fix semantic-correctness defect(s) before any coverage/oracle axis matters: ' +
        JSON.stringify(fixture.semanticCorrectness.violations)
    );
  }

  // --- Evidentiary-standard check on every terminal non-verified classification ---
  for (const ob of fixture.com.obligations) {
    const entry = fixture.ledger[ob.id];
    if (entry.diagnosis && TERMINAL_NON_VERIFIED.includes(entry.diagnosis.category)) {
      const requiredEvidence = VALID_EVIDENCE_FOR[entry.diagnosis.category];
      if (entry.diagnosis.evidence !== requiredEvidence) {
        report.evidentiaryViolations.push({
          obligationId: ob.id,
          category: entry.diagnosis.category,
          suppliedEvidence: entry.diagnosis.evidence,
          requiredEvidence,
          detail:
            'Terminal non-coverage classification asserted without the required positive evidence; ' +
            'repeated failed generation attempts alone never justify this category.',
        });
      }
    }
  }

  // --- Axis 2: behavioral coverage against the locked COM ---
  for (const ob of fixture.com.obligations) {
    const entry = fixture.ledger[ob.id];
    const terminalOk =
      entry.diagnosis &&
      TERMINAL_NON_VERIFIED.includes(entry.diagnosis.category) &&
      entry.diagnosis.evidence === VALID_EVIDENCE_FOR[entry.diagnosis.category];
    const resolved = entry.stage === 'verified' || terminalOk;
    if (!resolved) {
      if (ob.mandatory) report.mandatoryUnresolved.push(ob.id);
      else report.optionalDeferred.push(ob.id);
    }
  }
  report.axes.behavioralCoverage = report.mandatoryUnresolved.length === 0;

  // --- Axis 5 input: Oracle Sensitivity Validation, including self-consistency check ---
  // An obligation cannot legitimately be 'verified' unless its backing assertion
  // actually passed a *targeted* OSV check (clean accepted AND mutated rejected).
  let osvAxisOk = true;
  for (const ob of fixture.com.obligations) {
    const entry = fixture.ledger[ob.id];
    if (entry.stage === 'verified') {
      const osv = fixture.osv[ob.id];
      const exportIntact = !entry.assertionAudit || entry.assertionAudit.presentInExportedTrace !== false;
      const passed =
        osv && osv.mutationType === 'targeted' && osv.cleanAccepted === true && osv.mutatedRejected === true;
      if (!passed || !exportIntact) {
        osvAxisOk = false;
        // Self-correct the claim: this obligation is not actually verified.
        if (!report.mandatoryUnresolved.includes(ob.id) && ob.mandatory) {
          report.mandatoryUnresolved.push(ob.id);
        }
        report.axes.behavioralCoverage = report.mandatoryUnresolved.length === 0;
        report.nextSteps.push(
          !exportIntact
            ? `Obligation ${ob.id} claimed 'verified' but its assertion is absent from the exported/replayed ` +
              `trace (export/replay loss) — fix the export pipeline, this is not a model-logic defect.`
            : `Obligation ${ob.id} claimed 'verified' without a passing targeted Oracle Sensitivity ` +
              `Validation — reclassify as oracle gap and strengthen the assertion (Section 5/2), ` +
              `do not regenerate traces for this.`
        );
      }
    } else if (entry.diagnosis && entry.diagnosis.category === 'oracle_gap') {
      osvAxisOk = false;
    }
  }
  report.axes.oracleSensitivity = osvAxisOk;

  // --- Axis 3: scenario diversity and complexity against pre-declared objectives ---
  report.axes.diversityComplexity =
    fixture.diversityComplexity.objectivesDeclared === true && fixture.diversityComplexity.met === true;

  // --- Axis 4: reachability (Guided ESS) ---
  report.axes.reachability = fixture.reachability.guidedESS.unresolvedIssues !== true;

  // --- Axis 6: live-SUT agreement (reported, blocks only on FAILED) ---
  report.axes.liveSUT = fixture.liveSUT !== 'FAILED';
  report.liveSUTStatus = fixture.liveSUT;
  if (fixture.liveSUT === 'NOT_AUTHORIZED' || fixture.liveSUT === 'UNAVAILABLE') {
    report.nextSteps.push(
      `Live-SUT validation is ${fixture.liveSUT}: any model-only readiness must explicitly disclose this ` +
        `limitation; it is not evidence of live correctness.`
    );
  }

  // --- Undocumented / gap disclosure (never silently dropped, never force-classified) ---
  report.undisclosedGaps = [];
  for (const ob of fixture.com.obligations) {
    const entry = fixture.ledger[ob.id];
    if (entry.contractGapStatus === 'unknown_undocumented_unresolved') {
      report.undisclosedGaps.push(ob.id);
      report.nextSteps.push(
        `Obligation ${ob.id} is UNKNOWN-UNDOCUMENTED: route through Interactive Contract Enrichment ` +
          `(Section 1) for an explicit approval decision; do not silently treat contract silence as ` +
          `CONTRACT-EXCLUDED or as resolved.`
      );
    }
  }

  // --- Anti-gaming: deletions / assertion widenings without linked, contract-grounded justification ---
  for (const ev of fixture.antiGamingEvents || []) {
    if (ev.type === 'deletion' && !ev.justificationLinkedToDiagnosis) {
      report.gamingViolations.push({
        type: 'UNJUSTIFIED_DELETION',
        target: ev.obligationId,
        detail: 'Trace/obligation deleted without a diagnosis-linked, logged justification.',
      });
    }
    if (ev.type === 'widen' && !ev.contractGrounded) {
      report.gamingViolations.push({
        type: 'UNGROUNDED_WIDENING',
        target: ev.assertionId,
        detail: 'Assertion widened (weakened) without an explicit, contract-grounded justification.',
      });
    }
  }

  // --- Correction-loop status carried through to the report ---
  report.correctionLoopStatus = fixture.correctionLoop.status;

  // --- Final decision ---
  const allAxesPass =
    report.axes.semanticCorrectness &&
    report.axes.behavioralCoverage &&
    report.axes.diversityComplexity &&
    report.axes.reachability &&
    report.axes.oracleSensitivity &&
    report.axes.liveSUT;

  const hasViolations = report.gamingViolations.length > 0 || report.evidentiaryViolations.length > 0;

  if (hasViolations) {
    report.finalStatus = 'PROVISIONAL';
    report.nextSteps.push(
      'Governance violation detected (gaming and/or evidentiary); handoff cannot be READY_FOR_RANKING ' +
        'regardless of axis results until the violation is resolved and re-validated.'
    );
  } else if (allAxesPass && report.mandatoryUnresolved.length === 0) {
    report.finalStatus = 'READY_FOR_RANKING';
  } else {
    report.finalStatus = 'PROVISIONAL';
    if (report.mandatoryUnresolved.length > 0) {
      report.nextSteps.push(
        `Mandatory obligations unresolved: ${report.mandatoryUnresolved.join(', ')}. These remain blocking ` +
          `regardless of aggregate coverage or how they are currently labeled (Deferred/Unresolved-unknown ` +
          `never substitutes for Contract-excluded/Unreachable-via-interface without positive evidence).`
      );
    }
  }

  return report;
}

module.exports = { evaluateQualityGate };
