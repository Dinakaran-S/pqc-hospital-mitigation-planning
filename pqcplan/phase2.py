"""Phase 2: stress the central claim.

Central claim: "Under stated assumptions, actions beyond migration reduce
modelled exposure only above a certain effectiveness; we map where that
advantage disappears."

Because the optimizer's menu contains migration, its exposure can never exceed
the best migrate-only plan's. The claim is therefore about *how large* the
lead is. We call the claim "holding" in a draw if the lead (best migrate-only
exposure minus optimizer exposure, both relative to doing nothing) is at least
MATERIAL = 0.02, and report 0.0 and 0.05 as well. MATERIAL is a convention
fixed before running, not tuned.

Everything is synthetic. The parameter ranges below are deliberately wide and
are our assumption, not elicited values.
"""
import math
from dataclasses import replace

import numpy as np

from . import model
from .inventory import CATEGORIES
from .model import (Asset, ModelOptions, VendorPolicy, full_migration_cost, make_problem,
                    shift_scenarios, SCENARIOS)
from .planners import MIGRATE_ACTIONS, restrict, solve_exact
from .registry import default_actions

MATERIAL = 0.02

# name: (low, high, scale)  scale "lin" or "log". Ranges are assumptions.
RANGES = {
    "eff_compensate_x": (0.2, 1.2, "lin"),      # times 0.5, capped at 1
    "eff_hybridize_x": (0.3, 1.1, "lin"),       # times 0.9, capped at 1
    "cost_compensate_x": (0.5, 2.0, "log"),
    "cost_hybridize_x": (0.5, 2.0, "log"),
    "cost_retain_x": (0.5, 2.0, "log"),
    "delay_x": (0.5, 2.0, "log"),               # all action delays
    "retention_factor": (0.1, 0.9, "lin"),
    "arrival_shift": (-6.0, 10.0, "lin"),
    "blocked_share": (0.0, 0.6, "lin"),
    "vendor_delay": (1.0, 8.0, "lin"),
    "budget_fraction": (0.05, 0.6, "log"),
    "transit_scale": (0.5, 1.3, "lin"),         # times each category's in-transit share, capped at 1
    "sig_equivalent_years": (1.0, 20.0, "log"),
    "life_scale": (0.5, 2.0, "log"),            # generator structure
    "weight_sigma": (0.2, 0.9, "lin"),          # generator structure
    "complexity_shift": (-1.0, 1.0, "lin"),     # generator structure, rounded
    "mix_concentration": (1.0, 20.0, "log"),    # generator structure: Dirichlet around base mix
}
CATEGORICAL = {"vendor_mode": ("blocked", "delayed"), "window": ("before_arrival", "all")}


def latin_hypercube(n, dims, rng):
    u = np.empty((n, dims))
    for j in range(dims):
        u[:, j] = (rng.permutation(n) + rng.uniform(size=n)) / n
    return u


def draw_parameters(n, seed=0):
    rng = np.random.default_rng(seed)
    names = list(RANGES) + list(CATEGORICAL)
    u = latin_hypercube(n, len(names), rng)
    draws = []
    for i in range(n):
        d, unit = {}, {}
        for j, name in enumerate(names):
            x = u[i, j]
            if name in RANGES:
                lo, hi, sc = RANGES[name]
                d[name] = float(math.exp(math.log(lo) + x * (math.log(hi) - math.log(lo))) if sc == "log"
                                else lo + x * (hi - lo))
                unit[name] = x
            else:
                opts = CATEGORICAL[name]
                d[name] = opts[min(len(opts) - 1, int(x * len(opts)))]
                unit[name] = float(opts.index(d[name]))
        d["_unit"] = unit
        draws.append(d)
    return draws


