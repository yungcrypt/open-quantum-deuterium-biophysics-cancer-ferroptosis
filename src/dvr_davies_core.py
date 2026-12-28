#!/usr/bin/env python3
"""
Core Open-Quantum Proton/Deuteron Transfer Engine (Paper XIV):
Exact 1D Colbert-Miller sinc-DVR Schrödinger diagonalization coupled to a
physiological 310 K Ohmic-Drude bath via the secular Redfield-Lindblad (Davies)
master equation, with exact KMS detailed-balance verification and exact analytical
multi-exponential mean equilibration rate extraction.

Author: Peyton Randolph Barrett (Independent Theoretical Physics Research)
"""

from __future__ import annotations

import math
from typing import Dict

import numpy as np

# CODATA 2018 physical constants
HBAR_J_S = 1.054571817e-34
E_CHARGE = 1.602176634e-19
K_B_J_K = 1.380649e-23
AMU_KG = 1.66053906660e-27
HBAR_EV_S = HBAR_J_S / E_CHARGE      # 6.582119569e-16 eV*s
K_B_EV_K = K_B_J_K / E_CHARGE        # 8.617333262e-5 eV/K
ANG_TO_M = 1e-10
MASS_H_AMU = 1.00784
MASS_D_AMU = 2.01410


def solve_1d_dvr_davies(
    x0_A: float,
    v_sym_eV: float,
    a_lin_eV: float,
    mass_amu: float,
    temp_K: float = 310.0,
    lambda_bath_eV: float = 0.045,
    omega_c_eV: float = 0.065,
    n_grid: int = 110,
    n_states: int = 24,
) -> Dict[str, float]:
    """
    Solve H_S = -(hbar^2 / 2m) d^2/dx^2 + V(x) via exact Colbert-Miller sinc-DVR
    on V(u) = v_sym*(u^2 - 1)^2 + a_lin*u (u = x/x0), construct the exact secular
    Davies-Lindblad generator coupled to an Ohmic-Drude bath, verify KMS detailed
    balance, and return the exact forward rate k_f (s^-1) via analytical integration
    of the multi-exponential relaxation function C(t).
    """
    x_max = 2.4 * x0_A
    x = np.linspace(-x_max, x_max, n_grid)
    dx = x[1] - x[0]

    m_si = mass_amu * AMU_KG
    t_fac = (HBAR_J_S**2) / (2.0 * m_si * (dx * ANG_TO_M)**2) / E_CHARGE
    idx = np.arange(n_grid)
    diff = idx[:, None] - idx[None, :]
    t_mat = np.zeros((n_grid, n_grid), dtype=np.float64)
    np.fill_diagonal(t_mat, t_fac * (math.pi**2) / 3.0)
    off = diff != 0
    t_mat[off] = t_fac * 2.0 * ((-1.0)**diff[off]) / (diff[off]**2)

    u = x / x0_A
    v = v_sym_eV * (u**2 - 1.0)**2 + a_lin_eV * u
    v -= float(np.min(v))

    i_l = int(np.argmin(v[x < 0.0]))
    i_off = int(np.searchsorted(x, 0.0))
    i_r = i_off + int(np.argmin(v[x >= 0.0]))
    i_b = i_l + int(np.argmax(v[i_l:i_r + 1]))
    x_b = float(x[i_b])
    v_f = float(v[i_b] - v[i_l])
    v_r = float(v[i_b] - v[i_r])
    dE_wells = float(v[i_r] - v[i_l])

    evals, evecs = np.linalg.eigh(t_mat + np.diag(v))
    evals = evals[:n_states]
    evecs = evecs[:, :n_states]

    w_left = np.sum((evecs**2) * (x < x_b).astype(np.float64)[:, None], axis=0)
    w_right = np.sum((evecs**2) * (x >= x_b).astype(np.float64)[:, None], axis=0)
    q_op = (evecs.T * (x / x0_A)[None, :]) @ evecs

    kbt = K_B_EV_K * temp_K
    boltz = np.exp(-(evals - evals[0]) / kbt)
    p_gibbs = boltz / np.sum(boltz)
    p_right_eq = float(np.dot(w_right, p_gibbs))

    # Vectorized secular Davies-Lindblad transition matrix W_{m,n} = gamma_{n->m}
    q_sq = q_op**2
    dE_mat = evals[None, :] - evals[:, None]
    abs_dE = np.abs(dE_mat)
    jw = 2.0 * lambda_bath_eV * (abs_dE * omega_c_eV) / (abs_dE**2 + omega_c_eV**2 + 1e-30)

    arg = np.minimum(abs_dE / kbt, 500.0)
    s_bath = np.zeros_like(dE_mat)
    pos = dE_mat > 1e-12
    neg = dE_mat < -1e-12
    zero = (~pos) & (~neg)
    s_bath[pos] = jw[pos] / (-np.expm1(-arg[pos]))
    neg_ok = neg & (abs_dE / kbt < 500.0)
    s_bath[neg_ok] = jw[neg_ok] / np.expm1(arg[neg_ok])
    s_bath[zero] = 2.0 * lambda_bath_eV * kbt / omega_c_eV

    w_mat = (2.0 / HBAR_EV_S) * q_sq * s_bath
    np.fill_diagonal(w_mat, 0.0)
    np.fill_diagonal(w_mat, -np.sum(w_mat, axis=0))

    # KMS detailed-balance audit
    max_db_err = 0.0
    for n in range(min(n_states, 16)):
        for m in range(n + 1, min(n_states, 16)):
            if w_mat[m, n] > 1e-30 and w_mat[n, m] > 1e-30:
                ratio = w_mat[m, n] / w_mat[n, m]
                expected = math.exp(-(evals[m] - evals[n]) / kbt)
                max_db_err = max(max_db_err, abs(ratio - expected) / max(expected, 1e-30))

    # Exact analytical mean equilibration time from left-basin Gibbs distribution
    s_half = np.sqrt(np.maximum(p_gibbs, 1e-300))
    m_sym = (w_mat * s_half[None, :]) / s_half[:, None]
    m_sym = 0.5 * (m_sym + m_sym.T)
    eigs_w, u_w = np.linalg.eigh(m_sym)

    p0 = (w_left * p_gibbs) / max(float(np.dot(w_left, p_gibbs)), 1e-300)
    p_r0 = float(np.dot(w_right, p0))
    delta_proj = u_w.T @ ((p0 - p_gibbs) / s_half)
    obs_proj = u_w.T @ (w_right * s_half)
    denom = max(p_right_eq - p_r0, 1e-30)

    tau_eq = 0.0
    for k in range(n_states - 1):
        lam_k = float(-eigs_w[k])
        if lam_k > 1e-18:
            a_k = float(-obs_proj[k] * delta_proj[k]) / denom
            tau_eq += a_k / lam_k
    k_relax = 1.0 / max(tau_eq, 1e-30)
    k_f = k_relax * p_right_eq
    k_r = k_relax * (1.0 - p_right_eq)

    return {
        "V_f_eV": v_f,
        "V_r_eV": v_r,
        "dE_eV": dE_wells,
        "k_f_s": k_f,
        "k_r_s": k_r,
        "k_relax_s": k_relax,
        "P_right_eq": p_right_eq,
        "detailed_balance_err": max_db_err,
    }
