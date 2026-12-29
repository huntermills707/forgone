pois <- glm(events ~ x + z + offset(log(years)), poisson, df)
dispersion <- sum(residuals(pois, "pearson")^2) / df.residual(pois)
zeros <- c(observed = mean(df$events == 0), expected = mean(exp(-fitted(pois))))
nb <- MASS::glm.nb(events ~ x + z + offset(log(years)), df)
est <- coef(nb)[["x"]]; se <- sqrt(vcov(nb)["x", "x"])                            # log rate ratio
