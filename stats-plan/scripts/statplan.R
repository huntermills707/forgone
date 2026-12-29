# R side of statplan. The rules live in tools/statplan.py, and this file only calls it, so R and Python projects behave the same.
# Needs jsonlite, and python3 on the path (or set the PYTHON environment variable). In a notebook: source("tools/statplan.R")

sp_root <- function() {
  d <- normalizePath(getwd())
  repeat {
    if (file.exists(file.path(d, "plan.md")) && dir.exists(file.path(d, ".statplan"))) return(d)
    if (dirname(d) == d) stop("No project found here. Change into the project folder.")
    d <- dirname(d)
  }
}
.sp_run <- function(args, input = NULL) {
  old <- setwd(sp_root()); on.exit(setwd(old)); err <- tempfile(); on.exit(unlink(err), add = TRUE)
  out <- suppressWarnings(system2(Sys.getenv("PYTHON", "python3"), c("tools/statplan.py", args), stdout = TRUE, stderr = err, input = input))
  if (!is.null(attr(out, "status"))) stop(paste(c(readLines(err, warn = FALSE), out), collapse = "\n"), call. = FALSE)
  as.character(out)
}
sp_call <- function(.fn, ...) .sp_run(c("call", .fn), jsonlite::toJSON(list(...), auto_unbox = TRUE, null = "null", na = "null", digits = NA))

# ---- data: same rules as in Python. Outcomes stay hidden unless outcome = TRUE, which needs a locked, validated plan and a reason ----
sp_load <- function(item, outcome = FALSE, why = "", part = NULL, ...) {
  explore <- identical(part, "explore"); if (!is.null(part) && !explore) stop("part must be \"explore\" or left out.")
  f <- file.path(sp_root(), "work", paste0(".", basename(tempfile("load")), ".csv")); on.exit(unlink(f))
  .sp_run(c("data", item, if (outcome) "--outcome", if (explore) "--explore", "--why", shQuote(why), "--out", shQuote(f)))
  utils::read.csv(f, check.names = FALSE, na.strings = c("", "NA", "NaN", "nan"), ...)
}
sp_outcome_shape <- function(item) jsonlite::fromJSON(paste(sp_call("outcome_shape", item = item), collapse = ""))

# ---- log. Arguments as in Python: see `python3 tools/statplan.py --help` ----
sp_log_fit <- function(item, estimate = NULL, se = NULL, p = NULL, n = NULL, spec = "", low = NULL, high = NULL, question = NULL, note = "", part = NULL, scale = "", error = "")
  invisible(sp_call("log_fit", item = item, estimate = unname(estimate), se = unname(se), p = unname(p), n = n, spec = spec, low = unname(low), high = unname(high), question = question, note = note, part = part, scale = scale, error = error))
sp_log_simulation <- function(item, truth, estimates, ses = NULL, intervals = NULL, failed = 0, note = "")
  invisible(sp_call("log_simulation", item = item, truth = truth, estimates = unname(estimates), ses = unname(ses), intervals = if (is.null(intervals)) NULL else unname(as.matrix(intervals)), failed = failed, note = note))
sp_log_swap_test <- function(item, truth, estimate, se, note = "") invisible(sp_call("log_swap_test", item = item, truth = truth, estimate = unname(estimate), se = unname(se), note = note))
sp_log_check <- function(item, plot, numbers, saw = "", measured = "", figure = "", lean = "", verdict = NULL, action = "", on = NULL)
  invisible(sp_call("log_check", item = item, plot = plot, numbers = numbers, saw = saw, measured = as.character(measured), figure = figure, lean = lean, verdict = verdict, action = action, on = on))
