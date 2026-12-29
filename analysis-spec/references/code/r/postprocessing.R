fit <- glm(y ~ x * z, binomial, df)                                                 # an interaction: no single coefficient is "the effect"
r <- sp_contrast(fit, df, list(x = 1), list(x = 0))                                 # average difference in risk, with everyone's own z
est <- r$estimate; se <- r$se                                                       # marginaleffects::avg_comparisons() covers more model types
