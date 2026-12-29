analysis <- function(d) {                                                           # every step that used the data goes in here
  fit <- glm(y ~ x * z, binomial, d)
  mean(predict(fit, transform(d, x = 1), type = "response")) - mean(predict(fit, transform(d, x = 0), type = "response"))
}
r <- sp_bootstrap(df, analysis, by = "clinic", n = 400, seed = 1)                   # n = 1000 or more for a real result
est <- r$estimate; se <- r$se; low <- r$low; high <- r$high
