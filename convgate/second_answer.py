"""docs/second-answer-plan.md: how often does comparing an answer with a second one catch a wrong answer, and how often a right one?

python -m convgate.second_answer collect [task ...] [--jobs N] [--size 200]   runs every answer once, in Docker; carries on where it stopped
python -m convgate.second_answer table                                        the results, from the saved lines alone
python -m convgate.second_answer pack                                         after collect: the lines as the .xz files that git keeps

`collect --redo "<task> <model> <answer>"`, named as the table names it, runs an answer again. Never run two collects for one task at the same time.
With --trial both use the hand-written solutions, dealt out to three pretended models, and keep their lines in data/.

An answer runs on the hardened grader's inputs. Its line in results/second_answer/<task>.jsonl holds, per seed, where it first makes an
error (`errors`), where the hardened grader first rejects it (`hardened`) and its outputs before the first error (`outputs`), as digests:
two outputs that count as the same have the same one. Only for daily_z, which has a tolerance, the values themselves are kept.
"""
import argparse
import base64
import hashlib
import json
import lzma
import os
import subprocess
import sys
from collections import Counter
from concurrent.futures import ProcessPoolExecutor, as_completed
from fractions import Fraction
from itertools import combinations, takewhile
from statistics import fmean

from convgate import again, runner, score
from convgate.measure import SCORING_SEEDS, SIZES, by_properties, targeted_stream
from convgate.set_c import FEWER_INPUTS, names
from convgate.stronger_score import detected, sign_flip
from convgate.tables import cell, contrast, load
from convgate.task import TASKS, load_module

ATTEMPTS, SIZE = 10, 20  # answers per model and task; inputs of the main result
MODELS = {"Haiku 5.5": "claude-haiku-5-5/", "Sonnet 5": "claude-sonnet-5/", "Haiku 4.5": ""}  # how their solutions are called in results/
MAIN = ("Haiku 5.5", "Sonnet 5")  # each of them has the other as "the other model"
OUT, TRIAL_OUT = score.RESULTS / "second_answer", score.ROOT / "data" / "second_answer_trial"
SUSPECTS = ("shift_pay", "room_bookings")  # named by the plan
# The truth check first called these right, but they stop working out a series' dates too soon after the period, and so lose a booking that is
# moved back into it from a later date. The first truth inputs only moved dates from up to about 5 days after it. Found when this table was first
# made; the truth inputs were then extended (docs/rules.md, 2026-12-28), and the answers now count as wrong.
RELABELLED = (("room_bookings", "Haiku 5.5", "09"), ("room_bookings", "Sonnet 5", "09"))
SLOW_START = tuple(f"does not load: {why}" for why in (runner.TIMED_OUT, runner.DIED))
DIGEST = 6  # characters of 6 bits


# When do two outputs count as the same?

def plain(value):
    """The value with whole numbers written one way: 1.0 becomes 1. `true` stays what it is."""
    if type(value) is float and value.is_integer():
        return int(value)
    if type(value) is list:
        return [plain(item) for item in value]
    if type(value) is dict:
        return {key: plain(item) for key, item in value.items()}
    return value


def has_whole_float(value):
    if type(value) in (list, dict):
        return any(map(has_whole_float, value.values() if type(value) is dict else value))
    return type(value) is float and value.is_integer()


def top_keys(pairs, k):
    """One window of window_top, without what the spec leaves open: the order of ties and, in a full list, which of the keys tied at the
    cut are there. Two lists have the same form exactly if one set of totals allows both. A list that no totals allow stays as it is."""
    if type(pairs) is not list or len(pairs) > k or not all(
            type(pair) is list and len(pair) == 2 and type(pair[0]) is str and type(pair[1]) is int for pair in pairs):
        return pairs
    totals = [total for _, total in pairs]
    if len({key for key, _ in pairs}) < len(pairs) or totals != sorted(totals, reverse=True):
        return pairs
    return {"totals": totals, "sure": sorted(pair for pair in pairs if len(pairs) < k or pair[1] > totals[-1])}


