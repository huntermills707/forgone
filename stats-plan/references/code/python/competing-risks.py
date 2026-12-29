from lifelines import AalenJohansenFitter, CoxPHFitter
risk = {}
for g, d in df.groupby("x"):                                   # status: 0 censored, 1 event of interest, 2 competing
    aj = AalenJohansenFitter(calculate_variance=True, seed=1).fit(d["time"], d["status"], event_of_interest=1)
    risk[g] = aj.cumulative_density_.loc[:3].iloc[-1, 0]       # risk by time 3
hr = {k: CoxPHFitter().fit(df.assign(e=(df["status"] == k).astype(int))[["time", "e", "x", "z"]], "time", "e") for k in (1, 2)}
est, se = hr[1].params_["x"], hr[1].standard_errors_["x"]      # cause-specific log hazard ratio
