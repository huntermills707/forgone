t <- t.test(df$y[df$x == 1], df$y[df$x == 0])                                      # Welch by default. First group minus second
est <- unname(t$estimate[1] - t$estimate[2]); se <- t$stderr; ci <- t$conf.int
