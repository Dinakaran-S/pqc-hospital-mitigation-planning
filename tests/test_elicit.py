import csv
import json

import pytest

from pqcplan.elicit import aggregate, load, main
from pqcplan.params import ParamError, apply_overrides


def write(path, rows):
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["respondent_id", "role", "action", "parameter", "low", "likely", "high"])
        w.writerows(rows)


def test_aggregate_uses_median_and_counts_respondents(tmp_path):
    p = tmp_path / "r.csv"
    # TEST DATA ONLY, not real answers.
    write(p, [["a", "x", "hybridize", "cost_factor", 0.2, 0.3, 0.5],
              ["b", "x", "hybridize", "cost_factor", 0.3, 0.4, 0.6],
              ["c", "x", "hybridize", "cost_factor", 0.4, 0.5, 0.7]])
    agg = aggregate(load(p))
    assert agg[("hybridize", "cost_factor")] == {"low": 0.3, "likely": 0.4, "high": 0.6, "n": 3}


def test_cli_writes_loadable_overrides(tmp_path, capsys):
    p = tmp_path / "r.csv"
    write(p, [["a", "x", "compensate", "effectiveness", 0.2, 0.4, 0.6],
              ["a", "x", "vendor", "delay_years", 2, 4, 6]])
    assert main([str(p), str(tmp_path / "out")]) == 0
    spec = json.loads((tmp_path / "out" / "overrides_likely.json").read_text())
    apply_overrides(spec)
    assert spec["actions"]["compensate"]["effectiveness"] == 0.4
    assert spec["vendor"]["delay_years"] == 4
    assert "WARNING" in capsys.readouterr().out      # n < 3 is reported


def test_out_of_range_answer_is_rejected(tmp_path):
    p = tmp_path / "r.csv"
    write(p, [["a", "x", "compensate", "effectiveness", 0.2, 1.4, 1.5]])
    with pytest.raises(ParamError):
        main([str(p), str(tmp_path / "out")])
