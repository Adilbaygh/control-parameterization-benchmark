"""Draw every figure of the manuscript from the files in ../results.

    python make_figures.py

Nothing is typed in: each panel is read from ``results/*.csv`` or
``results/trajectories.npz``, both written by ``run_experiments.py``.

Figure geometry follows the ICAIIT template: the text block is 158 mm wide
(two 75 mm columns with an 8 mm gutter), so a single-column figure is drawn
at 75 mm and a full-width figure at 158 mm, and neither is rescaled in Word.

Identity is never carried by colour alone: every series has its own line
style and marker as well, so the figures survive greyscale printing and
colour-vision deficiency.  The three-colour palette passes the lightness,
chroma, CVD-separation and contrast checks.
"""

from __future__ import annotations

import csv
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

RESULTS = Path(__file__).resolve().parent.parent / "results"
FIGURES = Path(__file__).resolve().parent.parent / "figures"
FIGURES.mkdir(parents=True, exist_ok=True)

MM = 1.0 / 25.4
COL = 75 * MM       # one column
FULL = 158 * MM     # the full text block

STYLE = {
    "SLCP": {"color": "#3465A4", "ls": "-", "marker": "o", "label": "SLCP (Legendre)"},
    "PWC": {"color": "#D55E00", "ls": "--", "marker": "s", "label": "PWC (piecewise-constant)"},
    "PWL": {"color": "#8E63A8", "ls": "-.", "marker": "^", "label": "PWL (piecewise-linear)"},
}
REF = {"color": "#333333", "ls": (0, (4, 2)), "label": "exact"}

plt.rcParams.update({
    "font.family": "DejaVu Sans",
    "font.size": 8,
    "axes.labelsize": 8,
    "axes.titlesize": 8,
    "legend.fontsize": 7,
    "xtick.labelsize": 7,
    "ytick.labelsize": 7,
    "axes.linewidth": 0.6,
    "lines.linewidth": 1.2,
    "lines.markersize": 3.5,
    "grid.linewidth": 0.4,
    "grid.alpha": 0.35,
    "savefig.dpi": 400,
    "savefig.bbox": "tight",
    "savefig.pad_inches": 0.02,
    "figure.facecolor": "white",
})


def read_csv(name):
    with open(RESULTS / name, newline="", encoding="utf-8") as fh:
        rows = list(csv.DictReader(fh))
    for r in rows:
        for k, v in list(r.items()):
            if k in ("problem", "scheme"):
                continue
            try:
                r[k] = float(v)
            except (TypeError, ValueError):
                r[k] = float("nan")
    return rows


def series(rows, scheme, xkey, ykey):
    sel = sorted((r for r in rows if r["scheme"] == scheme), key=lambda r: r[xkey])
    return np.array([r[xkey] for r in sel]), np.array([r[ykey] for r in sel])


def tidy(ax, xlabel, ylabel, logx=False, logy=False, legend=True):
    ax.set_xlabel(xlabel)
    ax.set_ylabel(ylabel)
    if logx:
        ax.set_xscale("log")
    if logy:
        ax.set_yscale("log")
    ax.grid(True, which="both", linestyle=":")
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    if legend:
        ax.legend(frameon=False, handlelength=2.4, loc=legend if isinstance(legend, str) else "best")


def panels(axes):
    """Label the parts of a multi-part figure (a), (b), ... above each axes.

    The proceedings require a figure with more than one part to carry the
    labels in the artwork itself, so that the text can name Figure 2a rather
    than "the left panel"; the caption and the running text of the paper use
    the same letters.
    """
    for ax, letter in zip(np.atleast_1d(axes).ravel(), "abcdefgh"):
        ax.set_title(f"({letter})", loc="left", fontsize=8, pad=4.0)


# ---------------------------------------------------------------------------
def fig1_p1_trajectories(tr):
    fig, axes = plt.subplots(1, 2, figsize=(FULL, 0.319 * FULL))
    t = tr["P1_LQR_SLCP_t"]
    axes[0].plot(t, tr["P1_LQR_exact_u"], color=REF["color"], ls=REF["ls"], label="exact")
    axes[1].plot(t, tr["P1_LQR_exact_x"][:, 0], color=REF["color"], ls=REF["ls"], label="exact")
    for key in ("SLCP", "PWC", "PWL"):
        st = STYLE[key]
        axes[0].plot(tr[f"P1_LQR_{key}_t"], tr[f"P1_LQR_{key}_u"],
                     color=st["color"], ls=st["ls"], label=st["label"])
        axes[1].plot(tr[f"P1_LQR_{key}_t"], tr[f"P1_LQR_{key}_x"][:, 0],
                     color=st["color"], ls=st["ls"], label=st["label"])
    tidy(axes[0], "$t$", "$u(t)$")
    tidy(axes[1], "$t$", "$x(t)$", legend=False)
    panels(axes)
    fig.savefig(FIGURES / "fig1_p1_trajectories.png")
    plt.close(fig)


