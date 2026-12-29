# ---- start within 2 intervals, against never starting ----
import longitudinal as lg
d = df.assign(l_prev=lg.lag(df, "id", "time", "l"), a_prev=lg.lag(df, "id", "time", "a"), started=lg.ever_before(df, "id", "time", "a"))
r = lg.weighting(d, "id", "time", "a", "y", treat="C(time) + l + l_prev + a_prev + age", A=lg.start_within(2), B=lambda d: 0,
                 cens="cens", left="C(time) + l + a + age", bound=.01, boot=200, seed=1)                    # cloning, censoring and weighting. Use boot=1000 for the real run
est, se = r["estimate"], r["se"]                                                                           # risk difference by the end. r["curves"]: risk after each interval
# Stay on the first treatment (a = 1 for A, 0 for B): A=lambda d: 1, B=lambda d: 0
# If nobody stops once started, add decided=lambda d: d.a_prev == 0
# Second estimator, as S: lg.tmle(..., outcome="a + l + l_prev + a_prev + age") with the same strategies
