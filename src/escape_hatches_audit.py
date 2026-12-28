"""
Module 5: Quantitative Audit of the Four Collective & Non-Equilibrium Escape Hatches
for Trace 150 -> 25 ppm Deuterium Depletion (Paper XIV).

Tests the four subtler biophysical amplification candidates beyond Pillars 1-3:
  1. Giant-Complex Combinatorics (N = 10^4 - 10^6 sequential/cooperative bonds):
     - 1A: Serial additive traversal (exact N-independent cancellation)
     - 1B: Cooperative catastrophic abort under an m-stage Erlang proofreading clock
           (exact closed-form scaling law Delta ln S ~ alpha_0^(1/K) * Delta f_D * N^(1-1/K)
           plus 50,000-complex Gamma/Exponential Monte Carlo verification and comparison
           to Castro et al. 2007 PNAS two-proton polymerase SDIE)
     - 1C: Exact Gillespie single-file L-site proton-wire TASEP queue
  2. Transient Step-Down "Isotopic Shock" (d[D]/dt, NHE1 & Intracellular pH_i):
     - Coupled 3-compartment ODE (plasma-membrane AQP water exchange, slowly exchanging
       buried protein amides, Hill-cooperative NHE1 antiporter) + Gross-Butler pKw shift
  3. Long-Term Covalent "Isotopic Aging" (Months to 80 Years):
     - Open steady-state turnover with selective oxidative retention (cardiolipin K=10.85)
     - Non-renewing Rayleigh selective survival ceiling
  4. Quantum Nuclear Spin (1H I=1/2 vs. 2H I=1 + Quadrupole) & Hydration Correlation:
     - Exact Liouville-space Haberkorn radical-pair solver (flavin-superoxide at 50 uT)
     - Bulk liquid water D-D spacing vs. hydrogen-bond correlation length
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import numpy as np
from scipy.integrate import solve_ivp
from scipy.linalg import solve


F_NAT = 150e-6
F_DDW = 25e-6


def erlang_abort_prob(p_H: float, K: float, m: float) -> float:
    """Exact single-step deuteron failure probability under an m-stage Erlang deadline
    calibrated to baseline protium failure probability p_H.
    For m = np.inf (deterministic deadline): p_D = p_H^(1/K).
    For finite m: p_H = (1 + x/m)^(-m) => x/m = p_H^(-1/m) - 1,
                  p_D = (1 + (x/m)/K)^(-m).
    """
    if np.isinf(m):
        return float(p_H ** (1.0 / K))
    xm = p_H ** (-1.0 / m) - 1.0
    return float((1.0 + xm / K) ** (-m))


def run_tasep_single_file(
    L: int,
    K: float,
    f_D: float,
    n_exits: int = 25_000,
    seed: int = 42,
) -> float:
    """Exact Gillespie simulation of a single-file L-site proton wire (TASEP).
    States: 0 = empty, 1 = H (hop rate 1.0), 2 = D (hop rate 1.0 / K).
    """
    rng = np.random.default_rng(seed)
    wire = np.zeros(L, dtype=np.int8)
    r_D = 1.0 / K
    t = 0.0
    exits = 0
    burnin = 1500
    t_start = 0.0

    while exits < n_exits + burnin:
        rates = []
        moves = []
        if wire[0] == 0:
            rates.append(1.0)
            moves.append(-1)
        for i in range(L - 1):
            s = wire[i]
            if s != 0 and wire[i + 1] == 0:
                rates.append(1.0 if s == 1 else r_D)
                moves.append(i)
        if wire[L - 1] != 0:
            rates.append(1.0 if wire[L - 1] == 1 else r_D)
            moves.append(L - 1)

        total_rate = sum(rates)
        t += rng.exponential(1.0 / total_rate)
        u = rng.random() * total_rate
        acc = 0.0
        chosen = moves[-1]
        for r, mv in zip(rates, moves):
            acc += r
            if u <= acc:
                chosen = mv
                break

        if chosen == -1:
            wire[0] = 2 if rng.random() < f_D else 1
        elif chosen == L - 1:
            wire[L - 1] = 0
            exits += 1
            if exits == burnin:
                t_start = t
        else:
            wire[chosen + 1] = wire[chosen]
            wire[chosen] = 0

    return float(n_exits / (t - t_start))


def audit_escape_hatch_1() -> dict[str, Any]:
    """Escape Hatch #1: Giant-Complex Combinatorics (1A serial, 1B Erlang checkpoint, 1C TASEP)."""
    N_ref = 10_000
    alpha_0 = 0.10  # 90.48% pure-H baseline survival

    # 1A: Serial additive traversal (N-independent)
    serial_results = []
    for K in [1.3, 3.0, 10.0, 29.3]:
        t_nat = 1.0 + F_NAT * (K - 1.0)
        t_ddw = 1.0 + F_DDW * (K - 1.0)
        serial_results.append({
            "K": K,
            "gain_150_25_pct": float((t_nat / t_ddw - 1.0) * 100.0),
        })

    # 1B: Cooperative catastrophic abort under m-stage Erlang proofreading clock
    m_list = [1, 2, 3, 4, 5, 6, 8, 10, 20, float("inf")]
    K_list = [1.3, 1.73, 2.65, 3.0, 5.0, 7.0, 10.0, 15.0]
    erlang_grid: dict[str, dict[str, dict[str, dict[str, float]]]] = {}
    for N in [10_000, 100_000, 1_000_000]:
        p_H = alpha_0 / N
        grid_N: dict[str, dict[str, dict[str, float]]] = {}
        for m in m_list:
            m_key = "inf" if np.isinf(m) else str(int(m))
            grid_N[m_key] = {}
            for K in K_list:
                p_D = erlang_abort_prob(p_H, K, m)
                S_nat = float(np.exp(-N * ((1.0 - F_NAT) * p_H + F_NAT * p_D)))
                S_ddw = float(np.exp(-N * ((1.0 - F_DDW) * p_H + F_DDW * p_D)))
                S_1pct = float(np.exp(-N * ((1.0 - 0.01) * p_H + 0.01 * p_D)))
                gain_pct = float((S_ddw / S_nat - 1.0) * 100.0)
                grid_N[m_key][f"{K:.2f}"] = {
                    "p_D": p_D,
                    "amplification_pD_over_pH": float(p_D / p_H),
                    "S_150ppm": S_nat,
                    "S_25ppm": S_ddw,
                    "S_1pct_D2O": S_1pct,
                    "gain_150_25_pct": gain_pct,
                }
        erlang_grid[str(N)] = grid_N

    # Exact Monte Carlo verification at N=10,000, m=10, K=10 (50,000 complexes)
    rng = np.random.default_rng(2026)
    m_mc, K_mc = 10, 10.0
    p_H_ref = alpha_0 / N_ref
    xm_mc = p_H_ref ** (-1.0 / m_mc) - 1.0
    n_trials = 50_000
    mc_verify = {}
    for label, fD in [("150ppm", F_NAT), ("25ppm", F_DDW)]:
        n_D = rng.binomial(N_ref, fD, size=n_trials)
        h_fail = rng.binomial(N_ref - n_D, p_H_ref) > 0
        d_fail = np.zeros(n_trials, dtype=bool)
        for idx in np.where(n_D > 0)[0]:
            t_d = rng.exponential(scale=K_mc, size=n_D[idx])
            t_clk = rng.gamma(shape=m_mc, scale=xm_mc, size=n_D[idx])
            if np.any(t_d > t_clk):
                d_fail[idx] = True
        mc_verify[label] = float(np.mean(~(h_fail | d_fail)))
    mc_verify["gain_150_25_pct"] = float((mc_verify["25ppm"] / mc_verify["150ppm"] - 1.0) * 100.0)
    mc_verify["analytic_gain_150_25_pct"] = erlang_grid["10000"]["10"]["10.00"]["gain_150_25_pct"]

    # Castro et al. (2007) PNAS two-proton polymerase check (SDIE = 3x in Mg2+, 7x in Mn2+)
    # Two synchronous proton transfers => effective single-proton K_1 = sqrt(SDIE), hit prob = 2*f_D
    castro_check = {}
    for ion, sdie in [("Mg2+_physiol", 3.0), ("Mn2+_max", 7.0)]:
        K1 = float(np.sqrt(sdie))
        castro_check[ion] = {}
        for N_gene in [10_000, 100_000]:
            p_H_g = alpha_0 / N_gene
            res_m = {}
            for m in [10, float("inf")]:
                p_D1 = erlang_abort_prob(p_H_g, K1, m)
                f_hit_nat = 2.0 * F_NAT
                f_hit_ddw = 2.0 * F_DDW
                S_nat = float(np.exp(-N_gene * ((1.0 - f_hit_nat) * p_H_g + f_hit_nat * p_D1)))
                S_ddw = float(np.exp(-N_gene * ((1.0 - f_hit_ddw) * p_H_g + f_hit_ddw * p_D1)))
                m_key = "inf" if np.isinf(m) else str(int(m))
                res_m[m_key] = float((S_ddw / S_nat - 1.0) * 100.0)
            castro_check[ion][str(N_gene)] = {"K_single_proton": K1, "gain_pct": res_m}

    # 1C: Exact Gillespie single-file L-site proton-wire TASEP
    tasep_results = []
    f_probe = 2.0e-3
    for L in [5, 10, 20]:
        J_ref = run_tasep_single_file(L, 10.0, 0.0, n_exits=25_000, seed=100 + L)
        for K in [10.0, 29.3]:
            J_test = run_tasep_single_file(L, K, f_probe, n_exits=25_000, seed=200 + L + int(K))
            c_eff = float((J_ref / J_test - 1.0) / (f_probe * (K - 1.0)))
            gain_pct = float(
                ((1.0 + c_eff * F_NAT * (K - 1.0)) / (1.0 + c_eff * F_DDW * (K - 1.0)) - 1.0) * 100.0
            )
            tasep_results.append({
                "L": L,
                "K": K,
                "J_ref": J_ref,
                "c_eff": c_eff,
                "gain_150_25_pct": gain_pct,
            })

    return {
        "N_ref": N_ref,
        "mean_D_150ppm": float(N_ref * F_NAT),
        "mean_D_25ppm": float(N_ref * F_DDW),
        "prob_ge1_D_150ppm": float(1.0 - np.exp(-N_ref * F_NAT)),
        "prob_ge1_D_25ppm": float(1.0 - np.exp(-N_ref * F_DDW)),
        "serial_1A": serial_results,
        "erlang_1B": erlang_grid,
        "erlang_mc_verify": mc_verify,
        "castro_2007_two_proton": castro_check,
        "tasep_1C": tasep_results,
    }


