"""
Module 6: Empirical Re-Analysis of Published A549 40/80/150/300 ppm NanoString
Transcriptomics (Csonka, Somlyai & Somlyai, IJMS 2026, 27, 2605; raw counts from
Kovács et al., Cancer Control 2022) Against the Processive Erlang Length-Scaling Law
and Official NanoString HK6 Normalization (Paper XIV v3).
"""

from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Any

import numpy as np
from scipy import stats

ROOT = Path(__file__).resolve().parents[1]
DATA_PATH = ROOT / "data" / "a549_nanostring_grch38_snapshot.json"


def run_a549_empirical_audit() -> dict[str, Any]:
    snap = json.loads(DATA_PATH.read_text(encoding="utf-8"))
    lanes = ["40/1", "40/2", "80/1", "80/2", "150/1", "150/2", "300/1", "300/2"]
    hk6 = ["CLTC", "GAPDH", "GUSB", "HPRT1", "PGK1", "TUBB"]
    cons = snap["consensus_102"]
    lane_totals = snap["lane_totals_raw_240"]
    hk_counts = snap["hk6_counts"]

    # 1. Raw lane totals & HK6 geometric-mean normalization (official NanoString nSolver protocol)
    m150_tot = 0.5 * (lane_totals["150/1"] + lane_totals["150/2"])
    lane_ratio_vs_150 = {
        d: float(0.5 * (lane_totals[f"{d}/1"] + lane_totals[f"{d}/2"]) / m150_tot)
        for d in ["40", "80", "150", "300"]
    }
    dup40_loading_ratio = float(lane_totals["40/1"] / lane_totals["40/2"])

    geo = {
        ln: float(np.exp(np.mean(np.log([float(hk_counts[g][ln]) for g in hk6]))))
        for ln in lanes
    }
    ref_geo = float(np.mean(list(geo.values())))
    scale = {ln: float(ref_geo / geo[ln]) for ln in lanes}
    scaled_totals = {ln: float(lane_totals[ln] * scale[ln]) for ln in lanes}

    hk6_300_ratios = {}
    for g in hk6:
        m150 = 0.5 * (hk_counts[g]["150/1"] + hk_counts[g]["150/2"])
        m300 = 0.5 * (hk_counts[g]["300/1"] + hk_counts[g]["300/2"])
        hk6_300_ratios[g] = float(m300 / m150)
    hk6_300_geomean = float(np.exp(np.mean(np.log(list(hk6_300_ratios.values())))))

    # Technical duplicate CV improvement before vs after HK6 normalization
    dup_cv = {}
    for dose in ["40", "80", "150", "300"]:
        cv_raw, cv_hk = [], []
        for r in cons:
            x1, x2 = r["counts"][f"{dose}/1"], r["counts"][f"{dose}/2"]
            y1, y2 = x1 * scale[f"{dose}/1"], x2 * scale[f"{dose}/2"]
            cv_raw.append(abs(x1 - x2) / (x1 + x2))
            cv_hk.append(abs(y1 - y2) / (y1 + y2))
        w_p = float(stats.wilcoxon(cv_raw, cv_hk).pvalue)
        dup_cv[dose] = {
            "raw_median_cv": float(np.median(cv_raw)),
            "hk6_median_cv": float(np.median(cv_hk)),
            "wilcoxon_p": w_p,
        }

    # 2. Sign & monotonicity vs processive Erlang stalling (40 > 80 > 150 > 300)
    r40 = np.array([r["rel_40"] for r in cons], dtype=float)
    r80 = np.array([r["rel_80"] for r in cons], dtype=float)
    r300 = np.array([r["rel_300"] for r in cons], dtype=float)
    n_c = len(cons)
    sign_audit = {
        "n_genes": n_c,
        "count_40_down": int(np.sum(r40 < 1.0)),
        "count_80_down": int(np.sum(r80 < 1.0)),
        "count_300_up": int(np.sum(r300 > 1.0)),
        "strict_erlang_monotonic": int(np.sum((r40 > r80) & (r80 > 1.0) & (1.0 > r300))),
        "strict_opposite_monotonic": int(np.sum((r40 < r80) & (r80 < 1.0) & (1.0 < r300))),
    }

    # 3. Compute HK6-normalized fold changes for all 102 genes
    enriched_records = []
    for r in cons:
        m_hk = {
            d: 0.5 * (r["counts"][f"{d}/1"] * scale[f"{d}/1"] + r["counts"][f"{d}/2"] * scale[f"{d}/2"])
            for d in ["40", "80", "150", "300"]
        }
        enriched_records.append({
            "gene": r["gene"],
            "genomic_bp": r["genomic_bp"],
            "mrna_nt": r["mrna_nt"],
            "protein_aa": r["protein_aa"],
            "rel_40": r["rel_40"],
            "rel_80": r["rel_80"],
            "rel_300": r["rel_300"],
            "hk6_40": float(m_hk["40"] / m_hk["150"]),
            "hk6_80": float(m_hk["80"] / m_hk["150"]),
            "hk6_300": float(m_hk["300"] / m_hk["150"]),
        })

    # 4. Correlations across genomic_bp, mrna_nt, protein_aa
    correlations: dict[str, dict[str, dict[str, float]]] = {}
    for lkey in ["genomic_bp", "mrna_nt", "protein_aa"]:
        sub = [x for x in enriched_records if x[lkey] and x[lkey] > 0]
        L = np.log10(np.array([x[lkey] for x in sub], dtype=float))
        correlations[lkey] = {}
        for ykey in ["rel_40", "rel_80", "rel_300", "hk6_40", "hk6_80", "hk6_300"]:
            Y = np.log2(np.array([x[ykey] for x in sub], dtype=float))
            pr, pp = stats.pearsonr(L, Y)
            sr, sp = stats.spearmanr(L, Y)
            correlations[lkey][ykey] = {
                "n": len(sub),
                "pearson_r": float(pr),
                "pearson_p": float(pp),
                "spearman_rho": float(sr),
                "spearman_p": float(sp),
            }

    # 5. Power-law slope rejection vs Erlang beta = 1 - 1/K (0.80 for K=5, 0.90 for K=10)
    power_law = {}
    for dose in ["40", "80", "300"]:
        sub = [x for x in enriched_records if abs(math.log(x[f"rel_{dose}"])) > 1e-4]
        lx = np.log(np.array([x["genomic_bp"] for x in sub], dtype=float))
        ly = np.log(np.array([abs(math.log(x[f"rel_{dose}"])) for x in sub], dtype=float))
        slope, intercept, r_val, p_val, se = stats.linregress(lx, ly)
        power_law[dose] = {
            "beta": float(slope),
            "se": float(se),
            "p_val": float(p_val),
            "sigma_reject_K5": float(abs(slope - 0.80) / se),
            "sigma_reject_K10": float(abs(slope - 0.90) / se),
        }

    # 6. Short (<10 kb) vs Ultra-Long (>100 kb) Mann-Whitney U
    short = [x for x in enriched_records if x["genomic_bp"] < 10_000]
    vlong = [x for x in enriched_records if x["genomic_bp"] > 100_000]
    short_vs_long = {"n_short": len(short), "n_ultralong": len(vlong)}
    for dose in ["40", "80", "300"]:
        s_fc = np.array([x[f"rel_{dose}"] for x in short], dtype=float)
        l_fc = np.array([x[f"rel_{dose}"] for x in vlong], dtype=float)
        short_vs_long[dose] = {
            "short_median_fc": float(np.median(s_fc)),
            "ultralong_median_fc": float(np.median(l_fc)),
            "mwu_p": float(stats.mannwhitneyu(s_fc, l_fc, alternative="two-sided").pvalue),
        }

    # 7. Summary of Raw vs HK6-normalized >=1.5x counts
    norm_summary = {}
    for dose in ["40", "80", "300"]:
        raw_arr = np.array([x[f"rel_{dose}"] for x in enriched_records], dtype=float)
        hk_arr = np.array([x[f"hk6_{dose}"] for x in enriched_records], dtype=float)
        raw_15 = int(np.sum((raw_arr >= 1.5) | (raw_arr <= 1.0 / 1.5)))
        hk_outliers = [
            {"gene": x["gene"], "fc": round(x[f"hk6_{dose}"], 3)}
            for x in enriched_records
            if x[f"hk6_{dose}"] >= 1.5 or x[f"hk6_{dose}"] <= 1.0 / 1.5
        ]
        norm_summary[dose] = {
            "raw_median": float(np.median(raw_arr)),
            "raw_ge_1p5_count": raw_15,
            "hk6_median": float(np.median(hk_arr)),
            "hk6_q25": float(np.percentile(hk_arr, 25)),
            "hk6_q75": float(np.percentile(hk_arr, 75)),
            "hk6_ge_1p5_count": len(hk_outliers),
            "hk6_ge_1p5_genes": hk_outliers,
        }

    return {
        "source_study": snap["source_study"],
        "lane_totals_raw": lane_totals,
        "lane_totals_hk6_scaled": scaled_totals,
        "lane_ratio_vs_150": lane_ratio_vs_150,
        "dup40_loading_ratio": dup40_loading_ratio,
        "hk6_300_ratios": hk6_300_ratios,
        "hk6_300_geomean": hk6_300_geomean,
        "duplicate_cv_audit": dup_cv,
        "sign_monotonicity": sign_audit,
        "length_correlations": correlations,
        "power_law_slope": power_law,
        "short_vs_ultralong": short_vs_long,
        "raw_vs_hk6_summary": norm_summary,
        "records_102": enriched_records,
    }


if __name__ == "__main__":
    res = run_a549_empirical_audit()
    out_p = ROOT / "results" / "a549_empirical_audit.json"
    out_p.write_text(json.dumps(res, indent=2), encoding="utf-8")
    print(f"Wrote {out_p}")
    print("Sign:", res["sign_monotonicity"])
    print("HK6 300 geomean:", round(res["hk6_300_geomean"], 4))
    print("Raw vs HK6:", res["raw_vs_hk6_summary"])
