library(survival)
# one row per interval: id, start, stop, event (1 if the interval ended with an event), x, z
fit <- coxph(Surv(start, stop, event) ~ x + z, df, cluster = id, ties = "efron")
est <- coef(fit)[["x"]]; se <- sqrt(vcov(fit)["x", "x"])                           # log rate ratio, errors clustered on person
