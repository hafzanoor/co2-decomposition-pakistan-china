"""Kaya-LMDI analysis of fossil CO2 in Pakistan and China, 1990-2024.
Run from the repository root:  python src/analysis.py
Outputs: results/*.csv, results/summary.json, figures/fig1-fig6, data/processed/kaya_factors.csv.
GDP: World Bank WDI, GDP PPP constant 2021 international $ (NY.GDP.MKTP.PP.KD), retrieved Dec 2026.
Emissions, energy, population: Our World in Data CO2 dataset (GCB 2025, EI/EIA, UN WPP).
Robustness: the 1990-2022 decomposition is repeated with Maddison GDP (OWID)."""
import json
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

HERE = Path(__file__).resolve().parents[1]
FIG = HERE / "figures"; FIG.mkdir(exist_ok=True)
RES = HERE / "results"; RES.mkdir(exist_ok=True)
raw = pd.read_csv(HERE / "data/raw/owid_pakistan_china.csv")           # has OWID 'gdp' = Maddison
raw["C"] = raw[["coal_co2", "oil_co2", "gas_co2"]].sum(axis=1)
wb = pd.read_csv(HERE / "data/raw/wb_gdp_ppp_const2021.csv")
d = raw.rename(columns={"gdp": "gdp_mad"}).merge(wb.rename(columns={"gdp_wb": "gdp"}), on=["country", "year"], how="left")

C = ["Pakistan", "China"]
F = ["pop", "aff", "ei", "ci"]
START, END = 1990, 2024
PER = [(1990, 1995), (1995, 2000), (2000, 2005), (2005, 2010), (2010, 2015), (2015, 2020), (2020, 2024)]
EXTRA = [(2020, 2022), (2022, 2024)]


def kaya(c, gdpcol="gdp", end=END):
    s = d[(d.country == c) & d.year.between(START, end)].set_index("year")
    k = pd.DataFrame({"C": s.C, "pop": s.population, "aff": s[gdpcol] / s.population,
                      "ei": s.primary_energy_consumption / s[gdpcol],
                      "ci": s.C / s.primary_energy_consumption, "gdp": s[gdpcol], "E": s.primary_energy_consumption})
    assert k.notna().all().all(), c
    assert np.allclose(k["pop"] * k.aff * k.ei * k.ci, k.C)
    return k


L = lambda a, b: (a - b) / (np.log(a) - np.log(b)) if a != b else a


def lmdi(k, a, b):
    w = L(k.at[b, "C"], k.at[a, "C"])
    e = {f: w * np.log(k.at[b, f] / k.at[a, f]) for f in F}
    e["total"] = k.at[b, "C"] - k.at[a, "C"]
    e["residual"] = e["total"] - sum(e[f] for f in F)
    return e


def tapio(dc, dg):
    e = dc / dg
    if dg > 0:
        st = "Strong decoupling" if dc < 0 else "Weak decoupling" if e < 0.8 else "Expansive coupling" if e <= 1.2 else "Expansive negative decoupling"
    else:
        st = "Strong negative decoupling" if dc > 0 else "Recessive decoupling" if e > 1.2 else "Recessive coupling" if e >= 0.8 else "Weak negative decoupling"
    return e, st


K = {c: kaya(c) for c in C}
(HERE / "data/processed").mkdir(parents=True, exist_ok=True)
pd.concat([K[c].assign(country=c) for c in C]).reset_index().to_csv(HERE / "data/processed/kaya_factors.csv", index=False)
rows, dec = [], []
for c in C:
    for a, b in PER + EXTRA + [(START, END)]:
        rows.append({"country": c, "period": f"{a}-{b}", **lmdi(K[c], a, b)})
        if (a, b) != (START, END):
            dc = K[c].at[b, "C"] / K[c].at[a, "C"] - 1
            dg = K[c].at[b, "gdp"] / K[c].at[a, "gdp"] - 1
            e, st = tapio(dc, dg)
            dec.append({"country": c, "period": f"{a}-{b}", "dC%": dc * 100, "dG%": dg * 100, "e": e, "state": st})
lm = pd.DataFrame(rows); dec = pd.DataFrame(dec)
assert lm.residual.abs().max() < 1e-8
pd.set_option("display.width", 220)
print(lm.round(2).to_string()); print(dec.round(3).to_string())

