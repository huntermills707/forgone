import arviz as az, bambi as bmb
model = bmb.Model("y ~ x + (1|group)", df, family="gaussian")        # "bernoulli", "poisson", "negativebinomial", ...
idata = model.fit(draws=1000, chains=4, random_seed=1, progressbar=False)
x = idata.posterior["x"].values.ravel()
est, se = x.mean(), x.std()
prob_above = (x > 0.3).mean()                                        # chance the effect exceeds what matters