def structured_inventory(n_assets, seed, p):
    """Sensitivity generator (NOT the benchmark generator): varies the category
    mix, lifetime scale, weight spread and complexity level."""
    rng = np.random.default_rng(seed)
    names = list(CATEGORIES)
    base = np.array([CATEGORIES[k][1] for k in names], float)
    base /= base.sum()
    mix = rng.dirichlet(base * p["mix_concentration"] * len(names))
    picks = rng.choice(len(names), size=n_assets, p=mix)
    life_noise = rng.uniform(0.7, 1.3, n_assets)
    weight_noise = rng.lognormal(0.0, p["weight_sigma"], n_assets)
    cx_noise = rng.integers(-1, 2, n_assets)
    u = rng.uniform(0.01, 1.0, n_assets)
    shift = int(round(p["complexity_shift"]))
    drafts = []
    for i, k in enumerate(picks):
        name = names[k]
        role, _, life, weight, cx, prop, floor = CATEGORIES[name]
        life_i = round(life * p["life_scale"] * life_noise[i], 1)
        drafts.append(dict(id=f"A{i:03d}", cat=name, role=role, life=life_i,
                           weight=round(weight * weight_noise[i], 2),
                           cx=int(min(5, max(1, cx + cx_noise[i] + shift))),
                           floor=float(min(floor, life_i)), score=u[i] / prop))
    n_blocked = int(round(p["blocked_share"] * n_assets))
    blocked = {d["id"] for d in sorted(drafts, key=lambda d: d["score"])[:n_blocked]}
    return [Asset(d["id"], d["cat"], d["role"], d["life"], d["weight"], d["cx"], d["id"] in blocked, d["floor"])
            for d in drafts]


def build_actions(p):
    out = []
    for a in default_actions():
        if a.cost_factor == 0:
            out.append(a)
            continue
        eff, cost, lf = a.effectiveness, a.cost_factor, a.lifetime_factor
        if a.name == "compensate":
            eff, cost = min(1.0, eff * p["eff_compensate_x"]), cost * p["cost_compensate_x"]
        elif a.name == "hybridize":
            eff, cost = min(1.0, eff * p["eff_hybridize_x"]), cost * p["cost_hybridize_x"]
        elif a.name.startswith("retain"):
            lf = p["retention_factor"]
            if a.name == "retain":
                cost *= p["cost_retain_x"]
        out.append(replace(a, effectiveness=eff, cost_factor=cost, lifetime_factor=lf,
                           delay_years=a.delay_years * p["delay_x"]))
    return tuple(out)


def run_draw(p, inv_seed, n_assets=60):
    """One parameter draw. Returns relative exposures and the lead."""
    old_t, old_s = dict(model.TRANSIT_SHARE), model.SIG_EQUIVALENT_YEARS
    try:
        model.TRANSIT_SHARE = {k: min(1.0, v * p["transit_scale"]) for k, v in old_t.items()}
        model.SIG_EQUIVALENT_YEARS = p["sig_equivalent_years"]
        assets = structured_inventory(n_assets, inv_seed, p)
        scen = shift_scenarios(SCENARIOS, p["arrival_shift"])
        vendor = VendorPolicy(p["vendor_mode"], p["vendor_delay"])
        problem = make_problem(assets, build_actions(p), scen, vendor,
                               model_options=ModelOptions(p["window"], True))
        budget = int(p["budget_fraction"] * full_migration_cost(assets))
        defer = sum(o[0].exposure for o in problem.options.values())
        opt = sum(o.exposure for o in solve_exact(problem.options, budget).values())
        mig = sum(o.exposure for o in solve_exact(restrict(problem.options, MIGRATE_ACTIONS), budget).values())
    finally:
        model.TRANSIT_SHARE, model.SIG_EQUIVALENT_YEARS = old_t, old_s
    return {"optimizer": opt / defer, "migrate_only": mig / defer, "lead": (mig - opt) / defer}


def global_sensitivity(n=400, seed=0):
    rows = []
    for i, p in enumerate(draw_parameters(n, seed)):
        res = run_draw(p, inv_seed=1000 + i)
        unit = p.pop("_unit")
        rows.append({**{k: (round(v, 5) if isinstance(v, float) else v) for k, v in p.items()}, **{k: round(v, 5) for k, v in res.items()},
                     **{"u_" + k: round(v, 5) for k, v in unit.items()}})
    return rows


def _ranks(x):
    order = np.argsort(x, kind="mergesort")
    r = np.empty(len(x))
    r[order] = np.arange(len(x))
    return r


def spearman(x, y):
    rx, ry = _ranks(np.asarray(x, float)), _ranks(np.asarray(y, float))
    if rx.std() == 0 or ry.std() == 0:
        return 0.0
    return float(np.corrcoef(rx, ry)[0, 1])