# robustness: Maddison GDP 1990-2022 (should reproduce repository results)
rob = {}
for c in C:
    km = kaya(c, "gdp_mad", 2022); r = lmdi(km, 1990, 2022)
    rob[c] = {f: r[f] / r["total"] * 100 for f in F}
    kw = kaya(c, "gdp", 2022); r2 = lmdi(kw, 1990, 2022)
    rob[c + "_WB_1990_2022"] = {f: r2[f] / r2["total"] * 100 for f in F}
print("robustness", json.dumps(rob, indent=1))

# robustness: Tapio classification with Maddison vs World Bank GDP, 1990-2022 periods
PER22 = [(1990, 1995), (1995, 2000), (2000, 2005), (2005, 2010), (2010, 2015), (2015, 2020), (2020, 2022)]
tap_rob = []
for c in C:
    km = kaya(c, "gdp_mad", 2022); kw = kaya(c, "gdp", 2022)
    for a_, b_ in PER22:
        dc = kw.at[b_, "C"] / kw.at[a_, "C"] - 1
        ew, sw = tapio(dc, kw.at[b_, "gdp"] / kw.at[a_, "gdp"] - 1)
        em, sm = tapio(dc, km.at[b_, "gdp"] / km.at[a_, "gdp"] - 1)
        tap_rob.append({"country": c, "period": f"{a_}-{b_}", "e_WB": ew, "state_WB": sw, "e_Maddison": em, "state_Maddison": sm, "changed": sw != sm})
tap_rob = pd.DataFrame(tap_rob); print(tap_rob.round(2).to_string())
tap_rob.round(3).to_csv(RES / "tapio_robustness_maddison.csv", index=False)

ex = {}
for c in C:
    k = K[c]; full = lm[(lm.country == c) & (lm.period == f"{START}-{END}")].iloc[0]
    n = END - START
    ex[c] = {"C1990": k.at[START, "C"], "C2022": k.at[2022, "C"], "C2023": k.at[2023, "C"], "C2024": k.at[END, "C"],
             "ratio": k.at[END, "C"] / k.at[START, "C"], "cagr_C%": ((k.at[END, "C"] / k.at[START, "C"]) ** (1 / n) - 1) * 100,
             "pop_ratio": k.at[END, "pop"] / k.at[START, "pop"], "aff_ratio": k.at[END, "aff"] / k.at[START, "aff"],
             "gdp_ratio": k.at[END, "gdp"] / k.at[START, "gdp"],
             "ei_change%": (k.at[END, "ei"] / k.at[START, "ei"] - 1) * 100,
             "ci_change%": (k.at[END, "ci"] / k.at[START, "ci"] - 1) * 100,
             "share%": {f: full[f] / full.total * 100 for f in F}, "full_Mt": {f: full[f] for f in F + ["total"]},
             "ci": {y: round(k.at[y, "ci"], 3) for y in [1990, 2011, 2015, 2020, 2022, 2023, 2024]},
             "gdp_growth%": {f"{a}-{b}": (k.at[b, "gdp"] / k.at[a, "gdp"] - 1) * 100 for a, b in [(2021, 2022), (2022, 2023), (2023, 2024), (2022, 2024)]},
             "C_growth%": {f"{a}-{b}": (k.at[b, "C"] / k.at[a, "C"] - 1) * 100 for a, b in [(2021, 2022), (2022, 2023), (2023, 2024), (2022, 2024)]},
             "E_growth%": {f"{a}-{b}": (k.at[b, "E"] / k.at[a, "E"] - 1) * 100 for a, b in [(2021, 2022), (2022, 2024)]}}
for c in C:
    s = d[d.country == c].set_index("year")
    ex[c]["coal_share%"] = {y: round(s.coal_co2[y] / s.C[y] * 100, 1) for y in [1990, 2010, 2015, 2020, 2021, 2022, 2023, 2024]}
    ex[c]["coal_co2"] = {y: s.coal_co2[y] for y in [2015, 2020, 2022, 2024]}
pk = lm[(lm.country == "Pakistan") & (lm.period == "2015-2020")].iloc[0]
ex["Pakistan"]["ci_share_2015_20%"] = pk.ci / pk.total * 100
ex["pc2024"] = d[d.year == 2024].set_index("country").co2_per_capita.to_dict()

