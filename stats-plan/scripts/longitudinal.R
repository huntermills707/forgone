# Treatment that changes over time, people who switch or leave early, and moves between states. Guide: references/models/time-varying.md
# Version 1.0.0. The same methods, arguments and results as longitudinal.py, with lg_ in front. In a notebook: source("tools/longitudinal.R")
#
# DATA: one row per person per interval, in this order within the interval:
#   what was known at its start (l) -> treatment (a, 0/1) -> left (cens, 0/1) -> outcome (y)
#   time 0, 1, 2, ... without gaps. y: did the event happen in this interval (rows stop at the event), or kind = "end": a value read only on the last interval's row
#   cens: optional. 1 on the last row of someone who left before the outcome of that interval was seen (y is then ignored)
# STRATEGY: a function of the rows that returns 1, 0, or NA for "either is fine": function(d) 1, function(d) as.numeric(d$pressure >= 160), lg_start_within(3)
# FORMULAS are one-sided text: "a_prev + l + factor(time)"

lg_lag <- function(d, id, time, col, by = 1, first = 0) { o <- order(d[[id]], d[[time]]); v <- d[[col]][o]; g <- d[[id]][o]; n <- length(v); w <- rep(first, n); if (n > by) { i <- (by + 1):n; same <- g[i] == g[i - by]; w[i[same]] <- v[(i - by)[same]] }; w[is.na(w)] <- first; out <- w; out[o] <- w; out }
lg_ever_before <- function(d, id, time, col) { o <- order(d[[id]], d[[time]]); v <- d[[col]][o]; w <- as.integer(stats::ave(v, d[[id]][o], FUN = cumsum) - v > 0); out <- w; out[o] <- w; out }
lg_start_within <- function(m, time = "time", started = "started") function(d) ifelse(d[[started]] == 1 | d[[time]] < m - 1 | d[[time]] >= m, NA, 1)

.lg_expit <- function(x) 1 / (1 + exp(-pmin(pmax(x, -35), 35))); .lg_logit <- function(p) log(p / (1 - p))
.lg_fit <- function(X, y, w, offset = NULL) {
  o <- if (is.null(offset)) 0 else offset; b <- numeric(ncol(X)); k <- ncol(X)
  if (is.null(offset)) { m <- if (sum(w) > 0) sum(w * y) / sum(w) else .5; m <- min(max(m, 1e-4), 1 - 1e-4); q <- qr(X); z <- qr.coef(q, rep(.lg_logit(m), length(y))); z[is.na(z)] <- 0; b <- z }
  for (i in 1:60) {
    p <- .lg_expit(drop(X %*% b) + o); v <- pmax(p * (1 - p), 1e-9) * w; H <- crossprod(X * v, X); s <- drop(solve(H + diag(1e-6 * max(sum(diag(H)) / k, 1e-9), k), crossprod(X, w * (y - p)), tol = 1e-30)); s <- s * min(1, 5 / max(abs(s), 1e-12)); b <- b + s
    if (max(abs(s)) < 1e-8) return(b)
  }
  if (max(abs(b)) > 25) warning("A model has very large coefficients: some group has almost no events, or always the same treatment. Use longer intervals or a simpler formula."); b
}
.lg_X <- function(f, d) { tt <- stats::terms(stats::as.formula(paste("~", f)), data = d); m <- stats::model.frame(tt, d, na.action = stats::na.fail); list(X = stats::model.matrix(tt, m), tt = attr(m, "terms"), lev = stats::.getXlevels(attr(m, "terms"), m)) }
.lg_again <- function(q, d) stats::model.matrix(q$tt, stats::model.frame(q$tt, d, xlev = q$lev, na.action = stats::na.fail))

