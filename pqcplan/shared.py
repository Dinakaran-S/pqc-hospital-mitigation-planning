"""Shared (group) actions: gateways and segments with a fixed charge.

A shared action is bought once for a group of assets (a PQC gateway in front of
a network zone, a segment). It costs `fixed_cost` regardless of how many assets
it covers, and each covered asset then gets a zero-marginal-cost option "via:<group>"
whose exposure reflects what the shared action does for that asset. Ranking
planners score assets one at a time, so they undervalue such actions; this
module adds the planners that do not.

Everything here is an ASSUMPTION-level model (see docs/mitigation_model.md).
The exact solver requires DISJOINT groups; the greedy planners accept
overlapping groups.

SharedProblem is deliberately small so the constructed examples in the master
record (docs/shared_actions.md) can be built by hand from raw numbers.
"""

from dataclasses import dataclass, field

import numpy as np

from .model import Action, Option, expected_exposure
from .planners import (Plan, defer_choices, make_plan, restrict, solve_exact,
                       MIGRATE_ACTIONS)

GATEWAY = Action("gateway", 0.0, 0.9, 1.0, ("kex",), False)
SEGMENT = Action("segment", 0.0, 0.4, 1.0, ("kex",), False, rest_effectiveness=0.4)
GATEWAY_FIXED_COST = 40   # assumption, in k units
SEGMENT_FIXED_COST = 15   # assumption, in k units


@dataclass(frozen=True)
class SharedAction:
    group_id: str
    kind: str                 # "gateway" | "segment" | free text
    fixed_cost: int
    via: tuple                # ((asset_id, exposure_if_covered), ...)


@dataclass
class SharedProblem:
    options: dict             # asset_id -> [Option, ...], defer first
    shared: tuple             # SharedAction, ...
    assets: tuple = ()
    base: object = None       # the underlying Problem, if any


@dataclass
class SharedPlan(Plan):
    bought: tuple = field(default_factory=tuple)   # group ids bought


def build_shared_problem(problem, groups, gateway=GATEWAY, segment=SEGMENT,
                         gateway_cost=GATEWAY_FIXED_COST,
                         segment_cost=SEGMENT_FIXED_COST, kinds=("gateway", "segment")):
    """Attach gateway/segment shared actions to a Problem.

    groups: {group_id: [asset_id, ...]} (assets of role kex only are covered).
    Each group may buy at most one of its shared actions (gateway or segment).
    """
    by_id = {a.asset_id: a for a in problem.assets}
    specs = {"gateway": (gateway, gateway_cost), "segment": (segment, segment_cost)}
    shared = []
    for gid, members in groups.items():
        for kind in kinds:
            action, fixed = specs[kind]
            via = tuple(
                (aid, expected_exposure(by_id[aid], action, problem.scenarios,
                                        problem.horizon, 0.0, problem.model_options))
                for aid in members if by_id[aid].role in action.roles)
            if via:
                shared.append(SharedAction(f"{gid}:{kind}", kind, fixed, via))
    return SharedProblem(problem.options, tuple(shared), problem.assets, problem)


def make_groups(assets, fanout):
    """Partition kex assets into zones of `fanout` assets, clustered by category."""
    kex = sorted((a for a in assets if a.role == "kex"),
                 key=lambda a: (a.category, a.asset_id))
    return {f"Z{i // fanout:02d}": [a.asset_id for a in kex[i:i + fanout]]
            for i in range(0, len(kex), fanout)}


def _group_of(sp):
    """gid -> list of SharedAction sharing that group (disjointness check)."""
    out = {}
    for sa in sp.shared:
        out.setdefault(sa.group_id.split(":")[0], []).append(sa)
    return out


def _with_via(options, sa):
    new = {a: list(o) for a, o in options.items()}
    for aid, expo in sa.via:
        new[aid].append(Option(aid, f"via:{sa.group_id}", 0, expo))
    return new


