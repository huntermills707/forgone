# R pitfalls

Reproduced with R 4.3.3, survival 3.5.8, geepack 1.3.10 and metafor 4.4.0. Check again on other versions.

**Calling the tools from R:** the guides write `sp.log_fit(...)`. In R it is `sp_log_fit(...)`, with the same arguments. Use `NULL` for `None`, and `list(x = 1)` for `dict(x=1)`. Needs `jsonlite` and `python3`. `sp_diagnose()` also needs Python's `pandas` and `matplotlib`, and `lifelines` for the `cox` command. Without them, use R's own plots, such as `plot(cox.zph(fit))`.

| Problem | What happens | Do |
|---|---|---|
| **`geeglm` with rows not sorted by `id`** | Each run of rows counts as a separate cluster, with no message. Shuffled data gave 799 clusters instead of 200, and half the standard error | Sort by id and time. Check `length(fit$geese$clusz)` |
| **`Surv(time, state)` with a factor** | The first level is taken as censoring. With "died", "none", "readmitted", **deaths became censoring**, with no message | Set the levels yourself, censoring first |
| **`Surv(time, status)` with 0/1/2** | Only 1 and 2 count as valid, so censored rows are dropped, with just a warning | `status == 1` |
| **Factor outcome in `glm`** | The first level is the failure. With levels "dead", "alive", you model staying alive, and every sign flips | Code it 0/1 yourself |
| **Text as a group variable** | Alphabetical reference: with "drug" and "placebo", you get placebo vs drug | 0/1, or `relevel(factor(g), "placebo")` |
| **`t.test(y ~ x)`** | First group minus second, so 0 minus 1 | `t.test(y1, y0)` |
| **`as.numeric()` on a factor** | Gives level numbers: "10", "20", "5" becomes 1, 2, 3 | `as.numeric(as.character(f))` |
| **`predict()` on a `glm`** | Log odds, not probabilities | `type = "response"` |
| **`anova()` on one model** | Tests terms in the order written. Reordering changes the p-values | Compare two named models |
| **Ordered factors as predictors** | Coefficients are trends (`.L`, `.Q`), not group differences | `factor(x, ordered = FALSE)` |
| **`rma()` without `test`** | Normal intervals. With 6 studies, Hartung-Knapp ones were 31% wider | `test = "knha"` |
| **Missing values in `lm` and `glm`** | Rows are dropped, so `fitted()` is shorter than the data | Drop rows first, or `na.action = na.exclude` |
| **Shortened argument names** | R fills `name` when you pass `n = 100` to `f(name, ...)`, with no message | Spell arguments out, and start your own wrappers' names with a dot |