def claim_rates(rows):
    lead = np.array([r["lead"] for r in rows])
    return {"draws": len(rows), "lead_median": float(np.median(lead)),
            "lead_p10": float(np.quantile(lead, 0.10)), "lead_p90": float(np.quantile(lead, 0.90)),
            "share_lead_over_0": float(np.mean(lead > 1e-9)),
            "share_lead_over_0.02": float(np.mean(lead >= MATERIAL)),
            "share_lead_over_0.05": float(np.mean(lead >= 0.05))}


def importance(rows):
    """Spearman correlation with the lead, and the best single threshold split
    (largest difference in the share of draws with lead >= MATERIAL)."""
    lead = np.array([r["lead"] for r in rows])
    holds = lead >= MATERIAL
    out = []
    for name in list(RANGES) + list(CATEGORICAL):
        x = np.array([r["u_" + name] for r in rows])
        rho = spearman(x, lead)
        best = (0.0, None, None, None)
        for t in (np.unique(x) if name in CATEGORICAL else np.quantile(x, np.linspace(0.1, 0.9, 9))):
            lo, hi = holds[x <= t], holds[x > t]
            if len(lo) < 20 or len(hi) < 20:
                continue
            gap = abs(lo.mean() - hi.mean())
            if gap > best[0]:
                best = (gap, float(t), float(lo.mean()), float(hi.mean()))
        if name in RANGES:
            lo_v, hi_v, sc = RANGES[name]
            thr = None if best[1] is None else (math.exp(math.log(lo_v) + best[1] * (math.log(hi_v) - math.log(lo_v)))
                                                if sc == "log" else lo_v + best[1] * (hi_v - lo_v))
        else:
            thr = best[1]
        out.append({"parameter": name, "spearman_with_lead": round(rho, 3),
                    "best_split_value": None if thr is None else round(thr, 3),
                    "share_holding_at_or_below": None if best[2] is None else round(best[2], 3),
                    "share_holding_above": None if best[3] is None else round(best[3], 3),
                    "split_gap": round(best[0], 3)})
    out.sort(key=lambda r: -abs(r["spearman_with_lead"]))
    return out


# ---------------------------------------------------------------- shared actions
SHARED_RANGES = {
    "fanout": (4, 20, "lin"), "gateway_cost": (10.0, 400.0, "log"),
    "gateway_effectiveness": (0.3, 1.0, "lin"), "budget_fraction": (0.05, 0.6, "log"),
    "blocked_share": (0.0, 0.6, "lin"), "eff_compensate_x": (0.2, 1.2, "lin"),
}


def shared_sensitivity(n=300, seed=0, n_assets=60):
    """Claim 2: a shared gateway adds a material lead over the best plan that
    has the full action menu but no shared actions."""
    from .shared import (GATEWAY, SharedProblem, build_shared_problem, make_groups,
                         solve_shared_exact)
    rng = np.random.default_rng(seed)
    names = list(SHARED_RANGES)
    u = latin_hypercube(n, len(names), rng)
    rows = []
    for i in range(n):
        p = {}
        for j, name in enumerate(names):
            lo, hi, sc = SHARED_RANGES[name]
            x = u[i, j]
            p[name] = math.exp(math.log(lo) + x * (math.log(hi) - math.log(lo))) if sc == "log" else lo + x * (hi - lo)
        p["fanout"] = int(round(p["fanout"]))
        from .inventory import generate_inventory
        assets = generate_inventory(n_assets, seed=2000 + i, vendor_blocked_share=p["blocked_share"])
        acts = tuple(replace(a, effectiveness=min(1.0, a.effectiveness * p["eff_compensate_x"])) if a.name == "compensate" else a
                     for a in default_actions())
        problem = make_problem(assets, acts, vendor=VendorPolicy("blocked"))
        sp = build_shared_problem(problem, make_groups(assets, p["fanout"]),
                                  gateway=replace(GATEWAY, effectiveness=p["gateway_effectiveness"]),
                                  gateway_cost=int(round(p["gateway_cost"])), kinds=("gateway",))
        budget = int(p["budget_fraction"] * full_migration_cost(assets))
        defer = sum(o[0].exposure for o in problem.options.values())
        menu = sum(o.exposure for o in solve_exact(problem.options, budget).values())
        shared = solve_shared_exact(sp, budget).exposure
        mig = sum(o.exposure for o in solve_exact(restrict(problem.options, MIGRATE_ACTIONS), budget).values())
        rows.append({**{k: round(v, 4) if isinstance(v, float) else v for k, v in p.items()},
                     "migrate_only": round(mig / defer, 4), "menu_no_shared": round(menu / defer, 4),
                     "with_shared": round(shared / defer, 4), "shared_lead": round((menu - shared) / defer, 4) + 0.0})   # + 0.0 turns -0.0 into 0.0
    return rows