def _curve(options, budget):
    """Min total exposure for every spend limit 0..budget (multiple-choice knapsack)."""
    dp = np.zeros(budget + 1)
    for opts in options.values():
        new = np.full(budget + 1, np.inf)
        for o in opts:
            if o.cost > budget:
                continue
            cand = np.full(budget + 1, np.inf)
            cand[o.cost:] = dp[:budget + 1 - o.cost] + o.exposure
            np.minimum(new, cand, out=new)
        dp = new
    return dp


def solve_shared_exact(sp, budget):
    """Exact optimum with disjoint groups: per-group budget curves, then a
    min-plus combination over groups. Returns a SharedPlan."""
    budget = int(budget)
    groups = _group_of(sp)
    members, seen = {}, set()
    for gid, sas in groups.items():
        ids = {aid for sa in sas for aid, _ in sa.via}
        if ids & seen:
            raise ValueError("solve_shared_exact needs disjoint groups")
        seen |= ids
        members[gid] = ids
    # sorted: set order depends on PYTHONHASHSEED and would change which of several
    # equal-cost optima the dynamic programme returns
    parts = [(gid, {a: sp.options[a] for a in sorted(ids)}) for gid, ids in members.items()]
    rest = {a: o for a, o in sp.options.items() if a not in seen}
    if rest:
        parts.append((None, rest))

    # per part: curve over spend, best state per spend
    tables = []
    for gid, opts in parts:
        states = [(None, opts)]
        if gid is not None:
            states += [(sa, _with_via(opts, sa)) for sa in groups[gid] if sa.fixed_cost <= budget]
        best = np.full(budget + 1, np.inf)
        arg = np.zeros(budget + 1, dtype=int)
        for si, (sa, o) in enumerate(states):
            fixed = sa.fixed_cost if sa else 0
            c = _curve(o, budget - fixed)
            cand = np.full(budget + 1, np.inf)
            cand[fixed:] = c
            better = cand < best
            best[better] = cand[better]
            arg[better] = si
        tables.append((states, best, arg))

    total = tables[0][1].copy()
    split = []
    for _, best, _ in tables[1:]:
        new = np.full(budget + 1, np.inf)
        choose = np.zeros(budget + 1, dtype=int)
        for k in range(budget + 1):
            cand = np.full(budget + 1, np.inf)
            cand[k:] = total[:budget + 1 - k] + best[k]
            better = cand < new
            new[better] = cand[better]
            choose[better] = k
        total = new
        split.append(choose)

    spend = [0] * len(tables)
    c = budget
    for idx in range(len(tables) - 1, 0, -1):
        k = int(split[idx - 1][c])
        spend[idx] = k
        c -= k
    spend[0] = c

    picks, bought = {}, []
    for (states, _, arg), s in zip(tables, spend):
        sa, o = states[int(arg[s])]
        fixed = sa.fixed_cost if sa else 0
        picks.update(solve_exact(o, s - fixed))
        if sa:
            bought.append(sa.group_id)
    return _shared_plan("shared_optimizer", sp, picks, bought)


def _shared_plan(method, sp, picks, bought):
    fixed = {sa.group_id: sa.fixed_cost for sa in sp.shared}
    base = make_plan(method, picks)
    return SharedPlan(
        method=method,
        choices=base.choices,
        cost=base.cost + sum(fixed[g] for g in bought),
        exposure=base.exposure,
        bought=tuple(bought),
    )


def _effective_options(sp, bought):
    options = {a: list(o) for a, o in sp.options.items()}
    by_group = {sa.group_id: sa for sa in sp.shared}
    for g in bought:
        for aid, expo in by_group[g].via:
            options[aid].append(Option(aid, f"via:{g}", 0, expo))
    return options


