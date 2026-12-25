import json

from convgate.__main__ import main
from convgate.task import TASKS


def test_window_top_table(tmp_path, capsys):
    main(TASKS / "window_top", tmp_path, ["correct", "wrong/smoke"])
    table = capsys.readouterr().out
    rows = [line.split() for line in table.split("\n\n")[0].splitlines()[1:]]
    correct = [row for row in rows if row[0].startswith("correct/")]
    wrong = [row for row in rows if row[0].startswith("wrong/")]
    assert len(correct) == 4 and all(row[1:] == ["right", "passes", "passes"] for row in correct)
    assert len(wrong) >= 6 and all(row[1] == "wrong" for row in wrong)
    assert {row[0]: row[-2:] for row in wrong if row[0].startswith("wrong/smoke/")} == {
        f"wrong/smoke/{name}": ["rejects" if name == "ascending" else "passes", "rejects"]
        for name in ("ascending", "crash_on_empty", "end_included", "start_excluded", "truncated_index",
                     "zero_totals_dropped")
    }

    kept = json.loads((tmp_path / "window_top_truth_failures.json").read_text(encoding="utf-8"))
    assert set(kept) == {row[0] for row in wrong}
    assert all(set(failure) == {"index", "input", "output", "reason"} for some in kept.values() for failure in some)
    assert all(len(some) == 5 for some in kept.values()) and kept["wrong/smoke/ascending"][-1]["index"] < 100
    assert kept["wrong/smoke/crash_on_empty"][0]["input"]["events"] == []

    main(TASKS / "window_top", tmp_path, ["correct", "wrong/smoke"])
    assert capsys.readouterr().out == table
