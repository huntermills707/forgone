from lifelines import CoxPHFitter
ADJUST = ["age", "female", "diabetes", "osteoporosis", "hypertension"]
def cox(d, x=("drug_a", *ADJUST)): return CoxPHFitter(baseline_estimation_method="breslow").fit(d[["days", "event", *x]], "days", "event")
def drug(f): s = f.summary.loc["drug_a"]; return s["coef"], s["se(coef)"], s["p"]
