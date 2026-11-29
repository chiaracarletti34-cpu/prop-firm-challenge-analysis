"""
phase15_pricing.py — What drives the price of a prop firm challenge? (thesis §1.4)

The thesis regressed the price of 89 challenge contracts from 7 prop firms (cTrader Store
and official websites, 2024-2025) on their characteristics, in Excel. It found that only
account size and profit split were significant (R² = 0.78), and noted two problems:
strong multicollinearity (steps vs profit target, daily vs maximum loss) and observations
that are not independent, because every firm sells many contracts.

This phase:
  1. replicates the thesis regression exactly (coefficients, R², F, VIF);
  2. fixes the inference: the 89 contracts come from only 7 firms, so standard errors are
     clustered by firm, and p-values come from a wild cluster bootstrap, which works with
     few clusters (Cameron, Gelbach and Miller 2008; Webb 2023);
  3. uses a log-log specification: challenge prices grow less than proportionally with the
     account size, which the linear model cannot capture;
  4. adds firm fixed effects: comparing contracts with the same terms across firms measures
     how much each firm charges beyond its contract terms (a "brand premium"), which the
     thesis suggested but could not quantify;
  5. checks that the results do not depend on a single firm (leave one firm out).

Firm-level variables (Trustpilot rating, reviews, age) take only 7 distinct values: with
7 firms their effect cannot be estimated reliably, which is why the fixed-effects model
replaces them with one dummy per firm.

Data: data/pricing/prop_firm_challenges.csv (collected for the thesis).
Results: results/phase15_*.csv and results/phase15_pricing.png
"""

from math import exp, lgamma, log
from pathlib import Path

import matplotlib

matplotlib.use("Agg")

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data" / "pricing" / "prop_firm_challenges.csv"
RESULTS = ROOT / "results"
N_BOOT = 9_999
SEED = 42

THESIS_VARS = ["account_size_usd", "steps", "profit_target_pct", "daily_loss_pct", "max_loss_pct",
               "profit_split_pct", "leverage", "trustpilot_rating", "firm_age_years"]
CONTRACT_VARS = ["steps", "profit_target_pct", "daily_loss_pct", "max_loss_pct", "profit_split_pct", "leverage"]
LABELS = {"const": "Intercept", "account_size_usd": "Account size ($)", "ln_account_size": "ln(account size)",
          "steps": "Number of steps", "profit_target_pct": "Profit target (%)", "daily_loss_pct": "Daily loss (%)",
          "max_loss_pct": "Maximum loss (%)", "profit_split_pct": "Profit split (%)", "leverage": "Leverage (dummy)",
          "trustpilot_rating": "Trustpilot rating", "firm_age_years": "Firm age (years)"}


# ─── Distributions (no scipy needed) ──────────────────────

def _betacf(a, b, x, itmax=300, eps=3e-16):
    """Continued fraction for the incomplete beta function (Numerical Recipes)."""
    qab, qap, qam = a + b, a + 1, a - 1
    c, d = 1.0, 1 - qab * x / qap
    d = 1 / (d if abs(d) > 1e-300 else 1e-300)
    h = d
    for m in range(1, itmax + 1):
        m2 = 2 * m
        aa = m * (b - m) * x / ((qam + m2) * (a + m2))
        d = 1 + aa * d
        d = 1 / (d if abs(d) > 1e-300 else 1e-300)
        c = 1 + aa / c if abs(1 + aa / c) > 1e-300 else 1e-300
        h *= d * c
        aa = -(a + m) * (qab + m) * x / ((a + m2) * (qap + m2))
        d = 1 + aa * d
        d = 1 / (d if abs(d) > 1e-300 else 1e-300)
        c = 1 + aa / c if abs(1 + aa / c) > 1e-300 else 1e-300
        delta = d * c
        h *= delta
        if abs(delta - 1) < eps:
            break
    return h


def betainc(a, b, x):
    """Regularised incomplete beta I_x(a, b)."""
    if x <= 0:
        return 0.0
    if x >= 1:
        return 1.0
    front = exp(lgamma(a + b) - lgamma(a) - lgamma(b) + a * log(x) + b * log(1 - x))
    if x < (a + 1) / (a + b + 2):
        return front * _betacf(a, b, x) / a
    return 1 - front * _betacf(b, a, 1 - x) / b


def t_pvalue(t, df):
    """Two-sided p-value of a t statistic."""
    return betainc(df / 2, 0.5, df / (df + t * t))


def f_pvalue(f, d1, d2):
    return betainc(d2 / 2, d1 / 2, d2 / (d2 + d1 * f))


