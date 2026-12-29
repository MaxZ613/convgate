"""Comparing an answer with a second one: when outputs count as the same, what is saved, and the averages. Hand-written solutions only."""
import json
import random
from fractions import Fraction

import pytest

from convgate import runner, second_answer as s, stronger_score
from convgate.measure import targeted_stream
from convgate.task import TASKS, load_module

A, B, C = s.MODELS  # the two main models, and the third


# When two outputs count as the same

def test_whole_numbers_are_the_same_in_both_spellings_and_true_is_not_a_number():
    def one(value):
        return s.digest(s.form("t", None, value))

    assert one({"a": 1, "b": [2.0]}) == one({"b": [2], "a": 1.0})
    assert one(-0.0) == one(0)
    assert len({one(value) for value in (1, True, "1", None, [1], 1.5, 0, False)}) == 8
    assert one(2**53 + 1) != one(float(2**53))
    assert len(one(1)) == s.DIGEST
    assert s.has_whole_float([{"a": 2.0}]) and not s.has_whole_float([1, 1.5, True, "1.0"])


def same_top(one, other, k):
    first, second = (s.form("window_top", {"k": k}, [pairs]) for pairs in (one, other))
    return s.digest(first) == s.digest(second)


def test_window_top_leaves_out_only_what_a_tie_leaves_open():
    assert same_top([["a", 5], ["b", 3], ["c", 3]], [["a", 5], ["c", 3], ["b", 3]], 4)  # another order
    assert same_top([["a", 5], ["b", 3]], [["a", 5], ["c", 3]], 2)  # another key kept at the cut
    assert not same_top([["a", 5], ["b", 3]], [["a", 5], ["c", 3]], 3)  # the list isn't full, so nothing was cut
    assert not same_top([["a", 5], ["b", 3]], [["c", 5], ["b", 3]], 2)  # above the cut there is no choice
    assert not same_top([["a", 5], ["b", 3]], [["a", 5], ["b", 2]], 2)
    assert not same_top([["a", 5], ["b", 3]], [["a", 5]], 2)
    assert same_top([["a", 5.0]], [["a", 5]], 1)


def test_window_top_lists_that_are_never_right_are_compared_as_they_are():
    rising = [["b", 3], ["a", 5]]
    assert same_top(rising, rising, 2) and not same_top(rising, [["a", 5], ["b", 3]], 2)
    twice, too_long = [["a", 3], ["a", 3]], [["a", 3], ["b", 3], ["c", 3]]
    assert not same_top(twice, [["a", 3], ["b", 3]], 2)
    assert not same_top(too_long, [["a", 3], ["c", 3], ["b", 3]], 2)
    assert s.form("window_top", {"k": 1}, "oops") == "oops" and s.form("window_top", {"k": 1}, [None, 3]) == [None, 3]


def test_the_form_of_window_top_is_exact():
    """Against trying every set of totals: two lists have one form exactly if some totals allow both."""
    folder = TASKS / "window_top"
    check, rng, seen = load_module(folder / "check.py").check, random.Random(1), set()
    worlds = [{key: total for key, total in zip("abc", (x, y, z)) if total is not None}
              for x in (None, 1, 2) for y in (None, 1, 2) for z in (None, 1, 2)]

    def allows(world, pairs, k):
        events = [{"t": 0, "key": key, "value": total} for key, total in world.items()]
        return check({"events": events, "start": 0, "width": 1, "count": 1, "k": k}, [pairs]) is None

    for _ in range(1500):
        k = rng.choice((1, 2, 3))
        one, other = ([[key, rng.choice((1, 2))] for key in rng.sample("abc", rng.randint(0, k))] for _ in range(2))
        if any(pairs != sorted(pairs, key=lambda pair: -pair[1]) for pairs in (one, other)):
            continue
        both = any(allows(world, one, k) and allows(world, other, k) for world in worlds)
        assert same_top(one, other, k) is both, (one, other, k)
        seen.add(both)
    assert seen == {True, False}


