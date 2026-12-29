"""Fair-comparison adaptations: ranking baselines that may use the full menu.

The published or textbook baselines rank assets and migrate them. That gives
them a smaller action set than our optimizer, so a gap between them mixes two
things: the solver and the menu. Here each ranking baseline keeps its own
ordering of assets but is allowed to spend on any action in our menu.

THESE ARE OUR ADAPTATIONS. The original methods do not specify what to do with
actions other than migration. Two ways of choosing an action for the asset
currently at the head of the ranking, both using only the budget left:
  "+menu_density": the action with the largest exposure reduction per cost
  "+menu_best":    the action with the largest exposure reduction

The ordering is captured from the baseline itself by intercepting the call to
`fill_in_order`, so the ordering code is exactly the baseline's.
"""
from . import planners
from .planners import make_plan, defer_choices
from .registry import PLANNER_REGISTRY

RANKING_BASELINES = ("rank_risk", "rank_lifetime", "rank_weight", "rank_density", "rank_mosca",
                     "qars", "europol_style", "europol_scored", "aivd_handbook", "shaw_cod",
                     "cost_of_delay")
MODES = ("density", "best")


def menu_fill(problem, order, budget, mode):
    """Walk the ranking repeatedly, upgrading each asset to the best option the
    remaining budget allows, until no upgrade fits. Repeating the walk means
    leftover money is not wasted after a cheap first choice."""
    picks = defer_choices(problem.options)
    spent = 0
    changed = True
    while changed:
        changed = False
        for asset in order:
            cur = picks[asset.asset_id]
            best = None
            for o in problem.options[asset.asset_id]:
                gain = cur.exposure - o.exposure
                extra = o.cost - cur.cost
                if gain <= 1e-12 or spent + extra > budget:
                    continue
                score = gain if mode == "best" else (gain / extra if extra > 0 else float("inf"))
                if best is None or score > best[0]:
                    best = (score, o, extra)
            if best:
                picks[asset.asset_id] = best[1]
                spent += best[2]
                changed = True
    return picks


def menu_adapted(name, mode):
    """Return a planner `(problem, budget, rng) -> Plan` for baseline `name`
    that keeps the baseline's ordering but may use any action."""
    base = PLANNER_REGISTRY[name]

    def planner(problem, budget, rng):
        original = planners.fill_in_order
        planners.fill_in_order = lambda pr, order, b: menu_fill(pr, order, b, mode)
        try:
            plan = base(problem, budget, rng)
        finally:
            planners.fill_in_order = original
        plan.method = f"{name}+menu_{mode}"
        return plan
    return planner