# ─── OLS ───────────────────────────────────────────────────

def ols(y, X, clusters=None):
    """OLS with classic and (optionally) cluster-robust standard errors (CR1, as in Stata)."""
    y, X = np.asarray(y, float), np.asarray(X, float)
    n, k = X.shape
    xtx_inv = np.linalg.inv(X.T @ X)
    b = xtx_inv @ X.T @ y
    e = y - X @ b
    s2 = e @ e / (n - k)
    out = {"b": b, "e": e, "se": np.sqrt(np.diag(xtx_inv) * s2), "n": n, "k": k,
           "r2": 1 - (e @ e) / ((y - y.mean()) @ (y - y.mean())), "sigma": np.sqrt(s2)}
    out["r2_adj"] = 1 - (1 - out["r2"]) * (n - 1) / (n - k)
    out["F"] = (out["r2"] / (k - 1)) / ((1 - out["r2"]) / (n - k))
    if clusters is not None:
        g = np.asarray(clusters)
        groups = np.unique(g)
        meat = sum(np.outer(X[g == c].T @ e[g == c], X[g == c].T @ e[g == c]) for c in groups)
        G = len(groups)
        adj = G / (G - 1) * (n - 1) / (n - k)
        out["se_cl"] = np.sqrt(np.diag(xtx_inv @ meat @ xtx_inv) * adj)
        out["G"] = G
    return out


def design(df, cols, firm_dummies=False):
    X = df[cols].astype(float).copy()
    if firm_dummies:
        X = pd.concat([X, pd.get_dummies(df["firm"], prefix="FE", drop_first=True, dtype=float)], axis=1)
    X.insert(0, "const", 1.0)
    return X


def wild_cluster_p(y, X, clusters, j, n_boot=N_BOOT, seed=SEED):
    """Wild cluster restricted bootstrap p-value for H0: b_j = 0 (Webb six-point weights)."""
    rng = np.random.default_rng(seed)
    y, X = np.asarray(y, float), np.asarray(X, float)
    g = pd.factorize(np.asarray(clusters))[0]
    G = g.max() + 1
    full = ols(y, X, g)
    t_obs = full["b"][j] / full["se_cl"][j]
    Xr = np.delete(X, j, axis=1)
    br = np.linalg.lstsq(Xr, y, rcond=None)[0]
    fit_r, e_r = Xr @ br, y - Xr @ br
    webb = np.array([-np.sqrt(1.5), -1, -np.sqrt(0.5), np.sqrt(0.5), 1, np.sqrt(1.5)])
    xtx_inv = np.linalg.inv(X.T @ X)
    n, k = X.shape
    adj = G / (G - 1) * (n - 1) / (n - k)
    count = 0
    for _ in range(n_boot):
        w = rng.choice(webb, size=G)[g]
        ys = fit_r + e_r * w
        b = xtx_inv @ X.T @ ys
        e = ys - X @ b
        meat_j = 0.0
        # only the j-th diagonal element of the sandwich is needed
        a = xtx_inv[j] @ X.T          # row vector: contribution of each observation to b_j
        for c in range(G):
            s = a[g == c] @ e[g == c]
            meat_j += s * s
        t = b[j] / np.sqrt(meat_j * adj)
        count += abs(t) >= abs(t_obs)
    return (count + 1) / (n_boot + 1)


def vif(df, cols):
    out = {}
    for c in cols:
        others = [o for o in cols if o != c]
        r2 = ols(df[c].astype(float), design(df, others))["r2"]
        out[LABELS.get(c, c)] = {"R² (auxiliary)": round(r2, 2), "VIF": round(1 / (1 - r2), 2)}
    return pd.DataFrame(out).T


def coef_table(res, names, df_resid, boot=None):
    rows = {}
    for i, name in enumerate(names):
        t = res["b"][i] / res["se"][i]
        row = {"Coefficient": res["b"][i], "Std. error (OLS)": res["se"][i], "t": t,
               "p (OLS, as in the thesis)": t_pvalue(t, df_resid)}
        if "se_cl" in res:
            tc = res["b"][i] / res["se_cl"][i]
            row["Std. error (clustered by firm)"] = res["se_cl"][i]
            row["p (clustered, G-1 df)"] = t_pvalue(tc, res["G"] - 1)
        if boot is not None and name in boot:
            row["p (wild cluster bootstrap)"] = boot[name]
        rows[LABELS.get(name, name)] = row
    return pd.DataFrame(rows).T


# ─── Analysis ──────────────────────────────────────────────

