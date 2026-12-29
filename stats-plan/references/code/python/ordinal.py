import statsmodels.formula.api as smf
from statsmodels.miscmodels.ordinal_model import OrderedModel
fit = OrderedModel(df["y"], df[["x", "z"]], distr="logit").fit(method="bfgs", disp=0)     # y: 0, 1, 2, ...
est, se = fit.params["x"], fit.bse["x"]                                                    # log odds ratio, higher category
cuts = {k: smf.logit("above ~ x + z", df.assign(above=(df["y"] > k).astype(int))).fit(disp=0).params["x"] for k in (0, 1)}
