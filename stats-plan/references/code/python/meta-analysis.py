import numpy as np
from scipy import stats
from statsmodels.stats.meta_analysis import combine_effects
res = combine_effects(df["effect"].to_numpy(), df["se"].to_numpy() ** 2, method_re="iterated", use_t=True)
tab = res.summary_frame(); est, se = tab.loc["random effect wls", ["eff", "sd_eff"]]     # Hartung-Knapp
low, high = tab.loc["random effect wls", ["ci_low", "ci_upp"]]
k = len(df); half = stats.t.ppf(.975, k - 2) * np.sqrt(res.tau2 + se ** 2); prediction = est - half, est + half
