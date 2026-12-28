#!/usr/bin/env python3
"""Generate 6 publication-grade vector PDF 1.4 figures for Paper XIV (zero external plot deps)."""

from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Dict, List, Tuple

ROOT = Path(__file__).resolve().parents[1]
RES_DIR = ROOT / "results"
OUT_DIR = ROOT / "paper"
OUT_DIR.mkdir(parents=True, exist_ok=True)


class PDFCanvas:
    """Zero-dependency vector PDF 1.4 canvas (Helvetica / Helvetica-Bold)."""

    def __init__(self, width: float, height: float) -> None:
        self.w = width
        self.h = height
        self.cmds: List[str] = []

    @staticmethod
    def _esc(s: str) -> str:
        return s.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")

    def set_stroke(self, r: float, g: float, b: float, lw: float = 1.0) -> None:
        self.cmds.append(f"{r:.3f} {g:.3f} {b:.3f} RG {lw:.2f} w")

    def set_fill(self, r: float, g: float, b: float) -> None:
        self.cmds.append(f"{r:.3f} {g:.3f} {b:.3f} rg")

    def set_dash(self, pattern: str = "") -> None:
        self.cmds.append(f"[{pattern}] 0 d")

    def line(self, x1: float, y1: float, x2: float, y2: float) -> None:
        self.cmds.append(f"{x1:.2f} {y1:.2f} m {x2:.2f} {y2:.2f} l S")

    def rect(self, x: float, y: float, w: float, h: float, fill: bool = False, stroke: bool = True) -> None:
        op = "B" if (fill and stroke) else ("f" if fill else "S")
        self.cmds.append(f"{x:.2f} {y:.2f} {w:.2f} {h:.2f} re {op}")

    def polygon(self, pts: List[Tuple[float, float]], fill: bool = True, stroke: bool = False) -> None:
        if len(pts) < 3:
            return
        op = "B" if (fill and stroke) else ("f" if fill else "S")
        buf = [f"{pts[0][0]:.2f} {pts[0][1]:.2f} m"]
        for x, y in pts[1:]:
            buf.append(f"{x:.2f} {y:.2f} l")
        buf.append(f"h {op}")
        self.cmds.append(" ".join(buf))

    def polyline(self, pts: List[Tuple[float, float]]) -> None:
        if len(pts) < 2:
            return
        buf = [f"{pts[0][0]:.2f} {pts[0][1]:.2f} m"]
        for x, y in pts[1:]:
            buf.append(f"{x:.2f} {y:.2f} l")
        buf.append("S")
        self.cmds.append(" ".join(buf))

    def circle(self, cx: float, cy: float, r: float, fill: bool = True, stroke: bool = True) -> None:
        k = 0.55228475 * r
        op = "B" if (fill and stroke) else ("f" if fill else "S")
        self.cmds.append(
            f"{cx + r:.2f} {cy:.2f} m "
            f"{cx + r:.2f} {cy + k:.2f} {cx + k:.2f} {cy + r:.2f} {cx:.2f} {cy + r:.2f} c "
            f"{cx - k:.2f} {cy + r:.2f} {cx - r:.2f} {cy + k:.2f} {cx - r:.2f} {cy:.2f} c "
            f"{cx - r:.2f} {cy - k:.2f} {cx - k:.2f} {cy - r:.2f} {cx:.2f} {cy - r:.2f} c "
            f"{cx + k:.2f} {cy - r:.2f} {cx + r:.2f} {cy - k:.2f} {cx + r:.2f} {cy:.2f} c {op}"
        )

    def text(self, x: float, y: float, s: str, size: float = 8.5, bold: bool = False,
             align: str = "left", rotate: float = 0.0) -> None:
        font = "/F2" if bold else "/F1"
        est_w = len(s) * size * 0.50
        if align == "center":
            x -= est_w * 0.5
        elif align == "right":
            x -= est_w
        if abs(rotate) < 1e-3:
            self.cmds.append(f"BT {font} {size:.1f} Tf 1 0 0 1 {x:.2f} {y:.2f} Tm ({self._esc(s)}) Tj ET")
        else:
            rad = math.radians(rotate)
            ca, sa = math.cos(rad), math.sin(rad)
            self.cmds.append(
                f"BT {font} {size:.1f} Tf {ca:.4f} {sa:.4f} {-sa:.4f} {ca:.4f} {x:.2f} {y:.2f} Tm ({self._esc(s)}) Tj ET"
            )

    def save(self, path: Path) -> None:
        stream = "\n".join(self.cmds).encode("latin-1", errors="replace")
        objs: List[bytes] = [
            b"1 0 obj\n<< /Type /Catalog /Pages 2 0 R >>\nendobj\n",
            b"2 0 obj\n<< /Type /Pages /Kids [3 0 R] /Count 1 >>\nendobj\n",
            (
                f"3 0 obj\n<< /Type /Page /Parent 2 0 R /MediaBox [0 0 {self.w:.1f} {self.h:.1f}] "
                f"/Resources << /Font << /F1 4 0 R /F2 5 0 R >> >> /Contents 6 0 R >>\nendobj\n"
            ).encode(),
            b"4 0 obj\n<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>\nendobj\n",
            b"5 0 obj\n<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica-Bold >>\nendobj\n",
            f"6 0 obj\n<< /Length {len(stream)} >>\nstream\n".encode() + stream + b"\nendstream\nendobj\n",
        ]
        out = bytearray(b"%PDF-1.4\n")
        offsets = [0]
        for o in objs:
            offsets.append(len(out))
            out.extend(o)
        xref_pos = len(out)
        out.extend(f"xref\n0 {len(objs) + 1}\n".encode())
        out.extend(b"0000000000 65535 f \n")
        for off in offsets[1:]:
            out.extend(f"{off:010d} 00000 n \n".encode())
        out.extend(f"trailer\n<< /Size {len(objs) + 1} /Root 1 0 R >>\nstartxref\n{xref_pos}\n%%EOF\n".encode())
        path.write_bytes(bytes(out))


