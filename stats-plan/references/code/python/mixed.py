import statsmodels.formula.api as smf
fit = smf.mixedlm("y ~ time * x", df, groups=df["id"], re_formula="~time").fit(reml=True)
est, se = fit.params["time:x"], fit.bse["time:x"]        # difference in slopes
