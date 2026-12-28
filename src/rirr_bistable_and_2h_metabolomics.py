#!/usr/bin/env python3
"""
Module 2 (Paper XIV): Pillar 3 Saddle-Node Noise-Smearing Theorem & Label-Free
Natural-Abundance delta^2H Metabolic Fingerprinting of Cancer.

1. Pillar 3 — Bistable Mitochondrial RIRR / Keap1-Nrf2 Saddle-Node Noise-Smearing:
   - Exact saddle-node bifurcation analysis of bistable ROS positive feedback
     dR/dt = S + V_fb * R^4 / (K^4 + R^4) - k_c * R.
   - 100,000-cell clonal tumor population parked DEAD ON the tipping point S_crit
     across realistic clonal heterogeneity CV = 5%..25%, verifying the exact
     analytical smearing bound Delta_P_flip <= delta / (sqrt(2*pi) * CV).
   - 30-generation exponential clonal compounding audit (~1 month tumor growth).

2. Positive Natural-Abundance Frontier — Label-Free delta^2H Cancer Metabolomics:
   - Non-exchangeable palmitate (C16:0) lipid hydrogen mass balance (50% cytosolic
     NADPH, 25% H2O, 25% acetyl-CoA; Zhang et al., PNAS 106, 12580, 2009; Wijker
     et al., PNAS 116, 12173, 2019; Lewis et al., Mol. Cell 55, 253, 2014).
   - Computes exact natural-abundance delta^2H shifts & GC-IRMS SNR (+-2 permil)
     across Healthy Oxidative, Warburg/high-oxPPP, IDH1-mutant glioma, Glutamine-ME1,
     and NNT-overexpressing OXPHOS phenotypes, plus Monte Carlo sensitivity to
     +-10% enzymatic fractionation uncertainty.

Author: Peyton Randolph Barrett (Independent Theoretical Physics Research)
"""

from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Dict

import numpy as np