def make_fig1(atp: Dict):
    """Fig 1: ATP Synthase c8-Ring 150 ppm No-Go & ZPE Ceiling / Trap-Energy Exclusion."""
    W, H = 680.0, 274.0
    c = PDFCanvas(W, H)

    # Panel (a): Relative ATP Synthase Flux vs log10(f_D in ppm)
    x0, y0, pw, ph = 52.0, 44.0, 274.0, 194.0
    lx_min, lx_max = 1.2, 5.8  # 16 ppm to 630,000 ppm (63%)
    y_min, y_max = 0.0, 1.08

    def sx(ppm: float) -> float:
        return x0 + pw * (math.log10(max(ppm, 10.0)) - lx_min) / (lx_max - lx_min)

    def sy(val: float) -> float:
        return y0 + ph * (val - y_min) / (y_max - y_min)

    # Shaded DDW band (25-150 ppm)
    c.set_fill(0.92, 0.96, 1.0); c.set_stroke(0.92, 0.96, 1.0, 0.0)
    c.rect(sx(25.0), y0, sx(150.0) - sx(25.0), ph, fill=True, stroke=False)

    c.set_stroke(0.88, 0.88, 0.88, 0.5)
    for xv, lbl in [(25, "25"), (150, "150"), (1e3, "1e3"), (1e4, "1%"), (1e5, "10%"), (5e5, "50%")]:
        c.line(sx(xv), y0, sx(xv), y0 + ph)
        c.set_fill(0.15, 0.15, 0.15)
        c.text(sx(xv), y0 - 12, lbl, size=6.8, align="center")
    for yv in [0.0, 0.25, 0.50, 0.75, 1.0]:
        c.line(x0, sy(yv), x0 + pw, sy(yv))
        c.set_fill(0.15, 0.15, 0.15)
        c.text(x0 - 5, sy(yv) - 2.5, f"{yv:.2f}", size=7.0, align="right")

    # Smooth curves
    ppms = [10.0**(1.3 + 4.4 * i / 80.0) for i in range(81)]
    kie_f0 = atp["kie_f0_openq"]
    pts_mix = [(sx(p), sy(1.0 / (0.90 + 0.10 * (1.0 + p * 1e-6 * (kie_f0 - 1.0))))) for p in ppms]
    pts_oq = [(sx(p), sy(1.0 / (1.0 + p * 1e-6 * (kie_f0 - 1.0)))) for p in ppms]
    pts_jam = [(sx(p), sy(1.0 / (1.0 + p * 1e-6 * (1000.0 - 1.0)))) for p in ppms]

    c.set_stroke(0.14, 0.54, 0.36, 1.8); c.set_dash("4 2"); c.polyline(pts_mix)
    c.set_stroke(0.10, 0.21, 0.36, 2.2); c.set_dash(""); c.polyline(pts_oq)
    c.set_stroke(0.77, 0.19, 0.19, 1.7); c.set_dash("2 2"); c.polyline(pts_jam)

    c.set_fill(0.12, 0.36, 0.62)
    c.text(0.5 * (sx(25) + sx(150)), y0 + 26, "DDW Band", size=6.0, bold=True, align="center")
    c.text(0.5 * (sx(25) + sx(150)), y0 + 16, "+0.35% max", size=5.8, align="center")

    # Legend bottom-left
    lx, ly = x0 + 6, y0 + 50
    c.set_fill(1.0, 1.0, 1.0); c.set_stroke(0.7, 0.7, 0.7, 0.7)
    c.rect(lx, ly, 150, 48, fill=True, stroke=True)
    for idx, (col, dash, lw, lbl) in enumerate([
        ((0.14, 0.54, 0.36), "4 2", 1.8, "Mixed F1+F0 (10% H+ ctrl)"),
        ((0.10, 0.21, 0.36), "",    2.2, f"Open-Q KIE={kie_f0:.1f}x (100% H+)"),
        ((0.77, 0.19, 0.19), "2 2", 1.7, "Hypothetical Jam (KIE=1000x)"),
    ]):
        yy = ly + 38 - idx * 13
        c.set_stroke(*col, lw); c.set_dash(dash); c.line(lx + 5, yy, lx + 19, yy)
        c.set_fill(0.1, 0.1, 0.1); c.text(lx + 23, yy - 2.3, lbl, size=6.0, bold=(idx == 1))

    c.set_dash(""); c.set_stroke(0.2, 0.2, 0.2, 0.9); c.rect(x0, y0, pw, ph, fill=False, stroke=True)
    c.set_fill(0.05, 0.05, 0.05)
    c.text(x0 + pw / 2, y0 + ph + 10, "(a) Mammalian c8-Ring ATP Synthase Flux vs [D]", size=8.6, bold=True, align="center")
    c.text(x0 + pw / 2, y0 - 27, "Deuterium Concentration [D] (ppm -> % D2O, log)", size=7.8, align="center")
    c.text(x0 - 34, y0 + ph / 2 - 42, "Relative Flux omega / omega(0)", size=7.8, rotate=90)

    # Panel (b): Required Extra Trap Energy dV_trap vs Target 150->25 ppm Flux Gain
    x2, y2, pw2, ph2 = 386.0, 44.0, 274.0, 194.0
    g_min, g_max = 0.0, 32.0
    v_min, v_max = 0.0, 0.25

    def sx2(g: float) -> float:
        return x2 + pw2 * (g - g_min) / (g_max - g_min)

    def sy2(v: float) -> float:
        return y2 + ph2 * (v - v_min) / (v_max - v_min)

    # Shaded physically allowed ZPE zone (<= 0.0558 eV)
    c.set_fill(0.92, 0.98, 0.93); c.set_stroke(0.92, 0.98, 0.93, 0.0)
    c.rect(x2, y2, pw2, sy2(0.0558) - y2, fill=True, stroke=False)
    # Shaded forbidden zone (> 0.0558 eV)
    c.set_fill(1.0, 0.95, 0.95); c.set_stroke(1.0, 0.95, 0.95, 0.0)
    c.rect(x2, sy2(0.0558), pw2, y2 + ph2 - sy2(0.0558), fill=True, stroke=False)

    c.set_stroke(0.88, 0.88, 0.88, 0.5)
    for xv in [0, 5, 10, 15, 20, 25, 30]:
        c.line(sx2(xv), y2, sx2(xv), y2 + ph2)
        c.set_fill(0.15, 0.15, 0.15)
        c.text(sx2(xv), y2 - 12, f"{xv}%", size=7.0, align="center")
    for yv in [0.00, 0.05, 0.10, 0.15, 0.20, 0.25]:
        c.line(x2, sy2(yv), x2 + pw2, sy2(yv))
        c.set_fill(0.15, 0.15, 0.15)
        c.text(x2 - 5, sy2(yv) - 2.5, f"{yv:.2f}", size=7.0, align="right")

    # ZPE ceiling horizontal line
    c.set_stroke(0.14, 0.54, 0.36, 1.8); c.set_dash("4 2")
    c.line(x2, sy2(0.0558), x2 + pw2, sy2(0.0558))
    c.set_dash("")
    c.set_fill(0.10, 0.44, 0.26)
    c.text(x2 + pw2 - 6, sy2(0.0558) - 10, "Physical O-H/O-D ZPE Ceiling (0.056 eV)", size=6.1, bold=True, align="right")

    # Exact required dV_trap curve
    gs = [0.25 + 30.0 * i / 100.0 for i in range(101)]
    pts_req = []
    for g in gs:
        r = g / 100.0
        k_req = 1.0 + r / (150e-6 - (1.0 + r) * 25e-6)
        dv = 8.617333e-5 * 310.0 * math.log(k_req)
        pts_req.append((sx2(g), sy2(min(dv, v_max))))
    c.set_stroke(0.77, 0.19, 0.19, 2.2); c.polyline(pts_req)

    # Mark exact table points
    for row in atp["nogo_thresholds"]:
        px, py = sx2(row["target_flux_gain_pct"]), sy2(row["required_dV_trap_eV"])
        c.set_fill(0.77, 0.19, 0.19); c.circle(px, py, 2.6, fill=True, stroke=False)
        if row["target_flux_gain_pct"] in (1.0, 10.0, 20.0):
            c.set_fill(0.45, 0.08, 0.08)
            c.text(px + 4, py - 9, f"{row['required_KIE_eff']:.0f}x ({row['required_tau_jam_s']:.1f}s)", size=5.9, bold=True)

    # Inset note for Pillar 2 AQP8 washout
    c.set_fill(1.0, 1.0, 1.0); c.set_stroke(0.55, 0.55, 0.55, 0.8)
    c.rect(x2 + 86, y2 + 62, 180, 42, fill=True, stroke=True)
    c.set_fill(0.10, 0.21, 0.36)
    c.text(x2 + 92, y2 + 93, "Pillar 2: Mito Matrix Water Washout", size=6.2, bold=True)
    c.set_fill(0.18, 0.18, 0.18)
    c.text(x2 + 92, y2 + 81, "AQP8 exchange: tau = 0.64 ms (2.7e13 H2O/s)", size=5.8)
    c.text(x2 + 92, y2 + 70, "Max matrix [D] shift: -9.2e-7 ppm (washed out!)", size=5.8, bold=True)

    c.set_stroke(0.2, 0.2, 0.2, 0.9); c.rect(x2, y2, pw2, ph2, fill=False, stroke=True)
    c.set_fill(0.05, 0.05, 0.05)
    c.text(x2 + pw2 / 2, y2 + ph2 + 10, "(b) Exact 150->25 ppm Mechanical-Jamming No-Go", size=8.6, bold=True, align="center")
    c.text(x2 + pw2 / 2, y2 - 27, "Target ATP Synthase Flux Gain (150 -> 25 ppm)", size=7.8, align="center")
    c.text(x2 - 34, y2 + ph2 / 2 - 42, "Required Trap Energy dV_trap (eV)", size=7.8, rotate=90)

    out = OUT_DIR / "fig1_atp_synthase_150ppm_nogo.pdf"
    c.save(out)
    print("Wrote", out)


