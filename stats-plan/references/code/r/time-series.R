library(nlme)
# t: 0, 1, 2, ...; post: 1 after the change; since: periods since the change (0 before); month: 1-12
fit <- gls(y ~ t + post + since + factor(month), df, correlation = corAR1(form = ~ t))      # first-order autocorrelation, REML
est <- coef(fit)[["post"]]; se <- sqrt(vcov(fit)["post", "post"])                  # jump in level; coef(fit)[["since"]] is the change in slope