def test_daily_z_accepts_two_scores_that_one_exact_value_allows():
    assert s.close(0, 1.9e-6) and not s.close(0, 2.1e-6)
    assert s.close(-1e-6, 1e-6) and s.close(100, 100.00019) and not s.close(100, 100.00021)
    assert s.close(-100, -100.00019) and not s.close(-100, 100)
    assert s.close(None, None) and not s.close(None, 0) and not s.close(True, 1) and not s.close("1", 1)
    assert s.same_scores([None, 1], [None, 1.0000001]) and not s.same_scores([1], [1, 1])
    assert s.same_scores("oops", "oops") and not s.same_scores("oops", [1]) and not s.same_scores([[1]], [1])
    assert s.close(10**400, 10**400 + 1) and not s.close(10**400, 1)


def test_the_accepted_range_ends_where_the_spec_says():
    off = Fraction(1, 10**6)
    for number in (0, 0.5, 1 - 5e-7, 1, 1 + 5e-7, 3.7, -0.5, -1, -20.25):
        low, high = s.accepting(number)
        for exact, outside in ((low, -1), (high, 1)):
            assert abs(Fraction(number) - exact) == off * max(1, abs(exact))
            beyond = exact + outside * Fraction(1, 10**12)
            assert abs(Fraction(number) - beyond) > off * max(1, abs(beyond))


# What is saved

@pytest.fixture
def tasks(tmp_path, monkeypatch):
    """One invented task: the answer to n is n. The hardened grader only knows that it isn't negative. The seed is the first input."""
    folder = tmp_path / "tasks" / "echo"
    folder.mkdir(parents=True)
    for name, text in {
        "valid.py": "def problem(data): return None",
        "targeted_inputs.py": "def generate(rng):\n    rng.n = getattr(rng, 'n', 0) + 1\n    return rng.n",
        "properties.py": "def check(data, output): return 'negative' if output < 0 else None\ndef changes(data, rng): return []\ndef compare(*_): return None",
        "check.py": "def check(data, output): return None if output == data else 'wrong'",
        "examples.json": '[{"input": 100, "output": 100}]',
    }.items():
        (folder / name).write_text(text, encoding="utf-8")
    monkeypatch.setattr(s, "TASKS", tmp_path / "tasks")

    def write(name, source):
        path = folder / f"{name}.py"
        path.write_text(source, encoding="utf-8")
        return path

    return write


def test_a_line_holds_everything_up_to_the_first_error(tasks):
    fine = s.run_one("echo", tasks("fine", "def solve(n): return n"), 20, (1, 2))
    assert fine["errors"] == fine["hardened"] == [None, None] and not fine["naive_rejects"] and fine["size"] == 20
    assert [len(one) for one in fine["outputs"]] == [20 * s.DIGEST] * 2

    crash = s.run_one("echo", tasks("crash", "def solve(n): return -1 if n == 4 else 1 // (n != 8) * float(n)"), 20, (1, 2))
    assert len(crash["reasons"]) == 1 and "ZeroDivisionError" in crash["reasons"][0]
    assert crash["errors"] == [7, 7] and crash["hardened"] == [3, 3] and crash["whole_floats"] == [0, 0]
    assert [len(one) for one in crash["outputs"]] == [7 * s.DIGEST] * 2
    assert s.first_difference("echo", fine["outputs"][0], crash["outputs"][0]) == 3

    at_once = s.run_one("echo", tasks("at_once", "def solve(n): raise ValueError"), 5, (1,))
    assert at_once["errors"] == at_once["hardened"] == [0] and at_once["outputs"] == [""] and at_once["naive_rejects"]


def test_running_out_of_time_on_other_seeds_is_no_error(tasks, monkeypatch):
    """With one timeout the runner gives up on the rest, which is then run by itself."""
    monkeypatch.setattr(runner, "INPUT_LIMIT", 1)
    monkeypatch.setattr(runner, "MAX_TIMEOUTS", 1)
    path = tasks("slow", "import time\ndef solve(n):\n    if n == 7: time.sleep(9)\n    return n")
    line = s.run_one("echo", path, 20, (1, 2))
    assert line["errors"] == [6, 6] and line["trouble"] == {runner.TIMED_OUT: 2}
    assert [len(one) for one in line["outputs"]] == [6 * s.DIGEST] * 2