def make_fig2(rm: Dict):
    """Fig 2: Pillar 3 RIRR Saddle-Node Noise Smearing & Label-Free delta^2H Cancer Fingerprinting."""
    W, H = 680.0, 274.0
    c = PDFCanvas(W, H)

    # Panel (a): Population Fraction Flipped at Saddle-Node vs Clonal Heterogeneity CV (%)
    x0, y0, pw, ph = 52.0, 44.0, 274.0, 194.0
    cx_min, cx_max = 0.0, 27.0
    py_min, py_max = 0.0, 54.0

    def sx(cv: float) -> float:
        return x0 + pw * (cv - cx_min) / (cx_max - cx_min)

    def sy(p: float) -> float:
        return y0 + ph * (p - py_min) / (py_max - py_min)

    # Shaded realistic clonal tumor CV band (15-25%)
    c.set_fill(0.95, 0.95, 0.98); c.set_stroke(0.95, 0.95, 0.98, 0.0)
    c.rect(sx(15.0), y0, sx(25.0) - sx(15.0), ph, fill=True, stroke=False)

    c.set_stroke(0.88, 0.88, 0.88, 0.5)
    for xv in [0, 5, 10, 15, 20, 25]:
        c.line(sx(xv), y0, sx(xv), y0 + ph)
        c.set_fill(0.15, 0.15, 0.15)
        c.text(sx(xv), y0 - 12, f"{xv}%", size=7.0, align="center")
    for yv in [0, 10, 20, 30, 40, 50]:
        c.line(x0, sy(yv), x0 + pw, sy(yv))
        c.set_fill(0.15, 0.15, 0.15)
        c.text(x0 - 5, sy(yv) - 2.5, f"{yv}%", size=7.0, align="right")

    srows = rm["smearing_rows"]
    pts_drug = [(sx(r["CV_pct"]), sy(r["flip_20pct_drug_pct"])) for r in srows]
    pts_slo = [(sx(r["CV_pct"]), sy(r["flip_slo1_ddw_pct"])) for r in srows]
    pts_atp = [(sx(r["CV_pct"]), sy(r["flip_atp_ddw_pct"])) for r in srows]

    c.set_stroke(0.10, 0.21, 0.36, 2.1); c.set_dash(""); c.polyline(pts_drug)
    c.set_stroke(0.85, 0.48, 0.05, 1.8); c.set_dash("4 2"); c.polyline(pts_slo)
    c.set_stroke(0.77, 0.19, 0.19, 2.1); c.set_dash(""); c.polyline(pts_atp)

    for pts, col in [(pts_drug, (0.10, 0.21, 0.36)), (pts_slo, (0.85, 0.48, 0.05)), (pts_atp, (0.77, 0.19, 0.19))]:
        c.set_fill(*col)
        for px, py in pts:
            c.circle(px, py, 2.4, fill=True, stroke=False)

    c.set_fill(0.25, 0.25, 0.45)
    c.text(sx(20.0), y0 + ph - 14, "Real Tumor CV", size=6.1, bold=True, align="center")
    c.text(sx(20.0), y0 + ph - 22, "(15-25%)", size=5.8, align="center")
    c.set_fill(0.65, 0.12, 0.12)
    c.text(sx(20.0), sy(3.8), "DDW <= 1.0% flip!", size=6.2, bold=True, align="center")

    lx, ly = x0 + 104, y0 + 82
    c.set_fill(1.0, 1.0, 1.0); c.set_stroke(0.7, 0.7, 0.7, 0.7)
    c.rect(lx, ly, 162, 50, fill=True, stroke=True)
    for idx, (col, dash, lw, lbl) in enumerate([
        ((0.10, 0.21, 0.36), "",    2.1, "Macroscopic 20% drug/D2O"),
        ((0.85, 0.48, 0.05), "4 2", 1.8, "Record SLO-1 DDW (0.99%)"),
        ((0.77, 0.19, 0.19), "",    2.1, "ATP Synthase DDW (0.35%)"),
    ]):
        yy = ly + 39 - idx * 13.5
        c.set_stroke(*col, lw); c.set_dash(dash); c.line(lx + 5, yy, lx + 19, yy)
        c.set_fill(0.1, 0.1, 0.1); c.text(lx + 23, yy - 2.3, lbl, size=6.0, bold=(idx == 2))

    c.set_dash(""); c.set_stroke(0.2, 0.2, 0.2, 0.9); c.rect(x0, y0, pw, ph, fill=False, stroke=True)
    c.set_fill(0.05, 0.05, 0.05)
    c.text(x0 + pw / 2, y0 + ph + 10, "(a) Pillar 3: RIRR Saddle-Node Noise Smearing", size=8.6, bold=True, align="center")
    c.text(x0 + pw / 2, y0 - 27, "Clonal Tumor Cell-to-Cell Heterogeneity CV (%)", size=7.8, align="center")
    c.text(x0 - 34, y0 + ph / 2 - 42, "Population Flipped Across S_crit (%)", size=7.8, rotate=90)

    # Panel (b): Label-Free Natural-Abundance Palmitate delta^2H Shift vs Healthy (Horizontal Bar Chart)
    x2, y2, pw2, ph2 = 418.0, 44.0, 242.0, 194.0
    d_min, d_max = -58.0, 32.0

    def sx2(dv: float) -> float:
        return x2 + pw2 * (dv - d_min) / (d_max - d_min)

    # Shaded +-2 permil IRMS noise floor
    c.set_fill(0.92, 0.92, 0.92); c.set_stroke(0.92, 0.92, 0.92, 0.0)
    c.rect(sx2(-2.0), y2, sx2(+2.0) - sx2(-2.0), ph2, fill=True, stroke=False)

    c.set_stroke(0.88, 0.88, 0.88, 0.5)
    for xv in [-50, -40, -30, -20, -10, 0, 10, 20, 30]:
        c.line(sx2(xv), y2, sx2(xv), y2 + ph2)
        c.set_fill(0.15, 0.15, 0.15)
        if xv in (-50, -30, -10, 0, 10, 20, 30):
            c.text(sx2(xv), y2 - 12, f"{xv:+d}" if xv != 0 else "0", size=6.8, align="center")
    c.set_stroke(0.25, 0.25, 0.25, 1.0); c.line(sx2(0.0), y2, sx2(0.0), y2 + ph2)

    mrows = rm["metabolomics_rows"][1:]  # 4 tumor phenotypes vs Healthy
    short_names = [
        ("Warburg / oxPPP", (0.77, 0.19, 0.19)),
        ("IDH1-mut Glioma", (0.54, 0.20, 0.62)),
        ("Glutamine ME1",   (0.55, 0.55, 0.62)),
        ("NNT-OXPHOS",      (0.10, 0.46, 0.68)),
    ]
    bar_h = 24.0
    gap = (ph2 - 20.0) / len(mrows)
    for idx, (row, (lbl, col)) in enumerate(zip(mrows, short_names)):
        yc = y2 + ph2 - 26.0 - idx * gap
        val = row["shift_vs_healthy_permil"]
        sd = row["shift_mc_std_permil"]
        bx1 = sx2(min(0.0, val))
        bx2 = sx2(max(0.0, val))
        c.set_fill(*col); c.set_stroke(0.2, 0.2, 0.2, 0.6)
        c.rect(bx1, yc - bar_h / 2, max(bx2 - bx1, 2.0), bar_h, fill=True, stroke=True)

        # Error bar (+-1 MC std from enzymatic uncertainty)
        c.set_stroke(0.1, 0.1, 0.1, 1.1)
        ex1, ex2 = sx2(max(d_min + 1, val - sd)), sx2(min(d_max - 1, val + sd))
        c.line(ex1, yc, ex2, yc)
        c.line(ex1, yc - 3, ex1, yc + 3)
        c.line(ex2, yc - 3, ex2, yc + 3)

        c.set_fill(0.10, 0.10, 0.10)
        c.text(x2 - 5, yc - 2.5, lbl, size=6.6, bold=(row["irms_snr_sigma"] > 10), align="right")
        snr_lbl = f"{val:+.1f} ({row['irms_snr_sigma']:.0f}s)"
        if val < -10:
            c.set_fill(1.0, 1.0, 1.0)
            c.text(0.5 * (bx1 + bx2), yc - 2.5, snr_lbl, size=6.0, bold=True, align="center")
        elif val > 10:
            c.set_fill(1.0, 1.0, 1.0)
            c.text(0.5 * (bx1 + bx2), yc - 2.5, snr_lbl, size=5.8, bold=True, align="center")
        else:
            c.set_fill(0.25, 0.25, 0.25)
            c.text(bx1 - 4, yc - 2.5, snr_lbl, size=5.8, align="right")

    c.set_fill(0.30, 0.30, 0.30)
    c.text(sx2(0.0), y2 + 7, "IRMS +-2 permil", size=5.8, align="center")

    c.set_stroke(0.2, 0.2, 0.2, 0.9); c.rect(x2, y2, pw2, ph2, fill=False, stroke=True)
    c.set_fill(0.05, 0.05, 0.05)
    c.text(x2 + pw2 / 2, y2 + ph2 + 10, "(b) Label-Free Natural delta^2H Cancer Biomarker", size=8.6, bold=True, align="center")
    c.text(x2 + pw2 / 2, y2 - 27, "Palmitate delta^2H Shift vs Healthy (permil)", size=7.8, align="center")

    out = OUT_DIR / "fig2_rirr_smearing_and_2h_metabolomics.pdf"
    c.save(out)
    print("Wrote", out)


