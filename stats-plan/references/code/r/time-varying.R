# ---- event by the end: TMLE ----
source("tools/longitudinal.R")
d <- df; d$l_prev <- lg_lag(d, "id", "time", "l"); d$a_prev <- lg_lag(d, "id", "time", "a")                # history must be in columns
d$l_prev2 <- lg_lag(d, "id", "time", "l", 2); d$a_prev2 <- lg_lag(d, "id", "time", "a", 2)
always <- function(d) 1; never <- function(d) 0
treat <- "factor(time) + l + l_prev + a_prev + age"                                                        # chance of treatment, from what was known by then
left <- "factor(time) + l + a + age"                                                                       # chance of leaving
outcome <- "a + l + l_prev + a_prev + l_prev2 + a_prev2 + age"                                             # refitted at every interval
# before the lock, with the outcome hidden: lg_support(d, "id", "time", "a", NULL, treat, list(always = always, never = never), cens = "cens", left = left)
r <- lg_tmle(d, "id", "time", "a", "y", treat, outcome, always, never, cens = "cens", left = left, bound = .01)
est <- r$estimate; se <- r$se                                                                              # risk with everyone treated minus nobody. at_a, at_b: each risk
# S items: lg_weighting(d, "id", "time", "a", "y", treat, always, never, cens = "cens", left = left), lg_gcomp(d, "id", "time", "a", "y", outcome, always, never, cens = "cens")

# ---- marginal structural model: effect per interval on treatment ----
source("tools/longitudinal.R"); library(sandwich)
d <- df[order(df$id, df$time), ]; d$a_prev <- lg_lag(d, "id", "time", "a"); d$months <- ave(d$a, d$id, FUN = cumsum)
d$w <- lg_stabilized(d, "id", "time", "a", treat = "factor(time) + l + a_prev + age", treat_num = "factor(time) + a_prev", cens = "cens", left = "factor(time) + l + a + age", left_num = "factor(time) + a")
# w should average about 1 in every interval: with(d[d$cens == 0, ], tapply(w, time, mean))
last <- d[d$time == max(d$time) & d$cens == 0, ]                                                           # a value measured at the end, one row per person
fit <- lm(y ~ months, last, weights = w); est <- coef(fit)[["months"]]; se <- sqrt(vcovHC(fit, type = "HC1")["months", "months"])
