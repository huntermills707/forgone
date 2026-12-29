# Tests

`pytest tests`, or faster `pytest -n auto tests` with pytest-xdist. They build throwaway projects in a temporary folder. Needs pandas, numpy, scipy, statsmodels and matplotlib.

- **test_workflow:** locking, hidden outcomes, validation, fallbacks, repairs, amendments, and what the final check catches. The same steps through the R functions, if R is installed. Quarto isn't needed: a stand-in page is written instead
- **test_records:** every change in a result is noticed, impossible numbers are refused, what stays fixed once the outcome is open, what results are made from, and upgrading old projects
- **test_languages:** the plain-text bridge, reports without code, and the Julia client, if Julia is installed. Stata and SAS can't be run, so only the names of what their clients send are checked
- **test_methods:** known answers from simulated data, published values, and Python against R

`fixtures/format1` is a finished project made by the first version of the tools. Don't regenerate it: its age is the point. If a fingerprint in `methods.py`, `log.py` or `provenance.py` changes, raise `FORMAT` in `store.py`, add a step to `migrate.py`, and add a fixture made by the version before.

Run them after changing anything in `scripts/`, or on a new version of Python, R or a package.
