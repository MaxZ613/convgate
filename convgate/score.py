"""python -m convgate.score <set> [--jobs N]: how far every solution of a set gets with every grader, seeds 1001 to 1040.

Writes results/<set>.jsonl (results/sealed/ for set C), one line per solution: whether the naive examples reject it, and per grader and seed the place of
the first input that does (null if none). `a` and `tuning` may be scored at any time. The kept-aside sets only once
`python -m convgate.score freeze` has recorded the graders, and only while they are unchanged.
"""
import argparse
import hashlib
import json
from concurrent.futures import ProcessPoolExecutor

from convgate import runner
from convgate.measure import (HARDENING_SEEDS, SCORING_SEEDS, by_properties, by_reference, first_failures, plain_stream,
                              targeted_stream)
from convgate.task import TASKS, load_module

ROOT = TASKS.parent
FROZEN = ROOT / "docs" / "hardening" / "frozen.json"
RESULTS = ROOT / "results"
OPEN = {"a": "wrong/a", "tuning": "correct/tuning"}
KEPT = {"b": "wrong/b", "kept": "correct/kept", "c": "attempts/c"}
SEALED = ("c",)  # not to be opened before the user has checked the labels (docs/rules.md)
FILES = ("examples.json", "check.py", "valid.py", "random_inputs.py", "edge_inputs.py", "targeted_inputs.py", "properties.py")
CODE = ("runner.py", "child.py", "measure.py")
STREAMS = {"random": ("random",), "edge": ("edge",), "targeted": ("targeted", "hardened")}  # the last two share inputs


def fingerprints(root=ROOT):
    """{file: hash} of all that a verdict depends on, whatever the line endings."""
    paths = [root / "convgate" / name for name in CODE]
    paths += [folder.parent / name for folder in sorted(root.glob("tasks/*/spec.md")) for name in FILES]
    return {path.relative_to(root).as_posix(): hashlib.sha256(path.read_text(encoding="utf-8").encode()).hexdigest()
            for path in paths}


def require_frozen(root=ROOT, frozen=FROZEN):
    if not frozen.exists():
        raise SystemExit("the graders are not frozen yet, so only a and tuning may be scored")
    was, now = json.loads(frozen.read_text(encoding="utf-8")), fingerprints(root)
    changed = sorted(name for name in was.keys() | now.keys() if was.get(name) != now.get(name))
    if changed:
        raise SystemExit(f"changed since the graders were frozen: {', '.join(changed)}")


def rejected_by_examples(folder, path):
    examples = json.loads((folder / "examples.json").read_text(encoding="utf-8"))
    check = load_module(folder / "check.py").check
    results = runner.run(path, [example["input"] for example in examples])
    return any(result.error or check(example["input"], result.value) for example, result in zip(examples, results))


def score(folder, part, source, seeds=SCORING_SEEDS):
    """{solution: {grader: places}} for one task, one of its folders and one source of inputs."""
    generate = load_module(folder / f"{source}_inputs.py").generate
    judges = {source: by_reference(load_module(folder / "check.py").check)}
    if source == "targeted":
        properties = load_module(folder / "properties.py")
        streams = [targeted_stream(generate, properties.changes, seed) for seed in seeds]
        judges["hardened"] = by_properties(properties)
    else:
        streams = [plain_stream(generate, seed) for seed in seeds]
    return {path.stem: {grader: [hit and hit[0] for hit in first_failures(path, streams, judge)]
                        for grader, judge in judges.items()}
            for path in sorted((folder / part).glob("*.py"))}


def _naive(folder, part):
    return {path.stem: rejected_by_examples(folder, path) for path in sorted((folder / part).glob("*.py"))}


def main(name, jobs, seeds=SCORING_SEEDS):
    if name not in OPEN:
        require_frozen()
    part = (OPEN | KEPT)[name]
    folders = sorted(path.parent for path in TASKS.glob("*/spec.md"))
    with ProcessPoolExecutor(jobs) as pool:
        naive = {folder: pool.submit(_naive, folder, part) for folder in folders}
        scores = {(folder, source): pool.submit(score, folder, part, source, seeds) for folder in folders for source in STREAMS}
        lines = []
        for n, folder in enumerate(folders, 1):
            by_source = [scores[folder, source].result() for source in STREAMS]
            for solution, rejected in naive[folder].result().items():
                places = {grader: found for scored in by_source for grader, found in scored[solution].items()}
                lines.append(json.dumps({"task": folder.name, "solution": solution, "naive_rejects": rejected, "first": places}))
            print(f"{n} of {len(folders)} tasks done", flush=True)
    folder = RESULTS / "sealed" if name in SEALED else RESULTS
    folder.mkdir(parents=True, exist_ok=True)
    seen = "" if seeds is SCORING_SEEDS else "_hardening_seeds"
    out = folder / f"{name}{seen}.jsonl"
    out.write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
    print(f"{len(lines)} solutions: {out}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(prog="python -m convgate.score")
    parser.add_argument("set", choices=[*OPEN, *KEPT, "freeze"])
    parser.add_argument("--jobs", type=int, default=4)
    parser.add_argument("--hardening-seeds", action="store_true", help="seeds 1 to 40 instead, for a and tuning only")
    args = parser.parse_args()
    if args.set == "freeze":
        if FROZEN.exists():
            raise SystemExit("already frozen; a changed grader is a new version")
        FROZEN.write_text(json.dumps(fingerprints(), indent=1) + "\n", encoding="utf-8", newline="\n")
        print(f"frozen: {FROZEN}")
    elif args.hardening_seeds and args.set not in OPEN:
        parser.error("the hardening seeds are for a and tuning only")
    else:
        main(args.set, args.jobs, HARDENING_SEEDS if args.hardening_seeds else SCORING_SEEDS)
