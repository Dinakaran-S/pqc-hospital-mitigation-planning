"""Planners: baselines and the action-aware optimizer.

Every planner has the signature planner(problem, budget, rng) -> Plan and is
registered in PLANNER_REGISTRY.

Baselines that only migrate are "ranking-based". The Europol-style and
cost-of-delay planners are INSPIRED BY published prioritisation ideas; they
are not reproductions of any specific tool or report (see docs/baselines.md).
"""

from dataclasses import dataclass, replace

import numpy as np

from .model import expected_exposure, extra_delay
from .registry import register_planner

MIGRATE_ACTIONS = ("migrate", "migrate_sig")


@dataclass
class Plan:
    method: str
    choices: dict      # asset_id -> action name
    cost: int
    exposure: float


def make_plan(method, picks):
    """picks: {asset_id: Option}"""
    return Plan(
        method=method,
        choices={a: o.action for a, o in picks.items()},
        cost=sum(o.cost for o in picks.values()),
        exposure=sum(o.exposure for o in picks.values()),
    )


def defer_choices(options):
    return {a: opts[0] for a, opts in options.items()}


def find_option(opts, names):
    for o in opts:
        if o.action in names:
            return o
    return None


def migration_option(problem, asset):
    return find_option(problem.options[asset.asset_id], MIGRATE_ACTIONS)


def restrict(options, allowed):
    """Keep only options whose action is in `allowed` (defer always kept)."""
    return {
        a: [o for o in opts if o.action == "defer" or o.action in allowed]
        for a, opts in options.items()
    }


def solve_exact(options, budget):
    """Exact multiple-choice knapsack by DP over integer cost units."""
    if budget < 0:
        raise ValueError("budget must be non-negative")
    budget = int(budget)
    ids = list(options)
    dp = np.zeros(budget + 1)
    back = []
    for a in ids:
        new = np.full(budget + 1, np.inf)
        pick = np.zeros(budget + 1, dtype=int)
        for j, o in enumerate(options[a]):
            if o.cost > budget:
                continue
            cand = np.full(budget + 1, np.inf)
            cand[o.cost:] = dp[:budget + 1 - o.cost] + o.exposure
            better = cand < new
            new[better] = cand[better]
            pick[better] = j
        dp = new
        back.append(pick)
    picks = {}
    c = budget
    for a, pick in zip(reversed(ids), reversed(back)):
        o = options[a][pick[c]]
        picks[a] = o
        c -= o.cost
    return {a: picks[a] for a in ids}


def fill_in_order(problem, order, budget):
    """Migrate assets in the given order while budget allows (skip others)."""
    picks = defer_choices(problem.options)
    spent = 0
    for asset in order:
        mig = migration_option(problem, asset)
        if mig is None or spent + mig.cost > budget:
            continue
        picks[asset.asset_id] = mig
        spent += mig.cost
    return picks


def defer_exposure(problem, asset):
    return problem.options[asset.asset_id][0].exposure


@register_planner("defer_all")
def defer_all(problem, budget, rng):
    return make_plan("defer_all", defer_choices(problem.options))


def _ranking(name, key):
    def planner(problem, budget, rng):
        order = sorted(problem.assets, key=lambda a: key(problem, a), reverse=True)
        return make_plan(name, fill_in_order(problem, order, budget))
    register_planner(name)(planner)
    return planner


def _density(problem, asset):
    mig = migration_option(problem, asset)
    if mig is None:
        return -1.0
    return (defer_exposure(problem, asset) - mig.exposure) / mig.cost


rank_risk = _ranking("rank_risk", defer_exposure)
rank_lifetime = _ranking(
    "rank_lifetime",
    lambda p, a: a.data_lifetime_years if a.role == "kex" else 0.0)
rank_weight = _ranking("rank_weight", lambda p, a: a.weight)
rank_density = _ranking("rank_density", _density)


def mosca_margin(problem, asset):
    """Mosca-style margin X + Y - Z: data lifetime + migration time - expected
    arrival. Larger means more urgent (data outlives the safe period)."""
    mig = migration_option(problem, asset)
    if mig is None:
        return float("-inf")
    action = next(a for a in problem.actions if a.name == mig.action)
    y = action.delay_years + extra_delay(asset, action, problem.vendor)
    z = sum(s.probability * s.arrival_year for s in problem.scenarios)
    return asset.data_lifetime_years + y - z