def make_fig3(fer: Dict):
    """Fig 3: 2D (x_D, GPX4-Inhibition) Golden Selective Ferroptosis Window & Selectivity Spike."""
    W, H = 680.0, 276.0
    c = PDFCanvas(W, H)

    # Panel (a): 2D Phase Diagram (x_D % vs GPX4 Inhibition %)
    x0, y0, pw, ph = 52.0, 44.0, 274.0, 196.0
    xd_min, xd_max = 0.0, 72.0
    in_min, in_max = 20.0, 88.0

    def sx(xd: float) -> float:
        return x0 + pw * (xd - xd_min) / (xd_max - xd_min)

    def sy(inh: float) -> float:
        return y0 + ph * (inh - in_min) / (in_max - in_min)

    pb = [r for r in fer["phase_boundaries"] if r["gpx4_inh_pct"] >= 20.0]

    # Fill 3 phase regions cleanly using polygons!
    # 1. Whole box light gray (over-protected: both safe)
    c.set_fill(0.95, 0.96, 0.97); c.set_stroke(0.95, 0.96, 0.97, 0.0)
    c.rect(x0, y0, pw, ph, fill=True, stroke=False)

    # 2. Toxic region (left of x_safe curve): pale red
    poly_tox = [(sx(0.0), sy(pb[0]["gpx4_inh_pct"]))]
    for r in pb:
        poly_tox.append((sx(r["x_D_safe_pct"]), sy(r["gpx4_inh_pct"])))
    poly_tox.append((sx(0.0), sy(pb[-1]["gpx4_inh_pct"])))
    c.set_fill(1.0, 0.91, 0.91); c.polygon(poly_tox, fill=True, stroke=False)

    # 3. GOLDEN SELECTIVE WINDOW (between x_safe and x_max): rich soft emerald/gold
    poly_gold = []
    for r in pb:
        poly_gold.append((sx(r["x_D_safe_pct"]), sy(r["gpx4_inh_pct"])))
    for r in reversed(pb):
        poly_gold.append((sx(r["x_D_max_pct"]), sy(r["gpx4_inh_pct"])))
    c.set_fill(0.84, 0.96, 0.88); c.polygon(poly_gold, fill=True, stroke=False)

    # Gridlines
    c.set_stroke(0.86, 0.86, 0.86, 0.5)
    for xv in [0, 10, 20, 30, 40, 50, 60, 70]:
        c.line(sx(xv), y0, sx(xv), y0 + ph)
        c.set_fill(0.15, 0.15, 0.15)
        c.text(sx(xv), y0 - 12, f"{xv}%", size=6.8, align="center")
    for yv in [20, 35, 50, 65, 80]:
        c.line(x0, sy(yv), x0 + pw, sy(yv))
        c.set_fill(0.15, 0.15, 0.15)
        c.text(x0 - 5, sy(yv) - 2.5, f"{yv}%", size=7.0, align="right")

    # Phase boundary curves R0_H = 1 and R0_T = 1
    pts_safe = [(sx(r["x_D_safe_pct"]), sy(r["gpx4_inh_pct"])) for r in pb]
    pts_max = [(sx(r["x_D_max_pct"]), sy(r["gpx4_inh_pct"])) for r in pb]
    c.set_stroke(0.12, 0.52, 0.30, 2.2); c.polyline(pts_safe)
    c.set_stroke(0.10, 0.21, 0.36, 2.2); c.set_dash("4 2"); c.polyline(pts_max)
    c.set_dash("")

    # Region labels
    c.set_fill(0.68, 0.14, 0.14)
    c.text(sx(12.0), sy(74.0), "ORGAN TOXIC", size=6.5, bold=True, align="center")
    c.text(sx(12.0), sy(66.5), "(R0_H > 1)", size=5.9, align="center")

    c.set_fill(0.08, 0.42, 0.22)
    c.text(sx(35.0), sy(62.0), "GOLDEN WINDOW", size=6.7, bold=True, align="center")
    c.text(sx(35.0), sy(54.5), "R0_H < 1 < R0_T", size=6.0, bold=True, align="center")
    c.text(sx(35.0), sy(47.5), "(>1000-18000x Sel.)", size=5.8, align="center")

    c.set_fill(0.35, 0.38, 0.44)
    c.text(sx(57.0), sy(36.0), "OVER-PROTECTED", size=6.2, bold=True, align="center")
    c.text(sx(57.0), sy(29.0), "(R0_T < 1)", size=5.8, align="center")

    # Star markers for 50% and 80% optimal points
    for inh_k in (50, 80):
        rk = next(r for r in pb if int(round(r["gpx4_inh_pct"])) == inh_k)
        px, py = sx(rk["x_D_opt_pct"]), sy(rk["gpx4_inh_pct"])
        c.set_fill(0.85, 0.48, 0.05); c.set_stroke(0.1, 0.1, 0.1, 0.8)
        c.circle(px, py, 3.3, fill=True, stroke=True)

    c.set_stroke(0.2, 0.2, 0.2, 0.9); c.rect(x0, y0, pw, ph, fill=False, stroke=True)
    c.set_fill(0.05, 0.05, 0.05)
    c.text(x0 + pw / 2, y0 + ph + 10, "(a) 2D (x_D, GPX4-Inh) Selective Ferroptosis Map", size=8.6, bold=True, align="center")
    c.text(x0 + pw / 2, y0 - 27, "Bis-Allylic D-PUFA Membrane Fraction x_D (%)", size=7.8, align="center")
    c.text(x0 - 34, y0 + ph / 2 - 42, "Systemic GPX4 Inhibition (RSL3, %)", size=7.8, rotate=90)

    # Panel (b): Tumor Kill vs Healthy Organ Damage & Selectivity at 80% RSL3
    x2, y2, pw2, ph2 = 386.0, 44.0, 274.0, 196.0
    xd2_min, xd2_max = 0.0, 62.0
    p_min, p_max = 0.0, 108.0

    def sx2(xd: float) -> float:
        return x2 + pw2 * (xd - xd2_min) / (xd2_max - xd2_min)

    def sy2(pct: float) -> float:
        return y2 + ph2 * (pct - p_min) / (p_max - p_min)

    # Shaded Golden Window at 80% RSL3: [36.4%, 61.2%]
    c.set_fill(0.86, 0.97, 0.90); c.set_stroke(0.86, 0.97, 0.90, 0.0)
    c.rect(sx2(36.4), y2, sx2(61.2) - sx2(36.4), ph2, fill=True, stroke=False)

    c.set_stroke(0.88, 0.88, 0.88, 0.5)
    for xv in [0, 10, 20, 30, 40, 50, 60]:
        c.line(sx2(xv), y2, sx2(xv), y2 + ph2)
        c.set_fill(0.15, 0.15, 0.15)
        c.text(sx2(xv), y2 - 12, f"{xv}%", size=6.8, align="center")
    for yv in [0, 25, 50, 75, 100]:
        c.line(x2, sy2(yv), x2 + pw2, sy2(yv))
        c.set_fill(0.15, 0.15, 0.15)
        c.text(x2 - 5, sy2(yv) - 2.5, f"{yv}%", size=7.0, align="right")

    s80 = sorted([r for r in fer["slices"]["inh_80pct"] if r["x_D_pct"] >= 0.0 and r["x_D"] not in (25e-6, 150e-6)], key=lambda z: z["x_D_pct"])
    pts_t = [(sx2(r["x_D_pct"]), sy2(r["tumor_kill_pct"])) for r in s80]
    pts_h = [(sx2(r["x_D_pct"]), sy2(r["health_dmg_pct"])) for r in s80]

    c.set_stroke(0.77, 0.19, 0.19, 2.2); c.polyline(pts_t)
    c.set_stroke(0.12, 0.52, 0.30, 2.2); c.set_dash("4 2"); c.polyline(pts_h)
    c.set_dash("")

    for px, py in pts_t:
        c.set_fill(0.77, 0.19, 0.19); c.circle(px, py, 2.2, fill=True, stroke=False)
    for px, py in pts_h:
        c.set_fill(0.12, 0.52, 0.30); c.circle(px, py, 2.2, fill=True, stroke=False)

    # Annotate 18,810x selectivity at x_D = 45%
    c.set_fill(0.08, 0.42, 0.22)
    c.text(sx2(48.5), sy2(84.0), "Golden Window", size=6.4, bold=True, align="center")
    c.text(sx2(48.5), sy2(74.0), "Health Dmg < 0.01%", size=5.9, align="center")
    c.text(sx2(48.5), sy2(64.5), "Sel = 18,810x at 45%", size=6.0, bold=True, align="center")

    # Legend top-right/mid-left
    lx2, ly2 = x2 + 6, y2 + 12
    c.set_fill(1.0, 1.0, 1.0); c.set_stroke(0.7, 0.7, 0.7, 0.7)
    c.rect(lx2, ly2, 134, 38, fill=True, stroke=True)
    for idx, (col, dash, lbl) in enumerate([
        ((0.77, 0.19, 0.19), "",    "Tumor Ferroptosis (3x Fe2+)"),
        ((0.12, 0.52, 0.30), "4 2", "Healthy Organ Damage (1x Fe2+)"),
    ]):
        yy = ly2 + 27 - idx * 14
        c.set_stroke(*col, 2.1); c.set_dash(dash); c.line(lx2 + 5, yy, lx2 + 19, yy)
        c.set_fill(0.1, 0.1, 0.1); c.text(lx2 + 23, yy - 2.3, lbl, size=5.9, bold=(idx == 0))

    c.set_dash(""); c.set_stroke(0.2, 0.2, 0.2, 0.9); c.rect(x2, y2, pw2, ph2, fill=False, stroke=True)
    c.set_fill(0.05, 0.05, 0.05)
    c.text(x2 + pw2 / 2, y2 + ph2 + 10, "(b) 80% RSL3: Healthy Shielding vs Tumor Kill", size=8.6, bold=True, align="center")
    c.text(x2 + pw2 / 2, y2 - 27, "Bis-Allylic D-PUFA Membrane Fraction x_D (%)", size=7.8, align="center")
    c.text(x2 - 34, y2 + ph2 / 2 - 42, "Relative Lipid Peroxidation (%)", size=7.8, rotate=90)

    out = OUT_DIR / "fig3_dpufa_ferroptosis_phase_diagram.pdf"
    c.save(out)
    print("Wrote", out)