def audit_escape_hatch_2() -> dict[str, Any]:
    """Escape Hatch #2: Coupled 3-compartment transient step-down NHE1 / pH_i shock ODE."""
    r_cell = 8.0e-6
    V_cell = (4.0 / 3.0) * np.pi * r_cell**3
    A_cell = 4.0 * np.pi * r_cell**2
    P_f_pm = 2.0e-5  # 2e-3 cm/s conservative plasma-membrane water permeability
    k_w_ex = float(P_f_pm * A_cell / V_cell)
    tau_w_ms = float(1e3 / k_w_ex)

    C_w = 110.0          # M total H in water
    C_am = 0.25          # M slowly exchanging buried protein amide N-H
    k_am = 1.0 / 1800.0  # tau = 30 min
    beta_buf = 30.0e-3   # 30 mM / pH buffer capacity
    J_acid = 8.33e-6     # 0.5 mM / min basal metabolic acid load
    n_hill = 2.5
    dpKw_150_25 = float(0.95 * (F_NAT - F_DDW))

    nhe_sweeps = []
    for K_nhe in [5.0, 15.0, 30.0]:
        pH_150 = float(7.20 - np.log10(1.0 + F_NAT * (K_nhe - 1.0)) / n_hill)
        pH_25 = float(7.20 - np.log10(1.0 + F_DDW * (K_nhe - 1.0)) / n_hill)
        dpH_ss = float(pH_25 - pH_150)

        def rhs(t: float, y: np.ndarray) -> list[float]:
            fc, fa, pH = y
            dfc = k_w_ex * (F_DDW - fc) + (C_am / C_w) * k_am * (fa - fc)
            dfa = k_am * (fc - fa)
            J_nhe = J_acid * (10.0 ** (-n_hill * (pH - 7.20))) / (1.0 + fc * (K_nhe - 1.0))
            dpH = (J_nhe - J_acid) / beta_buf
            return [dfc, dfa, dpH]

        sol = solve_ivp(
            rhs, [0.0, 3600.0], [F_NAT, F_NAT, pH_150],
            method="BDF", rtol=1e-11, atol=1e-14, max_step=10.0,
        )
        mask = sol.t > 2.0
        excess_fc_ppm = float(np.max(sol.y[0, mask] - F_DDW) * 1e6)
        peak_dpH = float(np.max(np.abs(sol.y[2] - pH_150)))
        nhe_sweeps.append({
            "K_NHE1": K_nhe,
            "delta_pH_ss": dpH_ss,
            "peak_transient_delta_pH": peak_dpH,
            "amide_outgassing_excess_ppm": excess_fc_ppm,
        })

    ratio_req = 10.0 ** (0.10 * n_hill)
    K_req_0p10 = float(1.0 + (ratio_req - 1.0) / (F_NAT - ratio_req * F_DDW))

    return {
        "tau_water_pm_ms": tau_w_ms,
        "k_w_ex_s_inv": k_w_ex,
        "gross_butler_dpKw_150_25": dpKw_150_25,
        "n_hill": n_hill,
        "nhe1_sweeps": nhe_sweeps,
        "K_NHE1_required_for_0p10_pH": K_req_0p10,
    }