def load() -> pd.DataFrame:
    df = pd.read_csv(DATA)
    df["ln_price"] = np.log(df["price_usd"])
    df["ln_account_size"] = np.log(df["account_size_usd"])
    df["price_per_1000"] = df["price_usd"] / df["account_size_usd"] * 1000
    return df


def models(df):
    """The three specifications, with cluster-robust SEs and bootstrap p-values."""
    g = df["firm"].values
    specs = {
        "A. Thesis (linear)": (df["price_usd"], design(df, THESIS_VARS)),
        "B. Log-log": (df["ln_price"], design(df, ["ln_account_size"] + CONTRACT_VARS + ["trustpilot_rating", "firm_age_years"])),
        "C. Log-log + firm fixed effects": (df["ln_price"], design(df, ["ln_account_size"] + CONTRACT_VARS, firm_dummies=True)),
    }
    out = {}
    for name, (y, X) in specs.items():
        res = ols(y, X, g)
        test = [c for c in X.columns if c != "const" and not c.startswith("FE_")]
        boot = {c: wild_cluster_p(y, X, g, list(X.columns).index(c)) for c in test}
        out[name] = (res, X, coef_table(res, list(X.columns), res["n"] - res["k"], boot))
    return out


def summary_table(fitted):
    rows = {}
    for name, (res, X, tab) in fitted.items():
        col = {"Observations": res["n"], "Firms (clusters)": res["G"], "R²": round(res["r2"], 3),
               "Adjusted R²": round(res["r2_adj"], 3)}
        for var, r in tab.iterrows():
            if var == "Intercept" or var.startswith("FE_"):
                continue
            p = r["p (wild cluster bootstrap)"]
            star = "***" if p < 0.01 else "**" if p < 0.05 else "*" if p < 0.10 else ""
            col[var] = f"{r['Coefficient']:+.4g}{star} (p={p:.3f})"
        rows[name] = col
    return pd.DataFrame(rows)


def leave_one_firm_out(df):
    rows = {}
    for firm in ["(none)"] + sorted(df["firm"].unique()):
        d = df if firm == "(none)" else df[df["firm"] != firm]
        # a contract term that never varies within a firm is absorbed by the firm dummies
        varying = [c for c in CONTRACT_VARS if (d.groupby("firm")[c].nunique() > 1).any()]
        X = design(d, ["ln_account_size"] + varying, firm_dummies=True)
        res = ols(d["ln_price"], X, d["firm"].values)
        names = list(X.columns)
        rows[firm] = {"Contracts": len(d),
                      "Elasticity to account size": round(res["b"][names.index("ln_account_size")], 3),
                      "Profit split (+1 pt) %": round((np.exp(res["b"][names.index("profit_split_pct")]) - 1) * 100, 1),
                      "Profit target (+1 pt) %": round((np.exp(res["b"][names.index("profit_target_pct")]) - 1) * 100, 1),
                      "R²": round(res["r2"], 3)}
    return pd.DataFrame(rows).T


def plot_pricing(df, premium, path):
    import matplotlib.pyplot as plt
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(15, 6), gridspec_kw={"width_ratios": [1.3, 1]})
    colors = dict(zip(sorted(df["firm"].unique()), plt.cm.tab10.colors))
    for firm, d in df.groupby("firm"):
        ax1.scatter(d["account_size_usd"], d["price_usd"], label=firm, color=colors[firm], s=40, alpha=0.85)
    # log-log fit on account size only, for reference
    b = np.polyfit(df["ln_account_size"], df["ln_price"], 1)
    xs = np.linspace(df["account_size_usd"].min(), df["account_size_usd"].max(), 200)
    ax1.plot(xs, np.exp(b[1]) * xs ** b[0], color="black", linestyle="--", linewidth=1.3,
             label=f"log-log fit: price ∝ size^{b[0]:.2f}")
    ax1.set_xscale("log")
    ax1.set_yscale("log")
    ax1.set_xlabel("Account size ($, log scale)")
    ax1.set_ylabel("Challenge price ($, log scale)")
    ax1.set_title("89 challenge contracts from 7 prop firms")
    ax1.grid(alpha=0.3, which="both")
    ax1.legend(fontsize=9)

    p = premium.sort_values()
    ax2.barh(p.index, p.values, color=["#d62728" if v > 0 else "#1f77b4" for v in p.values])
    ax2.axvline(0, color="black", linewidth=1)
    for i, v in enumerate(p.values):
        ax2.text(v + (2 if v >= 0 else -2), i, f"{v:+.0f}%", va="center", ha="left" if v >= 0 else "right", fontsize=9)
    ax2.set_xlabel("Price difference vs the average firm, same contract terms (%)")
    ax2.set_title("Firm premium (log-log model with firm fixed effects)")
    ax2.grid(alpha=0.3, axis="x")
    lim = max(abs(p.values)) * 1.3
    ax2.set_xlim(-lim, lim)
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    return fig


