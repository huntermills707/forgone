import statsmodels.api as sm, statsmodels.formula.api as smf
fit = smf.glm("cost ~ x + z", df, family=sm.families.Gamma(link=sm.families.links.Log())).fit(cov_type="HC1")
est, se = fit.params["x"], fit.bse["x"]          # log ratio of means
