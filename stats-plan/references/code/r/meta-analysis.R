library(metafor)
res <- rma(yi = effect, sei = se, data = df, method = "REML", test = "knha")       # Hartung-Knapp
p <- predict(res); est <- p$pred; se <- p$se; low <- p$ci.lb; high <- p$ci.ub
prediction <- c(p$pi.lb, p$pi.ub); tau <- sqrt(res$tau2)                            # funnel(res); trimfill(res) with 10 or more studies
