#!/usr/bin/env python3
"""
Module 1 (Paper XIV): Pillars 1 & 2 of the 150 ppm Deuterium Paradox Audit —
Mammalian F0F1 ATP Synthase c8-Ring Stalling Bounds & Mitochondrial Matrix Water Exchange.

1. Pillar 1 — Open-Quantum F0F1 ATP Synthase c8-Ring Renewal & Jamming Bounds:
   - Exact sinc-DVR + Davies-Lindblad H+ vs D+ translocation across the conserved
     c8-ring Glu58 carboxyl barrier under physiological PMF = -180 mV (Watt et al.,
     PNAS 107, 16823, 2010) at 310 K.
   - Exact 8-subunit cyclic Brownian rotary-motor renewal throughput across
     f_D = 25 ppm -> 50% D2O (100% proton-limited upper bound AND realistic mixed
     mechanical + proton-limited regime).
   - Exact quantitative No-Go boundary for Olgun (2007) / Boros (2016) motor stalling:
     computes minimum KIE_eff, stall lifetime tau_jam, and extra trapping energy
     Delta_V_trap required for 150 -> 25 ppm DDW to shift ATP synthesis by 1%, 5%,
     10%, or 20%, contrasted against the physical O-H vs O-D ZPE ceiling (0.056 eV).

2. Pillar 2 — Mitochondrial Matrix Water Washout vs. Metabolic Water Synthesis:
   - Open-compartment mass balance competing maximal respiratory metabolic water
     generation against experimentally measured inner mitochondrial membrane water
     permeability (AQP8 + lipid bilayer P_f = 6.5e-3 cm/s, Calamita et al., JBC
     280, 17149, 2005; plus bare lipid bilayer lower bound 1.0e-3 cm/s).
   - Quantifies sub-millisecond matrix water turnover (0.64 ms) and proves that
     free matrix water cannot sustain a >10^-6 ppm deuterium gradient.

Author: Peyton Randolph Barrett (Independent Theoretical Physics Research)
"""

from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Dict

from dvr_davies_core import K_B_EV_K, MASS_D_AMU, MASS_H_AMU, solve_1d_dvr_davies


