import statsmodels.formula.api as smf
def analysis(d):                                         # every step that used the data goes in here
    fit = smf.logit("y ~ x * z", d).fit(disp=0)
    return fit.predict(d.assign(x=1)).mean() - fit.predict(d.assign(x=0)).mean()
r = sp.bootstrap(df, analysis, by="clinic", n=400, seed=1)      # n=1000 or more for a real result
est, se, low, high = r["estimate"], r["se"], r["low"], r["high"]