sp_checks_table <- function() knitr::asis_output(paste(sp_call("checks_table"), collapse = "\n"))
sp_quote <- function(item) sp_call("quote", item = item)      # in text: `r sp_quote("M1")`
sp_method_id <- function(item) sp_call("method_id", item = item)
sp_validation_status <- function(item) cat(sp_call("validation_status", item = item), sep = "\n")
sp_results_table <- function() knitr::asis_output(paste(sp_call("results_table"), collapse = "\n"))
sp_amendments_table <- function() knitr::asis_output(paste(sp_call("amendments_table"), collapse = "\n"))
sp_disclosures <- function() knitr::asis_output(paste(sp_call("disclosures"), collapse = "\n"))
# sp_diagnose("ols", "work/m1.csv", y = "y", x = c("x", "age"), out = "work/c1") writes the figure and the measurements
sp_diagnose <- function(command, file, out, ...) {
  old <- setwd(sp_root()); on.exit(setwd(old)); a <- list(...)
  o <- system2(Sys.getenv("PYTHON", "python3"), c("tools/diagnose.py", command, shQuote(file), unlist(lapply(names(a), function(k) c(paste0("--", gsub("_", "-", k)), shQuote(as.character(a[[k]]))))), "--out", shQuote(out)), stdout = TRUE, stderr = TRUE)
  if (!is.null(attr(o, "status"))) stop(paste(o, collapse = "\n"), call. = FALSE)
  c(figure = file.path(sp_root(), paste0(out, ".png")), results = file.path(sp_root(), paste0(out, ".txt")))
}

# Show a figure from sp_diagnose() in a notebook in notebooks/, and print its measurements
sp_show_figure <- function(f) knitr::include_graphics(file.path("..", "work", basename(f[["figure"]])), error = FALSE)
sp_show_results <- function(f) cat(readLines(f[["results"]]), sep = "\n")

