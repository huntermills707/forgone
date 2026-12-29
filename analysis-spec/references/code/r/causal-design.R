# ---- weighting, average effect in everyone ----
library(sandwich)
ps <- fitted(glm(x ~ z1 + z2, binomial, df))
df$w <- ifelse(df$x == 1, mean(df$x) / ps, (1 - mean(df$x)) / (1 - ps))            # stabilized
fit <- lm(y ~ x, df, weights = w); est <- coef(fit)[["x"]]; se <- sqrt(vcovHC(fit, type = "HC1")["x", "x"])
ess <- sum(df$w)^2 / sum(df$w^2)                                                    # effective sample size

# ---- difference-in-differences ----
library(sandwich)
df$did <- df$treated * df$post                                                      # same treatment date for all treated units
fit <- lm(y ~ did + factor(unit) + factor(period), df)
est <- coef(fit)[["did"]]; se <- sqrt(vcovCL(fit, cluster = df$unit)["did", "did"])
