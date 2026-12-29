import statsmodels.formula.api as smf
fit = smf.logit("y ~ x * z", df).fit(disp=0)          # an interaction: no single coefficient is "the effect"
r = sp.contrast(fit, df, dict(x=1), dict(x=0))         # average difference in risk, with everyone's own z
est, se = r["estimate"], r["se"]
