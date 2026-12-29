library(survival)
df$state <- factor(df$status, 0:2, c("censored", "event", "competing"))            # the first level must be censoring
aj <- summary(survfit(Surv(time, state) ~ x, df), times = 3)                       # Aalen-Johansen
risk <- setNames(aj$pstate[, aj$states == "event"], aj$strata)                     # risk by time 3
j <- aj$states == "event"; risk_diff <- unname(risk[2] - risk[1]); risk_diff_se <- sqrt(sum(aj$std.err[, j]^2))      # second group minus first, two groups
hr <- lapply(1:2, function(k) coxph(Surv(time, status == k) ~ x + z, df, ties = "efron"))
est <- coef(hr[[1]])[["x"]]; se <- sqrt(vcov(hr[[1]])["x", "x"])                   # cause-specific log hazard ratio
fg <- coxph(Surv(fgstart, fgstop, fgstatus) ~ x + z, finegray(Surv(time, state) ~ ., df, etype = "event"), weights = fgwt)      # Fine-Gray
