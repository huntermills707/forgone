library(splines); library(sandwich)
fit <- lm(y ~ x + bs(z, df = 4), df)
est <- coef(fit)[["x"]]; se <- sqrt(vcovHC(fit, type = "HC3")["x", "x"])
