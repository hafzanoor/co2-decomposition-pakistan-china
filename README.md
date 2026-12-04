# What Drives CO₂ Emissions in Pakistan and China? Kaya–LMDI Decomposition and Decoupling Analysis, 1990–2024

**Author:** Hafza Noor · [Portfolio](https://hafzanoor.github.io/portfolio/) · [GitHub](https://github.com/hafzanoor) · ORCID [0009-0006-9174-0558](https://orcid.org/0009-0006-9174-0558)

This repository contains the data and code for the paper:

> Noor, H. (2026). *What Drives CO₂ Emissions in Pakistan and China? A Kaya–LMDI Decomposition and Decoupling Analysis, 1990–2024.* Preprint (link and DOI will be added here once posted).

Running `src/analysis.py` reproduces every table and figure in the paper.

## Methods

1. **Kaya identity.** Fossil CO₂ is written as Population × (GDP / Population) × (Energy / GDP) × (CO₂ / Energy).
2. **Additive LMDI-I decomposition.** This splits the change in emissions between two years into population, affluence, energy-intensity and carbon-intensity effects, with no residual. It is applied to 1990–2024, to seven sub-periods, and to 2020–2022 and 2022–2024.
3. **Tapio decoupling elasticity.** This is the % change in CO₂ divided by the % change in GDP.
4. **Illustrative scenarios** for Pakistan to 2035.
5. **Robustness check.** The 1990–2022 decomposition and the Tapio classifications are repeated with Maddison Project GDP instead of World Bank GDP.

## Key results (World Bank GDP, 1990–2024)

| | Pakistan | China |
|---|---|---|
| Fossil CO₂, 1990 → 2024 | 64.9 → 192.9 Mt (3.0×) | 2,341 → 11,577 Mt (4.9×) |
| Population effect (share of net change) | +71% | +13% |
| Affluence effect | +50% | +167% |
| Energy-intensity effect | −23% | −66% |
| Carbon-intensity effect | +2% | −14% |

- In **2015–2020**, Pakistan's carbon-intensity effect added **66.8 Mt**, 72% of that period's increase, as coal's share of fossil CO₂ rose from 8.7% to 26.5%.
- The Tapio elasticity for Pakistan in 2015–2020 was **3.56** (expansive negative decoupling). That classification holds with both GDP series.
- With **Maddison GDP** (1990–2022), the population and carbon-intensity effects are unchanged by construction. However, affluence becomes slightly larger than population for Pakistan, and 4 of the 14 Tapio classifications change (see `results/tapio_robustness_maddison.csv`).
- Scenarios for 2035: Trend **252 Mt**, Efficiency push **233 Mt**, Efficiency + clean energy **172 Mt**. These are illustrative pathways, not forecasts.

See the paper for the full results, interpretation and limitations.

## How to run

```bash
pip install -r requirements.txt
python src/analysis.py
```

The script checks that the Kaya identity holds in every year and that every decomposition has a residual below 10⁻⁸ Mt. It then writes the results, the figures and the processed Kaya factors.

## Repository structure

```
├── data/
│   ├── raw/
│   │   ├── owid_pakistan_china.csv     OWID CO₂ data for Pakistan and China, 1990–2024
│   │   │                               (fossil CO₂ by fuel, primary energy, population, Maddison GDP)
│   │   ├── wb_gdp_ppp_const2021.csv    World Bank GDP, PPP, constant 2021 international $
│   │   ├── owid_peers_per_capita.csv   CO₂ per person for India, Bangladesh and the world (Figure 1)
│   │   └── owid-co2-codebook.csv       OWID variable definitions
│   └── processed/kaya_factors.csv      Kaya factors by country and year
├── figures/                            Figures 1–6 of the paper
├── results/
│   ├── lmdi_decomposition.csv          Table 2
│   ├── tapio_decoupling.csv            Table 3
│   ├── tapio_robustness_maddison.csv   Table 5
│   ├── pakistan_scenarios.csv          Figure 6
│   └── summary.json                    All other numbers quoted in the paper, including Table 4
└── src/analysis.py                     Full analysis
```

## Data sources

- **Our World in Data, CO₂ and Greenhouse Gas Emissions dataset** (CC BY 4.0), accessed December 2026. Variables used: `coal_co2`, `oil_co2`, `gas_co2`, `primary_energy_consumption`, `population` and `gdp` (Maddison Project 2023). OWID combines the Global Carbon Budget 2025 (emissions), U.S. EIA and Energy Institute data (primary energy) and UN population estimates.
- **World Bank, World Development Indicators**, indicator NY.GDP.MKTP.PP.KD (GDP, PPP, constant 2021 international $), accessed December 2026.

**Notes:**
- The upstream source of each OWID variable, and any change of source over time, is documented in OWID's codebook (`data/raw/owid-co2-codebook.csv`) and at [github.com/owid/co2-data](https://github.com/owid/co2-data). The OWID data used here were downloaded in December 2026.
- Emissions are fossil CO₂ from coal, oil and gas only. Cement, flaring, other industrial processes and land use are excluded.
- Primary energy covers commercial energy and excludes traditional biomass.
- Pakistan's national accounts follow a July–June fiscal year.

## License

Code: MIT. Data: CC BY 4.0, from Our World in Data, the World Bank and the original sources.