def test_a_slow_start_or_example_is_tried_once_more(tasks, monkeypatch):
    path, real, calls = tasks("fine", "def solve(n): return n"), runner.run, []

    def busy_at_first(path, inputs, command=None):
        calls.append(1)
        if len(calls) == 1:
            return [runner.Result(error=f"does not load: {runner.TIMED_OUT} after 60 s")] * len(inputs)
        if len(inputs) == 1 and not any(call == "example" for call in calls):
            calls.append("example")
            return [runner.Result(error=f"{runner.TIMED_OUT} after 5 s")]
        return real(path, inputs, command)

    monkeypatch.setattr(runner, "run", busy_at_first)
    found = s.run_one("echo", path, 20, (1, 2))
    assert "example" in calls and found["errors"] == [None, None] and not found["naive_rejects"]


@pytest.mark.parametrize("task", ["window_top", "daily_z"])
def test_correct_solutions_agree_and_places_are_the_graders(task):
    folder, seeds = TASKS / task, (1, 2, 3)
    right = [s.run_one(task, path, 50, seeds) for path in sorted(folder.glob("correct/*/*.py"))]
    assert len(right) >= 3
    for one in right:
        assert one["errors"] == one["hardened"] == [None] * 3
        assert all(s.first_difference(task, a, b) is None for other in right for a, b in zip(one["outputs"], other["outputs"]))
    path = sorted(folder.glob("wrong/a/*.py"))[0]
    wrong = s.run_one(task, path, 200, seeds)
    assert wrong["hardened"] == [hit and hit[0] for hit in stronger_score.places(folder, path, "targeted", seeds)["hardened"]]
    assert any(s.first_difference(task, a, b) is not None for a, b in zip(wrong["outputs"], right[0]["outputs"]))


def test_the_correct_solutions_of_window_top_really_break_ties_differently():
    """Otherwise the test above would show nothing about ties."""
    folder = TASKS / "window_top"
    stream = targeted_stream(load_module(folder / "targeted_inputs.py").generate, lambda *_: [], 1)
    outputs = [[json.dumps(one.value) for one in runner.run(path, [case.data for case in stream])] for path in sorted(folder.glob("correct/*/*.py"))]
    assert any(one != outputs[0] for one in outputs)


# Carrying on

def test_collect_resumes_and_replaces_an_unfinished_line(tasks, tmp_path, monkeypatch, capsys):
    class Here:  # in place of a pool: other processes would not see the invented task
        def __init__(self, _): pass
        def __enter__(self): return self
        def __exit__(self, *_): return False

        def submit(self, function, *args):
            future = s_future()
            try:
                future.set_result(function(*args))
            except Exception as error:
                future.set_exception(error)
            return future

    from concurrent.futures import Future as s_future
    monkeypatch.setattr(s, "ProcessPoolExecutor", Here)
    paths = {("echo", A, name): (tasks(name, "def solve(n): return n"), False) for name in ("01", "02", "03")}
    out, file = tmp_path / "out", tmp_path / "out" / "echo.jsonl"
    s.collect({key: paths[key] for key in list(paths)[:2]}, out, 1, 5, (1,))
    whole = file.read_text(encoding="utf-8")
    assert whole.count("\n") == 2 and "2 of 2 done" in capsys.readouterr().out
    file.write_text(whole[:-20], encoding="utf-8", newline="\n")  # killed in the second line

    ran, run_one = [], s.run_one
    monkeypatch.setattr(s, "run_one", lambda task, path, *rest: ran.append(path.stem) or run_one(task, path, *rest))
    s.collect(paths, out, 1, 5, (1,))
    assert ran == ["02", "03"] and "3 of 3 done" in capsys.readouterr().out
    assert file.read_text(encoding="utf-8").startswith(whole)
    s.collect(paths, out, 1, 5, (1,))
    assert ran == ["02", "03"]
    s.collect(paths, out, 1, 5, (1,), redo=[("echo", A, "02")])
    assert ran.pop() == "02" and len(ran) == 2 and file.read_text(encoding="utf-8").count("\n") == 3
    s.collect(paths, out, 1, 20, (1,))  # another size needs new lines, one for each answer
    assert len(ran) == 5 and {line["size"] for line in s.saved_lines(file).values()} == {20}
    assert file.read_text(encoding="utf-8").count("\n") == 3

    def docker_down(task, path, *rest):
        if path.stem == "02":
            raise RuntimeError("no docker")
        return run_one(task, path, *rest)

    monkeypatch.setattr(s, "run_one", docker_down)
    with pytest.raises(SystemExit, match="1 answers have no line"):
        s.collect(paths, out, 1, 5, (1,))
    assert [line["size"] for line in s.saved_lines(file).values()] == [5, 20, 5]  # the old line of 02 stays, and isn't taken for a new one
    with pytest.raises(SystemExit, match="different sizes"):
        s.read(paths, out, {})


