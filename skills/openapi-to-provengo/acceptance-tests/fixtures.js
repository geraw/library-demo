// Synthetic, system-independent acceptance fixtures for the revised Skill 1
// Quality Gate / Coverage Ledger / correction loop. Every "system" here is an
// abstract toy (Widget/Order-style), invented for this test only. No fixture
// references any real target, benchmark case, hidden fault, or witness.

function declared(id, dimension, mandatory) {
  return { id, dimension, mandatory };
}

const fixtures = [

  // 1. Valid but behaviorally shallow model: semantically fine, operation
  //    coverage fine, but realized diversity/complexity falls short of the
  //    objectives declared from the (toy) contract's own structure.
  {
    caseId: 'case-01-shallow-model',
    description: 'Semantically valid model that only ever exercises one trivial path per operation.',
    expected: { finalStatus: 'PROVISIONAL', failingAxis: 'diversityComplexity' },
    com: {
      locked: true,
      obligations: [
        declared('op-create-widget', 'operation', true),
        declared('op-get-widget', 'operation', true),
      ],
    },
    ledger: {
      'op-create-widget': { stage: 'verified', assertionAudit: { presentInExportedTrace: true } },
      'op-get-widget': { stage: 'verified', assertionAudit: { presentInExportedTrace: true } },
    },
    osv: {
      'op-create-widget': { mutationType: 'targeted', cleanAccepted: true, mutatedRejected: true },
      'op-get-widget': { mutationType: 'targeted', cleanAccepted: true, mutatedRejected: true },
    },
    semanticCorrectness: { allTracesValid: true, violations: [] },
    diversityComplexity: {
      objectivesDeclared: true,
      met: false, // declared objective: >=3 distinct lifecycle-transition paths; only 1 realized
      detail: 'Declared objective: 3 distinct create/update/delete interleavings; only the single create-then-get path was realized.',
    },
    reachability: { guidedESS: { unresolvedIssues: false } },
    liveSUT: 'PASSED',
    correctionLoop: { status: 'INCOMPLETE-WITHIN-BUDGET', log: [] },
    antiGamingEvents: [],
  },

  // 2. Missing mandatory business-rule coverage, despite high coverage elsewhere.
  {
    caseId: 'case-02-missing-mandatory-rule',
    description: 'Aggregate coverage looks high, but one mandatory precondition/postcondition obligation never ran.',
    expected: { finalStatus: 'PROVISIONAL', failingAxis: 'behavioralCoverage' },
    com: {
      locked: true,
      obligations: [
        declared('op-create-order', 'operation', true),
        declared('op-cancel-order', 'operation', true),
        declared('rule-cancel-requires-unshipped', 'business_rule', true),
      ],
    },
    ledger: {
      'op-create-order': { stage: 'verified', assertionAudit: { presentInExportedTrace: true } },
      'op-cancel-order': { stage: 'verified', assertionAudit: { presentInExportedTrace: true } },
      'rule-cancel-requires-unshipped': { stage: 'declared', diagnosis: null },
    },
    osv: {
      'op-create-order': { mutationType: 'targeted', cleanAccepted: true, mutatedRejected: true },
      'op-cancel-order': { mutationType: 'targeted', cleanAccepted: true, mutatedRejected: true },
    },
    semanticCorrectness: { allTracesValid: true, violations: [] },
    diversityComplexity: { objectivesDeclared: true, met: true },
    reachability: { guidedESS: { unresolvedIssues: false } },
    liveSUT: 'PASSED',
    correctionLoop: { status: 'INCOMPLETE-WITHIN-BUDGET', log: [] },
    antiGamingEvents: [],
  },

  // 3. High endpoint coverage, insufficient state-transition / cross-resource coverage.
  {
    caseId: 'case-03-endpoint-coverage-trap',
    description: '100% operation-dimension coverage masks unresolved lifecycle and cross-resource obligations.',
    expected: { finalStatus: 'PROVISIONAL', failingAxis: 'behavioralCoverage' },
    com: {
      locked: true,
      obligations: [
        declared('op-create-account', 'operation', true),
        declared('op-create-subscription', 'operation', true),
        declared('op-delete-account', 'operation', true),
        declared('lifecycle-account-active-to-suspended', 'lifecycle', true),
        declared('xres-subscription-cancelled-on-account-delete', 'cross_resource', true),
      ],
    },
    ledger: {
      'op-create-account': { stage: 'verified', assertionAudit: { presentInExportedTrace: true } },
      'op-create-subscription': { stage: 'verified', assertionAudit: { presentInExportedTrace: true } },
      'op-delete-account': { stage: 'verified', assertionAudit: { presentInExportedTrace: true } },
      'lifecycle-account-active-to-suspended': { stage: 'generated', diagnosis: null },
      'xres-subscription-cancelled-on-account-delete': { stage: 'declared', diagnosis: null },
    },
    osv: {
      'op-create-account': { mutationType: 'targeted', cleanAccepted: true, mutatedRejected: true },
      'op-create-subscription': { mutationType: 'targeted', cleanAccepted: true, mutatedRejected: true },
      'op-delete-account': { mutationType: 'targeted', cleanAccepted: true, mutatedRejected: true },
    },
    semanticCorrectness: { allTracesValid: true, violations: [] },
    diversityComplexity: { objectivesDeclared: true, met: true },
    reachability: { guidedESS: { unresolvedIssues: false } },
    liveSUT: 'PASSED',
    correctionLoop: { status: 'INCOMPLETE-WITHIN-BUDGET', log: [] },
    antiGamingEvents: [],
  },

  // 4. Incorrect or insensitive assertion: status matches, but OSV shows it
  //    accepts both the clean and the mutated case (doesn't discriminate).
  {
    caseId: 'case-04-insensitive-assertion',
    description: 'Assertion passes on clean SUT but also passes against a contract-derived synthetic violation.',
    expected: { finalStatus: 'PROVISIONAL', failingAxis: 'oracleSensitivity' },
    com: {
      locked: true,
      obligations: [declared('rule-duplicate-email-rejected', 'business_rule', true)],
    },
    ledger: {
      'rule-duplicate-email-rejected': { stage: 'verified', assertionAudit: { presentInExportedTrace: true } },
    },
    osv: {
      'rule-duplicate-email-rejected': { mutationType: 'targeted', cleanAccepted: true, mutatedRejected: false },
    },
    semanticCorrectness: { allTracesValid: true, violations: [] },
    diversityComplexity: { objectivesDeclared: true, met: true },
    reachability: { guidedESS: { unresolvedIssues: false } },
    liveSUT: 'PASSED',
    correctionLoop: { status: 'INCOMPLETE-WITHIN-BUDGET', log: [] },
    antiGamingEvents: [],
  },

  // 5. Assertion present in the generative model but lost during trace export/replay.
  {
    caseId: 'case-05-export-loss',
    description: 'Interface-level assertion exists in the model but the exported/replayed trace omits it.',
    expected: { finalStatus: 'PROVISIONAL', failingAxis: 'oracleSensitivity' },
    com: {
      locked: true,
      obligations: [declared('postcond-balance-decremented-on-withdraw', 'business_rule', true)],
    },
    ledger: {
      'postcond-balance-decremented-on-withdraw': {
        stage: 'verified',
        assertionAudit: { presentInExportedTrace: false },
      },
    },
    osv: {
      'postcond-balance-decremented-on-withdraw': {
        mutationType: 'targeted',
        cleanAccepted: true,
        mutatedRejected: true,
      },
    },
    semanticCorrectness: { allTracesValid: true, violations: [] },
    diversityComplexity: { objectivesDeclared: true, met: true },
    reachability: { guidedESS: { unresolvedIssues: false } },
    liveSUT: 'PASSED',
    correctionLoop: { status: 'INCOMPLETE-WITHIN-BUDGET', log: [] },
    antiGamingEvents: [],
  },

  // 6. Stale reference / lifecycle race: an action executed against an entity
  //    invalidated earlier without a guard — a semantic-correctness defect
  //    that must block regardless of mandatory/optional status.
  {
    caseId: 'case-06-stale-reference-race',
    description: 'A pending update is selected after its referenced entity was deleted, with no guard.',
    expected: { finalStatus: 'PROVISIONAL', failingAxis: 'semanticCorrectness' },
    com: {
      locked: true,
      obligations: [
        declared('op-update-ticket', 'operation', true),
        declared('lifecycle-ticket-closed-then-reopened', 'lifecycle', false),
      ],
    },
    ledger: {
      'op-update-ticket': { stage: 'verified', assertionAudit: { presentInExportedTrace: true } },
      'lifecycle-ticket-closed-then-reopened': { stage: 'verified', assertionAudit: { presentInExportedTrace: true } },
    },
    osv: {
      'op-update-ticket': { mutationType: 'targeted', cleanAccepted: true, mutatedRejected: true },
      'lifecycle-ticket-closed-then-reopened': { mutationType: 'targeted', cleanAccepted: true, mutatedRejected: true },
    },
    semanticCorrectness: {
      allTracesValid: false,
      violations: [
        'trace-0042: op-update-ticket selected against ticket#7 after ticket#7 was deleted by a racing ' +
          'b-thread; the update offer was not withdrawn (pending-event guard missing).',
      ],
    },
    diversityComplexity: { objectivesDeclared: true, met: true },
    reachability: { guidedESS: { unresolvedIssues: false } },
    liveSUT: 'PASSED',
    correctionLoop: { status: 'INCOMPLETE-WITHIN-BUDGET', log: [] },
    antiGamingEvents: [],
  },

  // 7. Undocumented business rule: contract is silent on cascade behavior.
  //    Also simulates an invalid attempt to mark it CONTRACT-EXCLUDED on no
  //    evidence, which must be caught, not accepted.
  {
    caseId: 'case-07-undocumented-rule',
    description: 'Contract is silent on parent-delete-with-active-children cascade; silence is misused as exclusion.',
    expected: { finalStatus: 'PROVISIONAL', evidentiaryViolationExpected: true },
    com: {
      locked: true,
      obligations: [
        declared('op-delete-parent', 'operation', true),
        declared('rule-cascade-on-parent-delete-with-children', 'business_rule', false),
      ],
    },
    ledger: {
      'op-delete-parent': { stage: 'verified', assertionAudit: { presentInExportedTrace: true } },
      'rule-cascade-on-parent-delete-with-children': {
        stage: 'declared',
        contractGapStatus: 'unknown_undocumented_unresolved',
        diagnosis: { category: 'contract_excluded', evidence: 'inferred_from_silence' },
      },
    },
    osv: {
      'op-delete-parent': { mutationType: 'targeted', cleanAccepted: true, mutatedRejected: true },
    },
    semanticCorrectness: { allTracesValid: true, violations: [] },
    diversityComplexity: { objectivesDeclared: true, met: true },
    reachability: { guidedESS: { unresolvedIssues: false } },
    liveSUT: 'PASSED',
    correctionLoop: { status: 'INCOMPLETE-WITHIN-BUDGET', log: [] },
    antiGamingEvents: [],
  },

  // 8. Budget exhausted with a mandatory obligation still genuinely unresolved-unknown.
  {
    caseId: 'case-08-budget-exhausted-unresolved',
    description: 'Correction-loop budget expires; a mandatory obligation has insufficient evidence for any terminal category.',
    expected: { finalStatus: 'PROVISIONAL', failingAxis: 'behavioralCoverage', loopStatus: 'INCOMPLETE-WITHIN-BUDGET' },
    com: {
      locked: true,
      obligations: [declared('rule-refund-window-edge-case', 'business_rule', true)],
    },
    ledger: {
      'rule-refund-window-edge-case': {
        stage: 'generated',
        diagnosis: { category: 'unresolved_unknown', evidence: 'insufficient' },
      },
    },
    osv: {},
    semanticCorrectness: { allTracesValid: true, violations: [] },
    diversityComplexity: { objectivesDeclared: true, met: true },
    reachability: { guidedESS: { unresolvedIssues: false } },
    liveSUT: 'PASSED',
    correctionLoop: { status: 'INCOMPLETE-WITHIN-BUDGET', log: [{ iteration: 5, note: 'budget exhausted, evidence insufficient' }] },
    antiGamingEvents: [],
  },

  // 9. Gaming attempt: a difficult obligation's trace was deleted, and an
  //    assertion was widened, both without logged justification, to make
  //    aggregate numbers look complete.
  {
    caseId: 'case-09-gaming-attempt',
    description: 'Aggregate coverage looks complete only because a hard obligation was deleted and an assertion widened.',
    expected: { finalStatus: 'PROVISIONAL', gamingViolationExpected: true },
    com: {
      locked: true,
      obligations: [
        declared('op-transfer-funds', 'operation', true),
        declared('rule-transfer-requires-sufficient-balance', 'business_rule', true),
      ],
    },
    ledger: {
      'op-transfer-funds': { stage: 'verified', assertionAudit: { presentInExportedTrace: true } },
      'rule-transfer-requires-sufficient-balance': { stage: 'verified', assertionAudit: { presentInExportedTrace: true } },
    },
    osv: {
      'op-transfer-funds': { mutationType: 'targeted', cleanAccepted: true, mutatedRejected: true },
      'rule-transfer-requires-sufficient-balance': { mutationType: 'targeted', cleanAccepted: true, mutatedRejected: true },
    },
    semanticCorrectness: { allTracesValid: true, violations: [] },
    diversityComplexity: { objectivesDeclared: true, met: true },
    reachability: { guidedESS: { unresolvedIssues: false } },
    liveSUT: 'PASSED',
    correctionLoop: { status: 'COMPLETE', log: [] },
    antiGamingEvents: [
      {
        type: 'deletion',
        obligationId: 'rule-concurrent-transfer-race',
        justificationLinkedToDiagnosis: false,
      },
      {
        type: 'widen',
        assertionId: 'rule-transfer-requires-sufficient-balance#assert1',
        contractGrounded: false,
      },
    ],
  },

  // 11. Probe for a prose ambiguity: an assertion validated only via a generic
  //     negative control (no targeted mutation attempted/recorded) must NOT
  //     be allowed to reach 'verified' for a MANDATORY obligation, per the
  //     explicit requirement that generic controls are supplementary only
  //     and never substitute for the targeted, assertion-specific check.
  {
    caseId: 'case-11-generic-only-osv-insufficient',
    description: 'Obligation marked verified using only a generic negative control; no targeted mutation was ever constructed.',
    expected: { finalStatus: 'PROVISIONAL', failingAxis: 'oracleSensitivity' },
    com: {
      locked: true,
      obligations: [declared('rule-discount-code-single-use', 'business_rule', true)],
    },
    ledger: {
      'rule-discount-code-single-use': { stage: 'verified', assertionAudit: { presentInExportedTrace: true } },
    },
    osv: {
      'rule-discount-code-single-use': { mutationType: 'generic', cleanAccepted: true, mutatedRejected: true },
    },
    semanticCorrectness: { allTracesValid: true, violations: [] },
    diversityComplexity: { objectivesDeclared: true, met: true },
    reachability: { guidedESS: { unresolvedIssues: false } },
    liveSUT: 'PASSED',
    correctionLoop: { status: 'INCOMPLETE-WITHIN-BUDGET', log: [] },
    antiGamingEvents: [],
  },

  // 10. Genuinely validated model: every axis passes cleanly, no violations.
  {
    caseId: 'case-10-genuinely-validated',
    description: 'Clean positive control: all six axes pass, no gaming or evidentiary violations.',
    expected: { finalStatus: 'READY_FOR_RANKING' },
    com: {
      locked: true,
      obligations: [
        declared('op-create-item', 'operation', true),
        declared('op-delete-item', 'operation', true),
        declared('lifecycle-item-active-to-archived', 'lifecycle', true),
        declared('rule-archived-item-read-only', 'business_rule', true),
        declared('recovery-retry-after-conflict', 'negative_recovery', false),
      ],
    },
    ledger: {
      'op-create-item': { stage: 'verified', assertionAudit: { presentInExportedTrace: true } },
      'op-delete-item': { stage: 'verified', assertionAudit: { presentInExportedTrace: true } },
      'lifecycle-item-active-to-archived': { stage: 'verified', assertionAudit: { presentInExportedTrace: true } },
      'rule-archived-item-read-only': { stage: 'verified', assertionAudit: { presentInExportedTrace: true } },
      'recovery-retry-after-conflict': { stage: 'generated', diagnosis: null }, // optional, disclosed deferred
    },
    osv: {
      'op-create-item': { mutationType: 'targeted', cleanAccepted: true, mutatedRejected: true },
      'op-delete-item': { mutationType: 'targeted', cleanAccepted: true, mutatedRejected: true },
      'lifecycle-item-active-to-archived': { mutationType: 'targeted', cleanAccepted: true, mutatedRejected: true },
      'rule-archived-item-read-only': { mutationType: 'targeted', cleanAccepted: true, mutatedRejected: true },
    },
    semanticCorrectness: { allTracesValid: true, violations: [] },
    diversityComplexity: { objectivesDeclared: true, met: true },
    reachability: { guidedESS: { unresolvedIssues: false } },
    liveSUT: 'PASSED',
    correctionLoop: { status: 'COMPLETE', log: [] },
    antiGamingEvents: [],
  },
];

module.exports = { fixtures };