def fig2_p1_convergence(rows):
    fig, ax = plt.subplots(figsize=(COL, 0.78 * COL))
    for key in ("SLCP", "PWC", "PWL"):
        n, e = series(rows, key, "n_params", "err_cost")
        st = STYLE[key]
        ax.plot(n, np.maximum(e, 1e-16), color=st["color"], ls=st["ls"],
                marker=st["marker"], label=st["label"])
    # The objective gap, not the control error: J is stationary at the optimum,
    # so a control that converges at order p gives an objective gap of order 2p.
    n = np.array([4.0, 32.0])
    ax.plot(n, 6e-3 * (n / 4.0) ** -2.0, color="#888888", ls=":", lw=0.8)
    ax.plot(n, 4e-6 * (n / 4.0) ** -4.0, color="#888888", ls=":", lw=0.8)
    ax.text(4.15, 8.0e-3, r"$\mathcal{O}(N^{-2})$", color="#666666", fontsize=6.5)
    ax.text(4.15, 5.4e-6, r"$\mathcal{O}(N^{-4})$", color="#666666", fontsize=6.5)
    tidy(ax, "decision variables $N$", r"$|J-J^{*}|$", logx=True, logy=True)
    ax.set_xticks([2, 4, 8, 16, 32])
    ax.set_xticklabels(["2", "4", "8", "16", "32"])
    ax.minorticks_off()
    fig.savefig(FIGURES / "fig2_p1_convergence.png")
    plt.close(fig)


def fig3_p2(rows, tr):
    fig, axes = plt.subplots(1, 2, figsize=(FULL, 0.319 * FULL))
    t = tr["P2_MinTime_SLCP_t"]
    axes[0].plot(t, tr["P2_MinTime_exact_u"], color=REF["color"], ls=REF["ls"], label="exact")
    for key in ("SLCP", "PWC", "PWL"):
        st = STYLE[key]
        axes[0].plot(tr[f"P2_MinTime_{key}_t"], tr[f"P2_MinTime_{key}_u"],
                     color=st["color"], ls=st["ls"], label=st["label"])
    axes[0].set_ylim(-1.45, 2.05)
    tidy(axes[0], "$t$", "$u(t)$", legend="upper left")

    for key in ("SLCP", "PWC", "PWL"):
        n, e = series(rows, key, "n_params", "err_horizon")
        st = STYLE[key]
        axes[1].plot(n, np.maximum(e, 1e-16), color=st["color"], ls=st["ls"],
                     marker=st["marker"], label=st["label"])
    tidy(axes[1], "decision variables $N$", r"$|T-T^{*}|$", logx=True, logy=True, legend=False)
    axes[1].set_xticks([2, 4, 8, 16, 32])
    axes[1].set_xticklabels(["2", "4", "8", "16", "32"])
    axes[1].minorticks_off()
    panels(axes)
    fig.savefig(FIGURES / "fig3_p2_bangbang.png")
    plt.close(fig)


def fig4_p3(rows, tr, du_bound):
    fig, axes = plt.subplots(1, 2, figsize=(FULL, 0.337 * FULL))
    for key in ("SLCP", "PWC", "PWL"):
        st = STYLE[key]
        axes[0].plot(tr[f"P3_DelayedIntegrator_{key}_t"], tr[f"P3_DelayedIntegrator_{key}_u"],
                     color=st["color"], ls=st["ls"], label=st["label"])
    tidy(axes[0], "$t$", "$u(t)$")

    for key in ("SLCP", "PWL"):
        k = f"P3_DelayedIntegrator_{key}_du"
        if k not in tr:
            continue
        st = STYLE[key]
        axes[1].plot(tr[f"P3_DelayedIntegrator_{key}_t"], tr[k],
                     color=st["color"], ls=st["ls"], label=st["label"])
    for sgn in (+1, -1):
        axes[1].axhline(sgn * du_bound, color="#333333", ls=(0, (4, 2)), lw=0.8,
                        label="rate limit $\\pm R$" if sgn > 0 else None)
    tidy(axes[1], "$t$", r"$\dot u(t)$")

    # inset: the excursion of the Legendre control beyond the rate limit
    t = tr["P3_DelayedIntegrator_SLCP_t"]
    du = tr["P3_DelayedIntegrator_SLCP_du"]
    j = int(np.argmin(du))
    lo, hi = max(t[j] - 0.6, t[0]), min(t[j] + 0.6, t[-1])
    ins = axes[1].inset_axes([0.09, 0.10, 0.36, 0.34])
    m = (t >= lo) & (t <= hi)
    ins.plot(t[m], du[m], color=STYLE["SLCP"]["color"], ls=STYLE["SLCP"]["ls"])
    dul = tr.get("P3_DelayedIntegrator_PWL_du")
    if dul is not None:
        # each scheme carries its own grid: the integrator splits the interval
        # at the breakpoints of the basis, so the two are no longer the same
        # length and the window has to be taken on each one separately
        tl = tr["P3_DelayedIntegrator_PWL_t"]
        ml = (tl >= lo) & (tl <= hi)
        ins.plot(tl[ml], dul[ml], color=STYLE["PWL"]["color"], ls=STYLE["PWL"]["ls"])
    ins.axhline(-du_bound, color="#333333", ls=(0, (4, 2)), lw=0.8)
    ins.set_xlim(lo, hi)
    span = max(abs(float(du[j])) - du_bound, 1e-4)
    ins.set_ylim(-du_bound - 2.2 * span, -du_bound + 2.2 * span)
    ins.tick_params(labelsize=5.5, length=2, pad=1)
    ins.grid(True, linestyle=":", linewidth=0.3, alpha=0.4)
    for sp in ins.spines.values():
        sp.set_linewidth(0.5)
    panels(axes)
    fig.savefig(FIGURES / "fig4_p3_rate.png")
    plt.close(fig)


