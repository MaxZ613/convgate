"""Set C, as docs/set-c.md fixes it: solutions written by a model for all 24 tasks.

python -m convgate.set_c plan      what would be sent, and the most it can cost. Sends nothing
python -m convgate.set_c collect   makes the paid calls that have no saved reply yet, only once the graders are frozen
python -m convgate.set_c check     runs the saved attempts, in Docker, through the truth check
"""
import sys
from collections import Counter
from concurrent.futures import ThreadPoolExecutor

from convgate import pilot
from convgate.score import require_frozen
from convgate.task import TASKS, Task
from convgate.truth import Truth

MODEL, ATTEMPTS = pilot.OLDER, 10


def names(tasks=TASKS):
    return sorted(path.parent.name for path in tasks.glob("*/spec.md"))


def jobs(tasks=TASKS):
    """(request, where its reply is saved) for every attempt."""
    return [(pilot.request(name, MODEL), tasks / name / "attempts" / "c" / f"{number:02}.json")
            for name in names() for number in range(1, ATTEMPTS + 1)]


def check():
    summary = []
    for name in names():
        truth = Truth(Task(TASKS / name))
        paths = sorted((TASKS / name / "attempts" / "c").glob("*.json"))
        with ThreadPoolExecutor(pilot.CONTAINERS) as pool:
            found = list(pool.map(lambda path: pilot.verdict(truth, path), paths))
        for path, (kind, note) in zip(paths, found):
            print(f"{name:<16} {path.stem}  {kind:<9} {note}", flush=True)
        kinds = Counter(kind for kind, _ in found)
        summary.append(f"{name:<16} " + "  ".join(f"{kind} {kinds[kind]}" for kind in ("right", "wrong", "unusable")))
    print("", *summary, sep="\n")


def main(action):
    if action == "check":
        return check()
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
    if len(sys.argv) != 2 or sys.argv[1] not in ("plan", "collect", "check"):
        sys.exit(__doc__)
    main(sys.argv[1])
