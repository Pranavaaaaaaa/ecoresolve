# Phase 8 UI parity: screen = map = highlighted row = CSV = printable brief (2026-12-19)

*Checked in a browser on the packaged 7.0.1 (`reports/phase8/after/`); CSVs are the files actually downloaded and parsed.
Values are additionally checked against the evidence in `reports/phase8/values_verification.json` (46/46).*

| sequence | screen | map | highlighted row | CSV `is_selected` / header | brief | 7.0.0 |
|---|---|---|---|---|---|---|
| 1. Compare, select rank 5 (X05 → X16), then **2021 map only** | X05 → X13 (rank 2), note "Your selected row (rank 5 …) is set aside" | X05 out, X13 proposed | rank 2 | rank 2 only; `# comparator: rank 2, X05 → X13 (2021-only preference (display only))` | Keep all five vs X05 → X13 | CSV marked rank 5 |
| 2. Rank 5 again under six scenarios, then **Decision** | "Keeping is 3.09 pp better than X05 → X13"; note that the Compare selection is set aside | X13 proposed; kept plan whole | — | rank 2 only; comparator line names X05 → X13 | table column X05 → X13; difference for the same plan | brief table X16 under an X13 statement; CSV rank 5 |
| 3a. Filter **Block out = X06** with rank 7 (X05 → X10) selected | "The compared plan is hidden by your current filter" + **Show all rows** | rank-7 plan still shown (X05 out, X10 proposed) | none | 22 rows exported; no row marked; `NOT among the exported rows (hidden by the current filter)` | — | no notice; header silent |
| 3b. Sort by worst case, descending | order follows the sort | — | rank 7 | rank 7 marked; rows in the visible order | — | passed |
| 3c. **Hectares** | hectare chart and table | — | rank 7 | `units: hectares`; `{scenario}_plan_area_ha` and `_best_five_area_ha` (min/max for 2021); ranking columns named `*_regret_pct` | — | hectares written under % column names |
| 3d. **What if X05 is unavailable?** | dashed SIMULATED banner; X13 and X14 tie, X13 first | X05 unavailable, X13 proposed | feasible rank 1 | file `…_SIMULATED_x05_unavailable.csv`, `is_shown_replacement` column | SIMULATED in title and scenario line | passed |
| 3e. **Reset** | real view restored; button label without SIMULATED | kept plan | — | real export | real brief | passed |

**Print per stage** (PDFs in `reports/phase8/after/screenshots/`):

| stage | legend | decision content | replay-order convention line |
|---|---|---|---|
| S00_archive | dots only ("eligibility and plans are assessed only from Stage A") | none | present |
| M2021-06 | dots only | none | present |
| A_design_maps | kept / eligible / excluded | Stage-A plan; no 2021 content | present |
| B_wc2021 | kept / proposed / eligible / excluded | keep vs compared plan | present |
