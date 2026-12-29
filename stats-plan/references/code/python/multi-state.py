# ---- average time in a state ----
import longitudinal as lg
states = ["home", "hospital", "dead"]
r = lg.compare_states(df, "id", "start", "stop", "state", "next", states, "g", 1, 0, "hospital", upto=20, begin="home", boot=200, seed=1)      # 1,000 for the real run
est, se = r["estimate"], r["se"]                                                                           # days in hospital, group 1 minus group 0
# every state, one group: q = lg.state_probabilities(df[df.g == 1], "id", "start", "stop", "state", "next", states, begin="home"); [lg.time_in_state(q, s, 20) for s in states]
# what="chance": the chance of being in the state at `upto`

# ---- one kind of move: home to hospital ----
import numpy as np, statsmodels.api as sm
h = df[df["state"] == "home"].copy(); h["event"] = (h["next"] == "hospital").astype(int)                  # everyone at risk of the move, other moves end the row
t = np.sort(h.loc[h["event"] == 1, "stop"].unique())
h = h[np.searchsorted(t, h["stop"], "right") > np.searchsorted(t, h["start"], "right")]                    # stays with no event time inside add nothing, and can turn clustered errors into NaN
fit = sm.PHReg(h["stop"], h[["g"]].astype(float), status=h["event"], entry=h["start"], ties="efron").fit(groups=h["id"]); est, se = fit.params[0], fit.bse[0]