def make_fig4(fer: Dict):
    """Fig 4: Unified 4-Channel Open-Quantum Biological Deuterium Map (25 ppm -> 50% D2O)."""
    W, H = 680.0, 260.0
    c = PDFCanvas(W, H)

    # Full-width log-x chart comparing all 4 biological channels across 4.5 orders of magnitude of [D]
    x0, y0, pw, ph = 58.0, 44.0, 594.0, 182.0
    lx_min, lx_max = 1.2, 5.8  # 16 ppm to 630,000 ppm
    y_min, y_max = -102.0, 8.0

    def sx(ppm: float) -> float:
        return x0 + pw * (math.log10(max(ppm, 10.0)) - lx_min) / (lx_max - lx_min)

    def sy(pct: float) -> float:
        return y0 + ph * (pct - y_min) / (y_max - y_min)

    # Three physical regimes shaded vertically
    c.set_fill(0.93, 0.96, 1.0); c.set_stroke(0.93, 0.96, 1.0, 0.0)
    c.rect(sx(25.0), y0, sx(150.0) - sx(25.0), ph, fill=True, stroke=False)
    c.set_fill(0.88, 0.97, 0.90); c.set_stroke(0.88, 0.97, 0.90, 0.0)
    c.rect(sx(1.0e5), y0, sx(3.5e5) - sx(1.0e5), ph, fill=True, stroke=False)
    c.set_fill(1.0, 0.93, 0.93); c.set_stroke(1.0, 0.93, 0.93, 0.0)
    c.rect(sx(2.0e5), y0, sx(5.5e5) - sx(2.0e5), ph, fill=True, stroke=False)

    c.set_stroke(0.88, 0.88, 0.88, 0.5)
    for xv, lbl in [(25, "25 ppm"), (150, "150 ppm (VSMOW)"), (1e3, "0.1%"), (1e4, "1%"), (1e5, "10%"), (2e5, "20%"), (5e5, "50% D2O")]:
        c.line(sx(xv), y0, sx(xv), y0 + ph)
        c.set_fill(0.15, 0.15, 0.15)
        c.text(sx(xv), y0 - 12, lbl, size=6.8, align="center")
    for yv in [-100, -75, -50, -25, 0]:
        c.line(x0, sy(yv), x0 + pw, sy(yv))
        c.set_fill(0.15, 0.15, 0.15)
        c.text(x0 - 6, sy(yv) - 2.5, f"{yv:+d}%" if yv != 0 else "0%", size=7.0, align="right")

    # Zero baseline
    c.set_stroke(0.35, 0.35, 0.35, 0.9); c.set_dash("2 2"); c.line(x0, sy(0.0), x0 + pw, sy(0.0)); c.set_dash("")

    ppms = [10.0**(1.3 + 4.42 * i / 120.0) for i in range(121)]
    styles = [
        ((0.10, 0.21, 0.36), "",    2.2, "ATP Synthase c8-Ring (KIE=29.3x)"),
        ((0.14, 0.54, 0.36), "4 2", 2.0, "Bis-Allylic LPO Step (KIE=10.9x)"),
        ((0.54, 0.20, 0.62), "2 2", 2.0, "DNA 5mC-G + Pol 2D (KIE=22.9x)"),
        ((0.77, 0.19, 0.19), "",    1.9, "SLO-1 Lipoxygenase Record (KIE=80x)"),
    ]
    for row, (col, dash, lw, _) in zip(fer["unified_map"], styles):
        kie = row["KIE"]
        r_ref = 1.0 / (1.0 + 150e-6 * (kie - 1.0))
        pts = [(sx(p), sy((1.0 / (1.0 + p * 1e-6 * (kie - 1.0)) / r_ref - 1.0) * 100.0)) for p in ppms]
        c.set_stroke(*col, lw); c.set_dash(dash); c.polyline(pts)

    # Regime banners
    c.set_fill(0.10, 0.34, 0.60)
    c.text(0.5 * (sx(25) + sx(150)), y0 + 18, "Trace DDW Regime", size=6.5, bold=True, align="center")
    c.text(0.5 * (sx(25) + sx(150)), y0 + 8, "(< +1.0% linear shift)", size=6.0, align="center")

    c.set_fill(0.08, 0.44, 0.22)
    c.text(sx(1.1e5), y0 + ph - 14, "Site-Specific D-PUFA", size=6.5, bold=True, align="center")
    c.text(sx(1.1e5), y0 + ph - 23, "Ferroptosis Window", size=6.0, align="center")

    c.set_fill(0.68, 0.14, 0.14)
    c.text(sx(3.6e5), y0 + ph - 14, "Systemic D2O Toxicity", size=6.5, bold=True, align="center")
    c.text(sx(3.6e5), y0 + ph - 23, "(20-50% lethal)", size=6.0, align="center")

    # Legend bottom-left
    lx, ly = x0 + 12, y0 + 46
    c.set_fill(1.0, 1.0, 1.0); c.set_stroke(0.7, 0.7, 0.7, 0.7)
    c.rect(lx, ly, 206, 62, fill=True, stroke=True)
    for idx, (col, dash, lw, lbl) in enumerate(styles):
        yy = ly + 51 - idx * 14
        c.set_stroke(*col, lw); c.set_dash(dash); c.line(lx + 6, yy, lx + 24, yy)
        c.set_fill(0.1, 0.1, 0.1); c.text(lx + 29, yy - 2.3, lbl, size=6.5, bold=(idx in (0, 1)))

    c.set_dash(""); c.set_stroke(0.2, 0.2, 0.2, 0.9); c.rect(x0, y0, pw, ph, fill=False, stroke=True)
    c.set_fill(0.05, 0.05, 0.05)
    c.text(x0 + pw / 2, y0 + ph + 10, "Unified 4-Channel Open-Quantum Biological Deuterium-Response Map (310 K)", size=9.2, bold=True, align="center")
    c.text(x0 + pw / 2, y0 - 27, "Deuterium Concentration [D] (log scale: 25 ppm DDW -> 150 ppm VSMOW -> 50% D2O)", size=8.0, align="center")
    c.text(x0 - 40, y0 + ph / 2 - 44, "Rate Shift vs 150 ppm (%)", size=8.0, rotate=90)

    out = OUT_DIR / "fig4_unified_deuterium_biology_map.pdf"
    c.save(out)
    print("Wrote", out)


