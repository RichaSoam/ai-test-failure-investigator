# Prompt and Model Configuration Comparison

## 1. Objective

Compare investigation behaviour under two reasoning configurations using the same synthetic Authentication failure.

The comparison examines token usage and output behaviour. It is not a controlled comparison of classification accuracy.

## 2. Test case

- Input: `test_data/incoming/demo_single_scenario_report.json`
- Scenario: `auth-feature-01;scenario-01`
- Task: Investigate the Authentication failure and identify a likely cause.
- Model: `openai/gpt-oss-20b` through Groq
- Prompt size: 8,973 characters in both runs

## 3. Comparison

| Metric | Default reasoning | Low reasoning |
|---|---:|---:|
| Input tokens | 2,142 | 2,107 |
| Output tokens | 1,729 | 886 |
| Reasoning tokens | 1,067 | 422 |
| Total tokens | 3,871 | 2,993 |
| Investigation errors | 0 | 0 |
| Prompt characters | 8,973 | 8,973 |

## 4. Observations

- Low reasoning used 878 fewer total tokens.
- This represents an approximate 22.7% reduction in total token consumption.
- Output tokens decreased by 843.
- Reasoning tokens decreased by 645.
- Both runs completed successfully for the same scenario.
- The low-reasoning run still produced a likely account-lockout hypothesis.
- The investigation did not confirm the root cause because account-lock status and lockout policy evidence were unavailable.

## 5. Interpretation

The low-reasoning configuration was more token-efficient in this example.

This single-scenario comparison does not establish that low reasoning is universally better, faster or equally accurate. A larger evaluation set would be required to assess answer quality and consistency.

## 6. Operational limitation

A separate ten-failure batch classified all ten failures, but its Groq investigation calls were blocked by HTTP 429 token-per-day limits.

This is reported separately from the successful Authentication comparison. Failed provider calls are not counted as successful investigations.

## 7. Conclusion

The comparison provides evidence that reasoning configuration can materially affect token consumption. Further testing across multiple failure categories is required before selecting a default configuration for broader use.