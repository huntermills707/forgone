import statsmodels.formula.api as smf
fit = smf.ols("y ~ x + bs(z, df=4)", df).fit(cov_type="HC3")
est, se = fit.params["x"], fit.bse["x"]
