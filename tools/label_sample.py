"""python tools/label_sample.py: writes docs/labelling/sample.md, the labels that the user checks. The sample is drawn by a fixed seed."""
import json
import random
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from convgate.tables import load_labels

SIZE, SEED = 20, 20261225
OUT = ROOT / "docs" / "labelling"


def entry(n, key, found):
    task, bug = key
    attempts = ", ".join(attempt for attempt, _ in found)
    one = found[0][1]
    return (f"{n}. **{task.replace('_', ' ')}**, {bug.replace('_', ' ')} ({one['kind']}; solutions {attempts})\n"
            f"   - The spec: {one['rule']}\n   - The code: {one['does']}\n")


def main():
    bugs = defaultdict(list)
    for task, labels in sorted(load_labels().items()):
        for attempt, mistakes in sorted(labels.items()):
            for mistake in mistakes:
                bugs[task, mistake["bug"]].append((attempt, mistake))
    reviews = [{(one["task"], one["bug"]): one["kind"] for one in json.loads((OUT / f"review-{n}.json").read_text(encoding="utf-8"))}
               for n in (1, 2)]
    agreed = sorted(key for key, found in bugs.items() if found[0][1]["agreed"])
    differ = sorted(key for key, found in bugs.items() if not found[0][1]["agreed"])
    split = [key for key in differ if key in reviews[0] and reviews[0][key] != reviews[1][key]]
    outvoted = [key for key in differ if key not in split]
    sample = sorted(random.Random(SEED).sample(agreed, SIZE))
    parts = [f"# Labels for you to check\n\n{len(bugs)} different bugs; all three sortings agree on {len(agreed)} of them.\n",
             f"## A. {SIZE} drawn at random from those {len(agreed)}\n\n"
             "Does the code break the rule as described, and is it another rule (convention), a slip (logic) or a crash?\n",
             *(entry(n, key, bugs[key]) for n, key in enumerate(sample, 1)),
             f"## B. {len(split)} on which the two reviewers differ\n\nThe kind given is what two of the three say.\n",
             *(entry(n, key, bugs[key]) for n, key in enumerate(split, SIZE + 1)),
             f"## C. {len(outvoted)} on which both reviewers changed what the labeller said\n\nThe kind given is the reviewers'.\n",
             *(entry(n, key, bugs[key]) for n, key in enumerate(outvoted, SIZE + len(split) + 1))]
    (OUT / "sample.md").write_text("\n".join(parts), encoding="utf-8", newline="\n")
    print(len(sample), len(split), len(outvoted))


if __name__ == "__main__":
    main()
