import numpy as np, statsmodels.api as sm, statsmodels.formula.api as smf
logit = smf.logit("y ~ x + z", df).fit(disp=0)
r = sp.contrast(logit, df, dict(x=1), dict(x=0)); est, se = r["estimate"], r["se"]      # risk difference
rr = smf.glm("y ~ x + z", df, family=sm.families.Poisson()).fit(cov_type="HC1")
risk_ratio, risk_ratio_ci = np.exp(rr.params["x"]), np.exp(rr.conf_int().loc["x"])
