library(geepack)
df <- df[order(df$id, df$visit), ]                                                  # rows of one cluster must be next to each other
fit <- geeglm(y ~ x * factor(visit) + z, binomial, df, id = id, corstr = "exchangeable")
k <- "x:factor(visit)2"; est <- coef(fit)[[k]]; se <- sqrt(vcov(fit)[k, k])        # does the effect differ at visit 2? log odds scale
clusters <- length(unique(df$id))
