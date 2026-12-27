"""The calls to newer models: what is sent, that the money stops, and the rule for going on. Nothing is sent here."""
import threading

import pytest

from convgate import set_c, stronger
from convgate.runner import untrusted

REPLY = "```python\ndef solve(data):\n    return data\n```"


class Client:
    """Stands in for the API: every reply uses this many output tokens."""

    def __init__(self, tokens_out, fail_at=None):
        self.sent, self.tokens_out, self.fail_at, self.lock, self.messages = [], tokens_out, fail_at, threading.Lock(), self

    def create(self, **sent):
        with self.lock:
            self.sent.append(sent)
            if len(self.sent) == self.fail_at:
                raise RuntimeError("refused")
        reply = {"stop_reason": "end_turn", "content": [{"type": "text", "text": REPLY}],
                 "usage": {"input_tokens": 1000, "output_tokens": self.tokens_out}}
        return type("Reply", (), {"to_dict": lambda self: reply})()


def test_the_calls_are_those_of_the_plan(tmp_path):
    first, second = stronger.jobs(1, tmp_path), stronger.jobs(2, tmp_path)
    jobs = first + second
    assert (len(first), len(second), len({path for _, path in jobs})) == (360, 240, 600)
    assert {sent["model"] for sent, _ in first[:3]} == set(stronger.PRICE)
    assert {sent["model"] for sent, _ in second[:2]} == {sent["model"] for sent, _ in second} == {"claude-haiku-5-5", "claude-sonnet-5"}
    assert {path.stem for _, path in second} == {"06", "07", "08", "09", "10"}
    old = {path.parts[-4]: sent for sent, path in set_c.jobs(tmp_path)}
    for sent, path in jobs:
        assert sent["thinking"] == {"type": "disabled"} and sent["output_config"] == {"effort": "high"}
        same = old[path.parts[-5]]
        assert (sent["messages"], sent["max_tokens"]) == (same["messages"], same["max_tokens"])
        assert untrusted(path.with_suffix(".py")) and path.parent.name == sent["model"]


def test_every_call_is_made_once_and_a_later_run_makes_none(tmp_path):
    jobs, client = stronger.jobs(2, tmp_path)[:30], Client(1000)
    total = stronger.collect(client, jobs)
    assert len(client.sent) == 30 and all(path.exists() and path.with_suffix(".py").exists() for _, path in jobs)
    again = Client(1000)
    assert stronger.collect(again, jobs) == pytest.approx(total) and not again.sent


def test_the_cap_holds_even_if_every_reply_is_as_long_as_it_may_be(tmp_path):
    jobs, client = stronger.jobs(2, tmp_path), Client(16_000)
    total = stronger.collect(client, jobs, cap=3)
    assert 2 < total <= 3 and 0 < len(client.sent) < 240
    assert stronger.collect(Client(16_000), jobs, cap=3) <= 3  # what an earlier run spent counts


def test_an_error_stops_the_calls_and_keeps_what_was_paid_for(tmp_path):
    jobs, client = stronger.jobs(2, tmp_path), Client(1000, fail_at=10)
    with pytest.raises(RuntimeError, match="refused"):
        stronger.collect(client, jobs)
    assert len(client.sent) < 25
    assert sum(path.exists() for _, path in jobs) == len(client.sent) - 1


def test_a_model_needs_enough_wrong_solutions_in_enough_tasks():
    assert stronger.enough({n: 4 for n in range(6)})
    assert not stronger.enough({n: 3 for n in range(6)})  # 18
    assert not stronger.enough({n: 5 for n in range(5)} | {5: 0})  # 25, but in 5 tasks


def test_nothing_is_sent_before_the_graders_are_frozen(monkeypatch):
    def refuse():
        raise SystemExit("locked")

    monkeypatch.setattr(stronger, "require_frozen", refuse)
    monkeypatch.setattr(stronger, "collect", lambda *_: pytest.fail("a call was made"))
    monkeypatch.setattr(stronger, "spent", lambda _: 0.01)
    stronger.main("plan")
    with pytest.raises(SystemExit, match="locked"):
        stronger.main("collect")