def form(task, data, output):
    output = plain(output)
    if task == "window_top" and type(output) is list:
        return [top_keys(pairs, data["k"]) for pairs in output]
    return output


def digest(value):
    return base64.urlsafe_b64encode(hashlib.sha256(json.dumps(value, sort_keys=True).encode()).digest())[:DIGEST].decode()


def accepting(number):
    """The lowest and highest exact value for which daily_z's spec accepts this number: at most 1e-6 * max(1, |exact|) away."""
    number, off = Fraction(number), Fraction(1, 10**6)
    if number < 0:
        low, high = accepting(-number)
        return -high, -low
    return min(number - off, number / (1 + off)), max(number + off, number / (1 - off))


def close(one, other):
    """Could one exact value make both acceptable?"""
    if type(one) not in (int, float) or type(other) not in (int, float):
        return type(one) is type(other) and one == other
    if one == other:
        return True
    low, high = sorted((one, other))
    try:  # nearly every pair is far from the border, and exact fractions are slow
        apart, allowed = high - low, 2e-6 * max(1.0, -low, high)
        if apart < 0.99 * allowed or apart > 1.01 * allowed:
            return apart < allowed
    except OverflowError:
        pass
    return accepting(high)[0] <= accepting(low)[1]


def same_scores(one, other):
    if type(one) is not list or type(other) is not list:
        return digest(one) == digest(other)
    return len(one) == len(other) and all(close(a, b) if type(a) not in (list, dict) else digest(a) == digest(b) for a, b in zip(one, other))