# ---- who is in the study ----
# d <- sp_cohort(d, list("E1: adults" = function(d) d$age >= 18, ...), id = "person", by = "drug"). TRUE = keep.
sp_cohort <- function(d, steps, id = NULL, by = NULL) {
  n <- function(x) if (is.null(id)) nrow(x) else length(unique(x[[id]])); g <- function(x) if (is.null(by)) setNames(list(), character()) else lapply(split(x, x[[by]]), n)
  row <- function(name, x, dropped) list(step = name, left = n(x), dropped = dropped, rows = nrow(x), groups = g(x)); out <- list(row("Start", d, 0))
  for (k in names(steps)) { keep <- steps[[k]](d); keep[is.na(keep)] <- FALSE; e <- d[keep, , drop = FALSE]; out[[length(out) + 1]] <- row(k, e, n(d) - n(e)); d <- e }
  writeLines(jsonlite::toJSON(out, auto_unbox = TRUE, pretty = TRUE), file.path(sp_root(), "work/cohort.json")); d
}
sp_cohort_table <- function() knitr::asis_output(paste(sp_call("cohort_table"), collapse = "\n"))
sp_cohort_figure <- function() { sp_call("cohort_figure"); knitr::include_graphics("../work/cohort.png", error = FALSE) }
sp_causes_figure <- function() { sp_call("causes_figure"); knitr::include_graphics("../work/causes.png", error = FALSE) }
# Baseline table: each group's values and the standardized difference. No p-values. The same rules as in Python.
sp_baseline <- function(d, by, cols, weights = NULL) {
  lev <- sort(unique(stats::na.omit(d[[by]]))); W <- if (is.null(weights)) rep(1, nrow(d)) else d[[weights]]; G <- lapply(lev, function(l) d[[by]] %in% l); two <- length(lev) == 2
  f <- function(v) if (abs(v) >= 1000) formatC(v, format = "f", digits = 0, big.mark = ",") else sprintf(if (abs(v) >= 10) "%.1f" else "%.2f", v); int <- function(v) formatC(v, format = "f", digits = 0, big.mark = ",")
  rows <- list(c(if (is.null(weights)) "People" else "People (weighted)", sapply(G, function(g) int(sum(W[g]))), "", ""))
  for (k in cols) {
    x <- d[[k]]; if (is.factor(x)) x <- as.character(x); ok <- !is.na(x); miss <- if (all(ok)) "" else sprintf("%.1f%%", 100 * mean(!ok))
    if (is.numeric(x) && length(unique(x[ok])) > 2) {
      m <- sapply(G, function(g) stats::weighted.mean(x[g & ok], W[g & ok])); v <- mapply(function(g, a) stats::weighted.mean((x[g & ok] - a)^2, W[g & ok]), G, m); z <- x[ok] - mean(x[ok]); sk <- abs(mean(z^3) / mean(z^2)^1.5) > 1.5 && is.null(weights)
      cell <- mapply(function(g, a, b) if (sk) { q <- stats::quantile(x[g & ok], c(.5, .25, .75), names = FALSE); sprintf("%s [%s to %s]", f(q[1]), f(q[2]), f(q[3])) } else sprintf("%s (%s)", f(a), f(sqrt(b))), G, m, v)
      n <- sapply(G, function(g) sum(g & ok)); s <- if (two && sum(v) > 0) sprintf("%.2f", abs(m[2] - m[1]) / sqrt(sum(v / ((n - 1) / n)) / 2)) else ""
      rows[[length(rows) + 1]] <- c(paste0(k, if (sk) ", median [quartiles]" else ", mean (SD)"), cell, s, miss)
    } else {
      L <- sort(unique(x[ok])); yes <- length(L) == 2 && all(as.character(L) %in% c("0", "1", "TRUE", "FALSE")); q <- sapply(G, function(g) sapply(L, function(l) stats::weighted.mean(x[g & ok] == l, W[g & ok]))); q <- matrix(q, nrow = length(L)); s <- ""
      if (two && length(L) > 1) { a <- q[-1, 1]; b <- q[-1, 2]; S <- (diag(a, length(a)) - outer(a, a) + diag(b, length(b)) - outer(b, b)) / 2; e <- eigen(S, symmetric = TRUE); w <- ifelse(e$values > 1e-12, 1 / e$values, 0); s <- sprintf("%.2f", sqrt(max(sum(w * drop(crossprod(e$vectors, b - a))^2), 0))) }
      for (j in seq_along(L)) { if (yes && j == 1) next; one <- j == 1 + yes; rows[[length(rows) + 1]] <- c(if (yes) paste0(k, ", n (%)") else paste0(k, ": ", L[j], ", n (%)"), sapply(seq_along(G), function(i) sprintf("%s (%.1f%%)", int(sum(W[G[[i]] & ok] * (x[G[[i]] & ok] == L[j]))), 100 * q[j, i])), if (one) s else "", if (one) miss else "") }
    }
  }
  out <- as.data.frame(do.call(rbind, rows)); names(out) <- c(" ", as.character(lev), "Std. difference", "Missing"); out
}

# ---- hidden bias, in numbers. Ratios, not logs ----
sp_evalue <- function(estimate, low, high, scale, common = FALSE, sd = NULL) jsonlite::fromJSON(sp_call("evalue", estimate = estimate, low = low, high = high, scale = scale, common = common, sd = sd))
sp_hidden_confounder <- function(estimate, low, high, share_exposed, share_unexposed, risk_ratio) jsonlite::fromJSON(sp_call("hidden_confounder", estimate = estimate, low = low, high = high, share_exposed = share_exposed, share_unexposed = share_unexposed, risk_ratio = risk_ratio))
sp_misrecorded_outcome <- function(risk_exposed, n_exposed, risk_unexposed, n_unexposed, sensitivity, specificity, same = TRUE) jsonlite::fromJSON(sp_call("misrecorded_outcome", risk_exposed = risk_exposed, n_exposed = n_exposed, risk_unexposed = risk_unexposed, n_unexposed = n_unexposed, sensitivity = sensitivity, specificity = specificity, same = same))

