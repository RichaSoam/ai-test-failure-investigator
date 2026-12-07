# Problem Framing — AI Test Failure Investigator

## 1. Problem

Automated test suites can generate large numbers of failures. QA engineers often need to inspect Cucumber reports, identify recurring patterns, compare failures across scenarios and determine whether an issue is caused by test automation, application behaviour, test data, an API or the execution environment.

This investigation can be repetitive and time-consuming. Similar failures may be analysed independently, useful historical knowledge may be overlooked, and recovery decisions may vary between engineers.

## 2. Target users

The primary users are QA automation engineers and test leads who investigate automated regression test failures and decide what action should be taken next.

## 3. Proposed solution

The AI Test Failure Investigator is a human-in-the-loop assistant that analyses Cucumber JSON reports and provides structured investigation support.

It combines:
- Deterministic rules and LLM-assisted failure classification.
- Grouping of related failures and comparison of scenario results.
- Retrieval of relevant application documentation and historical knowledge.
- Investigation summaries with likely causes, confidence and supporting evidence.
- Recovery recommendations with safety checks.
- Human approval or rejection and QA feedback capture.
- Structured JSON and Excel reporting.

## 4. Expected value

The POC aims to reduce the manual effort involved in initial failure triage, make recurring patterns easier to identify, provide more consistent investigation summaries and preserve human control over recovery decisions.

It is an investigation assistant, not an autonomous test-repair system.

## 5. Scope

The POC uses synthetic Ruby Cucumber test reports and synthetic application knowledge documents.

It demonstrates classification, investigation, retrieval, recovery recommendations, approval workflows, feedback capture and reporting.

It does not connect to a production Jenkins environment, execute live retries, modify application environments or automatically change test code.

## 6. Success criteria

The POC is evaluated against the following criteria:

- Parse and analyse synthetic Cucumber JSON reports.
- Produce structured failure classifications.
- Group related failures and identify patterns.
- Generate investigation hypotheses with evidence and confidence.
- Retrieve application knowledge where relevant.
- Enforce safety rules and require human approval.
- Record review decisions and QA feedback.
- Produce usable structured reports.
- Run the automated test suite successfully.

## 7. Evaluation boundaries

The benchmark and demonstrations use synthetic data. Results should not be interpreted as proof of production accuracy.

A predicted cause is not considered confirmed unless sufficient evidence supports it. External LLM rate limits and retrieval relevance are recorded as limitations rather than hidden from the evaluation.