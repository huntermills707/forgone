# Amendments

Every change to the plan after it was locked. Written by `statplan.py amend`, which works out what had been seen from the logs.

## A1: t

- **Date:** 2026-12-28T17:24:44-08:00
- **Plan version:** 1 to 2
- **Items:** M1
- **Type:** repair after a failed assumption check
- **Seen:** results
- **Why:** w
- **Expected effect:** i
- **Status:** repaired: M1 after check C1. Same question, not an extra test. Both results are reported
- **Signed off:** approved by T
- **Method changed, validate again:** M1, B1

```diff
-- formula: sbp6 ~ coach + sbp0
+- formula: sbp6 ~ coach + spline(sbp0)
-- validation: argued: a standard linear model with four hundred independent people
+- validation: argued: a standard linear model with four hundred independent people and a spline
```
