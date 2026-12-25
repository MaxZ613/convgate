"""python tools/settle_labels.py: puts together the labels of set C from the six labellers and the two blind reviews.

A bug's kind is what most of the three sortings say; `agreed` tells whether all three did. What both reviewers corrected is
changed here, by name. Reads docs/labelling/proposed/ and review-1.json, review-2.json; writes labels/. Edits stay as they were.
"""
import hashlib
import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
FROM = ROOT / "docs" / "labelling"
LABELS = ROOT / "labels"
# (task, bug, attempts or None for all): new name. Kinds of new names are given where the reviews name them apart.
RENAMED = {
    ("library_loans", "running_check_uses_old_start", None): "suspension_always_after_earlier_one",
    ("shift_pay", "break_judged_after_split", ("07",)): "break_judged_per_week",
    ("rota_handover", "weekend_by_start_of_block", ("02",)): "weekend_by_start_of_24_hours",
    ("survey_scale", "inexact_mean_of_answers", ("01", "02", "05", "06", "07", "08", "09")): "inexact_mean_stops_the_code",
}
KINDS = {("survey_scale", "inexact_mean_of_answers"): "convention", ("survey_scale", "inexact_mean_stops_the_code"): "crash",
         ("rating_update", "first_absence_counted_from_second_period"): "convention"}  # the user's decision, labels/checked-by-user.md
DOES = {
    ("invoice_run", "tax_rounded_to_hundredth_of_a_cent", ("06", "07", "08", "10")):
        "the tax is rounded to a hundredth of a cent instead of to a whole cent",
    ("survey_scale", "place_among_all_sheets", None):
        "To pick a person's best sheet, it assumes that all sheets of that person stand next to each other. If others stand between "
        "them, it looks past the end of the list and stops with an error, or takes another of that person's sheets.",
    ("version_pick", "unwritten_parts_not_zero", ("02",)):
        "It compares only as many parts of the numbers as are written, so 2-rc and 2.0 don't count as having the same number, or "
        "2.1-rc and 2 do.",
}


def pick(table, task, bug, attempt):
    return next((new for (t, b, attempts), new in table.items() if (t, b) == (task, bug) and (attempts is None or attempt in attempts)), None)


def main():
    reviews = [{(one["task"], one["bug"]): one["kind"] for one in json.loads((FROM / f"review-{n}.json").read_text(encoding="utf-8"))}
               for n in (1, 2)]
    for path in sorted((FROM / "proposed").glob("*.json")):
        task, labels = path.stem, json.loads(path.read_text(encoding="utf-8"))
        saved = LABELS / f"{task}.evidence.json"
        evidence = json.loads(saved.read_text(encoding="utf-8"))
        for attempt, mistakes in labels.items():
            rows = evidence[attempt]["mistakes"]
            for n, mistake in enumerate(mistakes):
                old = mistake["bug"]
                votes = [mistake["kind"], *(review[task, old] for review in reviews)]
                new = pick(RENAMED, task, old, attempt) or old
                mistake["bug"] = rows[n]["bug"] = new
                mistake["kind"] = KINDS.get((task, new)) or Counter(votes).most_common(1)[0][0]
                mistake["agreed"] = len(set(votes)) == 1
                mistake["does"] = pick(DOES, task, old, attempt) or mistake["does"]
            source = (ROOT / "tasks" / task / "attempts" / "c" / f"{attempt}.py").read_text(encoding="utf-8")
            evidence[attempt]["made_from"] = hashlib.sha256((source + json.dumps(mistakes)).encode()).hexdigest()
        for out, data in ((LABELS / path.name, labels), (saved, evidence)):
            out.write_text(json.dumps(data, indent=1, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