def audit_escape_hatch_3() -> dict[str, Any]:
    """Escape Hatch #3: Long-term covalent 'isotopic aging' (open turnover & Rayleigh survival)."""
    alpha_syn = 0.85
    f_in_nat = alpha_syn * F_NAT
    f_in_ddw = alpha_syn * F_DDW

    open_turnover = []
    for name, K_deg in [
        ("Generic protein C-H", 3.0),
        ("Histone H3/H4", 4.0),
        ("Mito Cardiolipin bis-allylic", 10.85),
        ("Hypothetical extreme K=30", 30.0),
    ]:
        x_nat = float((K_deg * f_in_nat) / (1.0 + (K_deg - 1.0) * f_in_nat))
        x_ddw = float((K_deg * f_in_ddw) / (1.0 + (K_deg - 1.0) * f_in_ddw))
        open_turnover.append({
            "pool": name,
            "K_deg": K_deg,
            "x_D_150ppm": x_nat,
            "x_D_150ppm_ppm": float(x_nat * 1e6),
            "x_D_25ppm_ppm": float(x_ddw * 1e6),
        })

    K_cardio = 10.85
    rayleigh = []
    for F_surv in [0.50, 0.10, 0.01, 0.001]:
        x_r = float(min(f_in_nat * (F_surv ** (1.0 / K_cardio - 1.0)), 1.0))
        rayleigh.append({
            "surviving_fraction": F_surv,
            "destroyed_pct": float((1.0 - F_surv) * 100.0),
            "x_D_pct": float(x_r * 100.0),
            "enrichment_factor": float(x_r / f_in_nat),
        })

    F_for_10pct = float((0.10 / f_in_nat) ** (1.0 / (1.0 / K_cardio - 1.0)))
    return {
        "alpha_syn": alpha_syn,
        "open_turnover": open_turnover,
        "rayleigh_cardiolipin": rayleigh,
        "destroyed_pct_for_10pct_D": float((1.0 - F_for_10pct) * 100.0),
    }