def test_packed_lines_are_read_only_without_the_file_itself(tmp_path):
    file = tmp_path / "t.jsonl"
    old, new = ({(A, "1"): {"model": A, "answer": "1", "size": size}} for size in (5, 20))
    s.write_lines(file, old)
    s.pack(tmp_path)
    s.write_lines(file, new)
    assert s.saved_lines(file) == new
    file.unlink()
    assert s.saved_lines(file) == old and s.saved_lines(tmp_path / "u.jsonl") == {}


def test_nothing_runs_if_a_grader_changed(monkeypatch):
    def refuse():
        raise SystemExit("changed")

    monkeypatch.setattr(s.again, "require_frozen", refuse)
    monkeypatch.setattr(s, "collect", lambda *_: pytest.fail("ran"))
    monkeypatch.setattr("sys.argv", ["second_answer", "collect"])
    with pytest.raises(SystemExit, match="changed"):
        s.main()


# The numbers. An answer's outputs are given as letters, one per input, the same on both seeds.

def line(outputs, rejects=False, error=None, hardened=None, size=20, trouble=None):
    """`error`: from this place on there is no output."""
    text = outputs * size if len(outputs) == 1 else outputs
    text = text[:error]
    return {"size": size, "naive_rejects": rejects, "trouble": trouble or {}, "reasons": [], "errors": [error] * 2, "whole_floats": [None] * 2,
            "hardened": [error if hardened is None else hardened] * 2, "outputs": ["".join(letter * s.DIGEST for letter in text)] * 2}


def checks(rows):
    """`rows` is {(task, model, answer): (is it wrong, line)}"""
    return s.Checks({key: one for key, (_, one) in rows.items()}, {key: wrong for key, (wrong, _) in rows.items()})


def test_who_checks_whom():
    rows = {("t", model, n): (True, line("r")) for model in (A, B, C) for n in "12"} | {("u", A, "1"): (True, line("r"))}
    found, one = checks(rows), ("t", A, "1")
    assert found.checkers(one, "same") == [("t", A, "2")]
    assert found.checkers(one, "other") == [("t", B, "1"), ("t", B, "2")]
    assert found.checkers(("t", B, "2"), "other") == [("t", A, "1"), ("t", A, "2")]
    assert found.checkers(one, C) == [("t", C, "1"), ("t", C, "2")] and found.checkers(one, A) == found.checkers(one, "same")
    with pytest.raises(ValueError):
        found.places(one, one)
    with pytest.raises(SystemExit, match="no checker"):
        found.checkers(("u", A, "1"), "same")


def test_an_error_on_either_side_or_both_flags_from_there_on():
    rows = {("t", A, "fine"): (False, line("r")), ("t", A, "stops"): (True, line("r", error=7)), ("t", A, "earlier"): (True, line("r", error=3)),
            ("t", A, "differs"): (True, line("r" * 5 + "x" * 15))}
    found = checks(rows)

    def place(one, other):
        assert found.places(("t", A, one), ("t", A, other)) == found.places(("t", A, other), ("t", A, one))
        return found.places(("t", A, one), ("t", A, other))[0]

    assert place("fine", "stops") == 7 and place("stops", "earlier") == 3
    assert place("differs", "stops") == 5 and place("differs", "earlier") == 3 and place("fine", "differs") == 5
    assert [found.passes(("t", A, "fine"), ("t", A, "stops"), size) for size in (5, 7, 8)] == [1, 1, 0]