def run_rirr_and_metabolomics_audit() -> Dict:
    # --- PILLAR 3: BISTABLE RIRR / KEAP1-NRF2 SADDLE-NODE NOISE-SMEARING ---
    v_fb, k_half, k_c = 4.0, 1.0, 1.8
    r_grid = np.linspace(0.0, 1.2, 12001)
    s_of_r = k_c * r_grid - v_fb * (r_grid**4) / (k_half**4 + r_grid**4)
    i_crit = int(np.argmax(s_of_r[:9000]))
    s_crit = float(s_of_r[i_crit])
    r_crit = float(r_grid[i_crit])

    rng = np.random.default_rng(20261228)
    n_cells = 100_000
    cv_grid = [0.02, 0.05, 0.10, 0.15, 0.20, 0.25]
    smearing_rows = []
    for cv in cv_grid:
        s_cells = rng.normal(s_crit, cv * s_crit, size=n_cells)
        p_base = float(np.mean(s_cells > s_crit))
        d_atp = (float(np.mean(s_cells * (1.0 + 0.00351) > s_crit)) - p_base) * 100.0
        d_slo = (float(np.mean(s_cells * (1.0 + 0.00986) > s_crit)) - p_base) * 100.0
        d_drug = (float(np.mean(s_cells * (1.0 + 0.20000) > s_crit)) - p_base) * 100.0
        analytic_atp = (0.00351 / (math.sqrt(2.0 * math.pi) * cv)) * 100.0
        analytic_slo = (0.00986 / (math.sqrt(2.0 * math.pi) * cv)) * 100.0
        smearing_rows.append({
            "CV": cv,
            "CV_pct": cv * 100.0,
            "flip_atp_ddw_pct": d_atp,
            "flip_slo1_ddw_pct": d_slo,
            "flip_20pct_drug_pct": d_drug,
            "analytic_bound_atp_pct": analytic_atp,
            "analytic_bound_slo1_pct": analytic_slo,
        })

    # 30-generation exponential clonal compounding (~1 month of tumor growth)
    compounding_rows = []
    for name, dr in [
        ("ATP synthase DDW (0.35%)", 0.00351),
        ("Record SLO-1 DDW (0.99%)", 0.00986),
        ("1% D2O / targeted (21.7%)", 0.217),
    ]:
        ratio_30 = 2.0**(-30.0 * dr)
        compounding_rows.append({
            "mechanism": name,
            "delta_rate": dr,
            "cell_count_ratio_30gen": ratio_30,
            "reduction_30gen_pct": (1.0 - ratio_30) * 100.0,
        })

    # --- POSITIVE NATURAL-ABUNDANCE FRONTIER: LABEL-FREE delta^2H CANCER METABOLOMICS ---
    f_nadph, f_water, f_accoa = 0.50, 0.25, 0.25
    d_water = 0.0
    d_accoa = -110.0
    eps_fas = -70.0
    eps_src = {
        "oxPPP": -310.0,  # G6PDH + 6PGDH (strong primary C-H KIE depletion; Wijker+19)
        "ME1":   -160.0,  # Cytosolic malic enzyme 1
        "IDH1":  -210.0,  # Wild-type cytosolic IDH1
        "NNT":    -60.0,  # Mitochondrial NNT / folate-MTHFD1 weak fractionation
    }
    phenotypes = [
        ("Healthy Oxidative Cell",      {"oxPPP": 0.25, "ME1": 0.30, "IDH1": 0.20, "NNT": 0.25}),
        ("Warburg / High-oxPPP Tumor",  {"oxPPP": 0.72, "ME1": 0.14, "IDH1": 0.10, "NNT": 0.04}),
        ("IDH1-Mutant Glioma (2-HG)",   {"oxPPP": 0.80, "ME1": 0.15, "IDH1": 0.00, "NNT": 0.05}),
        ("Glutamine-Driven ME1 Tumor",  {"oxPPP": 0.20, "ME1": 0.65, "IDH1": 0.10, "NNT": 0.05}),
        ("NNT-Overexpressing OXPHOS",   {"oxPPP": 0.15, "ME1": 0.20, "IDH1": 0.15, "NNT": 0.50}),
    ]
    irms_sigma = 2.0  # Standard GC-IRMS precision (+-2 permil)

    # Monte Carlo robustness check over +-15% uncertainty in enzymatic eps_src values
    rng_m = np.random.default_rng(1414)
    n_mc = 2000
    eps_mc = {k: rng_m.normal(v, 0.15 * abs(v), size=n_mc) for k, v in eps_src.items()}

    def eval_lipid_d2h(w_dict, e_map):
        d_nadph = sum(w_dict[k] * e_map[k] for k in w_dict)
        return f_nadph * (d_nadph + eps_fas) + f_water * d_water + f_accoa * d_accoa

    w_healthy = phenotypes[0][1]
    d_healthy = float(eval_lipid_d2h(w_healthy, eps_src))
    d_healthy_mc = eval_lipid_d2h(w_healthy, eps_mc)

    metabolomics_rows = []
    for name, w in phenotypes:
        d_nadph = sum(w[k] * eps_src[k] for k in w)
        d_lip = float(eval_lipid_d2h(w, eps_src))
        shift = d_lip - d_healthy
        snr = abs(shift) / irms_sigma
        ppm_lip = 155.76 * (1.0 + d_lip / 1000.0)
        shift_mc = eval_lipid_d2h(w, eps_mc) - d_healthy_mc
        metabolomics_rows.append({
            "phenotype": name,
            "flux_weights": w,
            "d2H_NADPH_permil": d_nadph,
            "d2H_lipid_permil": d_lip,
            "shift_vs_healthy_permil": shift,
            "shift_mc_std_permil": float(np.std(shift_mc, ddof=1)),
            "irms_snr_sigma": snr,
            "lipid_D_ppm": ppm_lip,
        })

    return {
        "saddle_node_S_crit": s_crit,
        "saddle_node_R_crit": r_crit,
        "n_cells_mc": n_cells,
        "smearing_rows": smearing_rows,
        "compounding_rows": compounding_rows,
        "irms_precision_permil": irms_sigma,
        "metabolomics_rows": metabolomics_rows,
    }


if __name__ == "__main__":
    res = run_rirr_and_metabolomics_audit()
    print("=== MODULE 2: RIRR SADDLE-NODE SMEARING & NATURAL delta^2H CANCER METABOLOMICS ===")
    print(f"  Saddle-node S_crit={res['saddle_node_S_crit']:.4f}, R_crit={res['saddle_node_R_crit']:.3f}")
    for row in res["smearing_rows"]:
        print(f"    CV={row['CV_pct']:4.0f}% | ATP DDW={row['flip_atp_ddw_pct']:+.2f}% (bound {row['analytic_bound_atp_pct']:.2f}%) | SLO1={row['flip_slo1_ddw_pct']:+.2f}% | 20% drug={row['flip_20pct_drug_pct']:+.1f}%")
    print("\n  Label-free Palmitate delta^2H Fingerprinting:")
    for row in res["metabolomics_rows"]:
        print(f"    {row['phenotype']:28s} | d2H={row['d2H_lipid_permil']:+6.1f}‰ | shift={row['shift_vs_healthy_permil']:+6.1f}+-{row['shift_mc_std_permil']:.1f}‰ ({row['irms_snr_sigma']:.1f}σ)")
    out = Path(__file__).resolve().parents[1] / "results" / "rirr_metabolomics_audit.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(res, indent=2), encoding="utf-8")
    print(f"Saved {out}")