def make_fig5(esc: Dict, atp: Dict, rm: Dict):
    """Fig 5: Four Collective/Non-Equilibrium Escape Hatches & Multi-Stage Erlang Loophole."""
    W, H = 612.0, 262.0
    c = PDFCanvas(W, H)
    c.set_fill(1.0, 1.0, 1.0)
    c.rect(0, 0, W, H, fill=True, stroke=False)

    # --- Panel (a): Erlang-m Deadline Tail-Amplification (150 -> 25 ppm survival gain %) ---
    x0, y0, pw, ph = 48.0, 44.0, 240.0, 186.0
    c.set_fill(0.985, 0.99, 0.995)
    c.rect(x0, y0, pw, ph, fill=True, stroke=False)

    m_vals = [1, 2, 3, 4, 5, 6, 8, 10, 20]

    def sx(m_val: float) -> float:
        # Smooth log-ish mapping of m in [1, 20]
        return x0 + pw * (math.log10(m_val) / math.log10(20.0))

    def sy(gain_pct: float) -> float:
        # Linear y from 0 to 60%
        return y0 + ph * (min(max(gain_pct, 0.0), 60.0) / 60.0)

    # Shaded >= 10% Macroscopic Loophole zone
    c.set_fill(0.88, 0.96, 0.90)
    c.rect(x0, sy(10.0), pw, sy(60.0) - sy(10.0), fill=True, stroke=False)

    # Grid lines
    c.set_stroke(0.85, 0.87, 0.90, 0.5)
    c.set_dash("2 2")
    for gv in [10, 20, 30, 40, 50]:
        yy = sy(gv)
        c.line(x0, yy, x0 + pw, yy)
    for mv in [1, 2, 3, 5, 8, 10, 20]:
        xx = sx(mv)
        c.line(xx, y0, xx, y0 + ph)

    # 10% threshold line
    c.set_stroke(0.10, 0.52, 0.24, 1.0)
    c.set_dash("4 2")
    c.line(x0, sy(10.0), x0 + pw, sy(10.0))
    c.set_dash("")

    # Curves from escape_hatches_audit.json
    e10k = esc["hatch_1_giant_complex"]["erlang_1B"]["10000"]
    e100k = esc["hatch_1_giant_complex"]["erlang_1B"]["100000"]

    curves = [
        (e100k, "7.00", (0.10, 0.26, 0.62), "4 2", 1.7, "N=10^5, K=7x (long gene)"),
        (e10k, "10.00", (0.78, 0.14, 0.16), "", 1.8, "N=10^4, K=10x (primary)"),
        (e10k, "7.00", (0.86, 0.48, 0.08), "", 1.5, "N=10^4, K=7x (primary)"),
        (e100k, "5.00", (0.08, 0.52, 0.36), "4 2", 1.4, "N=10^5, K=5x"),
        (e10k, "3.00", (0.45, 0.45, 0.50), "", 1.2, "N=10^4, K=3x / Castro Mg2+"),
    ]
    for grid, k_str, col, dash, lw, _lbl in curves:
        pts = [(sx(m), sy(grid[str(m)][k_str]["gain_150_25_pct"])) for m in m_vals]
        c.set_stroke(*col, lw)
        c.set_dash(dash)
        c.polyline(pts)
        c.set_dash("")
        c.set_fill(*col)
        for px, py in pts:
            if y0 <= py <= y0 + ph:
                c.circle(px, py, 2.0, fill=True, stroke=False)

    # MC verification star/dot at m=10, N=10k, K=10
    mc_g = esc["hatch_1_giant_complex"]["erlang_mc_verify"]["gain_150_25_pct"]
    c.set_fill(1.0, 0.95, 0.2); c.set_stroke(0.1, 0.1, 0.1, 0.9)
    c.circle(sx(10), sy(mc_g), 3.3, fill=True, stroke=True)

    # Callout labels
    c.set_fill(0.08, 0.44, 0.20)
    c.text(x0 + 6, sy(54.0), "Macroscopic Loophole (>=10%)", size=6.6, bold=True)
    c.set_fill(0.55, 0.12, 0.12)
    c.text(sx(1.06), sy(3.0), "m=1 Poisson: 0.01%", size=6.2, bold=True)

    # Legend top-left below banner
    lx, ly = x0 + 6, y0 + 100
    c.set_fill(1.0, 1.0, 1.0); c.set_stroke(0.7, 0.7, 0.7, 0.7)
    c.rect(lx, ly, 134, 62, fill=True, stroke=True)
    for idx, (_g, _k, col, dash, lw, lbl) in enumerate(curves):
        yy = ly + 53 - idx * 11.5
        c.set_stroke(*col, lw); c.set_dash(dash); c.line(lx + 4, yy, lx + 18, yy)
        c.set_dash(""); c.set_fill(0.1, 0.1, 0.1); c.text(lx + 21, yy - 2.2, lbl, size=5.7)

    # Axes & ticks panel (a)
    c.set_stroke(0.2, 0.2, 0.2, 0.9); c.set_dash(""); c.rect(x0, y0, pw, ph, fill=False, stroke=True)
    c.set_fill(0.1, 0.1, 0.1)
    for mv in [1, 2, 3, 5, 8, 10, 20]:
        c.text(sx(mv), y0 - 11, str(mv), size=7.0, align="center")
    for gv in [0, 10, 20, 30, 40, 50, 60]:
        c.text(x0 - 5, sy(gv) - 2.3, f"{gv}%", size=6.8, align="right")
    c.text(x0 + pw / 2, y0 + ph + 10, "(a) Sole Loophole: Multi-Stage Erlang Checkpoint", size=8.3, bold=True, align="center")
    c.text(x0 + pw / 2, y0 - 25, "Irreversible Checkpoint Stages m (log scale)", size=7.5, align="center")
    c.text(x0 - 34, y0 + ph / 2 - 42, "150->25 ppm Survival Gain (%)", size=7.5, rotate=90)

    # --- Panel (b): Master 9-Mechanism Log-Scale Classification (150 -> 25 ppm %) ---
    bx0, by0, bpw, bph = 378.0, 44.0, 218.0, 186.0
    c.set_fill(0.985, 0.99, 0.995)
    c.rect(bx0, by0, bpw, bph, fill=True, stroke=False)

    # Extract exact numbers
    val_spin = esc["hatch_4_nuclear_spin"]["radical_pair_sweeps"][1]["ensemble_150_25_N10_pct"]
    val_m1 = e10k["1"]["10.00"]["gain_150_25_pct"]
    val_serial = next(r["gain_150_25_pct"] for r in esc["hatch_1_giant_complex"]["serial_1A"] if abs(r["K"] - 10.0) < 1e-9)
    val_cardio = esc["hatch_3_covalent_aging"]["open_turnover"][2]["x_D_150ppm"] * 100.0
    val_atp = atp["ddw_150_to_25_gain_openq_upper_pct"]
    val_nhe_frac = (esc["hatch_2_transient_nhe1"]["nhe1_sweeps"][2]["peak_transient_delta_pH"] / 0.10) * 100.0
    val_rirr = next(r["flip_atp_ddw_pct"] for r in rm["smearing_rows"] if abs(r["CV"] - 0.15) < 1e-6)
    val_tasep = next(r["gain_150_25_pct"] for r in esc["hatch_1_giant_complex"]["tasep_1C"] if r["L"] == 20 and abs(r["K"] - 29.3) < 0.1)
    val_erl10k = e10k["10"]["10.00"]["gain_150_25_pct"]
    val_erl100k = e100k["10"]["7.00"]["gain_150_25_pct"]

    bars = [
        ("Erlang m=10, K=7 (100k)", val_erl100k, (0.08, 0.56, 0.28)),
        ("Erlang m=10, K=10 (10k)", val_erl10k, (0.14, 0.66, 0.36)),
        ("TASEP 20-site wire", val_tasep, (0.85, 0.52, 0.10)),
        ("RIRR saddle-node (15%)", val_rirr, (0.82, 0.34, 0.14)),
        ("NHE1 shock (% of 0.1pH)", val_nhe_frac, (0.78, 0.24, 0.18)),
        ("ATP c8-ring (100% H+)", val_atp, (0.76, 0.18, 0.18)),
        ("Cardiolipin aging (%D)", val_cardio, (0.72, 0.16, 0.22)),
        ("Serial 10k-bond (K=10)", val_serial, (0.68, 0.16, 0.26)),
        ("Nuclear spin RP (N=10)", val_spin, (0.62, 0.16, 0.30)),
        ("m=1 Poisson abort", val_m1, (0.55, 0.16, 0.32)),
    ]

    # Log10 x-axis from 1e-2% (-2) to 1e2% (+2)
    def bsx(pct: float) -> float:
        lv = math.log10(max(pct, 0.01))
        return bx0 + bpw * ((lv + 2.0) / 4.0)

    # Shaded >= 10% zone on right
    c.set_fill(0.88, 0.96, 0.90)
    c.rect(bsx(10.0), by0, bx0 + bpw - bsx(10.0), bph, fill=True, stroke=False)

    # Vertical grid lines
    c.set_stroke(0.85, 0.87, 0.90, 0.5); c.set_dash("2 2")
    for tv in [0.01, 0.1, 1.0, 10.0, 100.0]:
        c.line(bsx(tv), by0, bsx(tv), by0 + bph)
    c.set_stroke(0.10, 0.52, 0.24, 1.0); c.set_dash("4 2")
    c.line(bsx(10.0), by0, bsx(10.0), by0 + bph)
    c.set_dash("")

    n_b = len(bars)
    row_h = bph / n_b
    for idx, (lbl, val, col) in enumerate(bars):
        cy = by0 + bph - (idx + 0.5) * row_h
        bh = row_h * 0.60
        x_end = bsx(val)
        c.set_fill(*col)
        c.rect(bx0, cy - bh / 2, max(x_end - bx0, 1.5), bh, fill=True, stroke=False)
        c.set_fill(0.12, 0.12, 0.12)
        c.text(bx0 - 4, cy - 2.3, lbl, size=6.0, bold=(idx < 2), align="right")
        val_txt = f"{val:.1f}%" if val >= 1.0 else (f"{val:.2f}%" if val >= 0.1 else f"{val:.3f}%")
        c.text(min(x_end + 3, bx0 + bpw - 24), cy - 2.3, val_txt, size=5.8, bold=(idx < 2))

    c.set_stroke(0.2, 0.2, 0.2, 0.9); c.rect(bx0, by0, bpw, bph, fill=False, stroke=True)
    c.set_fill(0.1, 0.1, 0.1)
    for tv, tlbl in [(0.01, "0.01%"), (0.1, "0.1%"), (1.0, "1%"), (10.0, "10%"), (100.0, "100%")]:
        c.text(bsx(tv), by0 - 11, tlbl, size=6.8, align="center")
    c.text(bx0 + bpw / 2, by0 + bph + 10, "(b) Master Classification of 150->25 ppm Routes", size=8.3, bold=True, align="center")
    c.text(bx0 + bpw / 2, by0 - 25, "Predicted Macroscopic Response (%, log scale)", size=7.5, align="center")

    out = OUT_DIR / "fig5_escape_hatches_and_erlang_theorem.pdf"
    c.save(out)
    print("Wrote", out)