def first_difference(task, one, other):
    """The first place at which two answers' saved outputs for one seed differ, or None. Compares only as far as both go."""
    if one == other:
        return None
    if task == "daily_z":
        return next((i for i, (a, b) in enumerate(zip(one, other)) if not same_scores(a, b)), None)
    both = min(len(one), len(other))
    return next((i // DIGEST for i in range(0, both, DIGEST) if one[i:i + DIGEST] != other[i:i + DIGEST]), None)


# Running the answers

def run_one(task, path, size, seeds=SCORING_SEEDS):
    """What one answer's line holds. Inputs, order, judge and second tries are those of stronger_score.places."""
    folder = TASKS / task
    properties = load_module(folder / "properties.py")
    generate = score.allowed_only(load_module(folder / "targeted_inputs.py").generate, load_module(folder / "valid.py").problem)
    streams = [targeted_stream(generate, properties.changes, seed, size) for seed in seeds]
    kept = {}

    def keep(stream, outputs, _):
        kept[id(stream[0])] = outputs  # a second try starts a new list, for the same first case

    hits = score.first_hits(path, streams, keep)
    if any(hit and hit[1].startswith(SLOW_START) for hit in hits):  # a busy PC can do that; first_hits tries only other trouble again
        hits = score.first_hits(path, streams, keep)
    judge, found = by_properties(properties), {"errors": [], "hardened": [], "whole_floats": [], "outputs": []}
    for stream, hit in zip(streams, hits):
        end = hit[0] if hit else len(stream)
        outputs = kept[id(stream[0])][:end] if end else []
        if len(outputs) != end:
            raise RuntimeError(f"{path}: {len(outputs)} outputs before place {end}")
        found["errors"].append(hit and hit[0])
        found["hardened"].append(next((i for i in range(end) if judge(stream, outputs, i)), hit and hit[0]))
        found["whole_floats"].append(next((i for i in range(end) if has_whole_float(outputs[i])), None))
        forms = [form(task, case.data, output) for case, output in zip(stream, outputs)]
        found["outputs"].append(forms if task == "daily_z" else "".join(map(digest, forms)))
    rejected = score.rejected_by_examples(folder, path) and score.rejected_by_examples(folder, path)  # twice, in case the PC was busy
    return {"size": size, "naive_rejects": rejected, "trouble": score.trouble(hits), "reasons": sorted({hit[1][:100] for hit in hits if hit})} | found


def packed(path):
    return path.with_name(path.name + ".xz")


def pack(out):
    """The files that git keeps: 5 MB in place of 53. A file that isn't packed counts before its packed one."""
    for path in sorted(out.glob("*.jsonl")):
        packed(path).write_bytes(lzma.compress(path.read_bytes(), preset=9))


def saved_lines(path):
    """{(model, answer): line}. An unfinished last line, left by a run that was killed, doesn't count. Without the file, reads the packed one."""
    if path.exists():
        text = path.read_text(encoding="utf-8")
    elif packed(path).exists():
        text = lzma.decompress(packed(path).read_bytes()).decode()
    else:
        return {}
    whole = takewhile(lambda line: line.endswith("\n"), text.splitlines(keepends=True))
    return {(line["model"], line["answer"]): line for line in map(json.loads, whole)}


def write_lines(path, lines):
    path.parent.mkdir(parents=True, exist_ok=True)
    new = path.with_suffix(".new")
    new.write_text("".join(json.dumps(lines[key], separators=(",", ":")) + "\n" for key in sorted(lines)), encoding="utf-8", newline="\n")
    os.replace(new, path)


def collect(answers, out, jobs, size, seeds=SCORING_SEEDS, redo=()):
    """Runs the answers that have no line of this size yet, and those to redo. One that can't be run (Docker's fault) is named, and the rest goes on."""
    tasks = sorted({task for task, _, _ in answers})
    for task in tasks:  # takes out an unfinished line, so that the next one doesn't continue it
        write_lines(out / f"{task}.jsonl", saved_lines(out / f"{task}.jsonl"))
    done = {(task, *key) for task in tasks for key, line in saved_lines(out / f"{task}.jsonl").items() if line["size"] == size} - set(redo)
    todo = sorted(answers.keys() - done, key=lambda key: (key[0] not in FEWER_INPUTS, key))  # the slowest task first
    print(f"{len(answers) - len(todo)} of {len(answers)} done before", flush=True)
    failed = []
    with ProcessPoolExecutor(jobs) as pool:
        running = {pool.submit(run_one, key[0], answers[key][0], size, seeds): key for key in todo}
        for n, future in enumerate(as_completed(running), len(answers) - len(todo) + 1):
            task, model, answer = key = running[future]
            try:
                line = {"task": task, "model": model, "answer": answer} | future.result()
            except Exception as error:
                failed.append(key)
                print(f"not run: {' '.join(key)}: {type(error).__name__}: {error}", flush=True)
            else:
                with (out / f"{task}.jsonl").open("a", encoding="utf-8", newline="\n") as file:
                    file.write(json.dumps(line, separators=(",", ":")) + "\n")
            print(f"{n - len(failed)} of {len(answers)} done", flush=True)
    for task in tasks:
        write_lines(out / f"{task}.jsonl", saved_lines(out / f"{task}.jsonl"))
    if failed:
        raise SystemExit(f"{len(failed)} answers have no line; run it again")


# Which answers there are

def real_answers():
    """{(task, model, answer): (file, is it wrong)}, from the saved truth checks. Stops unless there are 10 per model and task."""
    found = {}
    for task in names():
        for model, prefix in MODELS.items():
            folder, attempts = ("stronger_truth", "stronger") if prefix else ("c_truth", "c")
            verdicts = json.loads((score.RESULTS / folder / f"{task}.json").read_text(encoding="utf-8"))
            mine = {name: one["verdict"] for name, one in verdicts.items() if name.startswith(prefix)}
            if len(mine) != ATTEMPTS or not set(mine.values()) <= {"right", "wrong"}:
                raise SystemExit(f"{task}, {model}: not {ATTEMPTS} answers that are right or wrong")
            for name, verdict in mine.items():
                found[task, model, name.removeprefix(prefix)] = (TASKS / task / "attempts" / attempts / f"{name}.py", verdict == "wrong")
    return found


def trial_answers():
    """The hand-written solutions in place of a model's: the right ones, then the wrong ones, dealt out in turn."""
    found = {}
    for task in names():
        folder = TASKS / task
        for n, path in enumerate([*sorted(folder.glob("correct/*/*.py")), *sorted(folder.glob("wrong/[ab]/*.py"))]):
            name = path.relative_to(folder).with_suffix("").as_posix()
            found[task, list(MODELS)[n % len(MODELS)], name] = (path, name.startswith("wrong"))
    return found


def saved_scores(trial):
    """{(task, model, answer): the earlier score}, for the answers that the hardened grader has judged on these seeds before."""
    if trial:
        old = {(row["task"], f"{part}/{row['solution']}"): row for name, part in (("b", "wrong/b"), ("kept", "correct/kept")) for row in load(name)}
        return {key: old[key[0], key[2]] for key in trial_answers() if (key[0], key[2]) in old}
    rows = [(row, model) for row in load("wrong", score.RESULTS / "stronger") for model in MAIN if row["solution"].startswith(MODELS[model])]
    rows += [(row, "Haiku 4.5") for row in load("c", score.RESULTS / "sealed")]
    return {(row["task"], model, row["solution"].removeprefix(MODELS[model])): row for row, model in rows}


# The results

def changed_scores(lines, old):
    """Answers whose hardened places are not the saved ones: (those that a time limit may explain, the others)."""
    explained, others = [], []
    for key, row in old.items():
        line = lines[key]
        same_examples, unscored = row["naive_rejects"] == line["naive_rejects"], row["naive_rejects"] and not row["first"]
        before = [place if place is not None and place < line["size"] else None for place in row["first"].get("hardened", [])]
        if same_examples and (unscored or before == line["hardened"]):  # unscored: the examples were enough then
            continue
        slow = runner.TIMED_OUT in row["trouble"].get("hardened", {}) and same_examples
        (explained if slow else others).append(" ".join(key))
    return explained, others


def read(answers, out, old, trial=False):
    """{(task, model, answer): line}; stops if one is missing or a wrong answer has no earlier score to compare with."""
    saved = {(task, *key): line for task in sorted({key[0] for key in answers}) for key, line in saved_lines(out / f"{task}.jsonl").items()}
    missing = sorted(answers.keys() - saved.keys())
    if missing:
        raise SystemExit(f"{len(missing)} answers have no line yet, such as {' '.join(missing[0])}")
    lines = {key: saved[key] for key in answers}
    if len({line["size"] for line in lines.values()}) != 1:
        raise SystemExit("the lines were made with different sizes")
    unscored = [key for key, (_, wrong) in answers.items() if wrong and key not in old]
    if unscored and not trial:
        raise SystemExit(f"{len(unscored)} wrong answers have no earlier score, such as {' '.join(unscored[0])}")
    return lines


class Checks:
    """Every answer as candidate, with every other answer to its task as checker."""

    def __init__(self, lines, wrong):
        self.lines, self.wrong, self.known = lines, wrong, {}

    def candidates(self, wrong, models=MAIN):
        return [key for key in self.lines if self.wrong[key] is wrong and key[1] in models]

    def checkers(self, candidate, kind):
        """`kind`: "same" model, the "other" of the two, or a model's name. Never the candidate itself."""
        model = candidate[1]
        if kind == "other":
            model, = set(MAIN) - {model}
        elif kind != "same":
            model = kind
        found = [key for key in self.lines if key[0] == candidate[0] and key[1] == model and key != candidate]
        if not found:
            raise SystemExit(f"{' '.join(candidate)} has no checker of the kind {kind}")
        return found

    def places(self, one, other):
        """Per seed the first place at which the two differ or one of them makes an error. The same either way round."""
        key = frozenset((one, other))
        if len(key) != 2:
            raise ValueError("an answer can't check itself")
        if key not in self.known:
            a, b = self.lines[one], self.lines[other]
            self.known[key] = [min((place for place in (first_difference(one[0], *outputs), *errors) if place is not None), default=None)
                               for outputs, errors in zip(zip(a["outputs"], b["outputs"], strict=True), zip(a["errors"], b["errors"], strict=True))]
        return self.known[key]

    def agree(self, one, other, size):
        """The share of the seeds on which nothing differs, whatever the examples say."""
        places = self.places(one, other)
        return sum(place is None or place >= size for place in places) / len(places)

    def passes(self, candidate, checker, size, tests=False):
        """The share of the seeds on which the candidate isn't flagged. With `tests`, the hardened grader may flag it as well.
        Without a checker, only that grader does."""
        line = self.lines[candidate]
        if line["naive_rejects"]:
            return 0.0
        found = [line["hardened"]] if tests or checker is None else []
        found += [self.places(candidate, checker)] if checker else []
        seeds = list(zip(*found, strict=True))
        return sum(all(place is None or place >= size for place in places) for places in seeds) / len(seeds)

    def rate(self, candidates, kind, size=SIZE, tests=False, only=None):
        """{task: the share of checks passed}, averaged over checkers, then over a task's candidates. `kind` None is the hardened grader
        alone. With `only`, the part of that share that comes from checkers that are wrong (True) or right (False)."""
        found = {}
        for one in candidates:
            checkers = self.checkers(one, kind) if kind else [None]
            found.setdefault(one[0], []).append(fmean(
                self.passes(one, checker, size, tests) if only is None or self.wrong[checker] is only else 0.0 for checker in checkers))
        return {task: fmean(shares) for task, shares in found.items()}

    def both_wrong(self, candidates, kind, size=SIZE):
        """{task: how often a wrong candidate and a wrong checker agree}, over the candidates that have a wrong checker; and the pairs."""
        found, pairs = {}, 0
        for one in candidates:
            if checkers := [key for key in self.checkers(one, kind) if self.wrong[key]]:
                pairs += len(checkers)
                found.setdefault(one[0], []).append(fmean(self.agree(one, checker, size) for checker in checkers))
        return {task: fmean(shares) for task, shares in found.items()}, pairs


def flagged(rates):
    return {task: 1 - share for task, share in rates.items()}


def without(rates, *tasks):
    return {task: share for task, share in rates.items() if task not in tasks}


def verdict(other, same):
    """The plan's words for the main result. Too few tasks for an interval count as not detected."""
    interval, flip = bool(detected(other, same)), sign_flip([other[task] - same[task] for task in same]) < 0.05
    needs = [" and ".join(left_out) for left_out in ((SUSPECTS[0],), (SUSPECTS[1],), SUSPECTS)
             if interval and not detected(without(other, *left_out), without(same, *left_out))]
    fragile = (["only one of the two tests finds it"] if interval != flip else []) + [f"not detected without {tasks}" for tasks in needs]
    return ("detected" if interval else "not detected") + (f", and fragile: {'; '.join(fragile)}" if fragile else "")


def beyond_the_plan(checks, miss):
    """How often a checker is wrong itself, the misses of candidates that pass the examples, how much the three tasks with the largest gaps
    matter, whether the answers called right agree, and the main numbers with the first labels."""
    text = ["\n## 6. Not in the plan\n", "| Candidates | Wrong checkers, same model | Wrong checkers, other model |", "|---|---|---|"]
    for title, is_wrong in (("wrong", True), ("right", False)):
        shares = []
        for kind in ("same", "other"):
            found = {}
            for one in checks.candidates(is_wrong):
                found.setdefault(one[0], []).append(fmean(checks.wrong[key] for key in checks.checkers(one, kind)))
            shares.append(cell({task: fmean(each) for task, each in found.items()}))
        text.append(f"| {title} | {' | '.join(shares)} |")
    passing = [one for one in checks.candidates(True) if not checks.lines[one]["naive_rejects"]]
    if passing:
        shares = {kind: checks.rate(passing, kind) for kind in ("same", "other", None)}
        text.append(f"\n- Wrong candidates that pass the examples ({len(passing)} in {len(shares['same'])} tasks): misses {cell(shares['same'])} with the same model, "
                    f"{cell(shares['other'])} with the other, {cell(shares[None])} with the hardened tests; other minus same: {contrast(shares['other'], shares['same'])}")
    largest = sorted(miss["same"], key=lambda task: (miss["other"][task] - miss["same"][task], task))[:3]
    if rest := without(miss["same"], *largest):
        text.append(f"- Main result without the three tasks with the largest gaps ({', '.join(largest)}): {contrast(without(miss['other'], *largest), rest)}")
    right, differ = [key for key in checks.lines if not checks.wrong[key]], Counter()
    for one, other in combinations(right, 2):
        if one[0] == other[0] and any(place is not None for place in checks.places(one, other)):
            differ[one[0]] += 1
    text.append(f"- Pairs of answers called right, of all three models, that differ on some input: {', '.join(f'{task} {n}' for task, n in sorted(differ.items())) or 'none'}")
    if all(checks.wrong.get(key) for key in RELABELLED):
        first = Checks(checks.lines, {**checks.wrong, **dict.fromkeys(RELABELLED, False)})
        bad, good = first.candidates(True), first.candidates(False)
        rates = {kind: (first.rate(bad, kind), flagged(first.rate(good, kind))) for kind in ("same", "other", None)}
        text.append(f"- With {' and '.join(map(' '.join, RELABELLED))} counted as right, as at first ({len(bad)} wrong, {len(good)} right): other minus same model: "
                    + "; ".join(f"{name} {contrast(rates['other'][n], rates['same'][n])}" for n, name in enumerate(("misses", "false alarms")))
                    + f". Hardened tests: misses {cell(rates[None][0])}, false alarms {cell(rates[None][1])}")
    return text


def report(lines, wrong, old=None):
    explained, others = changed_scores(lines, old or {})
    if others:
        raise SystemExit("the hardened grader rejects these at other places than in the saved scores:\n" + "\n".join(others))
    if refused := [" ".join(key) for key, line in lines.items() if line["naive_rejects"] and not wrong[key]]:
        raise SystemExit(f"the examples reject these, though the truth check calls them right: {', '.join(refused)}")
    checks, sizes = Checks(lines, wrong), [size for size in SIZES if size <= min(line["size"] for line in lines.values())]
    if SIZE not in sizes:
        raise SystemExit(f"the lines hold fewer than {SIZE} inputs")
    bad, good = checks.candidates(True), checks.candidates(False)
    miss = {kind: checks.rate(bad, kind) for kind in ("same", "other")}
    alarm = {kind: flagged(checks.rate(good, kind)) for kind in ("same", "other")}

    def count(candidates, *kinds):
        pairs = ", ".join(f"{sum(len(checks.checkers(one, kind)) for one in candidates)} pairs with the {kind} model" for kind in kinds)
        return f"{len(candidates)} candidates in {len({one[0] for one in candidates})} tasks" + (f"; {pairs}" if pairs else "")

    text = [f"{' and '.join(MAIN)}, {SIZE} inputs, {len(next(iter(lines.values()))['errors'])} seeds, unless it says otherwise. Shares are averaged over "
            "checkers, then a task's candidates, then tasks; intervals resample tasks. A pair is one candidate with one checker.\n",
            f"- Wrong candidates: {count(bad, 'same', 'other')}", f"- Right candidates: {count(good, 'same', 'other')}\n",
            "## 1. Main result: the other model minus the same model\n",
            f"**Misses: {verdict(miss['other'], miss['same'])}.** {contrast(miss['other'], miss['same'])}\n",
            f"False alarms: {contrast(alarm['other'], alarm['same'])}\n",
            "## 2. Against the hardened tests, on the same candidates and inputs\n", "| Check | Misses | False alarms |", "|---|---|---|"]
    ways = {"same model": ("same", False), "other model": ("other", False), "hardened tests": (None, False),
            "same model and hardened tests": ("same", True), "other model and hardened tests": ("other", True)}
    missed = {way: checks.rate(bad, kind, tests=tests) for way, (kind, tests) in ways.items()}
    alarms = {way: flagged(checks.rate(good, kind, tests=tests)) for way, (kind, tests) in ways.items()}
    text += [f"| {way} | {cell(missed[way])} | {cell(alarms[way])} |" for way in ways] + [""]
    for way in ways:
        if way != "hardened tests":
            text.append(f"- {way}, minus hardened tests: misses {contrast(missed[way], missed['hardened tests'])}; "
                        f"false alarms {contrast(alarms[way], alarms['hardened tests'])}")

    text += ["\n## 3. Why misses happen\n", "The two parts add up to the misses. A wrong checker that agrees may hold the same mistake, or neither mistake shows on these inputs.\n",
             "| Checker | Misses | Part with a right checker | Part with a wrong checker |", "|---|---|---|---|"]
    text += [f"| {kind} model | {cell(miss[kind])} | {cell(checks.rate(bad, kind, only=False))} | {cell(checks.rate(bad, kind, only=True))} |" for kind in miss]
    text += ["\nIf both are wrong, how often they agree (whatever the examples say):\n",
             "| Checker | Tasks, pairs | " + " | ".join(f"{size} inputs" for size in sizes) + " |", "|---" * (len(sizes) + 2) + "|"]
    for kind in miss:
        found = [checks.both_wrong(bad, kind, size) for size in sizes]
        text.append(f"| {kind} model | {len(found[0][0])}, {found[0][1]} | " + " | ".join(cell(rates) if rates else "none" for rates, _ in found) + " |")

    text += ["\n## 4. Descriptive\n", "| Candidate | Checker | Wrong: tasks, candidates, pairs | Misses | Right: tasks, candidates, pairs | False alarms |",
             "|---|---|---|---|---|---|"]
    for model in MODELS:
        for checker, tests in [(None, False), *((name, tests) for tests in (False, True) for name in MODELS)]:
            row, title = [], " and ".join(filter(None, (checker, "hardened tests" if tests or not checker else None)))
            for is_wrong in (True, False):
                chosen = checks.candidates(is_wrong, (model,))
                rates = checks.rate(chosen, checker, tests=tests)
                pairs = sum(len(checks.checkers(one, checker)) for one in chosen) if checker else "-"
                row += [f"{len(rates)}, {len(chosen)}, {pairs}",
                        cell(rates if is_wrong else flagged(rates)) if rates else "none"]
            text.append(f"| {model} | {title} | " + " | ".join(row) + " |")
    text += ["", "Other numbers of inputs:\n", "| Inputs | Check | Misses | False alarms |", "|---|---|---|---|"]
    for size in sizes:
        text += [f"| {size} | {way} | {cell(checks.rate(bad, kind, size, tests))} | {cell(flagged(checks.rate(good, kind, size, tests)))} |"
                 for way, (kind, tests) in ways.items()]
    text.append("")
    for size in sizes:
        text.append(f"- {size} inputs, other minus same model: misses {contrast(checks.rate(bad, 'other', size), checks.rate(bad, 'same', size))}; "
                    f"false alarms {contrast(flagged(checks.rate(good, 'other', size)), flagged(checks.rate(good, 'same', size)))}")
    for model in MAIN:
        mine, right = checks.candidates(True, (model,)), checks.candidates(False, (model,))
        if mine and right:
            text.append(f"- {model} as candidate, other minus same model: misses {contrast(checks.rate(mine, 'other'), checks.rate(mine, 'same'))}; "
                        f"false alarms {contrast(flagged(checks.rate(right, 'other')), flagged(checks.rate(right, 'same')))}")

    gaps = [miss["other"][task] - miss["same"][task] for task in miss["same"]]
    text += ["\n## 5. How fragile the main result is\n", f"- sign flip over {len(gaps)} tasks: p = {sign_flip(gaps):.3f}"]
    for left_out in [SUSPECTS, *((task,) for task in sorted(miss["same"]))]:
        rest = [without(miss[kind], *left_out) for kind in ("other", "same")]
        if rest[0]:
            text.append(f"- without {' and '.join(left_out)}: {contrast(*rest)}; {'detected' if detected(*rest) else 'not detected'}")
    text += ["\n| Task | Wrong candidates | Misses, same model | Misses, other model |", "|---|---|---|---|"]
    text += [f"| {task} | {sum(one[0] == task for one in bad)} | {miss['same'][task]:.1%} | {miss['other'][task]:.1%} |" for task in sorted(miss["same"])]

    text += beyond_the_plan(checks, miss)

    odd = [f"{' '.join(key)} (error on {sum(place is not None for place in lines[key]['errors'])} seeds, hardened tests on "
           f"{sum(place is not None for place in lines[key]['hardened'])}; {json.dumps(lines[key]['reasons'])})"
           for key in lines if not wrong[key] and any(place is not None for place in lines[key]["hardened"] + lines[key]["errors"])]
    slow = Counter(key[0] for key, line in lines.items() if runner.TIMED_OUT in line["trouble"])
    floats = Counter(key[0] for key, line in lines.items() if key[0] != "daily_z" and any(p is not None and p < SIZE for p in line["whole_floats"]))
    text += ["\n## About the runs\n",
             f"- Hardened places compared with the saved ones: {len(old or {})} answers. Different, which the time limit may explain: {', '.join(explained) or 'none'}",
             f"- Right answers that made an error or that the hardened tests reject; look at each, as they raise the false alarms: {'; '.join(odd) or 'none'}",
             f"- Answers that ran out of time on some seed: {', '.join(f'{task} {n}' for task, n in sorted(slow.items())) or 'none'}",
             "- 1 and 1.0 count as the same here, though some specs refuse 1.0. Answers that wrote a whole number as 1.0 within "
             f"{SIZE} inputs: {', '.join(f'{task} {n}' for task, n in sorted(floats.items())) or 'none'}"]
    return "\n".join(text)


def main():
    parser = argparse.ArgumentParser(prog="python -m convgate.second_answer")
    parser.add_argument("action", choices=["collect", "pack", "table"])
    parser.add_argument("tasks", nargs="*", help="collect only these")
    parser.add_argument("--jobs", type=int, default=4)
    parser.add_argument("--size", type=int, choices=SIZES, default=SIZES[-1])
    parser.add_argument("--redo", action="append", default=[], metavar="ANSWER", help="as the table names it, such as 'utc_days Sonnet 5 03'")
    parser.add_argument("--trial", action="store_true", help="the hand-written solutions in place of a model's")
    args = parser.parse_args()
    if not set(args.tasks) <= set(names()) or (args.tasks and args.action != "collect"):
        parser.error("tasks are for collect, and must exist")
    if args.redo and args.action != "collect":
        parser.error("--redo is for collect")
    answers, out = (trial_answers(), TRIAL_OUT) if args.trial else (real_answers(), OUT)
    if args.action == "collect":
        again.require_frozen()
        chosen = {key: one for key, one in answers.items() if not args.tasks or key[0] in args.tasks}
        redo = [key for key in chosen if " ".join(key) in args.redo]
        if len(redo) != len(set(args.redo)):
            parser.error("--redo names an answer that isn't there")
        return collect(chosen, out, args.jobs, args.size, redo=redo)
    if args.action == "pack":
        return pack(out)
    old = saved_scores(args.trial)
    sys.stdout.reconfigure(encoding="utf-8")
    if args.trial:
        print("TRIAL: hand-written solutions under the models' names. These numbers say nothing about the models.\n")
    print(report(read(answers, out, old, args.trial), {key: wrong for key, (_, wrong) in answers.items()}, old))


if __name__ == "__main__":
    if os.environ.get("PYTHONHASHSEED") != "0":  # as in convgate/score.py
        sys.exit(subprocess.call([sys.executable, "-m", "convgate.second_answer", *sys.argv[1:]], env={**os.environ, "PYTHONHASHSEED": "0"}))
    main()
