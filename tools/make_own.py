"""python tools/make_own.py: for each convention mistake of set C, the solution with all its other mistakes repaired.

Written to tasks/<task>/attempts/c_own/<attempt>__<bug>.py, so they stay untrusted code that only runs in Docker. One is left out if
labels/<task>.evidence.json doesn't show that this mistake alone still makes an input fail; those are printed.
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from convgate.label import repaired


def versions(source, mistakes, evidence):
    """({bug: code}, [bugs that aren't shown on their own]) for the convention mistakes of one solution."""
    shown = {row["bug"]: row["only"] for row in evidence["mistakes"]}
    found, left_out = {}, []
    for mistake in mistakes:
        if mistake["kind"] != "convention":
            continue
        if shown[mistake["bug"]]:
            found[mistake["bug"]] = repaired(source, [other for other in mistakes if other is not mistake])
        else:
            left_out.append(mistake["bug"])
    return found, left_out


def main():
    made = 0
    for path in sorted((ROOT / "labels").glob("*.json")):
        if "." in path.stem:
            continue
        evidence = json.loads((path.parent / f"{path.stem}.evidence.json").read_text(encoding="utf-8"))
        attempts = ROOT / "tasks" / path.stem / "attempts"
        (attempts / "c_own").mkdir(exist_ok=True)
        for old in (attempts / "c_own").glob("*.py"):
            old.unlink()
        for attempt, mistakes in json.loads(path.read_text(encoding="utf-8")).items():
            source = (attempts / "c" / f"{attempt}.py").read_text(encoding="utf-8")
            found, left_out = versions(source, mistakes, evidence[attempt])
            for bug, code in found.items():
                (attempts / "c_own" / f"{attempt}__{bug}.py").write_text(code, encoding="utf-8", newline="\n")
            made += len(found)
            for bug in left_out:
                print(f"left out: {path.stem} {attempt} {bug}")
    print(f"{made} versions")


if __name__ == "__main__":
    main()
