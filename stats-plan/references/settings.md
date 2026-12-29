# Settings: know what the code computes

The same model name can mean different numbers in another package, version or language. Every M item has `settings`. S and B items inherit them, and state only what differs. Look the values up, set them explicitly in the code, and write them down.

## 1. Look it up, don't remember it
Read the documentation of the **installed** version, for the exact function you call:
- Python: `help(function)`, or `inspect.signature(function)`
- R: `?function`, `args(function)`, `formals(function)$argument`
- Julia: `?function`. Stata: `help command`, and `version` in the script. SAS: the procedure's documentation for your SAS/STAT release

Defaults differ between packages in the same language too. Two Cox functions in Python handle tied times differently.

## 2. Write it down
`python3 tools/statplan.py models CLASS` lists what matters for each class. Always:
- **Package, version and function:** `survival 3.5.8 coxph()`
- **What the estimate compares, and in which direction:** `log hazard ratio, program vs usual care; above 0 = readmitted sooner`
- **Which level is the event, and which group is the reference**
- **Type of standard error**

Example: `- settings: survival 3.5.8 coxph(), ties = "efron", model-based standard errors, event = status 1, log hazard ratio for program vs usual care`

Project-wide choices, such as "always HC3", go under the plan's header as text, and still into each model's `settings`.

In the code, **pass every one of these explicitly,** even when it is the default. Code categories as 0/1, or set the level order yourself. Never leave it to the alphabet.

## 3. Prove it with a swap test
One large fake dataset, coded exactly like the real one (same labels, same types), with a **strong known effect in a stated direction**. Run the planned code, then `sp.log_swap_test("M1", truth=, estimate=, se=)`.

It catches a flipped event, a swapped reference group, a reversed contrast, the wrong scale and a forgotten offset. It takes seconds, and every model whose validation is argued needs one. A full fake-data test includes it.

It does **not** catch wrong standard errors. For those, run a full test, or fit the model in a second package and compare.

## 4. Check the known pitfalls
Read `code/LANGUAGE/pitfalls.md` once, before writing code. It holds only problems that documentation doesn't make obvious, or that have caught us.

**When a check or test exposes a new one,** propose an entry to the person: what happens, the package and version, and how it was shown. Don't add plain defaults. They belong in `settings`, and a copied list goes stale.
