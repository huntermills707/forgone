library(sandwich)
logit <- glm(y ~ x + z, binomial, df)                                              # y must be 0/1, with 1 = the event
r <- sp_contrast(logit, df, list(x = 1), list(x = 0)); est <- r$estimate; se <- r$se      # risk difference
rr <- glm(y ~ x + z, poisson, df); V <- vcovHC(rr, type = "HC1")
risk_ratio <- exp(coef(rr)[["x"]]); risk_ratio_ci <- exp(coef(rr)[["x"]] + c(-1.96, 1.96) * sqrt(V["x", "x"]))
