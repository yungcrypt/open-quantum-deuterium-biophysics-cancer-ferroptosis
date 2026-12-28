#!/usr/bin/env python3
"""
Unified Automated Verification Suite for Paper XIV:
  - 8 tests on Module 1A (ATP Synthase c8-Ring 150 ppm No-Go & ZPE Bounds)
  - 8 tests on Module 1B & 2A (AQP8 Mitochondrial Water Washout + RIRR Saddle-Node Smearing)
  - 8 tests on Module 2B (Label-Free Natural-Abundance delta^2H Cancer Metabolomics)
  - 8 tests on Module 3 (Isotope-Gated Selective Cancer Ferroptosis & Unified Map)
Total: 32 automated verification tests.

Author: Peyton Randolph Barrett (Independent Theoretical Physics Research)
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from atp_synthase_and_mito_water import run_atp_and_mito_audit
from rirr_bistable_and_2h_metabolomics import run_rirr_and_metabolomics_audit
from isotope_gated_ferroptosis import run_ferroptosis_and_unified_audit


def run_all_tests() -> bool:
    print("Running Paper XIV Open-Quantum Deuterium Biophysics Verification Suite (32 Tests)...")
    atp = run_atp_and_mito_audit()
    rm = run_rirr_and_metabolomics_audit()
    fer = run_ferroptosis_and_unified_audit(kie_atp=atp["kie_f0_openq"])

    res_dir = ROOT / "results"
    res_dir.mkdir(parents=True, exist_ok=True)
    (res_dir / "atp_mito_nogo_audit.json").write_text(json.dumps(atp, indent=2), encoding="utf-8")
    (res_dir / "rirr_metabolomics_audit.json").write_text(json.dumps(rm, indent=2), encoding="utf-8")
    (res_dir / "ferroptosis_unified_audit.json").write_text(json.dumps(fer, indent=2), encoding="utf-8")

    passed = 0
    total = 0

    def check(name: str, cond: bool, detail: str):
        nonlocal passed, total
        total += 1
        tag = "PASS" if cond else "FAIL"
        print(f"  [{tag}] {name}: {detail}")
        if cond:
            passed += 1

    # --- SECTION A: ATP SYNTHASE c8-RING 150 PPM NO-GO BOUNDS (8 TESTS) ---
    check("A01_F0_SincDVR_Davies_KMS_Detailed_Balance",
          atp["f0_proton_H"]["detailed_balance_err"] < 1e-9 and atp["f0_proton_D"]["detailed_balance_err"] < 1e-9,
          f"KMS err H={atp['f0_proton_H']['detailed_balance_err']:.2e}, D={atp['f0_proton_D']['detailed_balance_err']:.2e}")

    check("A02_F0_Glu58_OpenQuantum_KIE_Physical_Range",
          5.0 <= atp["kie_f0_openq"] <= 60.0,
          f"KIE(F0 Glu58, 310 K) = {atp['kie_f0_openq']:.2f}x")

    check("A03_150_To_25ppm_Flux_Gain_Sub1Percent_UpperBound",
          0.0 < atp["ddw_150_to_25_gain_openq_upper_pct"] < 0.50,
          f"100% H+-limited 150->25 ppm gain = +{atp['ddw_150_to_25_gain_openq_upper_pct']:.4f}%")

    check("A04_Realistic_Mixed_Control_Gain_Sub0_05Percent",
          0.0 < atp["ddw_150_to_25_gain_mixed_pct"] < 0.05,
          f"Mixed 90% F1 / 10% F0 gain = +{atp['ddw_150_to_25_gain_mixed_pct']:.5f}%")

    t10 = next(r for r in atp["nogo_thresholds"] if abs(r["target_flux_gain_pct"] - 10.0) < 1e-9)
    check("A05_10Percent_DDW_Gain_Requires_KIE_Over_800x",
          t10["required_KIE_eff"] > 800.0 and t10["required_tau_jam_s"] > 1.0,
          f"For +10%: KIE_eff >= {t10['required_KIE_eff']:.0f}x, tau_jam >= {t10['required_tau_jam_s']:.2f} s")

    check("A06_Required_Trap_Energy_Exceeds_3x_ZPE_Ceiling",
          t10["ratio_to_ZPE_ceiling"] > 3.0,
          f"dV_trap = {t10['required_dV_trap_eV']:.3f} eV = {t10['ratio_to_ZPE_ceiling']:.2f}x O-H/O-D ZPE ceiling (0.056 eV)")

    ms = {r["label"]: r for r in atp["motor_sweep"]}
    check("A07_Heavy_Water_20Percent_D2O_Severe_Inhibition",
          ms["20% D2O (toxic)"]["rel_flux_openq_100pct"] < 0.25 and ms["Natural VSMOW (150 ppm)"]["rel_flux_openq_100pct"] > 0.99,
          f"150 ppm flux={ms['Natural VSMOW (150 ppm)']['rel_flux_openq_100pct']:.4f} vs 20% D2O={ms['20% D2O (toxic)']['rel_flux_openq_100pct']:.4f}")

    check("A08_Monotonic_Throughput_Decrease_With_fD",
          all(atp["motor_sweep"][i]["rel_flux_openq_100pct"] > atp["motor_sweep"][i + 1]["rel_flux_openq_100pct"] for i in range(len(atp["motor_sweep"]) - 1)),
          "Strictly monotonically decreasing flux across 25 ppm -> 50% D2O")

    # --- SECTION R: MITO WATER WASHOUT & RIRR SADDLE-NODE SMEARING (8 TESTS) ---
    m_aqp = atp["mito_regimes"][0]
    m_bare = atp["mito_regimes"][1]
    check("R01_AQP8_Mito_Matrix_Water_SubMillisecond_Washout",
          m_aqp["tau_washout_ms"] < 1.0 and abs(m_aqp["steady_state_dD_matrix_ppm"]) < 1e-5,
          f"AQP8 tau_wash={m_aqp['tau_washout_ms']:.3f} ms, dD_mat={m_aqp['steady_state_dD_matrix_ppm']:+.2e} ppm")

    check("R02_Bare_Bilayer_Also_Washes_Out_Under_5ms",
          m_bare["tau_washout_ms"] < 5.0 and abs(m_bare["steady_state_dD_matrix_ppm"]) < 1e-4,
          f"Bare bilayer tau_wash={m_bare['tau_washout_ms']:.3f} ms, dD_mat={m_bare['steady_state_dD_matrix_ppm']:+.2e} ppm")

    check("R03_Metabolic_Over_Exchange_Flux_Ratio_Under_1e6",
          m_aqp["Phi_met_max_over_exch"] < 1e-6,
          f"Phi_met_max / Phi_exch = {m_aqp['Phi_met_max_over_exch']:.2e}")

    check("R04_RIRR_Saddle_Node_Positive_Critical_Point",
          0.3 < rm["saddle_node_S_crit"] < 1.2 and 0.2 < rm["saddle_node_R_crit"] < 0.9,
          f"S_crit={rm['saddle_node_S_crit']:.4f}, R_crit={rm['saddle_node_R_crit']:.3f}")

    sm_by_cv = {round(r["CV"], 2): r for r in rm["smearing_rows"]}
    check("R05_Clonal_Heterogeneity_Smears_ATP_DDW_Under_1_2Pct",
          sm_by_cv[0.15]["flip_atp_ddw_pct"] < 1.2 and sm_by_cv[0.25]["flip_atp_ddw_pct"] < 0.8,
          f"CV=15%: {sm_by_cv[0.15]['flip_atp_ddw_pct']:+.2f}%, CV=25%: {sm_by_cv[0.25]['flip_atp_ddw_pct']:+.2f}%")

    check("R06_Monte_Carlo_Matches_Analytical_Smearing_Bound",
          abs(sm_by_cv[0.15]["flip_atp_ddw_pct"] - sm_by_cv[0.15]["analytic_bound_atp_pct"]) < 0.15,
          f"MC={sm_by_cv[0.15]['flip_atp_ddw_pct']:.2f}% vs analytic={sm_by_cv[0.15]['analytic_bound_atp_pct']:.2f}%")

    check("R07_Macroscopic_20Pct_Drug_Still_Flips_Over_20Pct",
          sm_by_cv[0.15]["flip_20pct_drug_pct"] > 30.0 and sm_by_cv[0.25]["flip_20pct_drug_pct"] > 20.0,
          f"20% drug flips {sm_by_cv[0.15]['flip_20pct_drug_pct']:+.1f}% (CV=15%), {sm_by_cv[0.25]['flip_20pct_drug_pct']:+.1f}% (CV=25%)")

    c_atp, c_slo, c_drug = rm["compounding_rows"]
    check("R08_30_Generation_Compounding_Contrast",
          c_atp["reduction_30gen_pct"] < 10.0 and c_drug["reduction_30gen_pct"] > 95.0,
          f"30-gen reduction: ATP DDW={c_atp['reduction_30gen_pct']:.1f}% vs 1% D2O={c_drug['reduction_30gen_pct']:.1f}%")

    # --- SECTION M: LABEL-FREE NATURAL delta^2H CANCER METABOLOMICS (8 TESTS) ---
    m_by_p = {r["phenotype"]: r for r in rm["metabolomics_rows"]}
    check("M01_Healthy_Palmitate_Physiological_d2H_Range",
          -200.0 <= m_by_p["Healthy Oxidative Cell"]["d2H_lipid_permil"] <= -100.0,
          f"Healthy palmitate d2H = {m_by_p['Healthy Oxidative Cell']['d2H_lipid_permil']:+.1f} permil")

    check("M02_Warburg_High_oxPPP_Strong_Depletion_Over_20Sigma",
          m_by_p["Warburg / High-oxPPP Tumor"]["shift_vs_healthy_permil"] < -35.0 and m_by_p["Warburg / High-oxPPP Tumor"]["irms_snr_sigma"] > 20.0,
          f"Warburg shift={m_by_p['Warburg / High-oxPPP Tumor']['shift_vs_healthy_permil']:+.1f} permil ({m_by_p['Warburg / High-oxPPP Tumor']['irms_snr_sigma']:.1f} sigma)")

    check("M03_IDH1_Mutant_Glioma_Strongest_Depletion",
          m_by_p["IDH1-Mutant Glioma (2-HG)"]["shift_vs_healthy_permil"] < m_by_p["Warburg / High-oxPPP Tumor"]["shift_vs_healthy_permil"],
          f"IDH1-mut shift={m_by_p['IDH1-Mutant Glioma (2-HG)']['shift_vs_healthy_permil']:+.1f} permil ({m_by_p['IDH1-Mutant Glioma (2-HG)']['irms_snr_sigma']:.1f} sigma)")

    check("M04_NNT_OXPHOS_Tumor_Opposite_Sign_Enrichment",
          m_by_p["NNT-Overexpressing OXPHOS"]["shift_vs_healthy_permil"] > 15.0 and m_by_p["NNT-Overexpressing OXPHOS"]["irms_snr_sigma"] > 8.0,
          f"NNT-OXPHOS shift={m_by_p['NNT-Overexpressing OXPHOS']['shift_vs_healthy_permil']:+.1f} permil ({m_by_p['NNT-Overexpressing OXPHOS']['irms_snr_sigma']:.1f} sigma)")

    check("M05_Warburg_vs_NNT_Separation_Over_60Permil",
          (m_by_p["NNT-Overexpressing OXPHOS"]["d2H_lipid_permil"] - m_by_p["Warburg / High-oxPPP Tumor"]["d2H_lipid_permil"]) > 60.0,
          f"NNT - Warburg = {m_by_p['NNT-Overexpressing OXPHOS']['d2H_lipid_permil'] - m_by_p['Warburg / High-oxPPP Tumor']['d2H_lipid_permil']:+.1f} permil")

    check("M06_Monte_Carlo_Fractionation_Robustness",
          abs(m_by_p["Warburg / High-oxPPP Tumor"]["shift_vs_healthy_permil"]) > 3.0 * m_by_p["Warburg / High-oxPPP Tumor"]["shift_mc_std_permil"],
          f"Warburg shift {m_by_p['Warburg / High-oxPPP Tumor']['shift_vs_healthy_permil']:.1f} +- {m_by_p['Warburg / High-oxPPP Tumor']['shift_mc_std_permil']:.1f} permil (>3 sigma)")

    check("M07_Physical_Lipid_Deuterium_PPM_Bounds",
          all(100.0 <= r["lipid_D_ppm"] <= 155.0 for r in rm["metabolomics_rows"]),
          f"Lipid [D] range: {min(r['lipid_D_ppm'] for r in rm['metabolomics_rows']):.1f}..{max(r['lipid_D_ppm'] for r in rm['metabolomics_rows']):.1f} ppm")

    check("M08_Flux_Weight_Normalization_Unity",
          all(abs(sum(r["flux_weights"].values()) - 1.0) < 1e-12 for r in rm["metabolomics_rows"]),
          "All 5 NADPH pathway partitions sum exactly to 1.0")

    # --- SECTION F: ISOTOPE-GATED SELECTIVE FERROPTOSIS & UNIFIED MAP (8 TESTS) ---
    check("F01_BisAllylic_Tunneling_KIE_Matches_Hill2012",
          8.0 <= fer["kie_lpo_openq"] <= 14.0 and fer["bis_allylic_H"]["detailed_balance_err"] < 1e-10,
          f"Open-quantum KIE_LPO = {fer['kie_lpo_openq']:.2f}x (Hill+12: 8-13x), KMS err={fer['bis_allylic_H']['detailed_balance_err']:.2e}")

    pb = {int(round(r["gpx4_inh_pct"])): r for r in fer["phase_boundaries"]}
    check("F02_Moderate_50Pct_GPX4_Practical_Golden_Window",
          pb[50]["window_width_pct"] > 15.0 and pb[50]["x_D_safe_pct"] < 25.0 and pb[50]["sel_opt"] > 500.0,
          f"50% RSL3: x_D in [{pb[50]['x_D_safe_pct']:.1f}%, {pb[50]['x_D_max_pct']:.1f}%], opt sel={pb[50]['sel_opt']:.0f}x")

    check("F03_Aggressive_80Pct_GPX4_Huge_Selectivity_Jump",
          pb[80]["sel_x0"] < 3.0 and pb[80]["sel_opt"] > 5000.0 and pb[80]["health_dmg_rel_opt_pct"] < 0.05,
          f"80% RSL3: base sel={pb[80]['sel_x0']:.1f}x -> D-PUFA opt sel={pb[80]['sel_opt']:.0f}x (health dmg={pb[80]['health_dmg_rel_opt_pct']:.4f}%)")

    check("F04_Golden_Window_Persists_Across_50_To_85Pct_Inh",
          all(pb[k]["window_width_pct"] > 15.0 and pb[k]["R0_health_opt"] < 1.0 < pb[k]["R0_tumor_opt"] for k in (50, 60, 70, 80, 85)),
          "R0_health < 1 < R0_tumor verified across 50%-85% GPX4 inhibition")

    s80 = {round(r["x_D_pct"], 4): r for r in fer["slices"]["inh_80pct"]}
    check("F05_Trace_150_To_25ppm_Cannot_Alter_Ferroptosis",
          abs(s80[0.015]["R0_tumor"] - s80[0.0025]["R0_tumor"]) / s80[0.015]["R0_tumor"] < 0.005,
          f"80% RSL3 R0_tumor: 150 ppm={s80[0.015]['R0_tumor']:.4f} vs 25 ppm={s80[0.0025]['R0_tumor']:.4f}")

    db = fer["differential_dilution_bonus"]
    check("F06_Differential_Membrane_Turnover_Dilution_Bonus",
          db["R0_health"] < 1.0 and db["R0_tumor"] > 2.0 and db["selectivity_T_over_H"] > 2000.0,
          f"60% RSL3 (Health 24% / Tumor 14.4%): R0_H={db['R0_health']:.3f}, R0_T={db['R0_tumor']:.3f}, Sel={db['selectivity_T_over_H']:.0f}x")

    um = fer["unified_map"]
    check("F07_All_4_Channels_Sub1Pct_At_150_To_25ppm",
          all(0.0 < r["shift_150_to_25_ppm_pct"] < 1.0 for r in um),
          f"max 150->25 ppm shift across all 4 channels = +{max(r['shift_150_to_25_ppm_pct'] for r in um):.3f}% (SLO-1 80x)")

    check("F08_All_4_Channels_Macroscopic_At_20Pct_Deuteration",
          all(r["shift_20pct_D_pct"] < -60.0 for r in um),
          f"20% D slowdown range: {min(r['shift_20pct_D_pct'] for r in um):.1f}% to {max(r['shift_20pct_D_pct'] for r in um):.1f}%")

    print(f"\nPAPER XIV SUMMARY: {passed}/{total} tests PASSED.")
    return passed == total


if __name__ == "__main__":
    ok = run_all_tests()
    sys.exit(0 if ok else 1)
