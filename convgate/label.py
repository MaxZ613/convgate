"""python -m convgate.label <task> [attempt ...]: tests the labels of set C in labels/<task>.json by repairing the mistakes.

The file: {"04": [{"bug": "slug", "kind": "convention" | "logic" | "crash", "rule": "...", "does": "...", "unclear": "" or why,
"edits": [["old text", "new text"], ...]}, ...], ...}. Edits are made in the order of the list, and each old text must occur
exactly once at its turn. Every version runs in Docker. For each mistake it shows, on truth inputs:

alone     how many failures go away when only this one is repaired (breaks: how many new ones that makes)
only      how many inputs fail when all the others are repaired and this one is left, but pass with this one repaired too

One of the two above 0 shows the mistake. They come from a part of the truth inputs, so they are no totals. An input that wasn't run,
because the version hung or died too often, counts for nothing.
"""
import copy
import hashlib
import json
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from convgate.set_c import FEWER_INPUTS
from convgate.task import TASKS, Task
from convgate.truth import N, Truth

ROOT = TASKS.parent
LABELS = ROOT / "labels"
FAILURES = ROOT / "results" / "c_truth"
KINDS = ("convention", "logic", "crash")
FIELDS = {"bug", "kind", "rule", "does", "unclear", "edits"}
QUICK = 200  # inputs that fail, and as many that don't, for the first look
CONTAINERS = 3


def repaired(source, mistakes):
    for mistake in mistakes:
        for old, new in mistake["edits"]:
            if source.count(old) != 1:
                raise ValueError(f"{mistake['bug']}: this text occurs {source.count(old)} times, not once:\n{old}")
            source = source.replace(old, new)
    return source


def problem(mistakes):
    for mistake in mistakes:
        if mistake.keys() - {"agreed"} != FIELDS or mistake["kind"] not in KINDS or not mistake["edits"]:
            return f"{mistake.get('bug')}: needs exactly the fields {', '.join(sorted(FIELDS))}, a kind of {KINDS} and edits"
    if len({mistake["bug"] for mistake in mistakes}) != len(mistakes):
        return "the same bug twice in one attempt"
    return None


class Runs:
    """Runs versions of one task's attempts on some of the truth inputs."""

    def __init__(self, name, box):
        self.truth, self.box = Truth(Task(TASKS / name), n=FEWER_INPUTS.get(name, N)), box
        self.everything = range(len(self.truth.inputs))
        self.made = 0

    def failing(self, source, indexes):
        truth = copy.copy(self.truth)
        truth.inputs = [self.truth.inputs[index] for index in indexes]
        self.made += 1
        path = self.box / str(self.made) / "attempts" / "version.py"  # the folder name makes it untrusted, so Docker only
        path.parent.mkdir(parents=True)
        path.write_text(source, encoding="utf-8", newline="\n")
        found, not_run = truth.failures(path)
        return {indexes[failure.index] for failure in found}, set(indexes[len(indexes) - not_run:])  # the last ones


def evidence(runs, source, mistakes, failed):
    """What the repairs show for one attempt. `failed` are the truth inputs it fails as it is."""
    failed = [index for index in failed if index in runs.everything]
    fine = [index for index in runs.everything if index not in set(failed)]
    quick = sorted(failed[:QUICK] + fine[:QUICK])
    left, not_run = runs.failing(repaired(source, mistakes), list(runs.everything))
    rows = []
    for n, mistake in enumerate(mistakes):
        others = mistakes[:n] + mistakes[n + 1:]
        alone = breaks = only = None  # None: its edits, or those of the others, don't fit without the rest
        for inputs in (quick, list(runs.everything)):
            if not alone:
                try:
                    still, unknown = runs.failing(repaired(source, [mistake]), inputs)
                    alone = len(set(inputs) & set(failed) - still - unknown)
                    breaks = len(still - set(failed))
                except ValueError:
                    pass
            if not only:
                try:
                    broken, _ = runs.failing(repaired(source, others), inputs)
                    only = len(broken - left - not_run)
                except ValueError:
                    pass
        rows.append({"bug": mistake["bug"], "alone": alone, "breaks": breaks, "only": only})
    return {"mistakes": rows, "left": len(left), "not_run": len(not_run), "first_left": sorted(left)[:5],
            "made_from": hashlib.sha256((source + json.dumps(mistakes)).encode()).hexdigest()}


def main(name, only, folder=LABELS, places=None, saved=None):
    """`places`: {attempt: its file}, and `saved`: {attempt: its verdict}, if they aren't those of set C."""
    labels = json.loads((folder / f"{name}.json").read_text(encoding="utf-8"))
    saved = saved or json.loads((FAILURES / f"{name}.json").read_text(encoding="utf-8"))
    out = folder / f"{name}.evidence.json"
    done = json.loads(out.read_text(encoding="utf-8")) if out.exists() else {}
    with tempfile.TemporaryDirectory(prefix="convgate-") as box, ThreadPoolExecutor(CONTAINERS) as pool:
        runs, running = Runs(name, Path(box)), {}
        for attempt in only or sorted(labels):
            done.pop(attempt, None)  # no old evidence for a changed label
            source = (places[attempt] if places else TASKS / name / "attempts" / "c" / f"{attempt}.py").read_text(encoding="utf-8")
            if wrong := problem(labels[attempt]):
                print(f"{attempt}: {wrong}")
                continue
            try:
                repaired(source, labels[attempt])
            except ValueError as error:
                print(f"{attempt}: {error}")
                continue
            failed = [index for index, _ in saved[attempt]["failures"]]
            running[attempt] = pool.submit(evidence, runs, source, labels[attempt], failed)
        for attempt, future in running.items():
            done[attempt] = found = future.result()
            rest = f"{found['left']} still fail, such as {found['first_left']}" if found["left"] else "right"
            rest += f", {found['not_run']} not run" * bool(found["not_run"])
            print(f"{attempt}: all repaired: {rest}")
            for row in found["mistakes"]:
                print(f"    {row['bug']:<40} alone {row['alone']} (breaks {row['breaks']})   only {row['only']}", flush=True)
    out.write_text(json.dumps(done, indent=1, sort_keys=True) + "\n", encoding="utf-8", newline="\n")
    missing = [attempt for attempt, one in saved.items() if one["verdict"] == "wrong" and attempt not in labels]
    if missing:
        print("wrong, without a label:", *missing)


if __name__ == "__main__":
    if len(sys.argv) < 2 or not (LABELS / f"{sys.argv[1]}.json").exists():
        sys.exit(__doc__)
    main(sys.argv[1], sys.argv[2:])
