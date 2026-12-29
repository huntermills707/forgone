/* The whole analysis, top to bottom. Start SAS in the project folder, or set SP_ROOT to it.
   Then `quarto render`. Running it again adds nothing to the log if the results are the same, so keep random seeds fixed. */
%let SP_ROOT=.;
%include "&SP_ROOT/tools/statplan.sas";
%sp_log_versions();

/* 1. Before the plan is locked: the predictors, with the outcome hidden */
/* %sp_load(D1, out=work.d1); */

/* 2. Validate: a swap test on fake data with a strong, known effect */
/* %sp_log_swap_test(item=M1, truth=-20, estimate=&est, se=&se); */

/* 3. After locking the plan:  python3 tools/statplan.py lock --approved-by "name" */
/* %sp_load(D1, out=work.d1, outcome=1, why=fit M1); */
/* %sp_log_fit(item=M1, estimate=&est, se=&se, low=&low, high=&high, p=&p, n=&n, spec=%str(y ~ x + z), scale=mean difference); */

/* 4. Check the model: export outcome, fitted values and predictors to work/m1.csv, run tools/diagnose.py on it, then */
/* %sp_log_check(item=C1, plot=none, numbers=none, saw=, measured=, figure=work/c1.png); */