def _radical_pair_singlet_yield(
    I_spin: float,
    a_iso: float,
    omega_0: float,
    omega_Q: float,
    k_S: float,
    k_T: float,
) -> tuple[float, float]:
    """Exact Liouville-space Haberkorn singlet/triplet yields for a singlet-born radical pair."""
    sx = 0.5 * np.array([[0, 1], [1, 0]], dtype=complex)
    sy = 0.5 * np.array([[0, -1j], [1j, 0]], dtype=complex)
    sz = 0.5 * np.array([[1, 0], [0, -1]], dtype=complex)
    id2 = np.eye(2, dtype=complex)

    if I_spin == 0.5:
        Ix, Iy, Iz, IdI = sx, sy, sz, id2
        dI = 2
        Hq_nuc = np.zeros((2, 2), dtype=complex)
    else:
        Ix = (1.0 / np.sqrt(2.0)) * np.array([[0, 1, 0], [1, 0, 1], [0, 1, 0]], dtype=complex)
        Iy = (1.0 / np.sqrt(2.0)) * np.array([[0, -1j, 0], [1j, 0, -1j], [0, 1j, 0]], dtype=complex)
        Iz = np.array([[1, 0, 0], [0, 0, 0], [0, 0, -1]], dtype=complex)
        IdI = np.eye(3, dtype=complex)
        dI = 3
        Hq_nuc = (omega_Q / 4.0) * (3.0 * (Iz @ Iz) - 2.0 * IdI)

    S1x = np.kron(np.kron(sx, id2), IdI)
    S1y = np.kron(np.kron(sy, id2), IdI)
    S1z = np.kron(np.kron(sz, id2), IdI)
    S2z = np.kron(np.kron(id2, sz), IdI)

    NucX = np.kron(np.kron(id2, id2), Ix)
    NucY = np.kron(np.kron(id2, id2), Iy)
    NucZ = np.kron(np.kron(id2, id2), Iz)
    Hq = np.kron(np.kron(id2, id2), Hq_nuc)

    H = omega_0 * (S1z + S2z) + a_iso * (S1x @ NucX + S1y @ NucY + S1z @ NucZ) + Hq

    psi_S = np.array([0, 1, -1, 0], dtype=complex) / np.sqrt(2.0)
    Ps_e = np.outer(psi_S, psi_S.conj())
    Pt_e = np.eye(4, dtype=complex) - Ps_e
    Ps = np.kron(Ps_e, IdI)
    Pt = np.kron(Pt_e, IdI)

    rho0 = Ps / dI
    dim = 4 * dI
    K_op = 0.5 * k_S * Ps + 0.5 * k_T * Pt
    Id_d = np.eye(dim, dtype=complex)
    M_eff = -1j * H - K_op
    L_super = np.kron(Id_d, M_eff) + np.kron(M_eff.conj(), Id_d)
    R_vec = solve(L_super, -rho0.reshape(-1, order="F"))
    R_mat = R_vec.reshape((dim, dim), order="F")
    phi_S = float(np.real(k_S * np.trace(Ps @ R_mat)))
    phi_T = float(np.real(k_T * np.trace(Pt @ R_mat)))
    return phi_S, phi_T