.lg_data <- function(d, id, time, a, y, treat, outcome, strategies, cens, left, kind, decided) {
  stopifnot(kind %in% c("event", "end")); d <- as.data.frame(d)[order(d[[id]], d[[time]]), , drop = FALSE]; rownames(d) <- NULL; N <- nrow(d); t <- d[[time]]; K <- max(t) + 1; code <- match(d[[id]], unique(d[[id]])); n <- max(code); first <- c(TRUE, diff(code) != 0); last <- c(first[-1], TRUE)
  if (any(t[first] != 0) || any(diff(t)[!first[-1]] != 1)) stop("Each person's rows must run 0, 1, 2, ... without gaps.")
  if (!all(d[[a]] %in% c(0, 1))) stop(a, " must be 0 or 1 on every row.")
  C <- if (is.null(cens)) numeric(N) else ifelse(is.na(d[[cens]]), 0, d[[cens]]); if (any(C[!last] == 1)) stop("Someone has rows after leaving (cens = 1).")
  yy <- if (is.null(y)) numeric(N) else as.numeric(d[[y]]); need <- C == 0 & (if (kind == "end") t == K - 1 else TRUE)
  if (anyNA(yy[need])) stop(y, " is missing on ", sum(is.na(yy[need])), " row(s) where it should be known. Someone who left needs cens = 1 on the last row.")
  if (kind == "event") { if (!all(yy[need] %in% c(0, 1))) stop(y, " must be 0 or 1. For a final value, use kind = \"end\"."); if (any(yy[!last & need] == 1)) stop("Someone has rows after the event.") }
  stopped <- last & t < K - 1 & C == 0 & !(if (kind == "event") yy %in% 1 else FALSE); if (any(stopped) && !is.null(y)) stop(sum(stopped), " person(s) stop before the last interval with neither the event nor cens = 1. Say why their rows end.")
  s <- list(d = d, N = N, K = K, n = n, code = code, C = C, A = as.numeric(d[[a]]), kind = kind, id = id, lo = 0, hi = 1, at = lapply(0:(K - 1), function(k) which(t == k)), dec = if (is.null(decided)) rep(TRUE, N) else as.logical(decided(d)))
  if (kind == "end") { s$lo <- min(yy[need]); s$hi <- max(yy[need]) }; s$y <- ifelse(need, (yy - s$lo) / max(s$hi - s$lo, 1e-12), 0); s$rule <- lapply(strategies, function(f) rep_len(as.numeric(f(d)), N))
  if (!all(unlist(s$rule) %in% c(0, 1, NA))) stop("A strategy must return 1, 0 or NA.")
  if (any(C == 1) && !is.null(treat) && is.null(left)) stop("People leave early (cens = 1), so say what predicts it: left =.")
  if (!is.null(treat)) s$G <- .lg_X(treat, d)$X; if (!is.null(left) && any(C == 1)) s$L <- .lg_X(left, d)$X
  if (!is.null(outcome)) { q <- lapply(s$at, function(i) .lg_X(outcome, d[i, , drop = FALSE])); s$X <- lapply(q, `[[`, "X")
    s$XD <- lapply(s$rule, function(v) lapply(seq_len(K), function(k) { e <- d[s$at[[k]], , drop = FALSE]; u <- v[s$at[[k]]]; e[[a]] <- ifelse(is.na(u), e[[a]], u); .lg_again(q[[k]], e) })) }
  s
}
.lg_chances <- function(s, w, bound) {
  W <- w[s$code]; pa <- s$A; j <- s$dec; pa[j] <- .lg_expit(drop(s$G[j, , drop = FALSE] %*% .lg_fit(s$G[j, , drop = FALSE], s$A[j], W[j]))); pc <- if (is.null(s$L)) numeric(s$N) else .lg_expit(drop(s$L %*% .lg_fit(s$L, s$C, W)))
  lapply(s$rule, function(q) {
    free <- is.na(q); ok <- free | s$A == q; g <- ifelse(free, 1, ifelse(q == 1, pa, 1 - pa)); g <- ifelse(j, g, as.numeric(ok)); F <- P <- numeric(s$N); f0 <- p0 <- rep(1, s$n)
    for (i in s$at) { k <- s$code[i]; F[i] <- f0[k] * ok[i] * (s$C[i] == 0); P[i] <- p0[k] * g[i] * (1 - pc[i]); f0[k] <- F[i]; p0[k] <- P[i] }
    list(F = F, P = pmax(P, bound), raw = P)
  })
}
.lg_curves <- function(s, w, bound) lapply(.lg_chances(s, w, bound), function(q) {
  W <- w[s$code] * q$F / q$P; if (s$kind == "end") { i <- s$at[[s$K]]; return(sum(W[i] * s$y[i]) / sum(W[i])) }
  1 - cumprod(vapply(s$at, function(i) 1 - sum(W[i] * s$y[i]) / sum(W[i]), 0))
})
.lg_back <- function(s, w, j, target = NULL) {
  nxt <- NULL; ic <- numeric(s$n); W <- w[s$code]
  for (k in s$K:1) {
    i <- s$at[[k]]; g <- s$code[i]; stay <- s$C[i] == 0; z <- if (is.null(nxt)) s$y[i] else if (s$kind == "event") ifelse(s$y[i] == 1, 1, nxt[g]) else nxt[g]; z[!stay] <- 0; u <- stay & W[i] > 0; X <- s$X[[k]][u, , drop = FALSE]; D <- s$XD[[j]][[k]]
    if (s$kind == "event") q <- pmin(pmax(.lg_expit(drop(D %*% .lg_fit(X, z[u], W[i][u]))), 1e-6), 1 - 1e-6)
    else { b <- stats::lm.wfit(X, z[u], W[i][u])$coefficients; b[is.na(b)] <- 0; q <- drop(D %*% b); if (!is.null(target)) q <- pmin(pmax(q, 1e-3), 1 - 1e-3) }
    if (!is.null(target)) { h <- target$F[i] / target$P[i]; if (sum(h) > 0) { e <- .lg_fit(matrix(1, length(i), 1), z, W[i] * h, offset = .lg_logit(q)); q <- pmin(pmax(.lg_expit(.lg_logit(q) + e), 1e-9), 1 - 1e-9) }; ic[g] <- ic[g] + h * (z - q) }
    nxt <- numeric(s$n); nxt[g] <- q
  }
  m <- sum(w * nxt) / sum(w); list(m = m, ic = ic + nxt - m)
}
.lg_boot <- function(s, one, boot, seed, measure) {
  k <- s$hi - s$lo; f <- if (measure == "ratio") function(v) suppressWarnings(log(v[1] / v[2])) else function(v) k * (v[1] - v[2]); est <- one(rep(1, s$n)); set.seed(seed)
  B <- vapply(seq_len(boot), function(b) f(one(tabulate(sample.int(s$n, replace = TRUE), s$n))), 0); bad <- sum(!is.finite(B)); if (bad > .02 * boot) stop(bad, " of ", boot, " bootstrap samples failed. Leaving them out would bias the interval. Use longer intervals, a simpler formula or strategies that more people follow.")
  B <- B[is.finite(B)]; q <- stats::quantile(B, c(.025, .975), names = FALSE); list(estimate = f(est), se = stats::sd(B), low = q[1], high = q[2], p = min(1, 2 * (min(sum(B <= 0), sum(B >= 0)) + 1) / (length(B) + 1)), failed = bad, at_a = s$lo + k * est[1], at_b = s$lo + k * est[2], scale = if (measure == "ratio") "log risk ratio" else "difference")
}
.lg_ok <- function(measure, kind) { stopifnot(measure %in% c("difference", "ratio")); if (measure == "ratio" && kind == "end") stop("Use measure = \"difference\" for a final value.") }

