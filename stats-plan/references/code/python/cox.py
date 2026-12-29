from lifelines import CoxPHFitter, KaplanMeierFitter
from lifelines.utils import restricted_mean_survival_time
cph = CoxPHFitter().fit(df[["time", "event", "x", "z"]], "time", "event")
est, se = cph.params_["x"], cph.standard_errors_["x"]                      # log hazard ratio
km = {g: KaplanMeierFitter().fit(d["time"], d["event"]) for g, d in df.groupby("x")}
rmst_gain = restricted_mean_survival_time(km[1], t=5) - restricted_mean_survival_time(km[0], t=5)   # unadjusted, choose t in the plan
