import numpy as np, statsmodels.api as sm, statsmodels.formula.api as smf
off = np.log(df["years"])
pois = smf.glm("events ~ x + z", df, offset=off, family=sm.families.Poisson()).fit()
dispersion = pois.pearson_chi2 / pois.df_resid
zeros = (df["events"] == 0).mean(), np.exp(-pois.fittedvalues).mean()       # observed, expected
nb = smf.negativebinomial("events ~ x + z", df, offset=off).fit(disp=0, maxiter=200)
est, se = nb.params["x"], nb.bse["x"]                                       # log rate ratio
