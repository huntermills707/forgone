import statsmodels.api as sm
# one row per interval: id, start, stop, event (1 if the interval ended with an event), x, z
fit = sm.PHReg(df["stop"], df[["x", "z"]], status=df["event"], entry=df["start"], ties="efron").fit(groups=df["id"])
est, se = fit.params[0], fit.bse[0]      # log rate ratio, errors clustered on person
# se is nan? Some row covers no event time. Drop such rows, as in multi-state.py
