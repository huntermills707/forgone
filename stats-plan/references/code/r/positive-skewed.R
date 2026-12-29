library(sandwich)
fit <- glm(cost ~ x + z, Gamma(link = "log"), df)
est <- coef(fit)[["x"]]; se <- sqrt(vcovHC(fit, type = "HC1")["x", "x"])          # log ratio of means