def make_fig6(a549: Dict):
    """Fig 6: Empirical A549 40/80/150/300 ppm NanoString Length-Scaling & HK6 Audit."""
    recs = a549["records_102"]
    W, H = 612.0, 268.0
    c = PDFCanvas(W, H)
    c.set_fill(1.0, 1.0, 1.0)
    c.rect(0, 0, W, H, fill=True, stroke=False)

    # Panel (a): log2(FC) vs log10(genomic_bp)
    x0, y0, pw, ph = 48.0, 44.0, 265.0, 190.0
    c.set_fill(0.985, 0.99, 0.995)
    c.rect(x0, y0, pw, ph, fill=True, stroke=False)

    def sx(bp: float) -> float:
        return x0 + pw * ((math.log10(bp) - 3.3) / 2.7)

    def sy(l2: float) -> float:
        return y0 + ph * ((min(max(l2, -1.1), 1.2) + 1.1) / 2.3)

    c.set_stroke(0.86, 0.88, 0.91, 0.5); c.set_dash("2 2")
    for lv in [-1.0, -0.5, 0.5, 1.0]:
        c.line(x0, sy(lv), x0 + pw, sy(lv))
    for bp in [3e3, 1e4, 3e4, 1e5, 3e5, 1e6]:
        c.line(sx(bp), y0, sx(bp), y0 + ph)
    c.set_stroke(0.35, 0.35, 0.35, 0.8); c.set_dash("")
    c.line(x0, sy(0.0), x0 + pw, sy(0.0))

    # Erlang K=7, m=10 predicted 40 ppm curve
    erl_pts = []
    for k_i in range(60):
        lv = 3.4 + (5.9 - 3.4) * k_i / 59.0
        N = 10.0 ** lv
        p_H = 0.10 / N
        xm = p_H ** (-0.1) - 1.0
        p_D = (1.0 + xm / 7.0) ** (-10.0)
        dlnS = N * (150e-6 - 40e-6) * (p_D - p_H)
        erl_pts.append((sx(N), sy(dlnS / math.log(2.0))))
    c.set_stroke(0.08, 0.56, 0.24, 1.8); c.set_dash("4 2")
    c.polyline(erl_pts)
    c.set_dash("")

    for x in recs:
        px = sx(x["genomic_bp"])
        c.set_fill(0.84, 0.22, 0.20)
        c.circle(px, sy(math.log2(x["rel_300"])), 1.9, fill=True, stroke=False)
        c.set_fill(0.14, 0.38, 0.78)
        c.circle(px, sy(math.log2(x["rel_40"])), 1.9, fill=True, stroke=False)
        c.set_fill(0.85, 0.58, 0.10)
        c.circle(px, sy(math.log2(x["rel_80"])), 1.4, fill=True, stroke=False)

    for gname in ("CEBPA", "IL6", "ABCB1", "PTPRG"):
        x = next(r for r in recs if r["gene"] == gname)
        px = sx(x["genomic_bp"])
        c.set_fill(0.12, 0.12, 0.12)
        if gname == "ABCB1":
            c.text(px - 2, sy(math.log2(x["rel_80"])) - 9, "ABCB1 (211kb, 80ppm)", size=5.5, bold=True, align="center")
        elif gname == "IL6":
            c.text(px + 3, sy(math.log2(x["rel_300"])) + 4, "IL6 (6.1kb)", size=5.5, bold=True)
        elif gname == "CEBPA":
            c.text(px + 2, sy(math.log2(x["rel_40"])) - 9, "CEBPA (2.6kb)", size=5.5)
        elif gname == "PTPRG":
            c.text(px - 2, sy(math.log2(x["rel_40"])) - 9, "PTPRG (736kb)", size=5.5, align="right")

    lx, ly = x0 + 5, y0 + ph - 52
    c.set_fill(1.0, 1.0, 1.0); c.set_stroke(0.7, 0.7, 0.7, 0.7)
    c.rect(lx, ly, 152, 47, fill=True, stroke=True)
    leg = [
        ((0.08, 0.56, 0.24), "4 2", "Erlang K=7, m=10 (40 ppm pred.)"),
        ((0.84, 0.22, 0.20), None, "300 ppm raw (101/102 UP, med +43%)"),
        ((0.14, 0.38, 0.78), None, "40 ppm raw (r=-0.045, p=0.65)"),
        ((0.85, 0.58, 0.10), None, "80 ppm raw (r=+0.012, p=0.91)"),
    ]
    for i, (col, dash, lbl) in enumerate(leg):
        yy = ly + 39 - i * 10.5
        if dash:
            c.set_stroke(*col, 1.5); c.set_dash(dash); c.line(lx + 4, yy, lx + 16, yy); c.set_dash("")
        else:
            c.set_fill(*col); c.circle(lx + 10, yy, 2.2, fill=True, stroke=False)
        c.set_fill(0.1, 0.1, 0.1); c.text(lx + 19, yy - 2.2, lbl, size=5.4)

    c.set_stroke(0.2, 0.2, 0.2, 0.9); c.rect(x0, y0, pw, ph, fill=False, stroke=True)
    c.set_fill(0.1, 0.1, 0.1)
    for bp, lbl in [(3e3, "3kb"), (1e4, "10kb"), (3e4, "30kb"), (1e5, "100kb"), (3e5, "300kb"), (1e6, "1Mb")]:
        c.text(sx(bp), y0 - 11, lbl, size=6.6, align="center")
    for lv in [-1.0, -0.5, 0.0, 0.5, 1.0]:
        c.text(x0 - 4, sy(lv) - 2.3, f"{lv:+.1f}", size=6.6, align="right")
    c.text(x0 + pw / 2, y0 + ph + 10, "(a) A549 Fold-Change vs. Genomic Length (102 Genes)", size=8.2, bold=True, align="center")
    c.text(x0 + pw / 2, y0 - 25, "Canonical GRCh38 Genomic Length (bp, log scale)", size=7.4, align="center")
    c.text(x0 - 34, y0 + ph / 2 - 36, "log2(Fold Change vs 150 ppm)", size=7.4, rotate=90)

    # Panel (b): Raw vs Official NanoString HK6 Normalization
    bx0, by0, bpw, bph = 368.0, 44.0, 228.0, 190.0
    c.set_fill(0.985, 0.99, 0.995)
    c.rect(bx0, by0, bpw, bph, fill=True, stroke=False)

    def bsy(fc: float) -> float:
        return by0 + bph * ((min(max(fc, 0.5), 1.8) - 0.5) / 1.3)

    c.set_stroke(0.86, 0.88, 0.91, 0.5); c.set_dash("2 2")
    for gv in [0.6, 0.8, 1.2, 1.4, 1.6]:
        c.line(bx0, bsy(gv), bx0 + bpw, bsy(gv))
    c.set_stroke(0.75, 0.25, 0.25, 0.7); c.set_dash("3 2")
    c.line(bx0, bsy(1.5), bx0 + bpw, bsy(1.5))
    c.line(bx0, bsy(1.0 / 1.5), bx0 + bpw, bsy(1.0 / 1.5))
    c.set_stroke(0.25, 0.25, 0.25, 0.9); c.set_dash("")
    c.line(bx0, bsy(1.0), bx0 + bpw, bsy(1.0))

    def pct_vals(vals: List[float], ps: List[float]) -> List[float]:
        s = sorted(vals)
        n = len(s)
        out_p = []
        for p in ps:
            idx = (n - 1) * p / 100.0
            lo = int(math.floor(idx))
            hi = min(lo + 1, n - 1)
            frac = idx - lo
            out_p.append(s[lo] * (1.0 - frac) + s[hi] * frac)
        return out_p

    groups = [
        ("40 ppm\nRaw", [x["rel_40"] for x in recs], (0.72, 0.78, 0.88), (0.18, 0.36, 0.68), "2/102"),
        ("40 ppm\nHK6", [x["hk6_40"] for x in recs], (0.78, 0.92, 0.82), (0.10, 0.50, 0.24), "0/102"),
        ("80 ppm\nRaw", [x["rel_80"] for x in recs], (0.94, 0.84, 0.68), (0.76, 0.46, 0.08), "1/102"),
        ("80 ppm\nHK6", [x["hk6_80"] for x in recs], (0.78, 0.92, 0.82), (0.10, 0.50, 0.24), "1/102"),
        ("300 ppm\nRaw", [x["rel_300"] for x in recs], (0.95, 0.74, 0.74), (0.78, 0.16, 0.16), "41/102"),
        ("300 ppm\nHK6", [x["hk6_300"] for x in recs], (0.78, 0.92, 0.82), (0.10, 0.50, 0.24), "1/102"),
    ]
    xs = [bx0 + 22, bx0 + 50, bx0 + 96, bx0 + 124, bx0 + 170, bx0 + 198]
    for cx, (lbl, vals, fcol, scol, cnt_lbl) in zip(xs, groups):
        q10, q25, q50, q75, q90 = pct_vals(vals, [10, 25, 50, 75, 90])
        c.set_stroke(*scol, 1.1)
        c.line(cx, bsy(q10), cx, bsy(q90))
        c.line(cx - 5, bsy(q10), cx + 5, bsy(q10))
        c.line(cx - 5, bsy(q90), cx + 5, bsy(q90))
        c.set_fill(*fcol); c.set_stroke(*scol, 1.2)
        c.rect(cx - 9, bsy(q25), 18, bsy(q75) - bsy(q25), fill=True, stroke=True)
        c.set_stroke(*scol, 2.0)
        c.line(cx - 9, bsy(q50), cx + 9, bsy(q50))
        c.set_fill(*scol)
        c.text(cx, bsy(q90) + 5, cnt_lbl, size=5.6, bold=True, align="center")
        l1, l2 = lbl.split("\n")
        c.set_fill(0.1, 0.1, 0.1)
        c.text(cx, by0 - 10, l1, size=5.8, align="center")
        c.text(cx, by0 - 18, l2, size=5.8, bold=(l2 == "HK6"), align="center")

    c.set_fill(0.55, 0.10, 0.10)
    c.text(bx0 + 170, bsy(1.73), "HK6: +45%", size=5.8, bold=True, align="center")
    c.set_fill(0.08, 0.44, 0.20)
    c.text(bx0 + 6, bsy(1.52), "1.5x threshold", size=5.5, bold=True)
    c.text(bx0 + 6, bsy(0.61), "0.67x threshold", size=5.5, bold=True)

    c.set_stroke(0.2, 0.2, 0.2, 0.9); c.rect(bx0, by0, bpw, bph, fill=False, stroke=True)
    c.set_fill(0.1, 0.1, 0.1)
    for gv in [0.6, 0.8, 1.0, 1.2, 1.4, 1.6, 1.8]:
        c.text(bx0 - 4, bsy(gv) - 2.3, f"{gv:.1f}", size=6.6, align="right")
    c.text(bx0 + bpw / 2, by0 + bph + 10, "(b) Raw vs. Official NanoString HK6 Normalization", size=8.2, bold=True, align="center")
    c.text(bx0 + bpw / 2, by0 - 28, "Condition (Raw Counts vs. HK6-Normalized; labels = >=1.5x)", size=6.6, align="center")
    c.text(bx0 - 32, by0 + bph / 2 - 36, "Relative Fold Change vs 150 ppm", size=7.4, rotate=90)

    out = OUT_DIR / "fig6_a549_nanostring_empirical_audit.pdf"
    c.save(out)
    print("Wrote", out)


if __name__ == "__main__":
    atp = json.loads((RES_DIR / "atp_mito_nogo_audit.json").read_text(encoding="utf-8"))
    rm = json.loads((RES_DIR / "rirr_metabolomics_audit.json").read_text(encoding="utf-8"))
    fer = json.loads((RES_DIR / "ferroptosis_unified_audit.json").read_text(encoding="utf-8"))
    esc = json.loads((RES_DIR / "escape_hatches_audit.json").read_text(encoding="utf-8"))
    a549 = json.loads((RES_DIR / "a549_empirical_audit.json").read_text(encoding="utf-8"))
    make_fig1(atp)
    make_fig2(rm)
    make_fig3(fer)
    make_fig4(fer)
    make_fig5(esc, atp, rm)
    make_fig6(a549)
    print("All 6 Paper XIV vector PDF figures generated cleanly.")