lg_weighting <- function(d, id, time, a, y, treat, A, B, cens = NULL, left = NULL, kind = "event", measure = "difference", bound = .01, boot = 500, seed = 1, decided = NULL) {
  .lg_ok(measure, kind); s <- .lg_data(d, id, time, a, y, treat, NULL, list(A, B), cens, left, kind, decided); one <- function(w) vapply(.lg_curves(s, w, bound), function(x) x[length(x)], 0)
  c(.lg_boot(s, one, boot, seed, measure), list(curves = .lg_curves(s, rep(1, s$n), bound)))
}
lg_gcomp <- function(d, id, time, a, y, outcome, A, B, cens = NULL, kind = "event", measure = "difference", boot = 500, seed = 1) {
  .lg_ok(measure, kind); s <- .lg_data(d, id, time, a, y, NULL, outcome, list(A, B), cens, NULL, kind, NULL); .lg_boot(s, function(w) c(.lg_back(s, w, 1)$m, .lg_back(s, w, 2)$m), boot, seed, measure)
}
lg_tmle <- function(d, id, time, a, y, treat, outcome, A, B, cens = NULL, left = NULL, kind = "event", measure = "difference", bound = .01, cluster = NULL, decided = NULL) {
  .lg_ok(measure, kind); s <- .lg_data(d, id, time, a, y, treat, outcome, list(A, B), cens, left, kind, decided); w <- rep(1, s$n); G <- .lg_chances(s, w, bound); r1 <- .lg_back(s, w, 1, G[[1]]); r0 <- .lg_back(s, w, 2, G[[2]]); k <- s$hi - s$lo
  if (measure == "ratio") { e <- log(r1$m / r0$m); ic <- r1$ic / r1$m - r0$ic / r0$m } else { e <- k * (r1$m - r0$m); ic <- k * (r1$ic - r0$ic) }
  if (!is.null(cluster)) { ic <- as.numeric(rowsum(ic, s$d[[cluster]][!duplicated(s$code)])); se <- sqrt(length(ic) / (length(ic) - 1) * sum(ic^2)) / s$n } else se <- stats::sd(ic) / sqrt(s$n)
  list(estimate = e, se = se, low = e - 1.96 * se, high = e + 1.96 * se, p = 2 * stats::pnorm(-abs(e / se)), at_a = s$lo + k * r1$m, at_b = s$lo + k * r0$m, scale = if (measure == "ratio") "log risk ratio" else "difference")
}
# Can the data say anything about these strategies? strategies: list(always = function(d) 1, ...). Compares nothing. Leave y as NULL before the lock.
lg_support <- function(d, id, time, a, y, treat, strategies, cens = NULL, left = NULL, kind = "event", bound = .01, decided = NULL) {
  s <- .lg_data(d, id, time, a, y, treat, NULL, unname(strategies), cens, left, kind, decided); G <- .lg_chances(s, rep(1, s$n), bound)
  do.call(rbind, lapply(seq_along(G), function(g) do.call(rbind, lapply(seq_len(s$K), function(k) { i <- s$at[[k]]; q <- G[[g]]; h <- q$F[i] / q$P[i]; f <- q$F[i] == 1
    data.frame(strategy = names(strategies)[g], interval = k - 1, in_the_data = length(i), still_following = sum(f), events = if (kind == "event" && !is.null(y)) sum(s$y[i][f]) else NA, largest_weight = round(max(h), 1), average_weight = round(mean(h[f]), 2), effective_people = round(sum(h)^2 / sum(h^2)), at_the_bound = sprintf("%.0f%%", 100 * sum(f & q$raw[i] < bound) / max(sum(f), 1))) }))))
}
# Stabilized weights for a marginal structural model. They should average about 1 in every interval.
lg_stabilized <- function(d, id, time, a, treat, treat_num, cens = NULL, left = NULL, left_num = NULL, trim = NULL, decided = NULL) {
  o <- order(d[[id]], d[[time]]); e <- as.data.frame(d)[o, , drop = FALSE]; w <- rep(1, nrow(e)); A <- as.numeric(e[[a]]); chance <- function(f, z, i) { X <- .lg_X(f, e[i, , drop = FALSE])$X; p <- .lg_expit(drop(X %*% .lg_fit(X, z[i], rep(1, sum(i))))); ifelse(z[i] == 1, p, 1 - p) }
  i <- if (is.null(decided)) rep(TRUE, nrow(e)) else as.logical(decided(e)); w[i] <- chance(treat_num, A, i) / chance(treat, A, i)
  if (!is.null(cens)) { C <- ifelse(is.na(e[[cens]]), 0, e[[cens]]); j <- rep(TRUE, nrow(e)); w <- w * ifelse(C == 1, 0, chance(if (is.null(left_num)) treat_num else left_num, C, j) / chance(left, C, j)) }
  w <- stats::ave(w, e[[id]], FUN = cumprod); if (!is.null(trim)) w <- pmin(w, stats::quantile(w[w > 0], trim)); out <- w; out[o] <- w; out
}

