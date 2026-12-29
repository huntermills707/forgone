import statsmodels.api as sm, statsmodels.formula.api as smf
fit = smf.gee("y ~ x * C(visit) + z", groups="id", data=df, family=sm.families.Binomial(),
              cov_struct=sm.cov_struct.Exchangeable()).fit()
k = "x:C(visit)[T.2]"; est, se = fit.params[k], fit.bse[k]        # does the effect differ at visit 2? log odds scale
clusters = df["id"].nunique()
