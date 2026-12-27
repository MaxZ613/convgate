"""The second set of authors: its folders, which graders are scored, and how the two sets are put together."""
import json

import pytest

from convgate import again
from convgate.task import TASKS, load_module
from convgate.two import ARMS

tool = load_module(TASKS.parent / "tools" / "make_author_folders.py")


def test_the_second_set_gets_the_same_files_in_another_order(tmp_path):
    keys = []
    for name, seed in (("one", tool.SEED), ("other", tool.AGAIN[2])):
        tool.main(tmp_path / name, tmp_path / name / "authors.json", seed)
        keys.append(json.loads((tmp_path / name / "authors.json").read_text(encoding="utf-8")))
    folders = [{tuple(author.values()): tmp_path / name / number for number, author in key.items()}
               for name, key in zip(("one", "other"), keys)]
    assert keys[0] != keys[1] and folders[0].keys() == folders[1].keys() and len(folders[0]) == 48
    for author, one in folders[0].items():
        files = [{path.relative_to(folder).as_posix(): path.read_bytes() for path in folder.rglob("*") if path.is_file()}
                 for folder in (one, folders[1][author])]
        assert files[0] == files[1]


def test_as_written_is_scored_only_where_the_review_changed_the_grader(tmp_path):
    for arm in ARMS:
        (tmp_path / "t" / "again" / arm).mkdir(parents=True)
    (tmp_path / "t" / "again" / "with" / "properties_as_written.py").touch()
    assert set(again.graders("t", tmp_path)) == {"with_edge", "without_edge", "with_before"}


def test_each_task_is_averaged_over_its_two_authors():
    assert again.average({"a": 0.2, "b": 0}, {"a": 0.4, "b": 1}) == pytest.approx({"a": 0.3, "b": 0.5})
    with pytest.raises(ValueError):
        again.average({"a": 0}, {"b": 0})


@pytest.mark.parametrize("both, second, expected", [
    ([.1] * 8, [.1] * 8, True), ([-.1] * 8, [-.1] * 8, True),
    ([.1] * 8, [-.01] * 8, False), ([-.1] * 8, [.01] * 8, False),  # the second set alone points the other way
    ([.1, -.1] * 4, [.1] * 8, False), ([0] * 8, [0] * 8, False)])
def test_the_rule_fixed_in_advance(both, second, expected):
    assert again.detected(dict(enumerate(both)), dict(enumerate(second))) is expected


def test_the_main_result_uses_both_sets_after_the_review():
    def rows(with_place, without_place):
        first = {"with_edge": [with_place], "without_edge": [without_place], "with_before": [0], "without_before": [0]}
        return [{"task": str(n), "solution": "s", "bug": "b", "naive_rejects": False, "first": first} for n in range(8)]

    text = again.section("c_own", rows(None, 0), rows(None, None))
    main = [line for line in text.splitlines() if "main result" in line]
    assert len(main) == 1 and "both sets, 20 inputs: +50.0 points" in main[0] and "; not detected" in main[0]
    assert "second set, 20 inputs: no difference in any of 8 tasks" in text


def test_a_grader_the_review_left_alone_keeps_its_places():
    row = {"naive_rejects": False, "first": {"with_edge": [3], "without_edge": [5], "with_before": [1]}}
    assert again.fill_before([row])[0]["first"] == {"with_edge": [3], "without_edge": [5], "with_before": [1], "without_before": [5]}