def shared_importance(rows):
    lead = np.array([r["shared_lead"] for r in rows])
    out = []
    for name in SHARED_RANGES:
        out.append({"parameter": name, "spearman_with_shared_lead": round(spearman([r[name] for r in rows], lead), 3)})
    out.sort(key=lambda r: -abs(r["spearman_with_shared_lead"]))
    return out


# ---------------------------------------------------------------- correlated failure
def _plan_failure_stats(sp, plan, q, correlated, rng, draws=2000):
    """Mean and CVaR95 of relative exposure when each bought gateway/segment
    fails (protection lost, exposure returns to doing nothing) with probability
    q. correlated=True: one failure event per zone; False: each covered asset
    fails on its own. Same mean either way; the tails differ."""
    defer = {a: o[0].exposure for a, o in sp.options.items()}
    total_defer = sum(defer.values())
    via_assets = {a: act.split(":")[1] if ":" in act else None for a, act in sorted(plan.choices.items())
                  if act.startswith("via:")}
    base = 0.0
    per_asset = {}
    for aid, o in sp.options.items():
        act = plan.choices.get(aid, "defer")
        opt = next(x for x in (list(o) + [oo for oo in _via(sp, aid)]) if x.action == act)
        per_asset[aid] = opt.exposure
        base += opt.exposure if aid not in via_assets else 0.0
    groups = {}
    for aid, g in via_assets.items():
        groups.setdefault(g, []).append(aid)
    totals = np.empty(draws)
    for d in range(draws):
        t = base
        for g, members in groups.items():
            if correlated:
                failed = rng.random() < q
                t += sum(defer[a] if failed else per_asset[a] for a in members)
            else:
                t += sum(defer[a] if rng.random() < q else per_asset[a] for a in members)
        totals[d] = t
    k = max(1, int(math.ceil(0.05 * draws)))
    return float(totals.mean() / total_defer), float(np.sort(totals)[-k:].mean() / total_defer)


def _via(sp, aid):
    from .model import Option
    for sa in sp.shared:
        for a, expo in sa.via:
            if a == aid:
                yield Option(aid, f"via:{sa.group_id}", 0, expo)


def failure_aware(sp, q):
    """Planner that expects each shared action to fail with probability q: the
    exposure of a covered asset becomes (1-q)*protected + q*unprotected."""
    from .shared import SharedAction, SharedProblem
    shared = []
    for sa in sp.shared:
        via = tuple((aid, (1 - q) * e + q * sp.options[aid][0].exposure) for aid, e in sa.via)
        shared.append(SharedAction(sa.group_id, sa.kind, sa.fixed_cost, via))
    return SharedProblem(sp.options, tuple(shared), sp.assets, sp.base)


