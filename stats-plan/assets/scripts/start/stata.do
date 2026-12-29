* The whole analysis, top to bottom. Run it from the project folder:  do src/analysis.do
* Then `quarto render`. Running it again adds nothing to the log if the results are the same, so keep random seeds fixed.
version 14
do tools/statplan.do
sp_log_versions

* 1. Before the plan is locked: the predictors, with the outcome hidden
* sp_load D1, clear

* 2. Validate: a swap test on fake data with a strong, known effect
* sp_log_swap_test M1, truth(-20) estimate(`=_b[x]') se(`=_se[x]')

* 3. After locking the plan:  python3 tools/statplan.py lock --approved-by "name"
* sp_load D1, outcome why(fit M1) clear
* regress y x z
* matrix r = r(table)
* sp_log_fit M1, estimate(`=_b[x]') se(`=_se[x]') low(`=r["ll","x"]') high(`=r["ul","x"]') p(`=r["pvalue","x"]') n(`e(N)') spec(y ~ x + z) scale(mean difference)

* 4. Check the model: export outcome, fitted values and predictors to work/m1.csv, run tools/diagnose.py on it, then
* sp_log_check C1, plot(none) numbers(none) saw() measured() figure(work/c1.png)