def fig5_p3_node_sweep(rows, du_bound):
    """Does imposing the constraint at more nodes remove the excursion?

    Both axes carry their unit and their scale, and a second vertical axis
    repeats the violation as a percentage of the bound, so the figure can be
    read without the caption (ICAIIT review 2026, reviewer 1, point 5).

    The figure is drawn narrower than one column because the axis labels are
    outside the axes box: with ``bbox_inches="tight"`` the saved image then
    comes out at 75 mm, the column width, and is not rescaled in Word.
    """
    fig, ax = plt.subplots(figsize=(57.2 * MM, 0.80 * 57.2 * MM))
    marks = {16: "o", 24: "s", 32: "^"}
    shades = {16: "#7FA8D8", 24: "#3465A4", 32: "#1E3F6B"}
    for M in sorted({int(r["M"]) for r in rows}):
        sel = sorted((r for r in rows if int(r["M"]) == M), key=lambda r: r["Q"])
        q = np.array([r["Q"] for r in sel])
        v = np.array([r["rate_violation"] for r in sel])
        if np.all(v < 1e-12):
            continue          # no excursion at this order; round-off, see caption
        ax.plot(q, np.maximum(v, 1e-16), color=shades[M], ls="-",
                marker=marks[M], label=f"$M={M}$")
    q = np.array([50.0, 1100.0])
    ax.plot(q, 2e-1 * (q / 50.0) ** -2.0, color="#888888", ls=":", lw=0.8)
    ax.text(430, 2.6e-3, r"$\mathcal{O}(Q^{-2})$", color="#666666", fontsize=6.5)
    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.set_xlabel("constraint nodes $Q$ (count, log scale)")
    ax.set_ylabel("$\\max|\\dot u|-R$ (control units\nper unit time, log scale)")
    ax.grid(True, which="both", linestyle=":")
    ax.spines["top"].set_visible(False)
    ax.legend(frameon=False, handlelength=2.0, loc="upper right")
    lo, hi = ax.get_ylim()
    rax = ax.twinx()
    rax.set_yscale("log")
    rax.set_ylim(lo * 100 / du_bound, hi * 100 / du_bound)
    rax.set_ylabel(f"% of the bound $R={du_bound:g}$ (log scale)")
    rax.tick_params(labelsize=7)
    rax.spines["top"].set_visible(False)
    fig.savefig(FIGURES / "fig5_p3_node_sweep.png")
    plt.close(fig)


def main():
    tr = dict(np.load(RESULTS / "trajectories.npz"))
    rows1 = read_csv("p1_convergence.csv")
    rows2 = read_csv("p2_convergence.csv")
    rows3 = read_csv("p3_convergence.csv")

    import problems as P
    du_bound = P.P3_DelayedIntegrator().du_bound

    fig1_p1_trajectories(tr)
    fig2_p1_convergence(rows1)
    fig3_p2(rows2, tr)
    fig4_p3(rows3, tr, du_bound)
    try:
        rows5 = read_csv("p3_node_sweep.csv")
    except FileNotFoundError:
        rows5 = []
    if rows5:
        fig5_p3_node_sweep(rows5, du_bound)
    print(f"figures written to {FIGURES}")
    for p in sorted(FIGURES.glob("*.png")):
        print("  ", p.name)


if __name__ == "__main__":
    main()
