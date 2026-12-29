"""Figures for the sensitivity sweeps (matplotlib, Agg backend)."""

from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

# Okabe-Ito colour-blind-safe palette, one fixed colour per method.
STYLE = {
    "rank_risk":            ("#999999", "-",  "Rank by risk (migrate only)"),
    "europol_style":        ("#CC79A7", "-",  "Europol-style (migrate only)"),
    "cost_of_delay":        ("#E69F00", "-",  "Cost of delay, Smith's rule (migrate only)"),
    "migrate_only_optimal": ("#0072B2", "--", "Exact optimum, migrate only"),
    "greedy_action":        ("#009E73", ":",  "Action-aware greedy"),
    "optimizer":            ("#D55E00", "-",  "Action-aware optimizer (exact)"),
}
TITLES = {
    "budget_fraction": ("Budget (share of full-migration cost)", "Budget"),
    "blocked_share": ("Vendor-blocked share of assets", "Vendor-blocked share"),
    "arrival_shift": ("Shift of quantum-arrival dates (years)", "Arrival date"),
    "effectiveness_scale": ("Effectiveness scale of non-migrate actions", "Action effectiveness"),
    "vendor_delay": ("Extra vendor delay (years)", "Vendor delay"),
    "retention_factor": ("Retention lifetime factor (lower = stronger)", "Retention strength"),
}


def plot_sweep(summary, experiment, path):
    modes = ["delayed"] if experiment == "vendor_delay" else ["blocked", "delayed"]
    fig, axes = plt.subplots(1, len(modes), figsize=(5.6 * len(modes), 4.2),
                             sharey=True, squeeze=False)
    for ax, mode in zip(axes[0], modes):
        for method, (color, ls, label) in STYLE.items():
            pts = sorted(
                (r["value"], r["mean_relative_exposure"], r["sd_relative_exposure"])
                for r in summary
                if r["experiment"] == experiment and r["vendor_mode"] == mode
                and r["method"] == method)
            if not pts:
                continue
            x, y, sd = zip(*pts)
            ax.plot(x, y, color=color, linestyle=ls, marker="o", ms=3, label=label)
            ax.fill_between(x, [a - b for a, b in zip(y, sd)],
                            [a + b for a, b in zip(y, sd)], color=color, alpha=0.12)
        ax.set_title(f"vendor-dependent actions: {mode}", fontsize=10)
        ax.set_xlabel(TITLES[experiment][0])
        ax.grid(alpha=0.3)
        ax.set_ylim(bottom=0)
    axes[0][0].set_ylabel("Residual exposure (share of do-nothing)")
    handles, labels = axes[0][0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="lower center", ncol=2, fontsize=8, frameon=False)
    fig.suptitle(f"{TITLES[experiment][1]} sweep (synthetic inventories, mean ± sd over seeds)",
                 fontsize=11)
    fig.tight_layout(rect=(0, 0.14, 1, 0.95))
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path, dpi=150)
    plt.close(fig)
