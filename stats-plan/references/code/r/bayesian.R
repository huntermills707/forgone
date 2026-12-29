library(rstanarm)      # brms has the same formulas and more families, but compiles each model
model <- stan_glmer(y ~ x + (1 | group), df, family = gaussian(), chains = 4, iter = 2000, seed = 1, refresh = 0,
                    prior = normal(0, 2.5, autoscale = TRUE))                       # prior_summary(model) shows the priors actually used
x <- as.matrix(model)[, "x"]; est <- mean(x); se <- sd(x)
ci <- quantile(x, c(.025, .975)); prob_above <- mean(x > 0.3)                      # chance the effect exceeds what matters
