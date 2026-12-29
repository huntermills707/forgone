# ACF / PACF of residuals

Checks: independence over time. Are errors correlated with their own past?

## Read it
1. **Ignore lag 0.** It is always 1. R and statsmodels draw it, some tools don't.
2. Read lag 1, lags 2–3, and any seasonal lag (7, 12, 24, 52).
3. **Pattern:**

| ACF | PACF | Suggests |
|---|---|---|
| Decays gradually | Cuts off after lag p | AR(p) |
| Cuts off after lag q | Decays gradually | MA(q) |
| Spikes at multiples of s | | Seasonality left over |
| Very slow, almost linear decay | | Trend or unit root |

## Normal wobble (independent errors)
95% limits are ±2 / √n: 0.26 at n = 60, 0.14 at 200, 0.09 at 500, 0.03 at 5,000. **About 1 lag in 20 falls outside by chance.** An isolated, barely significant spike at a lag with no meaning (such as 13 or 17) is noise. Lag 1, seasonal lags and runs of neighbors count for more.

## Size
Absolute correlation at lag 1 or a seasonal lag: under 0.1 small, 0.1–0.3 moderate, over 0.3 large.

## Traps
- **Large n** puts trivial correlations outside the limits.
- **Widening limits** (statsmodels default) use Bartlett's formula. After a real early spike they grow, and later spikes look less significant.
- **Raw series or residuals?** Correlation in the raw series is expected and isn't a violation. Ask if the title doesn't say.
- Data not in time order, or several subjects stacked together, make the plot meaningless.

## Consequences and fixes
Positive correlation makes standard errors too small. For lag-1 correlation ρ in both predictor and error, the variance is understated by up to (1 + ρ²) / (1 − ρ²). Coefficients usually stay unbiased, except with a lagged outcome in the model. Add the missing trend or season, then model the errors (GLS, ARIMA). Newey-West errors suit long series only: they are too small in short ones.

## The numbers beside it
Correlation at lag 1 and the seasonal lag. Ljung-Box tests many lags together, Durbin-Watson only lag 1.

## Lean on
**Numbers:** the eye finds patterns in random series, and misses a steady 0.3. **Plot** for seasonality and slow decay, which means a trend was left in.