def audit_escape_hatch_4() -> dict[str, Any]:
    """Escape Hatch #4: Quantum nuclear-spin Haberkorn radical-pair solver & hydration range."""
    gamma_e = 1.7608596e11
    B0 = 50e-6       # 50 uT Earth field
    a_H_T = 1.0e-3   # 1.0 mT flavin hyperfine
    g_ratio = 6.5144
    omega_0 = gamma_e * B0
    a_H = gamma_e * a_H_T
    a_D = gamma_e * (a_H_T / g_ratio)
    omega_Q_D = 2.0 * np.pi * 2.0e5  # 200 kHz typical 2H quadrupole coupling

    rp_sweeps = []
    for k_rate in [1.0e6, 5.0e6, 2.0e7]:
        phiS_H, phiT_H = _radical_pair_singlet_yield(0.5, a_H, omega_0, 0.0, k_rate, k_rate)
        phiS_D, phiT_D = _radical_pair_singlet_yield(1.0, a_D, omega_0, omega_Q_D, k_rate, k_rate)
        rel_single_pct = float((phiS_D - phiS_H) / phiS_H * 100.0)
        ens_10protons_pct = float(abs(10.0 * (F_NAT - F_DDW) * (phiS_D - phiS_H) / phiS_H) * 100.0)
        rp_sweeps.append({
            "k_rate_s_inv": k_rate,
            "phi_S_1H": phiS_H,
            "phi_T_1H": phiT_H,
            "phi_S_2H": phiS_D,
            "phi_T_2H": phiT_D,
            "single_site_shift_pct": rel_single_pct,
            "ensemble_150_25_N10_pct": ens_10protons_pct,
        })

    n_H2O = 55.5 * 6.02214076e23 * 1e3
    n_D_150 = 2.0 * n_H2O * F_NAT
    r_DD_nm = float((n_D_150 ** (-1.0 / 3.0)) * 1e9)
    xi_water_nm = 0.40
    perturbed_vol_pct = float(((xi_water_nm / (0.5 * r_DD_nm)) ** 3) * 100.0)

    return {
        "B0_uT": 50.0,
        "a_H_mT": 1.0,
        "quadrupole_kHz": 200.0,
        "radical_pair_sweeps": rp_sweeps,
        "mean_DD_spacing_150ppm_nm": r_DD_nm,
        "water_hbond_corr_nm": xi_water_nm,
        "perturbed_water_vol_pct": perturbed_vol_pct,
    }


