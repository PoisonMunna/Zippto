# M1 · Data Quality Audit & Cleaning Log

- **Source file:** [orders.csv](../00_dataset/orders.csv) (`340,249` raw rows, 16 weeks: `2026-08-03` to `2026-11-22` IST)
- **Scripts:** [01_clean_orders.py](01_clean_orders.py) | [01_clean_orders.sql](01_clean_orders.sql)
- **Audit JSON:** [audit_summary.json](audit_summary.json)

## Issues Found, Fixes & Counts (Before vs. After)

| # | Data Issue | Rows Affected (Before) | Fix Applied | Counts After / Midnight Impact |
|---|---|---|---|---|
| **1** | **Duplicate `order_id` rows** | **3,702** extra rows (`1,133` exact duplicates + `2,569` cross-system/city-casing duplicates across `3,477` delivered, `123` refunded, `102` cancelled) | Normalize timestamps & cities first, then deduplicate on `order_id` (`ROW_NUMBER() OVER (PARTITION BY order_id)`). Confirmed `0` rows differed after normalization. | **336,547** unique rows (`0` duplicate `order_id`s remaining) |
| **2** | **Mixed UTC & IST timestamps** | **102,224** raw `legacy_pos` rows stamped in UTC (`...Z`), while `238,025` `app` rows are IST | Convert `legacy_pos` from UTC to IST (`+05:30` / `+330` min) | **Midnight window impact:** On cleaned delivered orders, **6,767** shifted *out* of `00:00–04:00` and **8,835** shifted *into* `00:00–04:00` (`+201` raw rows crossed `2026-09-28 00:00`) |
| **3** | **Inconsistent city spellings** | **102,359** non-canonical rows (`Bombay`: 15,687; `mumbai`: 15,577; `bengaluru `: 11,624; `Bangalore`: 11,578; `BLR`: 11,501; `Gurgaon`: 9,228; `gurugram`: 9,088; `hyderabad `: 9,041; `Hyd`: 9,035) | Trim whitespace, lowercase, map to 4 canonical names (`Bengaluru`, `Mumbai`, `Gurugram`, `Hyderabad`) | **4** canonical cities (`0` unmapped): Bengaluru `107,135`, Mumbai `97,030`, Gurugram `56,772`, Hyderabad `56,044` |
| **4** | **Refunds as negative rows** | **10,128** raw `REFUNDED` rows (`10,005` unique after dedup) with `-R` `order_id` suffix | Strip `-R` and link back to base `DELIVERED` order by `order_id`. All refund rows are stamped `+6.0 hours` after the original order, so linking by `order_id` prevents day/night misattribution. | **10,005** refunds matched 1:1 to delivered orders (`0` unmatched) |
| **5** | **Test orders (`is_test = True`)** | **917** raw rows (**900** unique: `870` `DELIVERED`, `30` `CANCELLED`) | Exclude `is_test = True` | **0** test orders in clean dataset |
| **6** | **Cancelled orders** | **8,793** raw rows (**8,661** unique non-test) | Filter to `status = 'DELIVERED'` | **316,981** final clean delivered orders (`143,255` pre-launch + `173,726` since launch) |