# scenarios: trend 2010-2024, base 2024
kp = K["Pakistan"]; T0 = 2010; nT = END - T0
g = {f: (kp.at[END, f] / kp.at[T0, f]) ** (1 / nT) - 1 for f in F}
sc = {"Trend": dict(g), "Efficiency": {**g, "ei": -0.030}, "Efficiency+clean": {**g, "ei": -0.030, "ci": -0.015}}
yrs = np.arange(END, 2036)
S = pd.DataFrame({nm: [kp.at[END, "C"] * np.prod([(1 + r[f]) ** (y - END) for f in F]) for y in yrs] for nm, r in sc.items()}, index=yrs)
ex["trend_rates%"] = {f: g[f] * 100 for f in F}
ex["scen2030"] = S.loc[2030].to_dict(); ex["scen2035"] = S.loc[2035].to_dict()
ex["gdp_trend%"] = ((kp.at[END, "gdp"] / kp.at[T0, "gdp"]) ** (1 / nT) - 1) * 100
print(json.dumps(ex, indent=1, default=float))

lm.round(2).to_csv(RES / "lmdi_decomposition.csv", index=False)
dec.round(3).to_csv(RES / "tapio_decoupling.csv", index=False)
S.round(1).to_csv(RES / "pakistan_scenarios.csv", index_label="year")
json.dump({"extra": ex, "robustness_pct": rob}, open(RES / "summary.json", "w"), indent=1, default=float)

# ================= figures
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 8.5, "axes.spines.top": False,
                     "axes.spines.right": False, "axes.titlesize": 9, "axes.titleweight": "bold",
                     "legend.frameon": False, "savefig.dpi": 300, "savefig.bbox": "tight"})
COL = {"pop": "#7B5EA7", "aff": "#E07B39", "ei": "#2F6DB5", "ci": "#2A9D8F"}
NAME = {"pop": "Population", "aff": "Affluence (GDP per person)", "ei": "Energy intensity (energy/GDP)", "ci": "Carbon intensity (CO$_2$/energy)"}
PC = {"Pakistan": "#2A9D8F", "China": "#E07B39", "India": "#2F6DB5", "Bangladesh": "#7B5EA7", "World": "#444444"}
lab = lambda a, b: f"{str(a)[2:]}–{str(b)[2:]}"

peers = pd.read_csv(HERE / "data/raw/owid_peers_per_capita.csv").set_index("year")
fig, ax = plt.subplots(figsize=(6.3, 3.0))
for c in ["China", "Pakistan"]:
    s = d[d.country == c].set_index("year").co2_per_capita
    ax.plot(s.index, s.values, color=PC[c], lw=2, label=c)
for c in ["India", "Bangladesh", "World"]:
    ax.plot(peers.index, peers[c], color=PC[c], lw=1.2, ls="--" if c == "World" else "-", label=c)
ax.set_ylabel("t CO$_2$ per person"); ax.set_xlim(1990, 2024); ax.set_ylim(0, None)
ax.legend(ncol=5, loc="upper left", fontsize=7.5)
fig.savefig(FIG / "fig1_per_capita.png"); plt.close(fig)

fig, axes = plt.subplots(1, 2, figsize=(6.6, 2.9), sharey=True)
for ax, c in zip(axes, C):
    k = K[c]
    ax.plot(k.index, k.C / k.C.iloc[0] * 100, color="black", lw=2.2, label="Fossil CO$_2$")
    for f in F:
        ax.plot(k.index, k[f] / k[f].iloc[0] * 100, color=COL[f], lw=1.4, label=NAME[f])
    ax.axhline(100, color="#999", lw=0.6); ax.set_yscale("log")
    ax.set_yticks([50, 100, 200, 400, 800, 1600]); ax.set_yticklabels(["50", "100", "200", "400", "800", "1600"])
    ax.yaxis.set_minor_formatter(plt.NullFormatter()); ax.set_title(f"({'ab'[C.index(c)]}) {c}")
axes[0].set_ylabel("Index, 1990 = 100 (log scale)")
h, l = axes[0].get_legend_handles_labels()
fig.legend(h, l, loc="lower center", ncol=3, fontsize=7.2, bbox_to_anchor=(0.5, -0.08))
fig.tight_layout(rect=(0, 0.1, 1, 1)); fig.savefig(FIG / "fig2_kaya_indexed.png"); plt.close(fig)

