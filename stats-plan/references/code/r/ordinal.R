fit <- MASS::polr(factor(y) ~ x + z, df, Hess = TRUE)                              # y: 0, 1, 2, ... Positive = higher categories more likely
est <- coef(fit)[["x"]]; se <- sqrt(vcov(fit)["x", "x"])                           # log odds ratio, higher category
cuts <- sapply(c(0, 1), function(k) coef(glm(I(y > k) ~ x + z, binomial, df))[["x"]])
# unequal effects across cuts: ordinal::clm(factor(y) ~ z, nominal = ~ x, data = df). Clustered: ordinal::clmm
