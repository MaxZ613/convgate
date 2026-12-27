"""python tools/make_count_folders.py: the closed folders in which the newer models' mistakes are counted (docs/count-plan.md).

They hold no grader, score or earlier label, and don't tell who wrote a solution: the newer models' wrong solutions and some of
Haiku 4.5's get neutral numbers in a random order. The key goes to docs/counting/key.json. Stops if a folder is already there.
"""
import json
import random
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from convgate.stronger import GO_ON  # noqa: E402
from convgate.stronger_score import OLD_TRUTH, TRUTH, wrong  # noqa: E402

OUT, KEY = ROOT / "harden" / "count", ROOT / "docs" / "counting" / "key.json"
CODE = ("runner.py", "container.py", "child.py", "task.py", "truth.py", "label.py", "set_c.py", "pilot.py", "score.py", "measure.py")
FILES = ("spec.md", "examples.json", "check.py", "random_inputs.py")  # the last only because Task loads it
MIXED_IN = 2  # of Haiku 4.5's, per task
SEED = 20261227
GROUPS = (("room_bookings", "cohort_retention", "daily_z"),
          ("irrigation_plan", "port_rules", "bus_timetable"),
          ("shift_pay", "survey_scale", "trailing_stats", "grade_book"),
          ("uptime_report", "version_pick", "rating_update", "sensor_rollup"),
          ("field_parser", "stock_expiry", "rota_handover", "library_loans", "invoice_run"))


def draw(task, rng):
    """{neutral number: where the solution is}, the newer models' and Haiku 4.5's mixed."""
    new = sorted(f"stronger/{solution}" for name, solution in wrong(TRUTH) if name == task and solution.split("/")[0] in GO_ON)
    old = sorted(f"c/{solution}" for name, solution in wrong(OLD_TRUTH) if name == task)
    both = new + rng.sample(old, min(MIXED_IN, len(old)))
    rng.shuffle(both)
    return {f"{number:02}": place for number, place in enumerate(both, 1)}


def main(out=OUT, key=KEY):
    rng, drawn = random.Random(SEED), {}
    for number, tasks in enumerate(GROUPS, 1):
        folder = out / str(number)
        folder.mkdir(parents=True)
        shutil.copy(ROOT / "docs" / "briefs" / "s6-count.md", folder / "BRIEF.md")
        for name in ("convgate", "labels", "scratch", "results/c_truth"):
            (folder / name).mkdir(parents=True)
        for name in CODE:
            shutil.copy(ROOT / "convgate" / name, folder / "convgate" / name)
        for task in tasks:
            target = folder / "tasks" / task
            (target / "attempts" / "c").mkdir(parents=True)
            for name in FILES:
                shutil.copy(ROOT / "tasks" / task / name, target / name)
            shutil.copytree(ROOT / "tasks" / task / "truth", target / "truth", ignore=shutil.ignore_patterns("__pycache__"))
            verdicts = {"stronger": TRUTH, "c": OLD_TRUTH}
            verdicts = {kind: json.loads((where / f"{task}.json").read_text(encoding="utf-8")) for kind, where in verdicts.items()}
            drawn[task], shown = draw(task, rng), {}
            for neutral, place in drawn[task].items():
                shutil.copy(ROOT / "tasks" / task / "attempts" / f"{place}.py", target / "attempts" / "c" / f"{neutral}.py")
                kind, solution = place.split("/", 1)
                shown[neutral] = verdicts[kind][solution]
            (folder / "results" / "c_truth" / f"{task}.json").write_text(json.dumps(shown), encoding="utf-8", newline="\n")
        print(number, *(f"{task} {len(drawn[task])}" for task in tasks))
    key.parent.mkdir(parents=True, exist_ok=True)
    key.write_text(json.dumps(drawn, indent=1) + "\n", encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
