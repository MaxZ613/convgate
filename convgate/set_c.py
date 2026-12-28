"""Set C, as docs/set-c.md fixes it: solutions written by a model for all 24 tasks.

python -m convgate.set_c plan      what would be sent, and the most it can cost. Sends nothing
python -m convgate.set_c collect   makes the paid calls that have no saved reply yet, only once the graders are frozen
python -m convgate.set_c check [task ...]     runs the saved attempts, in Docker, through the truth check
"""
import json
import sys
from collections import Counter
from concurrent.futures import ThreadPoolExecutor

from convgate import pilot
from convgate.score import RESULTS, require_frozen
from convgate.task import TASKS, Task
from convgate.truth import N, Truth

MODEL, ATTEMPTS = pilot.OLDER, 10
CONTAINERS = 6  # at once, for the check
# Some solutions take a second per input, and the failures of the first ones are enough. What passes them must pass all (`checked`).
FEWER_INPUTS = {"room_bookings": 300}


def names(tasks=TASKS):
    return sorted(path.parent.name for path in tasks.glob("*/spec.md"))


def jobs(tasks=TASKS):
    """(request, where its reply is saved) for every attempt."""
    return [(pilot.request(name, MODEL), tasks / name / "attempts" / "c" / f"{number:02}.json")
            for name in names() for number in range(1, ATTEMPTS + 1)]


def verdict(truth, path):
    _, unusable = pilot.code(json.loads(path.read_text(encoding="utf-8"))["reply"])
    if unusable:
        return {"verdict": "unusable", "why": unusable, "failures": [], "not_run": 0}
    failures, not_run = truth.failures(path.with_suffix(".py"))
    return {"verdict": "wrong" if failures else "right", "failures": [[f.index, f.reason[:300]] for f in failures], "not_run": not_run}


def checked(name, truth, path):
    """The verdict; for a task with fewer inputs, only a solution that is right on all N counts as right."""
    one = verdict(truth, path)
    return verdict(Truth(Task(TASKS / name)), path) if one["verdict"] == "right" and name in FEWER_INPUTS else one


def check(only):
    """Prints each verdict, and saves which truth inputs fail in results/c_truth/<task>.json."""
    out = RESULTS / "c_truth"
    out.mkdir(parents=True, exist_ok=True)
    summary = []
    with ThreadPoolExecutor(CONTAINERS) as pool:
        running = {}
        for name in only or names():
            truth = Truth(Task(TASKS / name), n=FEWER_INPUTS.get(name, N))
            paths = sorted((TASKS / name / "attempts" / "c").glob("*.json"))
            running[name] = {path.stem: pool.submit(checked, name, truth, path) for path in paths}
        for name, attempts in running.items():
            found = {attempt: future.result() for attempt, future in attempts.items()}
            for attempt, one in found.items():
                print(f"{name:<16} {attempt}  {one['verdict']:<9} {len(one['failures'])} fail, {one['not_run']} not run", flush=True)
            (out / f"{name}.json").write_text(json.dumps(found, indent=0) + "\n", encoding="utf-8", newline="\n")
            kinds = Counter(one["verdict"] for one in found.values())
            summary.append(f"{name:<16} " + "  ".join(f"{kind} {kinds[kind]}" for kind in ("right", "wrong", "unusable")))
    print("", *summary, sep="\n")


def main(action, only=()):
    if action == "check":
        return check(only)
    everything = jobs()
    todo = [(sent, path) for sent, path in everything if not path.exists()]
    # Every character counted as a token, and every reply as long as it may be: far more than it will be.
    most = sum(pilot.cost(MODEL, {"input_tokens": len(sent["messages"][0]["content"]), "output_tokens": pilot.MAX_TOKENS})
               for sent, _ in todo)
    print(f"{len(todo)} calls to {MODEL}, {len(everything) - len(todo)} already saved. They can cost ${most:.2f} at most.")
    if action == "collect" and todo:
        require_frozen()
        import anthropic  # only needed here

        pilot.collect(anthropic.Anthropic(), todo)


if __name__ == "__main__":
    if sys.argv[1:2] not in (["plan"], ["collect"], ["check"]) or not set(sys.argv[2:]) <= set(names()):
        sys.exit(__doc__)
    main(sys.argv[1], sys.argv[2:])