def failure_experiment(qs=(0.0, 0.1, 0.25, 0.5), seeds=range(10), fanout=10, budget_fraction=0.25, n_assets=60):
    from .inventory import generate_inventory
    from .shared import (build_shared_problem, make_groups, solve_shared_exact, solve_shared_greedy,
                         solve_migrate_only_shared)
    rows = []
    for seed in seeds:
        assets = generate_inventory(n_assets, seed=seed, vendor_blocked_share=0.30)
        problem = make_problem(assets, vendor=VendorPolicy("blocked"))
        sp = build_shared_problem(problem, make_groups(assets, fanout), kinds=("gateway",))
        budget = int(budget_fraction * full_migration_cost(assets))
        defer = sum(o[0].exposure for o in problem.options.values())
        naive = solve_shared_exact(sp, budget)
        greedy = solve_shared_greedy(sp, budget)
        mig = solve_migrate_only_shared(sp, budget)
        menu = type("P", (), {})()
        menu.choices = {a: o.action for a, o in solve_exact(problem.options, budget).items()}
        for q in qs:
            aware = solve_shared_exact(failure_aware(sp, q), budget)
            for name, plan in (("shared_optimizer_naive", naive), ("shared_optimizer_failure_aware", aware),
                               ("group_greedy", greedy), ("migrate_only", mig), ("menu_no_shared", menu)):
                for correlated in (True, False):
                    rng = np.random.default_rng([seed, int(q * 100), int(correlated)])
                    mean, cvar = _plan_failure_stats(sp, plan, q, correlated, rng)
                    rows.append({"seed": seed, "failure_prob": q, "plan": name,
                                 "failure_model": "one event per zone" if correlated else "independent per asset",
                                 "mean_rel_exposure": round(mean, 4), "cvar95_rel_exposure": round(cvar, 4)})
    return rows


# ---------------------------------------------------------------- gain decomposition
def decomposition(seeds=range(20), fanout=10, budget_fraction=0.25, n_assets=60):
    """Separate the gain from the action menu, shared actions and exact solving.

    Eight configurations over three factors; Shapley values split the total
    gain (rank_risk -> shared_optimizer) fairly across the factors."""
    from itertools import permutations
    from .inventory import generate_inventory
    from .planners import greedy_action, optimizer, migrate_only_optimal
    from .planners import _ranking  # noqa: F401  (rank_risk registered)
    from .registry import PLANNER_REGISTRY
    from .shared import (SharedProblem, build_shared_problem, make_groups, solve_ranked_gateway,
                         solve_shared_exact, solve_shared_greedy)
    sums = {}
    for seed in seeds:
        assets = generate_inventory(n_assets, seed=seed, vendor_blocked_share=0.30)
        problem = make_problem(assets, vendor=VendorPolicy("blocked"))
        sp = build_shared_problem(problem, make_groups(assets, fanout), kinds=("gateway",))
        budget = int(budget_fraction * full_migration_cost(assets))
        rng = np.random.default_rng(seed)
        defer = sum(o[0].exposure for o in problem.options.values())
        mig_sp = SharedProblem(restrict(sp.options, MIGRATE_ACTIONS), sp.shared, sp.assets, sp.base)
        f = {  # (menu, shared, exact)
            (0, 0, 0): PLANNER_REGISTRY["rank_risk"](problem, budget, rng).exposure,
            (0, 0, 1): migrate_only_optimal(problem, budget, rng).exposure,
            (1, 0, 0): greedy_action(problem, budget, rng).exposure,
            (1, 0, 1): optimizer(problem, budget, rng).exposure,
            (0, 1, 0): solve_ranked_gateway(mig_sp, budget).exposure,
            (0, 1, 1): solve_shared_exact(mig_sp, budget).exposure,
            (1, 1, 0): solve_shared_greedy(sp, budget).exposure,
            (1, 1, 1): solve_shared_exact(sp, budget).exposure,
        }
        for k, v in f.items():
            sums.setdefault(k, []).append(v / defer)
    val = {k: float(np.mean(v)) for k, v in sums.items()}
    rows = [{"row": "config", "menu": k[0], "shared": k[1], "exact": k[2], "mean_relative_exposure": round(v, 4)}
            for k, v in sorted(val.items())]
    shap = {0: 0.0, 1: 0.0, 2: 0.0}
    perms = list(permutations(range(3)))
    for perm in perms:
        cur = [0, 0, 0]
        prev = val[tuple(cur)]
        for fct in perm:
            cur[fct] = 1
            now = val[tuple(cur)]
            shap[fct] += (prev - now) / len(perms)
            prev = now
    for fct, name in enumerate(("action menu", "shared actions", "exact solving")):
        rows.append({"row": "shapley_gain", "factor": name, "gain": round(shap[fct], 4)})
    rows.append({"row": "total_gain", "gain": round(val[(0, 0, 0)] - val[(1, 1, 1)], 4)})
    return rows
