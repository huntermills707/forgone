# ---- constant effect ----
import numpy as np
from sklearn.model_selection import KFold, cross_val_predict
from sklearn.ensemble import HistGradientBoostingRegressor
learner = HistGradientBoostingRegressor(max_iter=150, max_leaf_nodes=8, random_state=0)
def double_ml(df, y, x, covariates, seeds=(1, 2, 3)):
    """Partially linear model: a constant effect of x, which can be 0/1 or numeric."""
    Y, D, Z, out = df[y].to_numpy(float), df[x].to_numpy(float), df[covariates], []
    for s in seeds:
        cv = KFold(5, shuffle=True, random_state=s)
        ry, rd = Y - cross_val_predict(learner, Z, Y, cv=cv), D - cross_val_predict(learner, Z, D, cv=cv)
        theta = rd @ ry / (rd @ rd); psi = (ry - theta * rd) * rd
        out.append((theta, np.sqrt((psi ** 2).mean() / len(Y)) / (rd ** 2).mean()))
    t, s = np.array(out).T; est = np.median(t)
    return est, np.sqrt(np.median(s ** 2 + (t - est) ** 2))      # median over splits, including their disagreement
est, se = double_ml(df, "y", "x", ["z1", "z2", "z3", "z4", "z5"])

# ---- average effect in everyone, 0/1 exposure ----
import numpy as np
from sklearn.model_selection import StratifiedKFold
from sklearn.ensemble import HistGradientBoostingRegressor as Reg, HistGradientBoostingClassifier as Clf
ml = lambda k: dict(max_iter=k, max_leaf_nodes=6, random_state=0)
Y, D, Z = df["y"].to_numpy(float), df["x"].to_numpy(int), df[["z1", "z2", "z3", "z4", "z5"]].to_numpy()
m1, m0, ps = np.zeros((3, len(Y)))
for a, b in StratifiedKFold(5, shuffle=True, random_state=1).split(Z, D):
    ps[b] = Clf(**ml(100)).fit(Z[a], D[a]).predict_proba(Z[b])[:, 1]
    m1[b] = Reg(**ml(200)).fit(Z[a][D[a] == 1], Y[a][D[a] == 1]).predict(Z[b])
    m0[b] = Reg(**ml(200)).fit(Z[a][D[a] == 0], Y[a][D[a] == 0]).predict(Z[b])
ps = ps.clip(.02, .98)
score = m1 - m0 + D * (Y - m1) / ps - (1 - D) * (Y - m0) / (1 - ps)
est, se = score.mean(), score.std(ddof=1) / np.sqrt(len(score))
