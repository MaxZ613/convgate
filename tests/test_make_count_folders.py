"""What a labeller can find in the folder made for the counting."""
import json

from convgate.stronger import GO_ON
from convgate.stronger_score import OLD_TRUTH, TRUTH, wrong
from convgate.task import TASKS, load_module

tool = load_module(TASKS.parent / "tools" / "make_count_folders.py")


def test_every_new_wrong_solution_is_there_once_and_nothing_tells_who_wrote_it(tmp_path):
    out, key_file = tmp_path / "out", tmp_path / "key.json"
    tool.main(out, key_file)
    key = json.loads(key_file.read_text(encoding="utf-8"))
    places = [(task, *place.split("/", 1)) for task, numbers in key.items() for place in numbers.values()]
    new = {(task, solution) for task, solution in wrong(TRUTH) if solution.split("/")[0] in GO_ON}
    assert sorted((task, solution) for task, kind, solution in places if kind == "stronger") == sorted(new)
    old = [(task, solution) for task, kind, solution in places if kind == "c"]
    assert len(set(old)) == len(old) and set(old) <= wrong(OLD_TRUTH)
    assert all(1 <= sum(task == name for name, _ in old) <= tool.MIXED_IN for task in key)
    for path in out.rglob("*"):
        inside = path.relative_to(out).parts[1:]
        if path.is_file() and inside[0] == "tasks":
            assert inside[2:] in {(name,) for name in tool.FILES} or inside[2] == "truth" or inside[2:4] == ("attempts", "c"), path
            if inside[2] == "attempts":
                source = TASKS / inside[1] / "attempts" / f"{key[inside[1]][path.stem]}.py"
                assert path.read_bytes() == source.read_bytes()
        elif path.is_file():
            assert inside[0] in ("BRIEF.md", "convgate", "results"), path
            if inside[0] == "results":
                text = path.read_text(encoding="utf-8")
                assert "claude" not in text and set(json.loads(text)) == set(key[path.stem])
                assert all(one["verdict"] == "wrong" for one in json.loads(text).values())
    assert not any("claude" in str(path.relative_to(out)) for path in out.rglob("*"))
