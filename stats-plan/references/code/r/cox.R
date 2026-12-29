library(survival)
cph <- coxph(Surv(time, event) ~ x + z, df, ties = "efron")
est <- coef(cph)[["x"]]; se <- sqrt(vcov(cph)["x", "x"])                           # log hazard ratio
km <- survfit(Surv(time, event) ~ x, df)
rmst <- summary(km, rmean = 5)$table[, "rmean"]; rmst_gain <- unname(rmst["x=1"] - rmst["x=0"])      # unadjusted, choose the time in the plan
ph <- cox.zph(cph)                                                                  # plot(ph): look at the shape and size, not only p
