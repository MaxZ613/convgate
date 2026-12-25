"""python tools/make_label_folders.py: the closed folders in which set C is labelled, one per labeller.

They hold no grader, no set A or B, no scores and no pilot attempt. Stops if a folder is already there.
"""
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "harden" / "label"
CODE = ("runner.py", "container.py", "child.py", "task.py", "truth.py", "label.py", "set_c.py", "pilot.py", "score.py", "measure.py")
FILES = ("spec.md", "examples.json", "check.py", "random_inputs.py")  # the last only because Task loads it
# By wrong solutions, so that all have about as many; a task stays with one labeller.
GROUPS = (("bus_timetable", "cohort_retention", "field_parser", "invoice_run"),
          ("click_sessions", "daily_z", "grade_book", "library_loans"),
          ("irrigation_plan", "port_rules", "loan_schedule", "season_table"),
          ("rating_update", "sensor_rollup", "shift_pay"),
          ("room_bookings", "stock_expiry", "trailing_stats"),
          ("rota_handover", "survey_scale", "uptime_report", "version_pick"))


def main(out=OUT):
    for number, tasks in enumerate(GROUPS, 1):
        folder = out / str(number)
        folder.mkdir(parents=True)
        shutil.copy(ROOT / "docs" / "briefs" / "s5-label.md", folder / "BRIEF.md")
        for name in ("convgate", "labels", "scratch", "results/c_truth"):
            (folder / name).mkdir(parents=True)
        for name in CODE:
            shutil.copy(ROOT / "convgate" / name, folder / "convgate" / name)
        for task in tasks:
            target = folder / "tasks" / task
            target.mkdir(parents=True)
            for name in FILES:
                shutil.copy(ROOT / "tasks" / task / name, target / name)
            shutil.copytree(ROOT / "tasks" / task / "truth", target / "truth", ignore=shutil.ignore_patterns("__pycache__"))
            (target / "attempts").mkdir()
            shutil.copytree(ROOT / "tasks" / task / "attempts" / "c", target / "attempts" / "c", ignore=shutil.ignore_patterns("*.json"))
            shutil.copy(ROOT / "results" / "c_truth" / f"{task}.json", folder / "results" / "c_truth" / f"{task}.json")
        print(number, *tasks)


if __name__ == "__main__":
    main()