# ---- moves between states ----
.lg_states <- function(d, id, start, stop, from, to) {
  d <- as.data.frame(d)[order(d[[id]], d[[start]]), , drop = FALSE]; n <- nrow(d); if (any(d[[stop]] <= d[[start]])) stop("Every row must end after it starts.", call. = FALSE)
  if (n > 1) { i <- 2:n; same <- d[[id]][i] == d[[id]][i - 1]; if (any(same & d[[start]][i] < d[[stop]][i - 1])) stop("Some rows overlap the row before.", call. = FALSE)
    before <- ifelse(is.na(d[[to]][i - 1]), as.character(d[[from]][i - 1]), as.character(d[[to]][i - 1])); if (any(same & d[[start]][i] == d[[stop]][i - 1] & as.character(d[[from]][i]) != before)) stop("Some rows start in a different state from where the row before ended.", call. = FALSE) }
  d
}
lg_state_probabilities <- function(d, id, start, stop, from, to, states, weights = NULL, begin = NULL) {
  d <- .lg_states(d, id, start, stop, from, to); f <- match(d[[from]], states); t <- match(d[[to]], states); if (anyNA(f) || any(!is.na(d[[to]]) & is.na(t))) stop("A state in the data isn't in `states`."); a <- d[[start]]; b <- d[[stop]]; w <- if (is.null(weights)) rep(1, nrow(d)) else d[[weights]]; m <- !is.na(t); k <- length(states); u <- sort(unique(b[m]))
  p <- if (!is.null(begin)) as.numeric(states == begin) else { z <- a == min(a); v <- vapply(seq_len(k), function(h) sum(w[z & f == h]), 0); v / sum(v) }
  below <- function(v, wt) { o <- order(v); c(0, cumsum(wt[o]))[findInterval(u, v[o], left.open = TRUE) + 1] }; risk <- vapply(seq_len(k), function(h) below(a[f == h], w[f == h]) - below(b[f == h], w[f == h]), numeric(length(u))); risk <- matrix(risk, ncol = k)
  N <- array(0, c(length(u), k, k)); x <- stats::aggregate(w[m], list(j = match(b[m], u), f = f[m], t = t[m]), sum); N[cbind(x$j, x$f, x$t)] <- x$x; out <- matrix(0, length(u) + 1, k + 1); out[1, ] <- c(min(a), p)
  for (j in seq_along(u)) { M <- diag(k); for (h in seq_len(k)) if (risk[j, h] > 1e-12) { M[h, ] <- M[h, ] + N[j, h, ] / risk[j, h]; M[h, h] <- M[h, h] - sum(N[j, h, ]) / risk[j, h] }; p <- drop(p %*% M); out[j + 1, ] <- c(u[j], p) }
  out <- as.data.frame(out); names(out) <- c("time", states); out
}
lg_time_in_state <- function(curve, state, upto) { t <- c(curve$time[curve$time < upto], upto); sum(diff(t) * curve[[state]][seq_len(length(t) - 1)]) }
lg_compare_states <- function(d, id, start, stop, from, to, states, group, a, b, state, upto, what = "time", weights = NULL, begin = NULL, boot = 500, seed = 1) {
  d <- .lg_states(d, id, start, stop, from, to); code <- match(d[[id]], unique(d[[id]])); g <- d[[group]][!duplicated(code)]; base <- if (is.null(weights)) rep(1, nrow(d)) else d[[weights]]
  one <- function(c) vapply(list(a, b), function(l) { e <- d; e$w__ <- base * c[code]; e <- e[d[[group]] == l & e$w__ > 0, , drop = FALSE]; q <- lg_state_probabilities(e, id, start, stop, from, to, states, "w__", begin); if (what == "time") lg_time_in_state(q, state, upto) else utils::tail(q[[state]][q$time <= upto], 1) }, 0)
  est <- one(rep(1, length(g))); set.seed(seed); B <- vapply(seq_len(boot), function(i) { c <- numeric(length(g)); for (l in list(a, b)) { j <- which(g == l); c[j] <- tabulate(sample.int(length(j), replace = TRUE), length(j)) }; v <- one(c); v[1] - v[2] }, 0); q <- stats::quantile(B, c(.025, .975), names = FALSE)
  list(estimate = est[1] - est[2], se = stats::sd(B), low = q[1], high = q[2], p = min(1, 2 * (min(sum(B <= 0), sum(B >= 0)) + 1) / (boot + 1)), at_a = est[1], at_b = est[2], scale = "difference")
}
