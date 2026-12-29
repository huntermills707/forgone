# Tasks

## 1. Plan

- [ ] 1.1 Edit the affected items in plan.md
- [ ] 1.2 Record it with `python tools/statplan.py amend ...` (or `lock` for the initial plan) and confirm the printed status

## 2. Analysis

- [ ] 2.0 Validate again if a method changed (`python tools/statplan.py validate`)
- [ ] 2.1 Update and rerun the affected notebooks

## 3. Verify

- [ ] 3.1 `python tools/statplan.py check` reports 0 problems
