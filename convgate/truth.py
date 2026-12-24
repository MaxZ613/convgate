"""The truth check: is a solution wrong by the spec? Uses inputs and a second reference no grader sees."""
import json
import random
from dataclasses import dataclass

from convgate import runner
from convgate.task import load_module

SEED = 20261224
N = 3000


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
        generate = load_module(folder / "inputs.py").generate
        self.inputs = [generate(rng) for _ in range(n)]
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

    def failures(self, path, command=runner.LOCAL):
        """Every truth input the solution gets wrong, and how many were not run. No failures means it is right."""
        found, not_run = [], 0
        for index, (data, result) in enumerate(zip(self.inputs, runner.run(path, self.inputs, command))):
            if result.error == runner.NOT_RUN:  # only happens after failures, so it can't make a solution look right
                not_run += 1
                continue
            reason = result.error or self._judge(index, data, result.value)
            if reason:
                found.append(Failure(index, data, result.value, reason))
        return found, not_run
