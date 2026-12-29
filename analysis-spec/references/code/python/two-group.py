from scipy import stats
a, b = df.loc[df["x"] == 1, "y"], df.loc[df["x"] == 0, "y"]
t = stats.ttest_ind(a, b, equal_var=False); est = a.mean() - b.mean(); se = est / t.statistic
low, high = t.confidence_interval(0.95)
