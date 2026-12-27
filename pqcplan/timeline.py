"""Time-indexed planning: the action menu plus when each action starts.

The static model spends one budget as if every action started today. Here the
budget arrives over `years` yearly tranches (unspent money rolls forward), and
an action started in year s takes effect s years later than its stated delay.
This is the bridge between the static action-aware model and time-indexed
planners such as Lee's (see docs/lee_head_to_head.md).

Planners:
  timeline_milp       joint choice of action and start year (needs scipy, HiGHS)
  schedule_static     take a static plan and start its actions as early as the
                      phased budget allows (pure python)
  schedule_ranking    rank by exposure reduction per cost, migrate only, then
                      schedule the same way (pure python)

Exposure is the model's expected exposure, the same quantity the static
optimizer minimises, so the comparison is exact within the model. It is not
scored on the independent simulator, which has no start-year input.
"""
from dataclasses import dataclass

from .model import expected_exposure, extra_delay, is_available, action_cost


@dataclass
class TimelinePlan:
    method: str
    choices: dict      # asset_id -> (action name, start year)
    cost: int
    exposure: float
    status: str = ""          # solver status for MILP plans ("optimal", "time_limit", ...)
    mip_gap: float = float("nan")   # relative gap reported by the solver


def _options(problem, years):
    """asset_id -> list of (action, start, cost, exposure); defer first, start 0."""
    out = {}
    for asset in problem.assets:
        opts = []
        for action in problem.actions:
            if not is_available(asset, action, problem.vendor):
                continue
            base = extra_delay(asset, action, problem.vendor)
            if action.cost_factor == 0:
                opts.append((action.name, 0, 0, expected_exposure(
                    asset, action, problem.scenarios, problem.horizon, base, problem.model_options)))
                continue
            for s in range(years):
                opts.append((action.name, s, action_cost(asset, action), expected_exposure(
                    asset, action, problem.scenarios, problem.horizon, base + s,
                    problem.model_options)))
        out[asset.asset_id] = opts
    return out


def _caps(budget, years):
    return [budget * (t + 1) / years for t in range(years)]


def _finish(method, opts, picks, status="", gap=float("nan")):
    cost = sum(o[2] for o in picks.values())
    return TimelinePlan(method, {a: (o[0], o[1]) for a, o in picks.items()}, cost,
                        sum(o[3] for o in picks.values()), status, gap)


def timeline_milp(problem, budget, years=6, time_limit=60.0, max_starts=None, fixed_actions=None,
                  method="timeline_milp"):
    import numpy as np
    from scipy.optimize import Bounds, LinearConstraint, milp
    from scipy.sparse import lil_matrix

    opts = _options(problem, years)
    if fixed_actions is not None:
        # keep only defer and the action the given plan chose for each asset:
        # this isolates scheduling quality from the choice of action
        opts = {a: [o for o in lst if o[0] == "defer" or o[0] == fixed_actions.get(a)]
                for a, lst in opts.items()}
    flat = [(a, o) for a, lst in opts.items() for o in lst]
    n = len(flat)
    rows = len(opts) + years + (years if max_starts else 0)
    A = lil_matrix((rows, n))
    lo, hi = np.zeros(rows), np.zeros(rows)
    idx = {a: r for r, a in enumerate(opts)}
    for j, (a, o) in enumerate(flat):
        A[idx[a], j] = 1
        for t in range(o[1], years):
            if o[2]:
                A[len(opts) + t, j] = o[2]
        if max_starts and o[2]:
            A[len(opts) + years + o[1], j] = 1
    lo[:len(opts)], hi[:len(opts)] = 1, 1
    lo[len(opts):len(opts) + years] = -np.inf
    hi[len(opts):len(opts) + years] = _caps(budget, years)
    if max_starts:
        lo[len(opts) + years:] = -np.inf
        hi[len(opts) + years:] = max_starts
    res = milp(c=np.array([o[3] for _, o in flat]), integrality=np.ones(n),
               bounds=Bounds(0, 1), constraints=LinearConstraint(A.tocsr(), lo, hi),
               options={"time_limit": float(time_limit), "mip_rel_gap": 1e-6})
    if res.x is None:
        raise RuntimeError("timeline_milp found no solution: " + str(res.message))
    picks = {a: o for (a, o), x in zip(flat, res.x) if x > 0.5}
    status = {0: "optimal", 1: "time_limit", 2: "infeasible", 3: "unbounded"}.get(res.status, str(res.status))
    gap = getattr(res, "mip_gap", float("nan"))
    return _finish(method, opts, picks, status, float("nan") if gap is None else float(gap))