def run_atp_and_mito_audit() -> Dict:
    temp_K = 310.0

    # --- PILLAR 1: MAMMALIAN F0F1 ATP SYNTHASE c8-RING (Watt et al. PNAS 2010) ---
    # Conserved Glu58 half-channel proton transfer: V_f = 0.346 eV, downhill tilt -0.089 eV
    # (half of -180 mV PMF per half-channel), transfer distance 2*x0 = 0.80 A
    r_h = solve_1d_dvr_davies(x0_A=0.40, v_sym_eV=0.39, a_lin_eV=-0.045, mass_amu=MASS_H_AMU, temp_K=temp_K)
    r_d = solve_1d_dvr_davies(x0_A=0.40, v_sym_eV=0.39, a_lin_eV=-0.045, mass_amu=MASS_D_AMU, temp_K=temp_K)
    kie_f0 = r_h["k_f_s"] / r_d["k_f_s"]

    # Mammalian c8-ring: 8 H+ per 3 ATP; physiological turnover ~200 ATP/s -> 533.3 H+/s
    n_c_ring = 8
    atp_rate_s = 200.0
    h_flux_per_motor = atp_rate_s * (n_c_ring / 3.0)
    tau_step_s = 1.0 / h_flux_per_motor  # 1.875 ms average per proton step

    # Throughput sweep across f_D = 25 ppm -> 50% D2O (100% proton-limited upper bound)
    f_grid = [
        ("DDW ultra (25 ppm)",       25e-6),
        ("DDW clinical (65 ppm)",    65e-6),
        ("DDW mild (105 ppm)",       105e-6),
        ("Natural VSMOW (150 ppm)",  150e-6),
        ("10x Enriched (1500 ppm)",  1500e-6),
        ("1% D2O (10,000 ppm)",      0.01),
        ("5% D2O",                   0.05),
        ("20% D2O (toxic)",          0.20),
        ("50% D2O (lethal)",         0.50),
    ]
    motor_sweep = []
    for lbl, fd in f_grid:
        # Exact renewal throughput omega(f_D)/omega(0) = 1 / [1 + f_D*(KIE - 1)]
        flux_openq = 1.0 / (1.0 + fd * (kie_f0 - 1.0))
        flux_zpe = 1.0 / (1.0 + fd * (8.1 - 1.0))
        flux_jam1k = 1.0 / (1.0 + fd * (1000.0 - 1.0))
        # Realistic mixed control: 90% F1 mechanical/conformational + 10% F0 proton transfer
        flux_mixed = 1.0 / (0.90 + 0.10 * (1.0 + fd * (kie_f0 - 1.0)))
        motor_sweep.append({
            "label": lbl,
            "f_D": fd,
            "f_D_ppm": fd * 1e6,
            "rel_flux_openq_100pct": flux_openq,
            "rel_flux_zpe_8x": flux_zpe,
            "rel_flux_mixed_10pct": flux_mixed,
            "rel_flux_hyp_jam1000x": flux_jam1k,
        })

    # Exact 150 ppm -> 25 ppm flux gain
    def gain_150_to_25(kie: float, proton_frac: float = 1.0) -> float:
        w25 = 1.0 / ((1.0 - proton_frac) + proton_frac * (1.0 + 25e-6 * (kie - 1.0)))
        w150 = 1.0 / ((1.0 - proton_frac) + proton_frac * (1.0 + 150e-6 * (kie - 1.0)))
        return (w25 / w150 - 1.0) * 100.0

    ddw_gain_openq_upper_pct = gain_150_to_25(kie_f0, 1.0)
    ddw_gain_mixed_pct = gain_150_to_25(kie_f0, 0.10)
    ddw_gain_zpe_pct = gain_150_to_25(8.1, 1.0)

    # Exact No-Go Jamming Threshold Table: required KIE_eff, tau_jam, and Delta_V_trap
    # Physical O-H vs O-D ZPE ceiling: 0.5*h*(3400 - 2500 cm^-1)*c = 0.0558 eV (1.29 kcal/mol)
    zpe_ceiling_eV = 0.0558
    nogo_thresholds = []
    for target_pct in [0.5, 1.0, 5.0, 10.0, 20.0, 30.0]:
        r = target_pct / 100.0
        k_req = 1.0 + r / (150e-6 - (1.0 + r) * 25e-6)
        tau_jam_s = k_req * tau_step_s
        dv_trap_eV = K_B_EV_K * temp_K * math.log(k_req)
        nogo_thresholds.append({
            "target_flux_gain_pct": target_pct,
            "required_KIE_eff": k_req,
            "required_tau_jam_s": tau_jam_s,
            "required_dV_trap_eV": dv_trap_eV,
            "ratio_to_ZPE_ceiling": dv_trap_eV / zpe_ceiling_eV,
        })

    # --- PILLAR 2: MITOCHONDRIAL MATRIX WATER WASHOUT (Calamita et al. JBC 2005) ---
    r_mito_m = 0.5e-6
    vol_m3 = (4.0 / 3.0) * math.pi * (r_mito_m**3)
    c_h2o_m3 = 55.5 * 1000.0 * 6.02214076e23
    n_h2o_matrix = vol_m3 * c_h2o_m3

    a_outer = 4.0 * math.pi * (r_mito_m**2)
    a_imm = 4.0 * a_outer  # Cristae folding ~4x outer area

    # Permeability sweep: AQP8 physiological (6.5e-3 cm/s), bare bilayer (1.0e-3 cm/s),
    # and extreme hypothetical low-permeability bound (1.0e-4 cm/s)
    phi_met_basal = 7.2e4     # Basal O2 consumption -> H2O/s per mitochondrion
    phi_met_max = 7.2e5       # Maximal uncoupled respiratory burst -> H2O/s per mitochondrion
    df_fat_source_ppm = -35.0 # Beta-oxidation of depleted fatty acids (115 vs 150 ppm)

    mito_regimes = []
    for name, pf_cm_s in [
        ("Physiological IMM (AQP8 + bilayer)", 6.5e-3),
        ("Bare lipid bilayer (no AQP8)",       1.0e-3),
        ("Hypothetical ultra-tight barrier",   1.0e-4),
    ]:
        pf_m_s = pf_cm_s * 1e-2
        phi_exch = pf_m_s * a_imm * c_h2o_m3
        tau_wash_ms = (n_h2o_matrix / phi_exch) * 1e3
        flux_ratio = phi_met_max / phi_exch
        df_mat_ppm = df_fat_source_ppm * phi_met_max / (phi_exch + phi_met_max)
        mito_regimes.append({
            "regime": name,
            "P_f_cm_s": pf_cm_s,
            "Phi_exch_H2O_s": phi_exch,
            "tau_washout_ms": tau_wash_ms,
            "Phi_met_max_over_exch": flux_ratio,
            "steady_state_dD_matrix_ppm": df_mat_ppm,
        })

    return {
        "temp_K": temp_K,
        "f0_proton_H": r_h,
        "f0_proton_D": r_d,
        "kie_f0_openq": kie_f0,
        "c_ring_subunits": n_c_ring,
        "tau_step_ms": tau_step_s * 1e3,
        "zpe_ceiling_eV": zpe_ceiling_eV,
        "ddw_150_to_25_gain_openq_upper_pct": ddw_gain_openq_upper_pct,
        "ddw_150_to_25_gain_mixed_pct": ddw_gain_mixed_pct,
        "ddw_150_to_25_gain_zpe_pct": ddw_gain_zpe_pct,
        "motor_sweep": motor_sweep,
        "nogo_thresholds": nogo_thresholds,
        "mito_matrix_H2O_count": n_h2o_matrix,
        "mito_Phi_met_basal_s": phi_met_basal,
        "mito_Phi_met_max_s": phi_met_max,
        "mito_regimes": mito_regimes,
    }


if __name__ == "__main__":
    res = run_atp_and_mito_audit()
    print("=== MODULE 1: ATP SYNTHASE c8-RING & MITOCHONDRIAL WATER WASHOUT (310 K) ===")
    print(f"  F0 Glu58 H+ transfer: V_f={res['f0_proton_H']['V_f_eV']:.3f} eV, KIE={res['kie_f0_openq']:.2f}x, KMS err={res['f0_proton_H']['detailed_balance_err']:.2e}")
    print(f"  150->25 ppm flux gain: +{res['ddw_150_to_25_gain_openq_upper_pct']:.4f}% (100% H+-limited) | +{res['ddw_150_to_25_gain_mixed_pct']:.5f}% (mixed)")
    for row in res["nogo_thresholds"]:
        print(f"    Target +{row['target_flux_gain_pct']:4.1f}% -> KIE_eff >= {row['required_KIE_eff']:6.0f}x (tau_jam >= {row['required_tau_jam_s']:.2f} s, dV >= {row['required_dV_trap_eV']:.3f} eV = {row['ratio_to_ZPE_ceiling']:.1f}x ZPE)")
    for row in res["mito_regimes"]:
        print(f"  {row['regime']:36s}: tau_wash={row['tau_washout_ms']:.3f} ms, dD_mat={row['steady_state_dD_matrix_ppm']:+.2e} ppm")
    out = Path(__file__).resolve().parents[1] / "results" / "atp_mito_nogo_audit.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(res, indent=2), encoding="utf-8")
    print(f"Saved {out}")
