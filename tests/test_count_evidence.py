"""Which file and which saved verdict belong to a neutral number."""
import json

from convgate.counting import FOLDER, read
from convgate.set_c import checked
from convgate import set_c
from convgate.task import TASKS, load_module

tool = load_module(TASKS.parent / "tools" / "count_evidence.py")


def test_a_number_leads_to_its_file_and_its_verdict(tmp_path):
    for kind, verdicts in (("stronger", {"m/03": "new", "m/04": "x"}), ("c", {"03": "old"})):
        (tmp_path / kind).mkdir()
        (tmp_path / kind / "t.json").write_text(json.dumps(verdicts), encoding="utf-8")
    places, saved = tool.places_and_verdicts("t", {"01": "c/03", "02": "stronger/m/03"}, tmp_path, {kind: tmp_path / kind for kind in ("stronger", "c")})
    assert saved == {"01": "old", "02": "new"}
    assert places == {"01": tmp_path / "t/attempts/c/03.py", "02": tmp_path / "t/attempts/stronger/m/03.py"}


def test_every_number_of_the_key_has_a_wrong_solution():
    for task, numbers in read(FOLDER / "key.json").items():
        places, saved = tool.places_and_verdicts(task, numbers)
        assert all(path.exists() for path in places.values()) and all(one["verdict"] == "wrong" for one in saved.values()), task


def test_what_passes_the_fewer_inputs_must_pass_them_all(monkeypatch):
    monkeypatch.setattr(set_c, "FEWER_INPUTS", {"slow": 3})
    monkeypatch.setattr(set_c, "Task", lambda folder: folder)
    monkeypatch.setattr(set_c, "Truth", lambda task: "all")
    monkeypatch.setattr(set_c, "verdict", lambda truth, path: {"verdict": path[truth], "from": truth})
    late, early, fine = ({"few": few, "all": everything} for few, everything in (("right", "wrong"), ("wrong", "wrong"), ("right", "right")))
    assert checked("slow", "few", late) == {"verdict": "wrong", "from": "all"}
    assert checked("slow", "few", early)["from"] == "few" and checked("slow", "few", fine) == {"verdict": "right", "from": "all"}
    assert checked("other", "few", late) == {"verdict": "right", "from": "few"}  # that one had all inputs from the start
