"""python tools/count_evidence.py <task> [number ...]: tests the labels in docs/counting/labels/ again, in Docker, as convgate.label does for set C.
python tools/count_evidence.py later <task>       the same for Haiku 4.5's solutions in docs/counting/found_later/

For when a task's truth inputs have changed. Run `convgate.stronger check <task>` and `convgate.set_c check <task>` first.
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from convgate import label  # noqa: E402
from convgate.counting import FOLDER, LATER, read  # noqa: E402
from convgate.stronger_score import OLD_TRUTH, TRUTH  # noqa: E402
from convgate.task import TASKS  # noqa: E402


def places_and_verdicts(task, numbers, tasks=TASKS, truths=None):
    """({neutral number: file}, {neutral number: saved verdict}) for one task of the key."""
    truths = truths or {"stronger": TRUTH, "c": OLD_TRUTH}
    verdicts = {kind: json.loads((folder / f"{task}.json").read_text(encoding="utf-8")) for kind, folder in truths.items()}
    split = {number: place.split("/", 1) for number, place in numbers.items()}
    return ({number: tasks / task / "attempts" / f"{place}.py" for number, place in numbers.items()},
            {number: verdicts[kind][solution] for number, (kind, solution) in split.items()})


if __name__ == "__main__":
    key = read(FOLDER / "key.json")
    if sys.argv[1:2] == ["later"] and len(sys.argv) == 3 and (LATER / f"{sys.argv[2]}.json").exists():
        sys.exit(label.main(sys.argv[2], sorted(read(LATER / f"{sys.argv[2]}.json")), LATER))
    if len(sys.argv) < 2 or sys.argv[1] not in key or not set(sys.argv[2:]) <= set(key[sys.argv[1]]):
        sys.exit(__doc__)
    label.main(sys.argv[1], sys.argv[2:], FOLDER / "labels", *places_and_verdicts(sys.argv[1], key[sys.argv[1]]))
