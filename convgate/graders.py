"""The graders. They see a solution's outputs on their own inputs, and never open the truth folder."""
import random

from convgate import runner

SEED = 1
N = 200


def random_inputs(task, seed=SEED, n=N):
    rng = random.Random(seed)
    return [task.generate(rng) for _ in range(n)]


def grade(task, path, seed=SEED, n=N, command=runner.LOCAL):
    """{grader: why it rejects the solution, or None if it passes}."""
    naive = [example["input"] for example in task.examples]
    inputs = naive + random_inputs(task, seed, n)
    results = runner.run(path, inputs, command)
    reasons = [result.error or task.checker.check(data, result.value) for data, result in zip(inputs, results)]

    def first(reasons):
        return next((reason for reason in reasons if reason), None)

    return {"naive": first(reasons[: len(naive)]), "more examples": first(reasons)}