def test_the_examples_flag_a_candidate_but_not_a_checker():
    rows = {("t", A, "1"): (True, line("x", rejects=True)), ("t", A, "2"): (True, line("x"))}
    found = checks(rows)
    assert found.passes(("t", A, "1"), ("t", A, "2"), 20) == 0 and found.passes(("t", A, "2"), ("t", A, "1"), 20) == 1
    assert found.agree(("t", A, "1"), ("t", A, "2"), 20) == 1


def test_an_always_wrong_checker_misses_nothing_and_raises_only_false_alarms():
    rows = {("t", A, "1"): (True, line("x")), ("t", A, "2"): (False, line("r")), ("t", B, "1"): (True, line("p")), ("t", B, "2"): (True, line("q"))}
    found = checks(rows)
    assert found.rate([("t", A, "1")], "other") == {"t": 0}
    assert s.flagged(found.rate([("t", A, "2")], "other")) == {"t": 1}


def test_checkers_then_candidates_then_tasks():
    """Task t: A's x1 agrees with 1 of 2 of A's others, y with none: mean 1/4, not 1/6 or a pooled share."""
    rows = {("t", A, "x1"): (True, line("x")), ("t", A, "x2"): (False, line("x")), ("t", A, "y"): (True, line("y")),
            ("t", B, "1"): (False, line("x")), ("t", B, "2"): (True, line("x")), ("t", B, "3"): (True, line("z")), ("t", B, "4"): (True, line("z"))}
    found = checks(rows)
    bad = found.candidates(True, (A,))
    assert found.rate(bad, "same") == {"t": pytest.approx((1 / 2 + 0) / 2)}
    assert found.rate(bad, "other") == {"t": pytest.approx((2 / 4 + 0) / 2)}
    assert found.rate(bad, "other", only=False) == found.rate(bad, "other", only=True) == {"t": pytest.approx(1 / 8)}
    assert found.both_wrong(bad, "other") == ({"t": pytest.approx((1 / 3 + 0) / 2)}, 6)
    assert found.both_wrong(bad, "same") == ({"t": 0}, 2)  # x1 with y, and y with x1


def test_the_tests_and_a_checker_together_flag_what_either_flags():
    late = line("x")
    late["hardened"] = [None, 10]
    rows = {("t", A, "1"): (True, late), ("t", A, "2"): (True, line("x")), ("t", A, "3"): (True, line("y"))}
    found, one = checks(rows), ("t", A, "1")
    assert found.rate([one], None) == {"t": 0.5}
    assert found.rate([one], "same") == {"t": 0.5}
    assert found.rate([one], "same", tests=True) == {"t": 0.25}
    assert found.rate([one], "same", size=5, tests=True) == {"t": 0.5}


# The report

def many(same="x", other="r", tasks=8):
    """In every task A has two wrong answers that agree, and B has right ones that don't."""
    rows = {}
    for n in range(tasks):
        rows |= {(f"t{n}", A, "1"): (True, line("x")), (f"t{n}", A, "2"): (True, line(same)), (f"t{n}", A, "3"): (False, line("r")),
                 (f"t{n}", B, "1"): (False, line(other)), (f"t{n}", B, "2"): (False, line(other)),
                 (f"t{n}", C, "1"): (True, line("x")), (f"t{n}", C, "2"): (False, line("r"))}
    return {key: one for key, (_, one) in rows.items()}, {key: wrong for key, (wrong, _) in rows.items()}


def test_the_report_has_every_part_with_its_numbers():
    text = s.report(*many())
    assert "Wrong candidates: 16 candidates in 8 tasks; 32 pairs with the same model, 32 pairs with the other model" in text
    assert "Right candidates: 24 candidates in 8 tasks" in text
    assert "**Misses: detected.** -50.0 points (-50.0 to -50.0); lower in 8 of 8 tasks" in text.replace("higher in 0, ", "")
    assert all(f"## {n}. " in text for n in range(1, 6)) and "- without shift_pay and room_bookings: " in text and "- without t3: " in text
    assert "| other model | 0 (at most" in text and "sign flip over 8 tasks: p = 0.0" in text


