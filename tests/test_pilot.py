import json

import pytest

from convgate import pilot

SOLUTION = "def solve(data):\n    return []\n"


class FakeClient:
    """Stands in for the paid API."""

    def __init__(self, text=f"Here:\n```python\n{SOLUTION}```\n", stop="end_turn", fail_at=None):
        self.messages, self.sent, self.fail_at = self, [], fail_at
        self.reply = {"stop_reason": stop, "usage": {"input_tokens": 1000, "output_tokens": 2000},
                      "content": [{"type": "thinking", "thinking": ""}, {"type": "text", "text": text}]}

    def create(self, **sent):
        self.sent.append(sent)
        if len(self.sent) == self.fail_at:
            raise ConnectionError("down")
        return self

    def to_dict(self):
        return self.reply


def test_the_jobs_are_those_of_the_protocol(tmp_path):
    jobs = pilot.jobs(tmp_path)
    assert len(jobs) == len({path for _, path in jobs}) == 240
    assert all("attempts" in path.parts for _, path in jobs)
    for sent, _ in jobs:
        effort = set() if sent["model"] == pilot.OLDER else {"output_config"}
        assert set(sent) == {"model", "max_tokens", "messages"} | effort
        assert len(sent["messages"]) == 1 and sent["messages"][0]["content"].endswith(pilot.ASK)


@pytest.mark.parametrize("text, expected", [
    (f"```python\n{SOLUTION}```", SOLUTION),
    (f"```\n{SOLUTION}```", SOLUTION),
    (f"```python\ndef solve(data): pass\n```\nBetter:\n```python\n{SOLUTION}```\n", SOLUTION),
    (f"```python\n{SOLUTION}```\nUse it:\n```python\nprint(solve({{}}))\n```\n", SOLUTION),
])
def test_the_last_block_defining_solve_is_the_solution(text, expected):
    assert pilot.code(FakeClient(text).reply) == (expected, None)


@pytest.mark.parametrize("client", [
    FakeClient("I can't."), FakeClient("```python\nprint(1)\n```"), FakeClient(stop="max_tokens"), FakeClient(stop="refusal"),
])
def test_unusable_replies_are_told_apart(client):
    solution, why = pilot.code(client.reply)
    assert solution is None and why


def test_replies_are_saved_whole_and_never_overwritten(tmp_path):
    client, path = FakeClient(), tmp_path / "attempts" / "01.json"
    sent = pilot.request("window_top", "claude-sonnet-5-5")
    assert pilot.collect(client, [(sent, path)]) == pytest.approx((1000 * 2 + 2000 * 10) / 1e6)
    saved = json.loads(path.read_text(encoding="utf-8"))
    assert saved["request"] == sent and saved["reply"] == client.reply
    assert path.with_suffix(".py").read_text(encoding="utf-8") == SOLUTION
    with pytest.raises(FileExistsError):
        pilot.collect(client, [(sent, path)])


def test_an_unusable_reply_is_saved_without_a_solution(tmp_path):
    path = tmp_path / "attempts" / "01.json"
    pilot.collect(FakeClient("Sorry."), [(pilot.request("utc_days", "claude-haiku-5-5"), path)])
    assert path.exists() and not path.with_suffix(".py").exists()


def test_an_error_stops_the_calls_not_started_yet(tmp_path, monkeypatch):
    monkeypatch.setattr(pilot, "AT_ONCE", 1)
    client = FakeClient(fail_at=2)
    sent = pilot.request("utc_days", "claude-haiku-5-5")
    with pytest.raises(ConnectionError):
        pilot.collect(client, [(sent, tmp_path / "attempts" / f"{n}.json") for n in range(50)])
    assert len(client.sent) < 50 and (tmp_path / "attempts" / "0.json").exists()
