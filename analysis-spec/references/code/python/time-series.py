import statsmodels.formula.api as smf
# t: 0, 1, 2, ...; post: 1 after the change; since: periods since the change (0 before); month: 1-12
fit = smf.glsar("y ~ t + post + since + C(month)", df, rho=1).iterative_fit(10)      # rho=1: first-order autocorrelation
est, se = fit.params["post"], fit.bse["post"]      # jump in level; fit.params["since"] is the change in slope
