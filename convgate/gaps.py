"""The inputs added on 2026-12-29 (docs/rules.md): who fails them, gap by gap. docs/answer-key-plan.md says what is asked of the results.

python -m convgate.gaps hand <task ...>       the hand-written solutions; saves nothing
python -m convgate.gaps answers <task ...>    every saved answer of every model, in Docker. Adds the failures to results/c_truth and results/stronger_truth
python -m convgate.gaps repaired <task ...>   the labelled wrong answers with their known mistakes repaired: all of them, and all but one

Only the added inputs are run: the old ones haven't changed, so neither have their results. Each gap is a run of its own, so that an answer that
hangs on one gap is still tried on the others. Details per gap go to results/gaps/.
"""
import copy
import json
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from convgate import pilot
from convgate.counting import FIRST, FOLDER, LATER, read
from convgate.label import repaired
from convgate.stronger_score import OLD_TRUTH, TRUTH
from convgate.score import RESULTS
from convgate.task import TASKS, Task
from convgate.truth import N, Truth

OUT = RESULTS / "gaps"
CONTAINERS = 4


def write(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, indent=0, sort_keys=True) + "\n", encoding="utf-8", newline="\n")


def by_gap(truth, path):
    """{gap: (its failures as [number, reason], how many inputs weren't run)} of one solution."""
    found = {}
    for gap in dict.fromkeys(truth.gaps.values()):
        numbers = [number for number, its in truth.gaps.items() if its == gap]
        part = copy.copy(truth)
        part.inputs = [truth.inputs[number] for number in numbers]
        failures, not_run = part.failures(path)
        found[gap] = [[numbers[one.index], one.reason[:300]] for one in failures], not_run
    return found


def added(saved, found):
    """The saved verdict on the old inputs, with what the new ones show. Doing it twice changes nothing."""
    if saved["verdict"] == "unusable":
        return saved
    old = [one for one in saved["failures"] if one[0] < N]
    new = sorted(one for failures, _ in found.values() for one in failures)
    waiting = saved.get("not_run_old", saved["not_run"])
    skipped = sum(count for _, count in found.values())
    more = {"verdict": "wrong" if old or new else "right", "failures": old + new, "not_run": waiting + skipped}
    return more | ({"not_run_old": waiting} if skipped else {})


def summary(found):
    return ", ".join(f"{gap} {len(failures)}" + f" ({not_run} not run)" * bool(not_run) for gap, (failures, not_run) in found.items())


def hand(name, pool):
    truth, solutions = Truth(Task(TASKS / name)), Task(TASKS / name).solutions()
    for solution, found in zip(solutions, pool.map(lambda path: by_gap(truth, path), solutions.values())):
        print(f"{name:<17}{solution:<45}{summary(found)}", flush=True)


def usable(path):
    return not pilot.code(json.loads(path.with_suffix(".json").read_text(encoding="utf-8"))["reply"])[1]


def answers(name, pool):
    truth, details = Truth(Task(TASKS / name)), {}
    for kind, folder in (("c", OLD_TRUTH), ("stronger", TRUTH)):
        saved = read(folder / f"{name}.json")
        paths = {solution: TASKS / name / "attempts" / kind / f"{solution}.py" for solution in saved}
        paths = {solution: path for solution, path in paths.items() if usable(path)}
        for solution, found in zip(paths, pool.map(lambda path: by_gap(truth, path), paths.values())):
            before, saved[solution] = saved[solution]["verdict"], added(saved[solution], found)
            details[f"{kind}/{solution}"] = {gap: {"fails": len(failures), "not_run": not_run} for gap, (failures, not_run) in found.items()}
            flip = f"  {before} -> {saved[solution]['verdict']}" if before != saved[solution]["verdict"] else ""
            print(f"{name:<17}{kind}/{solution:<27}{before:<6}{summary(found)}{flip}", flush=True)
        (folder / f"{name}.json").write_text(json.dumps(saved, indent=0) + "\n", encoding="utf-8", newline="\n")  # as they were written before
    write(OUT / f"{name}.json", details)


def labelled(name):
    """{"c/04" or "stronger/<model>/04": its known mistakes}. What was found later replaces the first study's list."""
    found = {f"c/{attempt}": mistakes for attempt, mistakes in read(FIRST / f"{name}.json").items()} if (FIRST / f"{name}.json").exists() else {}
    if (LATER / f"{name}.json").exists():
        found |= {f"c/{attempt}": mistakes for attempt, mistakes in read(LATER / f"{name}.json").items()}
    if (FOLDER / "labels" / f"{name}.json").exists():
        numbers, labels = read(FOLDER / "key.json")[name], read(FOLDER / "labels" / f"{name}.json")
        found |= {numbers[number]: mistakes for number, mistakes in labels.items() if numbers[number].startswith("stronger/")}
    return found


def repairs(name, pool):
    truth, jobs = Truth(Task(TASKS / name)), {}
    with tempfile.TemporaryDirectory(prefix="convgate-") as box:
        for place, mistakes in labelled(name).items():
            source = (TASKS / name / "attempts" / f"{place}.py").read_text(encoding="utf-8")
            versions = {"all repaired": mistakes} | {f"only {one['bug']}": [other for other in mistakes if other is not one] for one in mistakes}
            for version, chosen in versions.items():
                try:
                    text = repaired(source, chosen)
                except ValueError:  # its edits don't fit without the others
                    continue
                path = Path(box) / str(len(jobs)) / "attempts" / "version.py"  # the folder name makes it untrusted, so Docker only
                path.parent.mkdir(parents=True)
                path.write_text(text, encoding="utf-8", newline="\n")
                jobs[place, version] = path
        found = dict(zip(jobs, pool.map(lambda path: by_gap(truth, path), jobs.values())))
    details = {}
    for (place, version), one in found.items():
        details.setdefault(place, {})[version] = {gap: {"fails": len(failures), "not_run": not_run} for gap, (failures, not_run) in one.items()}
        if version == "all repaired" and any(failures for failures, _ in one.values()):
            print(f"{name:<17}{place:<30} still fails with all repaired: {summary(one)}", flush=True)
    write(OUT / f"{name}.repaired.json", details)
    print(f"{name}: {len(found)} versions run", flush=True)


ACTIONS = {"hand": hand, "answers": answers, "repaired": repairs}

if __name__ == "__main__":
    if len(sys.argv) < 3 or sys.argv[1] not in ACTIONS:
        sys.exit(__doc__)
    with ThreadPoolExecutor(CONTAINERS) as workers:
        for task in sys.argv[2:]:
            ACTIONS[sys.argv[1]](task, workers)
