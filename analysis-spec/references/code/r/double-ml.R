# ---- constant effect ----
library(ranger)
learn <- function(X, t) function(new) predict(ranger(x = X, y = t, num.trees = 300, min.node.size = 10, mtry = ceiling(.7 * ncol(X)), seed = 1), new)$predictions
crossfit <- function(X, t, fold) { p <- numeric(length(t)); for (k in unique(fold)) p[fold == k] <- learn(X[fold != k, ], t[fold != k])(X[fold == k, ]); p }
double_ml <- function(df, y, x, covariates, seeds = 1:3) {      # partially linear: x can be 0/1 or numeric
  X <- df[covariates]; r <- sapply(seeds, function(s) {
    set.seed(s); fold <- sample(rep_len(1:5, nrow(df)))         # with clusters: draw folds for whole clusters
    ry <- df[[y]] - crossfit(X, df[[y]], fold); rd <- df[[x]] - crossfit(X, df[[x]], fold)
    theta <- sum(rd * ry) / sum(rd^2); psi <- (ry - theta * rd) * rd; c(theta, sqrt(mean(psi^2) / nrow(df)) / mean(rd^2)) })
  est <- median(r[1, ]); c(est, sqrt(median(r[2, ]^2 + (r[1, ] - est)^2)))      # median over splits, including their disagreement
}
r <- double_ml(df, "y", "x", paste0("z", 1:5)); est <- r[1]; se <- r[2]

# ---- average effect in everyone, 0/1 exposure ----
library(ranger)
X <- df[paste0("z", 1:5)]; Y <- df$y; D <- df$x; m1 <- m0 <- ps <- numeric(nrow(df)); set.seed(1)
learn <- function(X, t, new) predict(ranger(x = X, y = t, num.trees = 300, min.node.size = 10, mtry = ceiling(.7 * ncol(X)), seed = 1), new)$predictions
fold <- ave(seq_along(D), D, FUN = function(i) sample(rep_len(1:5, length(i))))      # folds balanced on exposure
for (k in 1:5) { a <- fold != k; b <- !a
  ps[b] <- learn(X[a, ], D[a], X[b, ])                                              # regression forest on 0/1 estimates the probability
  m1[b] <- learn(X[a & D == 1, ], Y[a & D == 1], X[b, ]); m0[b] <- learn(X[a & D == 0, ], Y[a & D == 0], X[b, ]) }
ps <- pmin(pmax(ps, .02), .98); score <- m1 - m0 + D * (Y - m1) / ps - (1 - D) * (Y - m0) / (1 - ps)
est <- mean(score); se <- sd(score) / sqrt(length(score))