def run_all_escape_hatches() -> dict[str, Any]:
    """Run all four collective/non-equilibrium escape-hatch audits."""
    return {
        "hatch_1_giant_complex": audit_escape_hatch_1(),
        "hatch_2_transient_nhe1": audit_escape_hatch_2(),
        "hatch_3_covalent_aging": audit_escape_hatch_3(),
        "hatch_4_nuclear_spin": audit_escape_hatch_4(),
    }


if __name__ == "__main__":
    out = run_all_escape_hatches()
    out_path = Path(__file__).resolve().parent.parent / "results" / "escape_hatches_audit.json"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(out, indent=2))
    print(f"Wrote {out_path}")
    h1 = out["hatch_1_giant_complex"]
    print(f"1B Erlang (N=10k, m=10, K=10): analytic=+{h1['erlang_mc_verify']['analytic_gain_150_25_pct']:.2f}%, "
          f"MC=+{h1['erlang_mc_verify']['gain_150_25_pct']:.2f}%")
    print(f"1B Erlang (N=100k, m=10, K=7): +{h1['erlang_1B']['100000']['10']['7.00']['gain_150_25_pct']:.2f}%")
    h2 = out["hatch_2_transient_nhe1"]
    print(f"2 Transient NHE1 (K=30): max delta_pH={h2['nhe1_sweeps'][-1]['peak_transient_delta_pH']:.2e}, "
          f"K_req(0.10 pH)={h2['K_NHE1_required_for_0p10_pH']:.0f}x")
    h3 = out["hatch_3_covalent_aging"]
    print(f"3 Cardiolipin aging: x_ss(150ppm)={h3['open_turnover'][2]['x_D_150ppm_ppm']:.1f} ppm, "
          f"Rayleigh 10% requires {h3['destroyed_pct_for_10pct_D']:.4f}% destroyed")
    h4 = out["hatch_4_nuclear_spin"]
    print(f"4 Radical pair (5e6 s^-1): single-site={h4['radical_pair_sweeps'][1]['single_site_shift_pct']:.2f}%, "
          f"150->25 ensemble={h4['radical_pair_sweeps'][1]['ensemble_150_25_N10_pct']:.4f}%")
