# ---- start within 2 intervals, against never starting ----
source("tools/longitudinal.R")
d <- df; d$l_prev <- lg_lag(d, "id", "time", "l"); d$a_prev <- lg_lag(d, "id", "time", "a"); d$started <- lg_ever_before(d, "id", "time", "a")
r <- lg_weighting(d, "id", "time", "a", "y", treat = "factor(time) + l + l_prev + a_prev + age", A = lg_start_within(2), B = function(d) 0,
                  cens = "cens", left = "factor(time) + l + a + age", bound = .01, boot = 200, seed = 1)    # cloning, censoring and weighting. Use boot = 1000 for the real run
est <- r$estimate; se <- r$se                                                                              # risk difference by the end. r$curves: risk after each interval
# Stay on the first treatment (a = 1 for A, 0 for B): A = function(d) 1, B = function(d) 0
# If nobody stops once started, add decided = function(d) d$a_prev == 0
# Second estimator, as S: lg_tmle(..., outcome = "a + l + l_prev + a_prev + age") with the same strategies
