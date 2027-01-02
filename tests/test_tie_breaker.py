"""Who is kept when two answers differ and a third one, or the hardened tests, decides. Made-up lines only."""
from itertools import permutations

import pytest

from convgate import second_answer as s, tie_breaker as t

A, B, OLD = s.MODELS


def line(letter, rejects=False, hardened=(None, None), error=None):
    """Two seeds of 20 inputs. `letter` stands for the output: one for all, or one per seed."""
    return {"size": 20, "naive_rejects": rejects, "errors": [error] * 2, "hardened": list(hardened), "outputs": [one * s.DIGEST * 20 for one in (letter * 2)[:2]]}


def votes(rows):
    """`rows`: {(model, answer): (is it wrong, line)} for one task"""
    return t.Votes({("x", *key): one for key, (_, one) in rows.items()}, {("x", *key): wrong for key, (wrong, _) in rows.items()})


def kept(letters, **changes):
    """Per seed, which of the first two is kept; the third may be missing."""
    lines = {(A, str(n)): (False, line(letter)) for n, letter in enumerate(letters)}
    for n, one in changes.items():
        lines[A, n[1:]] = (False, one)
    first, second, apart = votes(lines).outcome([("x", *key) for key in lines], 20)
    assert not first & second
    return [1 if first >> seed & 1 else 2 if second >> seed & 1 else 0 for seed in range(2)], [apart >> seed & 1 for seed in range(2)]


@pytest.mark.parametrize("letters, who, apart", [("aaa", 1, 0), ("aab", 1, 0), ("aba", 1, 1), ("baa", 2, 1), ("abc", 0, 1), ("aa", 1, 0), ("ab", 0, 1)])
def test_who_is_kept(letters, who, apart):
    assert kept(letters) == ([who] * 2, [apart] * 2)


def test_each_seed_is_decided_by_itself():
    assert kept(["ab", "ba", "aa"]) == ([1, 2], [1, 1])


def test_one_that_fails_the_examples_or_makes_an_error_agrees_with_nothing():
    for bad in (line("a", rejects=True), line("a", error=19)):
        assert kept("aaa", n0=bad) == ([2, 2], [1, 1])  # the other two still agree
        assert kept("aaa", n2=bad) == ([1, 1], [0, 0])  # the third isn't asked
        assert kept("aba", n2=bad) == ([0, 0], [1, 1])
    assert kept("aaa", n0=line("a", error=20)) == ([1, 1], [0, 0])  # past the inputs used


def test_a_third_that_agrees_with_both_settles_nothing(monkeypatch):
    one = votes({(A, str(n)): (False, line("a")) for n in range(3)})
    monkeypatch.setattr(one, "agree", lambda first, second, size: 0 if {first[2], second[2]} == {"0", "1"} else 3)
    assert one.outcome([("x", A, str(n)) for n in range(3)], 20) == (0, 0, 3)


@pytest.mark.parametrize("first, second, who", [((None, 3), (3, None), [1, 2]), ((None, None), (None, 20), [0, 0]), ((3, 3), (0, 19), [0, 0])])
def test_the_tests_keep_the_only_one_that_passes(first, second, who):
    one = votes({(A, "0"): (False, line("a", hardened=first)), (B, "0"): (False, line("b", hardened=second))})
    left, right, _ = one.outcome([("x", A, "0"), ("x", B, "0")], 20, tests=True)
    assert [1 if left >> seed & 1 else 2 if right >> seed & 1 else 0 for seed in range(2)] == who


def test_the_draws_are_all_there_once_and_use_no_answer_twice():
    one = votes({(model, str(n)): (False, line("a")) for model in (A, B, OLD) for n in range(4)})
    for way, count in {"one model": 2 * 24, "mixed": 2 * 16 * 6, "two and one": 2 * 12 * 4, "older third": 2 * 16 * 4, "pair": 32, "same pair": 24}.items():
        draws = one.draws("x", way)
        assert len(draws) == len(set(draws)) == count and all(len(set(draw)) == len(draw) for draw in draws), way
        models = [[key[1] for key in draw] for draw in draws]
        assert all(len({*names[:2]}) == (2 if way in ("mixed", "pair", "older third") else 1) for names in models)
        if way == "two and one":
            assert all(names[2] != names[0] and OLD not in names for names in models)
        if way == "older third":
            assert all(names[2] == OLD for names in models)
    thirds = [draw[2][1] for draw in one.draws("x", "mixed")]
    assert thirds.count(A) == thirds.count(B)
    assert {key[1] for draw in one.draws("x", "one model", (B,)) for key in draw} == {B}


