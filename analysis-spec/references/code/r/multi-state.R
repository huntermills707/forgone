# ---- average time in a state ----
source("tools/longitudinal.R")
states <- c("home", "hospital", "dead")
r <- lg_compare_states(df, "id", "start", "stop", "state", "next", states, "g", 1, 0, "hospital", upto = 20, begin = "home", boot = 200, seed = 1)      # 1,000 for the real run
est <- r$estimate; se <- r$se                                                                              # days in hospital, group 1 minus group 0
# every state, one group: q <- lg_state_probabilities(df[df$g == 1, ], "id", "start", "stop", "state", "next", states, begin = "home"); sapply(states, function(s) lg_time_in_state(q, s, 20))
# what = "chance": the chance of being in the state at `upto`

# ---- one kind of move: home to hospital ----
library(survival)
h <- df[df$state == "home", ]; h$event <- as.integer(!is.na(h[["next"]]) & h[["next"]] == "hospital")     # everyone at risk of the move, other moves end the row
fit <- coxph(Surv(start, stop, event) ~ g, h, cluster = id, ties = "efron"); est <- coef(fit)[["g"]]; se <- sqrt(vcov(fit)["g", "g"])
