# ---- weighting, average effect in everyone ----
import numpy as np, statsmodels.formula.api as smf
# weighting, average effect in everyone
ps = smf.logit("x ~ z1 + z2", df).fit(disp=0).predict(df)
w = np.where(df["x"] == 1, df["x"].mean() / ps, (1 - df["x"].mean()) / (1 - ps))      # stabilized
fit = smf.wls("y ~ x", df, weights=w).fit(cov_type="HC1"); est, se = fit.params["x"], fit.bse["x"]
ess = w.sum() ** 2 / (w ** 2).sum()                                                    # effective sample size

# ---- difference-in-differences ----
import statsmodels.formula.api as smf
# difference-in-differences: same treatment date for all treated units
did = smf.ols("y ~ treated:post + C(unit) + C(period)", df).fit(cov_type="cluster", cov_kwds={"groups": df["unit"]})
est, se = did.params["treated:post"], did.bse["treated:post"]
