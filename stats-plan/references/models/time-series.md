# Time series and interruptions

**Use when** one or a few units are measured many times, often to ask whether a change at a known date shifted the level or trend (interrupted time series).

| Assumption | Check | If it fails |
|---|---|---|
| Errors not autocorrelated | `diagnose.py acf --season 12` on `fit.wresid` | Model it: raise `rho`, or use ARIMA errors |
| Trend and season captured | Plot the fit. ACF at the seasonal lag | Add month terms or a spline |
| **Nothing else changed at the same time** | Argue. A comparison series is the best defense | Controlled interrupted series, or `causal-design` |
| No anticipation, and the date is right | Argue. Plan any transition period to exclude | Leave out the transition |

**Size:** about 12 or more points on each side. With monthly data and seasons, two years on each side.

**Code:** `code/LANGUAGE/time-series`

**Traps**
- Comparing the mean before with the mean after ignores a trend that was already there
- Newey-West errors are often recommended here, but are too small in short series. With 96 months and mild autocorrelation (0.3), their 95% intervals covered the truth 82-89% of the time, against 93% for the model above
- Choose level change, slope change or both **before** looking. Testing all shapes is repeated testing
- Two trending series correlate even when unrelated. Model changes, or remove the trend
