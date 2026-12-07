# Demo Script — AI Test Failure Investigator

## Demo objective

Demonstrate how the investigator analyses Cucumber failures, produces investigation hypotheses, handles provider limitations and keeps recovery decisions under human control.

Use only the supplied synthetic reports and synthetic application knowledge.

## Interaction 1 — Authentication failure investigation

**Input:** `test_data/incoming/demo_single_scenario_report.json`

**Action:**
1. Run the investigation CLI against the Authentication report.
2. Open the generated investigation result.
3. Review the predicted category, likely cause, confidence and supporting evidence.

**Expected observation:**
- The scenario is classified and investigated successfully.
- The investigator identifies a possible account-lockout issue.
- The result identifies missing evidence, such as account lock status and lockout policy.
- The root cause remains unconfirmed.

**Evidence to capture:**
- CLI execution output.
- Investigation result showing the hypothesis and confidence.
- Supporting failure evidence.

## Interaction 2 — KYC synchronization failure

**Input:** `test_data/incoming/demo_single_kyc_scenario_report.json`

**Action:**
1. Run the investigation CLI against the KYC report.
2. Inspect the generated investigation result.
3. Review the likely cause and recommended next steps.

**Expected observation:**
- The investigation identifies a possible synchronization issue involving a stale WebElement.
- The recommendation includes explicit waits and re-finding the element.
- The root cause remains unconfirmed.
- Retrieved knowledge documents are not strongly relevant to this particular failure.

**Evidence to capture:**
- CLI execution output.
- Investigation result showing the synchronization hypothesis.
- Retrieved knowledge or investigation evidence demonstrating the relevance limitation.

## Interaction 3 — Batch classification and provider rate limit

**Input:** `test_data/incoming/demo_10_failures_report.json`

**Action:**
1. Run the batch investigation using the supplied configuration.
2. Inspect the classification and investigation outputs.
3. Review the recorded provider errors.

**Expected observation:**
- Ten failures are classified successfully.
- The batch identifies six failure groups, including three groups with multiple scenarios.
- The Groq investigation calls encounter HTTP 429 token-per-day rate limits.
- The system records the investigation errors instead of presenting failed calls as successful investigations.

**Evidence to capture:**
- Batch execution output.
- Classification summary.
- Investigation result showing ten provider errors.

## Interaction 4 — Human recovery review and safety

**Action:**
1. Launch the Streamlit recovery approval interface.
2. Review a recovery recommendation.
3. Approve or reject a recommendation.
4. Inspect the recorded decision.
5. Review the safety restrictions.

**Expected observation:**
- The interface supports human approval and rejection.
- Decisions are recorded in the approval store.
- Safety checks prevent an unsafe retry from being approved.
- Approval does not execute a Jenkins rerun or modify a test environment.

**Evidence to capture:**
- Streamlit review screen.
- Approval or rejection result.
- Safety validation evidence.
- Approval-store record showing the decision.

## Demo conclusion

The POC demonstrates automated failure triage, investigation hypotheses, knowledge retrieval, recovery recommendations and human review.

It also exposes important limitations: LLM rate limits, retrieval relevance and the need for additional evidence before confirming root causes.

No live recovery execution is performed.