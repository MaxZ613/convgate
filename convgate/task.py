"""Finds a task's files. Knows nothing about the truth folder: only truth.py opens that."""
import importlib.util
import json
from pathlib import Path

from convgate.runner import untrusted

TASKS = Path(__file__).resolve().parents[1] / "tasks"


def load_module(path):
    """Runs the file inside this very process, so only for the task's own files."""
    if untrusted(path):
        raise ValueError(f"{path} was written by a model and may only run in a container")
    spec = importlib.util.spec_from_file_location(f"{path.parent.name}_{path.stem}", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class Task:
    def __init__(self, folder):
        self.folder = Path(folder)
        self.examples = json.loads((self.folder / "examples.json").read_text(encoding="utf-8"))
        self.checker = load_module(self.folder / "check.py")
        self.generate = load_module(self.folder / "random_inputs.py").generate

    def solutions(self):
        """{name: path}, such as "wrong/smoke/end_included"."""
        paths = sorted([*self.folder.glob("correct/*/*.py"), *self.folder.glob("wrong/*/*.py")])
        return {path.relative_to(self.folder).with_suffix("").as_posix(): path for path in paths}
