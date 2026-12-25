"""The calls of set C, and that none is made before the graders are frozen."""
import pytest

from convgate import set_c
from convgate.runner import untrusted
from convgate.task import TASKS


def test_the_calls_are_those_of_the_protocol(tmp_path):
    jobs = set_c.jobs(tmp_path)
    assert len(jobs) == len({path for _, path in jobs}) == 240
    for sent, path in jobs:
        assert sent.keys() == {"model", "max_tokens", "messages"} and sent["model"] == "claude-haiku-4-5-20251001"
        assert (TASKS / path.parts[-4] / "spec.md").read_text(encoding="utf-8").strip() in sent["messages"][0]["content"]
        assert untrusted(path.with_suffix(".py")) and "pilot" not in path.parts


def test_nothing_is_sent_before_the_graders_are_frozen(tmp_path, monkeypatch):
    def refuse():
        raise SystemExit("locked")

    monkeypatch.setattr(set_c, "require_frozen", refuse)
    monkeypatch.setattr(set_c, "jobs", lambda: [(set_c.pilot.request("utc_days", set_c.MODEL), tmp_path / "01.json")])
    monkeypatch.setattr(set_c.pilot, "collect", lambda *_: pytest.fail("a call was made"))
    set_c.main("plan")
    with pytest.raises(SystemExit, match="locked"):
        set_c.main("collect")
