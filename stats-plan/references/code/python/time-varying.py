# ---- event by the end: TMLE ----
import longitudinal as lg
d = df.assign(l_prev=lg.lag(df, "id", "time", "l"), a_prev=lg.lag(df, "id", "time", "a"))                 # history must be in columns
d = d.assign(l_prev2=lg.lag(d, "id", "time", "l", 2), a_prev2=lg.lag(d, "id", "time", "a", 2))
always, never = lambda d: 1, lambda d: 0
treat = "C(time) + l + l_prev + a_prev + age"                                                              # chance of treatment, from what was known by then
left = "C(time) + l + a + age"                                                                             # chance of leaving
outcome = "a + l + l_prev + a_prev + l_prev2 + a_prev2 + age"                                              # refitted at every interval
# before the lock, with the outcome hidden: lg.support(d, "id", "time", "a", None, treat, {"always": always, "never": never}, cens="cens", left=left)
r = lg.tmle(d, "id", "time", "a", "y", treat, outcome, always, never, cens="cens", left=left, bound=.01)
est, se = r["estimate"], r["se"]                                                                           # risk with everyone treated minus nobody. at_a, at_b: each risk
# S items: lg.weighting(d, "id", "time", "a", "y", treat, always, never, cens="cens", left=left), lg.gcomp(d, "id", "time", "a", "y", outcome, always, never, cens="cens")

# ---- marginal structural model: effect per interval on treatment ----
import longitudinal as lg, statsmodels.formula.api as smf
d = df.assign(a_prev=lg.lag(df, "id", "time", "a")).sort_values(["id", "time"]); d["months"] = d.groupby("id")["a"].cumsum()
d["w"] = lg.stabilized(d, "id", "time", "a", treat="C(time) + l + a_prev + age", treat_num="C(time) + a_prev", cens="cens", left="C(time) + l + a + age", left_num="C(time) + a")
# w should average about 1 in every interval: d[d.cens == 0].groupby("time").w.mean()
last = d[(d["time"] == d["time"].max()) & (d["cens"] == 0)]                                                # a value measured at the end, one row per person
fit = smf.wls("y ~ months", last, weights=last["w"]).fit(cov_type="HC1"); est, se = fit.params["months"], fit.bse["months"]