fig, axes = plt.subplots(1, 2, figsize=(6.8, 3.1))
for ax, c in zip(axes, C):
    t = lm[(lm.country == c) & lm.period.isin([f"{a}-{b}" for a, b in PER])].reset_index(drop=True)
    x = np.arange(len(t)); pos = np.zeros(len(t)); neg = np.zeros(len(t))
    for f in F:
        v = t[f].values; bot = np.where(v >= 0, pos, neg)
        ax.bar(x, v, bottom=bot, color=COL[f], width=0.65, edgecolor="white", lw=0.6, label=NAME[f])
        pos += np.where(v >= 0, v, 0); neg += np.where(v < 0, v, 0)
    ax.scatter(x, t.total, color="black", s=14, zorder=5, label="Net change")
    ax.axhline(0, color="#555", lw=0.6)
    ax.set_xticks(x, [lab(a, b) for a, b in PER], fontsize=7)
    ax.set_title(f"({'ab'[C.index(c)]}) {c}"); ax.set_ylabel("Change in fossil CO$_2$ (Mt)")
h, l = axes[0].get_legend_handles_labels()
fig.legend(h, l, loc="lower center", ncol=3, fontsize=7.2, bbox_to_anchor=(0.5, -0.08))
fig.tight_layout(rect=(0, 0.1, 1, 1)); fig.savefig(FIG / "fig3_lmdi_periods.png"); plt.close(fig)

fig, ax = plt.subplots(figsize=(6.3, 2.8))
for c in C:
    t = dec[(dec.country == c) & dec.period.isin([f"{a}-{b}" for a, b in PER])]
    ax.plot(range(len(t)), t.e, marker="o", ms=5, color=PC[c], lw=1.6, label=c)
ax.axhspan(0, 0.8, color="#eeeeee", lw=0)
for yv in (0.8, 1.2): ax.axhline(yv, color="#777", lw=0.6, ls="--")
ax.axhline(0, color="#555", lw=0.6)
ax.set_xticks(range(7), [f"{a}–{str(b)[2:]}" for a, b in PER], fontsize=7.5)
ax.set_ylabel("Tapio elasticity"); ax.legend(loc="upper left")
ax.text(6.45, 0.4, "weak\ndecoupling", fontsize=6.5, color="#555", va="center")
ax.text(6.45, 1.0, "coupling", fontsize=6.5, color="#555", va="center")
ax.set_xlim(-0.3, 7.2)
fig.savefig(FIG / "fig5_tapio_decoupling.png"); plt.close(fig)

p = d[d.country == "Pakistan"].set_index("year").loc[1990:END]
fig, axes = plt.subplots(1, 2, figsize=(6.8, 2.8))
axes[0].stackplot(p.index, p.coal_co2, p.oil_co2, p.gas_co2, colors=["#444444", "#E07B39", "#2F6DB5"], labels=["Coal", "Oil", "Gas"], alpha=0.9)
axes[0].set_ylabel("Fossil CO$_2$ (Mt)"); axes[0].set_title("(a) Pakistan: fossil CO$_2$ by fuel")
axes[0].legend(loc="upper left", fontsize=7.5); axes[0].set_xlim(1990, END)
axes[1].plot(K["Pakistan"].index, K["Pakistan"].ci, color="#2A9D8F", lw=1.8, label="Pakistan")
axes[1].plot(K["China"].index, K["China"].ci, color="#E07B39", lw=1.8, label="China")
axes[1].axvspan(2015, 2020, color="#eeeeee", lw=0)
axes[1].set_ylabel("t CO$_2$ per MWh primary energy"); axes[1].set_title("(b) Carbon intensity of energy")
axes[1].legend(loc="lower left", fontsize=7.5); axes[1].set_xlim(1990, END)
fig.tight_layout(); fig.savefig(FIG / "fig4_pakistan_fuel_mix.png"); plt.close(fig)

fig, ax = plt.subplots(figsize=(6.3, 2.8))
ax.plot(kp.index, kp.C, color="black", lw=1.8, label="Historical")
for (nm, col, lb) in [("Trend", "#E07B39", "Trend (2010–24 rates)"), ("Efficiency", "#2F6DB5", "Efficiency push"),
                      ("Efficiency+clean", "#2A9D8F", "Efficiency + clean energy")]:
    ax.plot(S.index, S[nm], color=col, lw=1.6, ls="--", label=lb)
    ax.text(2035.4, S.at[2035, nm], f"{S.at[2035, nm]:.0f} Mt", va="center", fontsize=7)
ax.set_xlim(1990, 2039); ax.set_ylim(0, None); ax.set_ylabel("Fossil CO$_2$ (Mt)"); ax.legend(loc="upper left", fontsize=7.5)
fig.savefig(FIG / "fig6_scenarios.png"); plt.close(fig)
print("figures done")
