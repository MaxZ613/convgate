"""The truth check: is a solution wrong by the spec? Uses inputs and a second reference no grader sees."""
import json
import random
from dataclasses import dataclass

from convgate import runner
from convgate.task import load_module

SEED = 20261224
N = 3000
MORE = 300  # inputs from a task's `generate_more`, if it has one: what was added after the first results (docs/rules.md)


class ReferencesDisagree(Exception):
    """One of the two references or checks is wrong, so there is no truth to compare with."""


@dataclass
class Failure:
    index: int
    input: dict
    output: object
    reason: str


class Truth:
    def __init__(self, task, seed=SEED, n=N):
        folder = task.folder / "truth"
        self.first = task.checker
        self.second = load_module(folder / "second_reference.py")
        rng = random.Random(seed)
        source = load_module(folder / "inputs.py")
        self.inputs = [source.generate(rng) for _ in range(n)]
        if hasattr(source, "generate_more"):  # after the others, so that those and their numbers stay as they were
            rng = random.Random(seed + 1)
            self.inputs += [source.generate_more(rng) for _ in range(MORE)]
        self.gaps = {}  # {number of an added input: the gap of docs/truth-gaps.md it was made for}
        for n, (gap, count, make) in enumerate(getattr(source, "GAPS", ())):  # also after the others
            rng = random.Random(seed + 2 + n)
            self.gaps |= dict.fromkeys(range(len(self.inputs), len(self.inputs) + count), gap)
            self.inputs += [make(rng) for _ in range(count)]
        for index, data in enumerate(self.inputs):
            for reference in (self.first.reference, self.second.reference):
                reason = self._judge(index, data, reference(data))
                if reason:
                    raise ReferencesDisagree(f"truth input {index}: a reference's own answer is rejected: {reason}")

    def _judge(self, index, data, output):
        """Why the output is wrong, or None. Both checks must say the same."""
        first, second = self.first.check(data, output), self.second.check(data, output)
        if (first is None) != (second is None):
            raise ReferencesDisagree(
                f"truth input {index}: first check: {first}; second check: {second}\n"
                f"input {json.dumps(data)}\noutput {json.dumps(output)}"
            )
        return first

    def failures(self, path, command=None):
        """Every truth input the solution gets wrong, and how many were not run. No failures means it is right."""
        found, not_run = [], 0
        for index, (data, result) in enumerate(zip(self.inputs, self._run(path, command))):
            if result.error == runner.NOT_RUN:  # only happens after failures, so it can't make a solution look right
                not_run += 1
                continue
            reason = result.error or self._judge(index, data, result.value)
            if reason:
                found.append(Failure(index, data, result.value, reason))
        return found, not_run

    def _run(self, path, command):
        """One result per input. A time limit or a dead process counts only if it happens again with that input alone, as a
        busy PC can cause it too. If one doesn't, the inputs that weren't run because of it get their turn."""
        results = []
        while True:
            start = len(results)
            results += runner.run(path, self.inputs[start:], command)
            cleared = False
            for n in range(start, len(results)):
                if (results[n].error or "").startswith((runner.TIMED_OUT, runner.DIED)):
                    again = runner.run(path, [self.inputs[n]], command)[0]
                    cleared |= again.error is None
                    results[n] = again
            skipped = [n for n in range(start, len(results)) if results[n].error == runner.NOT_RUN]
            if not (cleared and skipped):
                return results
            del results[skipped[0]:]  # the inputs not run are always the last ones
