# The whole analysis, top to bottom. Run it from the project folder:  julia --project=. src/analysis.jl
# Then `quarto render`. Running it again adds nothing to the log if the results are the same, so keep random seeds fixed.
include(joinpath(@__DIR__, "..", "tools", "statplan.jl"))
using .Statplan

sp_log_versions()

# 1. Before the plan is locked: the predictors, with the outcome hidden. The first argument reads the file any way you like
# d = sp_load(path -> CSV.read(path, DataFrame), "D1")

# 2. Validate: a swap test on fake data with a strong, known effect
# sp_log_swap_test("M1"; truth = -20, estimate = est, se = se)

# 3. After `python3 tools/statplan.py lock --approved-by "name"`
# d = sp_load(path -> CSV.read(path, DataFrame), "D1"; outcome = true, why = "fit M1")
# sp_log_fit("M1"; estimate = est, se = se, low = low, high = high, p = p, n = n, spec = "y ~ x + z", scale = "mean difference")

# 4. Check the model: export outcome, fitted values and predictors to work/m1.csv, then
# sp_diagnose("ols", "work/m1.csv"; y = "y", x = ["x", "z"], out = "work/c1")
# sp_log_check("C1"; plot = "none", numbers = "none", saw = "", measured = "", figure = "work/c1.png")