def schedule_static(problem, choices, budget, years=6, method="schedule_static", max_starts=None):
    """Start a static plan's actions as early as the phased budget allows.

    choices: {asset_id: action name}. Order: largest exposure reduction per
    cost first. An action that fits in no year is dropped (becomes defer).
    """
    opts = _options(problem, years)
    caps = _caps(budget, years)
    spend = [0.0] * years
    starts = [0] * years
    picks = {a: lst[0] for a, lst in opts.items()}      # defer first
    want = []
    for a, act in choices.items():
        cands = {o[1]: o for o in opts[a] if o[0] == act}
        if act == "defer" or not cands:
            continue
        gain = picks[a][3] - cands[0][3]
        want.append((gain / max(1, cands[0][2]), a, cands))
    for _, a, cands in sorted(want, key=lambda w: -w[0]):
        for s in range(years):
            if max_starts and starts[s] >= max_starts:
                continue
            trial = list(spend)
            trial[s] += cands[s][2]
            running, ok = 0.0, True
            for t in range(years):
                running += trial[t]
                if running > caps[t] + 1e-9:
                    ok = False
                    break
            if ok:
                spend = trial
                starts[s] += 1
                picks[a] = cands[s]
                break
    return _finish(method, opts, picks)


def schedule_ranking(problem, budget, years=6, max_starts=None):
    """Rank assets by migrate gain per cost, fill the total budget with migrate
    only (the common practice), then schedule as early as phasing allows."""
    from .planners import defer_exposure, migration_option, fill_in_order

    def key(pr, a):
        m = migration_option(pr, a)
        return -1.0 if m is None else (defer_exposure(pr, a) - m.exposure) / m.cost
    order = sorted(problem.assets, key=lambda a: key(problem, a), reverse=True)
    picks = fill_in_order(problem, order, budget)
    return schedule_static(problem, {a: o.action for a, o in picks.items()}, budget, years,
                           method="schedule_ranking", max_starts=max_starts)


def timeline_greedy(problem, budget, years=6, max_starts=None, method="timeline_greedy"):
    """Joint greedy: repeatedly take the best exposure-reduction-per-cost upgrade
    of any asset to any (action, start year) that the phased budget and the start
    cap still allow. A stronger heuristic than scheduling a fixed plan."""
    opts = _options(problem, years)
    caps = _caps(budget, years)
    spend = [0.0] * years
    starts = [0] * years
    picks = {a: lst[0] for a, lst in opts.items()}      # defer

    def fits(o, cur):
        trial = list(spend)
        if cur[2]:
            trial[cur[1]] -= cur[2]
        trial[o[1]] += o[2]
        run = 0.0
        for t in range(years):
            run += trial[t]
            if run > caps[t] + 1e-9:
                return False
        if max_starts:
            n = starts[o[1]] + (0 if (cur[2] and cur[1] == o[1]) else 1)
            if n > max_starts:
                return False
        return True

    while True:
        best = None
        for a, lst in opts.items():
            cur = picks[a]
            for o in lst:
                gain = cur[3] - o[3]
                if o[2] == 0 or gain <= 1e-12 or not fits(o, cur):
                    continue
                extra = max(1e-9, o[2] - cur[2])
                score = gain / extra
                if best is None or score > best[0]:
                    best = (score, a, o, cur)
        if best is None:
            break
        _, a, o, cur = best
        if cur[2]:
            spend[cur[1]] -= cur[2]
            starts[cur[1]] -= 1
        spend[o[1]] += o[2]
        starts[o[1]] += 1
        picks[a] = o
    return _finish(method, opts, picks)


def static_exposure(problem, budget):
    """Reference: the static optimum, as if every action started at year 0."""
    from .planners import solve_exact
    return sum(o.exposure for o in solve_exact(problem.options, budget).values())