def main():
    RESULTS.mkdir(exist_ok=True)
    pd.set_option("display.width", 220)
    pd.set_option("display.max_columns", 20)
    df = load()
    print(f"Dataset: {len(df)} contracts, {df['firm'].nunique()} firms\n")

    # 1. Replication of the thesis
    fitted = models(df)
    res, X, tab = fitted["A. Thesis (linear)"]
    print("=== 1. THESIS REGRESSION (replication) ===")
    print(f"R² = {res['r2']:.3f}, adjusted R² = {res['r2_adj']:.3f}, F = {res['F']:.3f} "
          f"(p = {f_pvalue(res['F'], res['k'] - 1, res['n'] - res['k']):.2e}), "
          f"standard error of the regression = {res['sigma']:.2f} $")
    print(tab.round(4).to_string())
    tab.round(5).to_csv(RESULTS / "phase15_thesis_regression.csv")
    # Thesis reduced model (account size, profit split, firm age), with the same three inferences
    Xr = design(df, ["account_size_usd", "profit_split_pct", "firm_age_years"])
    rr = ols(df["price_usd"], Xr, df["firm"].values)
    boot_r = {c: wild_cluster_p(df["price_usd"], Xr, df["firm"].values, list(Xr.columns).index(c))
              for c in Xr.columns if c != "const"}
    tab_r = coef_table(rr, list(Xr.columns), rr["n"] - rr["k"], boot_r)
    tab_r.round(5).to_csv(RESULTS / "phase15_thesis_reduced_model.csv")
    print(f"\nReduced model of the thesis (R² = {rr['r2']:.3f})")
    print(tab_r.round(4).to_string())
    v = vif(df, THESIS_VARS)
    v.to_csv(RESULTS / "phase15_vif.csv")
    print("\nVIF\n" + v.to_string())

    # 2-4. Better inference and specifications
    summ = summary_table(fitted)
    summ.to_csv(RESULTS / "phase15_models.csv")
    print("\n=== 2-4. MODELS (p-values: wild cluster bootstrap by firm) ===")
    print(summ.to_string())
    for name in ["B. Log-log", "C. Log-log + firm fixed effects"]:
        fitted[name][2].round(5).to_csv(RESULTS / f"phase15_{name[0].lower()}_coefficients.csv")

    # Firm premium: fixed effects re-expressed against the average firm
    res_c, X_c, _ = fitted["C. Log-log + firm fixed effects"]
    names = list(X_c.columns)
    firms = sorted(df["firm"].unique())
    fe = np.array([0.0] + [res_c["b"][names.index(f"FE_{f}")] for f in firms[1:]])
    premium = pd.Series((np.exp(fe - fe.mean()) - 1) * 100, index=firms).round(1)
    per_1000 = df.groupby("firm")["price_per_1000"].median().round(2)
    firm_tab = pd.DataFrame({"Contracts": df.groupby("firm").size(),
                             "Median price per $1,000 of account ($)": per_1000,
                             "Premium vs average firm, same terms (%)": premium,
                             "Trustpilot rating": df.groupby("firm")["trustpilot_rating"].first(),
                             "Firm age (years)": df.groupby("firm")["firm_age_years"].first()})
    firm_tab = firm_tab.sort_values("Premium vs average firm, same terms (%)", ascending=False)
    firm_tab.to_csv(RESULTS / "phase15_firm_premium.csv")
    print("\n=== FIRM PREMIUM ===\n" + firm_tab.to_string())

    # 5. Robustness
    lofo = leave_one_firm_out(df)
    lofo.to_csv(RESULTS / "phase15_leave_one_firm_out.csv")
    print("\n=== LEAVE ONE FIRM OUT (model C) ===\n" + lofo.to_string())

    plot_pricing(df, premium, RESULTS / "phase15_pricing.png")
    print("\nSaved to results/: phase15_thesis_regression.csv, phase15_vif.csv, phase15_models.csv, "
          "phase15_b/c_coefficients.csv, phase15_firm_premium.csv, phase15_leave_one_firm_out.csv, phase15_pricing.png")


if __name__ == "__main__":
    main()
