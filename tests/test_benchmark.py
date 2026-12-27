from pqcplan.benchmark import GRID, SEEDS, score_planners, summarise_scores
from pqcplan.grounding import hybrid_extra_bytes, load_benchmark
from pqcplan.model import SCENARIO_SETS
from pqcplan.planners import defer_choices, make_plan
from pqcplan.score import main as score_main

# P(CRQC within 10 years) ranges from the Global Risk Institute's Quantum Threat
# Timeline reports. 2019: computed from Table 1 of the report supplied by the
# author (12%-27%). 2024 (19%-34%) and 2025 (28%-49%): as reported by Baradziej
# 2026; the primary reports were not read.
GRI_10Y_2019 = (0.12, 0.27)
GRI_10Y_2024 = (0.19, 0.34)
GRI_10Y_2025 = (0.28, 0.49)


def p10(name):
    return sum(s.probability for s in SCENARIO_SETS[name] if s.arrival_year <= 10)


def test_central_scenarios_consistent_with_2019_and_2024_ranges():
    for lo, hi in (GRI_10Y_2019, GRI_10Y_2024):
        assert lo <= p10("central-v1") <= hi


def test_central_set_is_below_the_2025_range_and_gri2025_set_matches_it():
    assert p10("central-v1") < GRI_10Y_2025[0]
    assert GRI_10Y_2025[0] <= p10("gri2025-v1") <= GRI_10Y_2025[1]
    p15 = sum(s.probability for s in SCENARIO_SETS["gri2025-v1"] if s.arrival_year <= 15)
    assert 0.51 <= p15 <= 0.70
    assert abs(sum(s.probability for s in SCENARIO_SETS["gri2025-v1"]) - 1.0) < 1e-9


def test_benchmark_is_fixed():
    assert len(SEEDS) == 20 and len(GRID) == 6


def test_scores_rank_optimizer_first_and_defer_last():
    summary = summarise_scores(score_planners())
    assert summary[0]["method"] in ("optimizer", "opt_no_retention")
    assert summary[-1]["method"] == "defer_all"
    by = {r["method"]: r for r in summary}
    assert by["optimizer"]["mean_regret_vs_best"] == 0.0
    assert by["migrate_only_optimal"]["mean_relative_exposure"] <= \
        by["rank_risk"]["mean_relative_exposure"]


def test_external_planner_is_scored():
    def my_planner(problem, budget, rng):
        return make_plan("x", defer_choices(problem.options))

    rows = score_planners(planner_names=["defer_all"], extra_planners={"mine": my_planner})
    assert {r["method"] for r in rows} == {"defer_all", "mine"}
    assert all(r["relative_exposure"] == 1.0 for r in rows)


def test_score_cli_runs(tmp_path, capsys):
    out = tmp_path / "scores.csv"
    score_main(["--out", str(out)])
    assert out.exists() and "pqcplan-bench-v1" in capsys.readouterr().out


def test_mlkem_grounding_loads():
    stats = load_benchmark()
    assert set(stats) == {"ML-KEM-512", "ML-KEM-768", "ML-KEM-1024"}
    assert stats["ML-KEM-768"]["public_key_bytes"] == 1184
    assert hybrid_extra_bytes(stats["ML-KEM-768"]) == 1184 + 1088
    assert stats["ML-KEM-512"]["handshake_us"] < stats["ML-KEM-1024"]["handshake_us"]


def test_short_horizon_set_registered_and_runs():
    from pqcplan.benchmark import scenario_set_experiment
    from pqcplan.model import SCENARIO_SETS
    assert [s.arrival_year for s in SCENARIO_SETS["short-v1"]] == [5.0, 7.0, 9.0]
    rows = scenario_set_experiment(seeds=(0,), budget_fractions=(0.25,), modes=("blocked",))
    sets = {r["scenario_set"] for r in rows}
    assert sets == {"central-v1", "gri2025-v1", "short-v1"}
    opt = {r["scenario_set"]: r["mean_relative_exposure"] for r in rows if r["method"] == "optimizer"}
    assert opt["short-v1"] >= opt["central-v1"] - 0.05