def test_every_table_holds_the_right_numbers():
    """Worked out by hand. All 8 tasks are alike, so every interval is a point. a1 first differs from a right answer at place 20, b3 at 30."""
    rows = {}
    for n in range(8):
        task = {(A, "a1"): (True, line("r" * 20 + "x" * 30, size=50)), (A, "a2"): (True, line("x", size=50, hardened=0)), (A, "a3"): (False, line("r", size=50)),
                (B, "b1"): (False, line("r", size=50, hardened=10)), (B, "b2"): (True, line("x", size=50, hardened=10)),
                (B, "b3"): (True, line("r" * 30 + "y" * 20, size=50)), (C, "c1"): (True, line("x", size=50)), (C, "c2"): (False, line("r", size=50))}
        rows |= {(f"t{n}", *key): one for key, one in task.items()}
    text = s.report({key: one for key, (_, one) in rows.items()}, {key: wrong for key, (wrong, _) in rows.items()})

    def point(share):
        return {0: "0 (at most 31% of tasks)", 100: "all"}.get(share, f"{share}% ({share}% to {share}%)")

    for way, misses, alarms in (("same model", 25.0, 50.0), ("other model", 50.0, 33.3), ("hardened tests", 50.0, 50.0),
                                ("same model and hardened tests", 25.0, 75.0), ("other model and hardened tests", 33.3, 66.7)):
        assert f"\n| {way} | {point(misses)} | {point(alarms)} |" in text
    assert f"| same model | {point(25.0)} | {point(25.0)} | {point(0)} |" in text  # misses, with a right checker, with a wrong one
    assert f"| other model | {point(50.0)} | {point(16.7)} | {point(33.3)} |" in text
    assert f"| same model | 8, 32 | {point(0)} | {point(0)} | {point(0)} |" in text  # both wrong: 5, 20 and 50 inputs
    assert f"| other model | 8, 64 | {point(50.0)} | {point(50.0)} | {point(25.0)} |" in text
    assert f"| 5 | hardened tests | {point(75.0)} | {point(0)} |" in text
    assert f"| 50 | same model | {point(0)} | {point(100)} |" in text and f"| 50 | other model | {point(16.7)} | {point(66.7)} |" in text
    assert f"| {C} | {A} | 8, 8, 24 | {point(33.3)} | 8, 8, 24 | {point(33.3)} |" in text
    assert f"| {B} | hardened tests | 8, 16, - | {point(50.0)} | 8, 8, - | {point(100)} |" in text
    assert "t0 Sonnet 5 b1 (error on 0 seeds, hardened tests on 2; [])" in text and "Sonnet 5 b2 (" not in text


def test_the_part_beyond_the_plan(monkeypatch):
    """Worked out by hand from many(). Relabelled in t0, A's 3 is a wrong answer that agrees with all of B's and none of A's."""
    lines, wrong = many()
    text = s.report(lines, wrong)
    assert "| wrong | 50.0% (50.0% to 50.0%) | 0 (at most 31% of tasks) |" in text
    assert "| right | 33.3% (33.3% to 33.3%) | 44.4% (44.4% to 44.4%) |" in text
    assert "pass the examples (16 in 8 tasks): misses 50.0%" in text and "largest gaps (t0, t1, t2): -50.0 points" in text
    lines["t0", A, "1"]["naive_rejects"] = True
    assert "pass the examples (15 in 8 tasks)" in s.report(lines, wrong)
    lines["t0", A, "1"]["naive_rejects"] = False
    assert "differ on some input: none" in text and "as at first" not in text  # the two named answers aren't here
    lines["t1", C, "2"] = line("z")  # called right, and differs from A's 3 and both of B's
    assert "differ on some input: t1 3" in s.report(lines, wrong)
    monkeypatch.setattr(s, "RELABELLED", (("t0", A, "3"),))
    assert "as at first" not in s.report(lines, wrong)  # it still counts as right
    wrong["t0", A, "3"] = True
    text = s.report(lines, wrong)
    assert "**Misses: detected.** -43.8 points" in text
    assert "t0 Haiku 5.5 3 counted as right, as at first (16 wrong, 24 right): other minus same model: misses -50.0 points" in text