# ---- post-processing and uncertainty ----
# Average prediction with everyone set to `a` against everyone set to `b`: sp_contrast(fit, df, list(x = 1), list(x = 0))
# Works for lm, glm and geeglm fits without an offset. vcov: pass a robust or clustered matrix if the plan uses one. The estimate is a minus b.
sp_contrast <- function(fit, data, a, b, measure = c("difference", "ratio"), vcov = stats::vcov(fit)) {
  measure <- match.arg(measure); if (!is.null(fit$offset) && any(fit$offset != 0)) stop("sp_contrast() doesn't handle an offset.")
  tt <- stats::delete.response(stats::terms(fit)); inv <- if (inherits(fit, "glm")) stats::family(fit)$linkinv else identity; th <- stats::coef(fit)
  if (anyNA(th)) stop("The model has coefficients that could not be estimated.")
  X <- lapply(list(a, b), function(v) { d <- data; for (k in names(v)) d[[k]] <- if (is.factor(d[[k]])) factor(v[[k]], levels(d[[k]])) else v[[k]]
    stats::model.matrix(tt, stats::model.frame(tt, d, xlev = fit$xlevels, na.action = stats::na.fail), contrasts.arg = fit$contrasts) })
  m <- function(t, i) mean(inv(drop(X[[i]] %*% t))); g <- if (measure == "ratio") function(t) log(m(t, 1) / m(t, 2)) else function(t) m(t, 1) - m(t, 2)
  h <- 1e-5 * pmax(1, abs(th)); J <- vapply(seq_along(th), function(i) { e <- replace(numeric(length(th)), i, h[i]); (g(th + e) - g(th - e)) / (2 * h[i]) }, 0)
  est <- g(th); se <- sqrt(drop(J %*% vcov %*% J))
  list(estimate = est, se = se, low = est - 1.96 * se, high = est + 1.96 * se, p = 2 * stats::pnorm(-abs(est / se)), scale = if (measure == "ratio") "log risk ratio" else "difference", at_a = m(th, 1), at_b = m(th, 2))
}
# Percentile bootstrap of fn(data) -> number. by: the unit that was sampled (person, clinic); its rows stay together.
# fn must redo every step that used the data: imputation, selection, weights, fitting, post-processing.
sp_bootstrap <- function(data, fn, by = NULL, n = 1000, seed = 1, null = 0) {
  set.seed(seed); est <- fn(data); rows <- if (is.null(by)) NULL else split(seq_len(nrow(data)), data[[by]])
  one <- function(i) {
    if (is.null(by)) d <- data[sample.int(nrow(data), replace = TRUE), , drop = FALSE]
    else { pick <- sample.int(length(rows), replace = TRUE); d <- data[unlist(rows[pick], use.names = FALSE), , drop = FALSE]; d[[by]] <- rep(seq_along(pick), lengths(rows[pick])) }  # a unit drawn twice becomes two units
    rownames(d) <- NULL; tryCatch(as.numeric(fn(d)), error = function(e) NA_real_)
  }
  b <- vapply(seq_len(n), one, 0); bad <- sum(!is.finite(b)); if (bad > .02 * n) stop(bad, " of ", n, " bootstrap samples failed. Leaving them out would bias the interval. Simplify the model, or use another method.")
  b <- b[is.finite(b)]; q <- stats::quantile(b, c(.025, .975), names = FALSE)
  list(estimate = est, se = stats::sd(b), low = q[1], high = q[2], p = min(1, 2 * (min(sum(b <= null), sum(b >= null)) + 1) / (length(b) + 1)), failed = bad)
}
# Rubin's rules with the Barnard-Rubin degrees of freedom
sp_pool <- function(estimates, ses, df_complete = NULL) {
  m <- length(estimates); b <- stats::var(estimates); total <- mean(ses^2) + (1 + 1 / m) * b; lam <- (1 + 1 / m) * b / total; df <- if (lam > 1e-12) (m - 1) / lam^2 else Inf
  if (!is.null(df_complete)) { obs <- (df_complete + 1) / (df_complete + 3) * df_complete * (1 - lam); df <- if (is.finite(df)) 1 / (1 / df + 1 / obs) else obs }
  est <- mean(estimates); s <- sqrt(total); k <- stats::qt(.975, df); list(estimate = est, se = s, low = est - k * s, high = est + k * s, p = 2 * stats::pt(-abs(est / s), df), df = df, missing_info = lam)
}