rank_mosca = _ranking("rank_mosca", mosca_margin)


# QARS (Grigaliunas and Bruzgiene, Electronics 2025, 14, 3338), Eq. (2)-(8):
#   QARS = wT*T + wS*S + wE*E, equal weights 1/3 in the baseline calibration;
#   T = min(1, (X + Y)/Z) (the paper's linear surrogate; Table 2 uses it);
#   S = g(sensitivity label), e.g. g(Low) = 0.25, g(Critical) = 1;
#   E = v*q, v = 1 if RSA/ECC/DH is in use else 0, q in [0,1] harvestability.
_QARS_SENSITIVITY = (0.25, 0.50, 0.75, 1.00)   # Low, Moderate, High, Critical;
#   the paper gives only the end points, the middle two values are OUR assumption.


@register_planner("qars")
def qars(problem, budget, rng):
    """QARS 2025 score as a ranking baseline (formulas read from the paper).

    The formulas are the paper's. MAPPING OF OUR FIELDS IS AN ASSUMPTION:
    X = data lifetime; Y = migration delay (+ vendor delay if blocked); Z = mean
    arrival over our scenarios; sensitivity label = quartile of asset weight;
    v = 1 for key-exchange assets (signature assets: v = 1 as well, although the
    paper says integrity risk is not modelled); q = 0.8 for key exchange and 0.2
    for signatures (the paper gives no values for q). Order: QARS high first,
    migrate in order while budget remains.
    """
    z = sum(sc.probability * sc.arrival_year for sc in problem.scenarios)
    weights = sorted(a.weight for a in problem.assets)
    n = len(weights)
    cuts = [weights[(n * k) // 4] for k in (1, 2, 3)] if n >= 4 else [0, 0, 0]

    def label(w):
        return sum(1 for c in cuts if w >= c)

    def score(a):
        mig = migration_option(problem, a)
        if mig is None:
            return float("-inf")
        action = next(x for x in problem.actions if x.name == mig.action)
        y = action.delay_years + extra_delay(a, action, problem.vendor)
        t = min(1.0, (a.data_lifetime_years + y) / z)
        sens = _QARS_SENSITIVITY[label(a.weight)]
        expo = 1.0 * (0.8 if a.role == "kex" else 0.2)
        return (t + sens + expo) / 3.0

    order = sorted(problem.assets, key=score, reverse=True)
    return make_plan("qars", fill_in_order(problem, order, budget))


def europol_levels(problem, n_levels=5):
    """Ordinal quantum-risk level 1..n_levels from exposure-if-deferred ranks."""
    ordered = sorted(problem.assets, key=lambda a: defer_exposure(problem, a))
    n = len(ordered)
    return {a.asset_id: 1 + min(n_levels - 1, int(n_levels * i / n))
            for i, a in enumerate(ordered)}


@register_planner("europol_style")
def europol_style(problem, budget, rng):
    """Ordinal risk level (high first) then shortest migration time first.

    Inspired by the idea of prioritising use cases by quantum risk and
    migration time. The 5-level scale and the use of complexity as migration
    time are OUR assumptions, not taken from the Europol material.
    """
    level = europol_levels(problem)
    order = sorted(problem.assets, key=lambda a: (-level[a.asset_id], a.complexity))
    return make_plan("europol_style", fill_in_order(problem, order, budget))


def _tertile(values):
    """Return a function mapping a value to 1, 2 or 3 by tertile of `values`."""
    v = sorted(values)
    if not v:
        return lambda x: 1
    lo, hi = v[len(v) // 3], v[(2 * len(v)) // 3]
    return lambda x: 1 if x < lo else (2 if x < hi else 3)


def europol_score(f1, f2, f3):
    """Europol (2026) score = round(sum of three 1-3 factors / 3). Used for both
    the Quantum Risk Score and the Migration Time Score."""
    return round((f1 + f2 + f3) / 3 + 1e-9)


@register_planner("europol_scored")
def europol_scored(problem, budget, rng):
    """Europol (2026) scoring scales, applied to our synthetic assets.

    Quantum Risk Score = round(mean(shelf life, exposure, severity)), each 1-3.
    Migration Time Score = round(mean(solution availability, execution cost
    and time, external dependencies)), each 1-3. Shelf-life bands follow the
    paper (<2y, 2-5y, >5y). The paper's priority matrix is a picture that we
    could not extract, so we order by risk (high first) then migration time
    (low first). MAPPINGS FROM OUR FIELDS ARE ASSUMPTIONS: exposure = 3 for
    key-exchange assets (traffic can be harvested) and 2 for signatures;
    severity and execution cost use tertiles of weight and complexity;
    availability and external dependencies are 3 if vendor-blocked, else 1.
    """
    sev = _tertile([a.weight for a in problem.assets])
    exe = _tertile([a.complexity for a in problem.assets])

    def risk(a):
        shelf = 1 if a.data_lifetime_years < 2 else (2 if a.data_lifetime_years <= 5 else 3)
        expo = 3 if a.role == "kex" else 2
        return europol_score(shelf, expo, sev(a.weight))

    def mtime(a):
        v = 3 if a.vendor_blocked else 1
        return europol_score(v, exe(a.complexity), v)

    order = sorted(problem.assets, key=lambda a: (-risk(a), mtime(a), a.complexity))
    return make_plan("europol_scored", fill_in_order(problem, order, budget))


# AIVD/CWI/TNO PQC Migration Handbook, 2nd ed. (2024), Figure 2.7:
# (weakness, impact, effort) -> risk 0..4. Weakness 0 always gives 0.
_AIVD_RISK = {
    (1, 1, 1): 1, (1, 1, 2): 1, (1, 1, 3): 1, (1, 2, 1): 1, (1, 2, 2): 1,
    (1, 2, 3): 1, (1, 3, 1): 1, (1, 3, 2): 2, (1, 3, 3): 2,
    (2, 1, 1): 1, (2, 1, 2): 1, (2, 1, 3): 2, (2, 2, 1): 2, (2, 2, 2): 2,
    (2, 2, 3): 3, (2, 3, 1): 3, (2, 3, 2): 4, (2, 3, 3): 4,
}


@register_planner("aivd_handbook")
def aivd_handbook(problem, budget, rng):
    """Risk table of the AIVD/CWI/TNO PQC Migration Handbook (Fig. 2.7).

    The table is reproduced from the handbook; the MAPPING of our assets onto
    its three scores is OUR assumption: weakness 2 for key exchange and 1 for
    signatures; impact from data lifetime (>10y: 3, >3y: 2, else 1); effort
    from complexity tertiles (the handbook maps effort to years: up to 2,
    up to 8, more than 8). Order: handbook risk high first, then effort low.
    """
    exe = _tertile([a.complexity for a in problem.assets])

    def parts(a):
        imp = 3 if a.data_lifetime_years > 10 else (2 if a.data_lifetime_years > 3 else 1)
        return (2 if a.role == "kex" else 1, imp, exe(a.complexity))

    order = sorted(problem.assets, key=lambda a: (-_AIVD_RISK[parts(a)], parts(a)[2]))
    return make_plan("aivd_handbook", fill_in_order(problem, order, budget))


def _weibull_from_scenarios(scenarios):
    """Weibull (alpha, beta) through the scenario set's CDF at its first two
    distinct arrival years. Used only by `shaw_cod`."""
    import math
    pts, cum = [], 0.0
    for sc in sorted(scenarios, key=lambda s: s.arrival_year):
        cum += sc.probability
        if cum < 1.0 - 1e-9:
            pts.append((sc.arrival_year, cum))
    (t1, f1), (t2, f2) = pts[0], pts[1]
    h1, h2 = -math.log(1 - f1), -math.log(1 - f2)
    beta = math.log(h2 / h1) / math.log(t2 / t1)
    return t1 / h1 ** (1 / beta), beta


@register_planner("shaw_cod")
def shaw_cod(problem, budget, rng):
    """Cost-of-delay ordering after Shaw (arXiv:2610.09029, abstract and
    formulas read from the v1 PDF; NOT a reproduction).

    CoD = lambda*V + r*h*I(kappa, L) with I = integral_0^L f(t) exp(-kappa t) dt,
    f the Weibull density of quantum arrival, r = tau*V, kappa = lambda + rho.
    Assets are ordered by CoD per unit of work (Smith's rule), work =
    migration complexity. OUR MAPPING (assumptions): V = harm weight,
    L = data lifetime, tau = 1/L, h = 1 for key exchange and 0 for
    signatures, lambda = 0.02, rho = 0.05, Weibull fitted to our scenario set.
    """
    import math
    lam, rho = 0.02, 0.05
    alpha, beta = _weibull_from_scenarios(problem.scenarios)
    kappa = lam + rho

    def density(t):
        return (beta / alpha) * (t / alpha) ** (beta - 1) * math.exp(-(t / alpha) ** beta)

    def integral(L, steps=200):
        dt = L / steps
        return sum(density((i + 0.5) * dt) * math.exp(-kappa * (i + 0.5) * dt) for i in range(steps)) * dt

    def cod(a):
        L = max(a.data_lifetime_years, 1e-6)
        q = (a.weight / L) * integral(L) if a.role == "kex" else 0.0
        return lam * a.weight + q

    order = sorted(problem.assets, key=lambda a: cod(a) / a.complexity, reverse=True)
    return make_plan("shaw_cod", fill_in_order(problem, order, budget))


def cost_of_delay(problem, asset):
    """Extra expected exposure caused by finishing migration one year later."""
    mig = migration_option(problem, asset)
    if mig is None:
        return -1.0
    action = next(a for a in problem.actions if a.name == mig.action)
    d = extra_delay(asset, action, problem.vendor)
    now = expected_exposure(asset, action, problem.scenarios, problem.horizon, d,
                            problem.model_options)
    later = expected_exposure(asset, action, problem.scenarios, problem.horizon, d + 1.0,
                              problem.model_options)
    return later - now


@register_planner("cost_of_delay")
def cost_of_delay_smith(problem, budget, rng):
    """Smith's rule (weighted shortest processing time): order by
    cost-of-delay rate divided by migration effort (complexity), then fill
    the budget. Smith's rule is exact for sequencing a single team with
    linear delay costs; here it is a heuristic ordering."""
    def key(a):
        return cost_of_delay(problem, a) / a.complexity
    order = sorted(problem.assets, key=key, reverse=True)
    return make_plan("cost_of_delay", fill_in_order(problem, order, budget))


@register_planner("random_migrate")
def random_migrate(problem, budget, rng):
    order = list(problem.assets)
    rng.shuffle(order)
    return make_plan("random_migrate", fill_in_order(problem, order, budget))


@register_planner("migrate_only_optimal")
def migrate_only_optimal(problem, budget, rng):
    """Best possible plan if migration were the only action (exact)."""
    options = restrict(problem.options, MIGRATE_ACTIONS)
    return make_plan("migrate_only_optimal", solve_exact(options, budget))


@register_planner("opt_no_retention")
def opt_no_retention(problem, budget, rng):
    """Exact optimum without the retention-reduction actions (ablation)."""
    allowed = {o.action for opts in problem.options.values() for o in opts}
    allowed -= {"retain", "retain_purge"}
    return make_plan("opt_no_retention", solve_exact(restrict(problem.options, allowed), budget))


@register_planner("greedy_action")
def greedy_action(problem, budget, rng):
    """Action-aware greedy: repeatedly take the best exposure-per-cost upgrade."""
    options = problem.options
    picks = defer_choices(options)
    spent = 0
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
                    best = (score, a, o, extra)
        if best is None:
            break
        _, a, o, extra = best
        picks[a] = o
        spent += extra
    return make_plan("greedy_action", picks)


@register_planner("optimizer")
def optimizer(problem, budget, rng):
    """Action-aware exact optimizer (all registered actions)."""
    return make_plan("optimizer", solve_exact(problem.options, budget))


def run_planners(problem, budget, rng, names=None):
    from .registry import PLANNER_REGISTRY
    names = list(names) if names else list(PLANNER_REGISTRY)
    return [PLANNER_REGISTRY[n](problem, budget, rng) for n in names]
