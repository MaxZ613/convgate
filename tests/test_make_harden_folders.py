"""What a hardener can find in the folder made for it."""
from convgate.task import TASKS, load_module

tool = load_module(TASKS.parent / "tools" / "make_harden_folders.py")


def test_a_hardener_gets_what_the_rules_allow_and_nothing_else(tmp_path):
    tool.main(tmp_path)
    found = sorted(path.relative_to(tmp_path) for path in tmp_path.rglob("*") if path.is_file())
    tasks = [path for path in found if path.parts[1] == "tasks"]
    assert sorted({path.parts[2] for path in tasks}) == sorted(path.parent.name for path in TASKS.glob("*/spec.md"))
    for path in tasks:
        inside = path.parts[3:]
        assert inside in {(name,) for name in tool.FILES} or inside[:2] in {("correct", "tuning"), ("wrong", "a")}, path
    others = {path.parts[1:] for path in found if path not in tasks}
    assert others == {("BRIEF.md",), *(("convgate", name) for name in tool.CODE)}
