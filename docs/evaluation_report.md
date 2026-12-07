# Evaluation Report — AI Test Failure Investigator

## 1. Evaluation objective

Evaluate whether the prototype can parse synthetic Cucumber reports, classify failures, generate investigation hypotheses, retrieve supporting knowledge, recommend recovery actions and enforce human review.

All evaluation data is synthetic.

## 2. Classification benchmark

An earlier 20-case synthetic benchmark produced:

- Total cases: 20
- Correct classifications: 15
- Classification accuracy: 75%

This is an initial benchmark, not a production accuracy estimate. The remaining five cases demonstrate that classification errors still need to be reviewed and addressed.

## 3. Ten-failure batch evaluation

**Input:** `test_data/incoming/demo_10_failures_report.json`

Observed results:

- Four features.
- Ten failed scenarios.
- Ten successful classifications.
- Three rule-based classifications.
- Seven Ollama classifications.
- Zero classification errors.
- Six failure groups identified.
- Three groups contained multiple scenarios.

The subsequent Groq investigation stage encountered HTTP 429 token-per-day rate limits. All ten investigation calls failed after retries.

Therefore, the batch demonstrates successful classification and grouping, but it does not demonstrate ten successful LLM investigations.

## 4. Successful individual investigations

### Authentication scenario

**Input:** `test_data/incoming/demo_single_scenario_report.json`

- Classification completed.
- Groq investigation completed successfully.
- Likely cause: test account may have been locked after exceeding the maximum login-attempt limit.
- Confidence: 0.70.
- Missing evidence: account lock status and the applicable lockout policy.
- Root cause confirmed: No.

The result is a useful investigation hypothesis, not a confirmed application defect.

### KYC scenario

**Input:** `test_data/incoming/demo_single_kyc_scenario_report.json`

- Classification completed.
- Groq investigation completed successfully.
- Likely category: synchronization.
- Likely cause: stale WebElement.
- Confidence: 0.78.
- Suggested action: use explicit waits, re-find the element and improve diagnostic logging.
- Root cause confirmed: No.

The retrieved knowledge documents were not strongly relevant to this failure. This highlights the need to improve document relevance and retrieval filtering.

## 5. Prompt configuration comparison

The same Authentication scenario was investigated using default and low reasoning configurations.

| Metric | Default | Low |
|---|---:|---:|
| Total tokens | 3,871 | 2,993 |
| Input tokens | 2,142 | 2,107 |
| Output tokens | 1,729 | 886 |
| Reasoning tokens | 1,067 | 422 |

Low reasoning reduced total token usage by approximately 22.7% in this comparison.

This is a token-efficiency observation, not proof of improved answer quality.

See `docs/prompt_comparison.md` for the detailed comparison.

## 6. Debugged failure case — Historical feedback retrieval

### Problem

Historical feedback retrieval included multiple reviewed records for the same scenario. This could cause duplicate or outdated feedback to be passed into the investigation context.

### Root cause

The retrieval query selected all reviewed records without restricting the result to the latest feedback entry for each scenario.

### Fix

Updated the retrieval query to use SQL `ROW_NUMBER()` partitioned by `scenario_id`, ordered by the latest creation timestamp and record ID. Only the latest reviewed record for each scenario is returned.

### Before and after

- Before: 33 feedback records retrieved.
- After: 3 latest records retrieved, one per scenario.
- The underlying audit history was retained; duplicate records were filtered at retrieval time.
- Automated test suite after the fix: 147 passed.

This demonstrates a real retrieval defect, its root cause, the implemented fix and the verification result.

## 7. Safety and human review evaluation

The prototype includes:

- Human approval and rejection of recovery recommendations.
- Safety validation before retry approval.
- A configured maximum retry count of one.
- A blocked live-execution mode.
- Approval and feedback persistence.
- A test verifying that a blocked retry cannot be approved.

Approval records a human decision. It does not trigger Jenkins or modify an execution environment.

## 8. Automated test validation

Latest recorded full test-suite result:

**147 tests passed.**

The test suite covers the implemented application components, including classification, investigation support, recovery safety, approval storage and execution audit behaviour.

## 9. Limitations and risks

1. The 20-case benchmark is small and synthetic.
2. A 75% benchmark accuracy leaves classification errors to address.
3. Groq rate limits prevented completion of the ten-case batch investigation.
4. Retrieved knowledge was not strongly relevant to the KYC example.
5. Successful investigation outputs are hypotheses, not confirmed root causes.
6. The prompt comparison uses one scenario and does not establish general model superiority.
7. No production Jenkins integration or live recovery execution was tested.
8. Production use would require approved data, security review, infrastructure approval and broader evaluation.

## 10. Overall assessment

The POC demonstrates an end-to-end human-in-the-loop investigation workflow, including classification, grouping, individual LLM investigation, recovery recommendations, safety checks, approval and feedback persistence.

The strongest evidence is the 147 passing tests, the 20-case classification benchmark, the two successful individual investigations, the documented provider-rate-limit handling and the debugged feedback retrieval defect.

The prototype is suitable for further controlled evaluation. It is not yet ready for autonomous recovery or production deployment.