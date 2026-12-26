# M7 · AI Judgment: How AI Helped, Verification & Where It Was Wrong

## 1. Where AI Helped
- **Rapid anomaly discovery:** Profiled `340,249` raw rows in seconds, surfacing exact counts for mixed UTC/IST (`source_system = 'legacy_pos'`), 13 city spelling variants, cross-system duplicate `order_id`s, and test orders.
- **Boilerplate & multi-stack parity:** Generated clean, modular Python (`pandas`/`scipy`) scripts alongside matching MySQL 8/9 DDL, recursive store-night calendar CTEs, and Power BI DAX measures.
- **Statistical rigor:** Automated SRM $\chi^2$ checks, Welch t-tests, 95% confidence intervals, Difference-in-Differences spillover checks, and Week 9–16 novelty decay analysis.

## 2. How Every Output Was Checked
- **Cross-implementation parity:** Every metric in the 12-question answer table and CFO memo was verified independently in Python ([solve_12_questions.py](../03_12_questions/solve_12_questions.py), [unit_economics.py](../02_unit_economics/unit_economics.py)) and matched against the MySQL query definitions ([12_questions.sql](../03_12_questions/12_questions.sql), [unit_economics.sql](../02_unit_economics/unit_economics.sql)).
- **Boundary & invariant tests:** Checked exact `00:00:00` and `04:00:00` timestamp boundaries, verified `0` differing attributes across all `3,702` deduplicated `order_id`s after UTC→IST and city normalization, and explicitly built the 896-row store-night calendar (`16 stores × 56 nights`) to ensure zero-order store-nights would never be dropped.

## 3. Where AI / Naive Logic Was Wrong (and Caught)
1. **The `+6 hour` Refund Timestamp Trap:**  
   - *Initial flaw:* Filtering `orders` by `created_at_ist` directly for `REFUNDED` rows (instead of joining `-R` rows back to their parent `order_id`) caused **1,357 night-order refunds** to look like daytime refunds and **2,946 day-order refunds** to look like night refunds, because every `-R` refund row in this dataset is stamped **exactly +6.0 hours** after the base order (and 33 pre-launch orders had refunds stamped post-launch!).
   - *Fix:* Stripped `-R` and joined refunds 1:1 onto the base `DELIVERED` order by `order_id` before evaluating `since_launch` and `is_night`.
2. **Rounding Discrepancy on Experiment Lift (Q12):**  
   - *Initial flaw:* Formatting `(0.746706 - 0.650129) / 0.650129 * 100` to 4 decimals printed `14.8550%`, which initially led to writing `14.86%` in prose.
   - *Fix:* Checking the exact unrounded floating-point lift (`14.854997%`) confirmed that 2-decimal rounding is **`14.85%`**, matching both Python `round(..., 2)` and SQL `ROUND(..., 2)`.
3. **Flask App Missing-Column SQL Query:**  
   - *Initial flaw:* Two NL-to-SQL routes in the "Ask the Data" prototype initially queried `day_orders_since_launch` and `night_cm_before_store` directly from `experiment_users`, failing with HTTP `400` during automated `test_client()` smoke testing because those columns live in `orders_clean`.
   - *Fix:* Rewrote both queries as CTEs joining `experiment_users` with `orders_clean` and re-verified `HTTP 200` across all 11 test cases.
