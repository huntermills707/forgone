library(lmerTest)                                                                   # adds Satterthwaite degrees of freedom to lme4
fit <- lmer(y ~ time * x + (time | id), df, REML = TRUE)
s <- coef(summary(fit)); est <- s["time:x", "Estimate"]; se <- s["time:x", "Std. Error"]      # difference in slopes
# yes/no or counts: lme4::glmer(y ~ time * x + (1 | id), df, binomial, nAGQ = 10), or glmmTMB::glmmTMB(..., family = nbinom2)