def solve_shared_greedy(sp, budget, method="group_greedy"):
    """Group-aware greedy: each step takes the best exposure-reduction per cost
    among per-asset upgrades and whole-group purchases (scored by the benefit
    summed over all covered assets). Handles overlapping groups."""
    options = {a: list(o) for a, o in sp.options.items()}
    picks = defer_choices(options)
    bought, spent = [], 0
    taken_groups = set()
    while True:
        best = None
        for a, opts in options.items():
            cur = picks[a]
            for o in opts:
                extra = o.cost - cur.cost
                gain = cur.exposure - o.exposure
                if gain <= 1e-12 or spent + extra > budget:
                    continue
                score = gain / extra if extra > 0 else float("inf")
                if best is None or score > best[0]:
                    best = (score, "asset", a, o, extra)
        for sa in sp.shared:
            gid = sa.group_id.split(":")[0]
            if gid in taken_groups or spent + sa.fixed_cost > budget:
                continue
            gain = sum(max(0.0, picks[aid].exposure - expo) for aid, expo in sa.via)
            if gain <= 1e-12:
                continue
            score = gain / sa.fixed_cost
            if best is None or score > best[0]:
                best = (score, "group", sa, None, sa.fixed_cost)
        if best is None:
            break
        score, kind, x, o, extra = best
        if kind == "asset":
            picks[x] = o
        else:
            taken_groups.add(x.group_id.split(":")[0])
            bought.append(x.group_id)
            for aid, expo in x.via:
                options[aid].append(Option(aid, f"via:{x.group_id}", 0, expo))
        spent += extra
    return _shared_plan(method, sp, picks, bought)


def solve_ranked_gateway(sp, budget, method="rank_risk_gateway"):
    """Stand-in for 'ranking plus a gateway rule' (master-record baseline B5):
    walk assets by stand-alone risk; migrate if possible, and if the asset cannot
    migrate, buy the gateway covering it (once) and use it. Never compares a
    gateway against other uses of the budget."""
    options = {a: list(o) for a, o in sp.options.items()}
    picks = defer_choices(options)
    gateways = {}
    for sa in sp.shared:
        if sa.kind == "gateway":
            for aid, _ in sa.via:
                gateways.setdefault(aid, sa)
    bought, spent = [], 0
    order = sorted(options, key=lambda a: options[a][0].exposure, reverse=True)
    for aid in order:
        mig = next((o for o in options[aid] if o.action in MIGRATE_ACTIONS), None)
        if mig is not None:
            if spent + mig.cost <= budget:
                picks[aid] = mig
                spent += mig.cost
            continue
        sa = gateways.get(aid)
        if sa is None:
            continue
        if sa.group_id not in bought:
            if spent + sa.fixed_cost > budget:
                continue
            bought.append(sa.group_id)
            spent += sa.fixed_cost
        expo = dict(sa.via)[aid]
        if expo < picks[aid].exposure:
            picks[aid] = Option(aid, f"via:{sa.group_id}", 0, expo)
    return _shared_plan(method, sp, picks, bought)


def solve_migrate_only_shared(sp, budget):
    """Migrate-only optimum (stand-in for a migrate-only scheduler), scored on the
    same problem."""
    picks = solve_exact(restrict(sp.options, MIGRATE_ACTIONS), budget)
    return _shared_plan("migrate_only", sp, picks, [])


def solve_ranking_shared(sp, budget):
    """Per-asset risk ranking, migrate only (no shared actions)."""
    picks = defer_choices(sp.options)
    spent = 0
    for aid in sorted(sp.options, key=lambda a: sp.options[a][0].exposure, reverse=True):
        mig = next((o for o in sp.options[aid] if o.action in MIGRATE_ACTIONS), None)
        if mig and spent + mig.cost <= budget:
            picks[aid] = mig
            spent += mig.cost
    return _shared_plan("rank_risk", sp, picks, [])


SHARED_PLANNERS = {
    "rank_risk": lambda sp, b: solve_ranking_shared(sp, b),
    "migrate_only": solve_migrate_only_shared,
    "rank_risk_gateway": solve_ranked_gateway,
    "group_greedy": solve_shared_greedy,
    "shared_optimizer": solve_shared_exact,
}