def test_a_right_answer_that_the_examples_reject_stops_the_table():
    lines, wrong = many()
    lines["t3", A, "3"] = line("r", rejects=True)
    with pytest.raises(SystemExit, match="calls them right: t3 Haiku 5.5 3"):
        s.report(lines, wrong)


def test_the_plans_words_for_the_main_result():
    same, other = {f"t{n}": 0.5 for n in range(8)}, {f"t{n}": 0.0 for n in range(8)}
    assert s.verdict(other, same) == "detected" and s.verdict(same, same) == "not detected"
    few = {task: 0.5 if task in ("t0", "t1", "t2", "t3", "t4") else 0.0 for task in same}
    assert "only one of the two tests" in s.verdict(other | {f"u{n}": 0.0 for n in range(2)}, few | {f"u{n}": 0.0 for n in range(2)})
    names = ["shift_pay", "room_bookings", "a", "b", "c", "d", "e", "f"]
    two_tasks = {task: 1.0 if task in s.SUSPECTS else 0.1 if task == "a" else 0.0 for task in names}
    assert s.verdict(dict.fromkeys(names, 0.0), two_tasks) == (
        "detected, and fragile: only one of the two tests finds it; not detected without shift_pay; not detected without room_bookings; "
        "not detected without shift_pay and room_bookings")


def test_a_missing_line_stops_the_table(tmp_path):
    answers = {("t", A, "1"): (None, True), ("t", A, "2"): (None, False)}
    old = {("t", A, "1"): {}}
    one = {("1"): line("x"), ("2"): line("r")}
    s.write_lines(tmp_path / "t.jsonl", {(A, "1"): {"model": A, "answer": "1"} | one["1"]})
    with pytest.raises(SystemExit, match="1 answers have no line yet, such as t Haiku 5.5 2"):
        s.read(answers, tmp_path, old)
    s.write_lines(tmp_path / "t.jsonl", {(A, n): {"model": A, "answer": n} | one[n] for n in one})
    assert s.read(answers, tmp_path, old).keys() == answers.keys()
    with pytest.raises(SystemExit, match="no earlier score"):
        s.read(answers, tmp_path, {})


def test_a_changed_hardened_result_stops_the_table_unless_time_ran_out():
    lines, wrong = many()
    key = ("t0", A, "1")
    saved = {"naive_rejects": False, "first": {"hardened": [None, 150]}, "trouble": {}}
    assert "Different, which the time limit may explain: none" in s.report(lines, wrong, {key: saved})  # 150 is beyond these 20 inputs
    changed = saved | {"first": {"hardened": [None, 15]}}
    with pytest.raises(SystemExit, match="other places than in the saved scores:\nt0 Haiku 5.5 1"):
        s.report(lines, wrong, {key: changed})
    with pytest.raises(SystemExit, match="other places"):
        s.report(lines, wrong, {key: changed | {"trouble": {"hardened": {runner.DIED: 1}, "edge": {runner.TIMED_OUT: 1}}}})
    assert "may explain: t0 Haiku 5.5 1" in s.report(lines, wrong, {key: changed | {"trouble": {"hardened": {runner.TIMED_OUT: 1}}}})
    with pytest.raises(SystemExit, match="other places"):
        s.report(lines, wrong, {key: {"naive_rejects": True, "first": {}, "trouble": {}}})
    lines[key] = line("x", rejects=True)
    s.report(lines, wrong, {key: {"naive_rejects": True, "first": {}, "trouble": {}}})  # then it was never scored


def test_the_real_answers_are_all_there_and_only_in_a_container():
    """Reads verdicts and file names only."""
    answers = s.real_answers()
    assert len(answers) == 720 and sum(wrong for key, (_, wrong) in answers.items() if key[1] in s.MAIN) == 116
    assert all(answers[key][1] for key in s.RELABELLED)  # right by the first truth inputs, wrong by the extended ones
    assert len({path for path, _ in answers.values()}) == 720
    assert all(path.exists() and runner.command_for(path) == runner.DOCKER for path, _ in answers.values())
    assert {key for key, (_, wrong) in answers.items() if wrong} <= s.saved_scores(False).keys()