def test_the_shares_by_hand():
    """Model A: two right, one wrong, all different inputs agree within the right ones. Model B: one right, two wrong in the same way."""
    rows = {(A, "0"): (False, line("a")), (A, "1"): (False, line("a")), (A, "2"): (True, line("w")),
            (B, "0"): (False, line("a")), (B, "1"): (True, line("v")), (B, "2"): (True, line("v")), (OLD, "0"): (True, line("z"))}
    one = votes(rows)
    found = one.shares("one model")  # A always ends right; B always wrong
    assert (found["right"]["x"], found["wrong"]["x"], found["nothing"]["x"]) == (0.5, 0.5, 0)
    assert found["asked"]["x"] == pytest.approx(2 + 2 / 3)  # one of three pairs agrees in each model

    letters = {("x", *key): one_line["outputs"][0][0] for key, (_, one_line) in rows.items()}
    right = wrong = total = 0
    for a, b, c in permutations([key for key in letters if key[1] != OLD], 3):
        if a[1] != b[1]:
            total += 1
            winner = letters[a] if letters[a] in (letters[b], letters[c]) else letters[b] if letters[b] == letters[c] else None
            right, wrong = right + (winner == "a"), wrong + (winner == "v")
    found = one.shares("mixed")
    assert (found["right"]["x"], found["wrong"]["x"]) == pytest.approx((right / total, wrong / total))
    assert one.shares("older third")["right"]["x"] == one.shares("pair")["right"]["x"] == pytest.approx(2 / 9)

    apart = one.shares("mixed", only="all")
    assert apart["asked"]["x"] == 3 and apart["right"]["x"] == pytest.approx((right / total - 2 / 9) / (7 / 9))
    assert one.shares("mixed", only=0)["right"]["x"] == 0
    alone = one.alone()
    assert (alone["right"]["x"], alone["wrong"]["x"], alone["nothing"]["x"]) == (0.5, 0.5, 0)


def test_tasks_in_which_nothing_differs_are_left_out():
    one = votes({(model, str(n)): (False, line("a")) for model in (A, B, OLD) for n in range(3)})
    assert one.shares("mixed", only="all")["right"] == {} and one.shares("mixed")["right"] == {"x": 1}


def test_the_verdict_names_what_a_difference_rests_on():
    small = {str(n): 0.0 for n in range(12)}
    assert t.verdict(dict.fromkeys(small, 0.1), small).startswith("detected (")
    assert t.verdict(small | {"0": 0.9}, small).startswith("not detected")
    few = t.verdict(small | {"0": 0.9, "1": 0.9, "2": 0.9, "3": 0.9}, small)
    assert few.startswith("detected, fragile")


def test_without_comparing_the_first_that_passes_the_tests_is_kept():
    one = votes({(A, "0"): (True, line("a", hardened=(None, 3))), (A, "1"): (False, line("b", hardened=(None, None))), (A, "2"): (False, line("b", rejects=True)),
                 (B, "0"): (False, line("b"))})
    found = one.until_passed("same pair", models=(A,))  # six ordered pairs, two seeds: 0 is kept on the first seed only, 1 always, 2 never
    assert found["right"]["x"] == pytest.approx((1 + 2 + 2 + 2) / 12)  # 0 then 1 (second seed), 1 then 0, 1 then 2, 2 then 1
    assert found["wrong"]["x"] == pytest.approx((1 + 1 + 1) / 12)  # 0 then 1, 0 then 2, 2 then 0, on the first seed
    assert found["nothing"]["x"] == pytest.approx(2 / 12)
    assert found["asked"]["x"] == pytest.approx((3 + 3 + 2 + 2 + 4 + 4) / 12)


def test_a_difference_that_shows_only_without_one_task_is_called_fragile():
    other = {str(n): 0.0 for n in range(12)}
    found = t.verdict(dict.fromkeys(other, 0.1) | {"3": -0.9}, other)
    assert found.startswith("not detected, fragile") and "detected without 3" in found


def test_pooled_counts_every_disagreement_once():
    """Task x: they differ in half the draws and a third always settles it rightly. Task y: in a tenth, always wrongly."""
    before = {"right": {"x": 0.5, "y": 0.9}, "wrong": {"x": 0.0, "y": 0.0}, "nothing": {"x": 0.5, "y": 0.1}}
    after = {"right": {"x": 1.0, "y": 0.9}, "wrong": {"x": 0.0, "y": 0.1}, "nothing": {"x": 0.0, "y": 0.0}}
    found = t.pooled(after, before)
    assert [found[name][0] for name in t.RESULTS] == pytest.approx([5 / 6, 1 / 6, 0])
    assert found["right"][1:] == pytest.approx((0, 1))


def test_only_answers_that_pass_the_examples_and_tasks_with_enough_of_them():
    rows = {(task, model, str(n)): line("a", rejects=n == 0 or (task, model, n) == ("y", B, 1)) for task in "xy" for model in (A, B, OLD) for n in range(4)}
    found = t.passing(t.Votes(rows, dict.fromkeys(rows, False)))
    assert found.tasks == ["x"] and sorted(key[1:] for key in found.lines) == sorted((model, str(n)) for model in (A, B) for n in (1, 2, 3))
