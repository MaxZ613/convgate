"""How often a solution gets past a grader: over many seeds, and at several numbers of inputs."""
import random
from dataclasses import dataclass
from itertools import pairwise

from convgate import runner

SIZES = (5, 20, 50, 200)
HARDENING_SEEDS = range(1, 41)
SCORING_SEEDS = range(1001, 1041)


@dataclass
class Case:
    """One input. If a property made it by changing an earlier input, `parent` is that one's place and `change` says how."""
    data: object
    parent: int | None = None
    change: str | None = None


def plain_stream(generate, seed, n=SIZES[-1]):
    rng = random.Random(seed)
    return [Case(generate(rng)) for _ in range(n)]


def targeted_stream(generate, changes, seed, n=SIZES[-1]):
    """What both the targeted and the hardened grader try. A changed input counts as an input like any other."""
    rng, stream = random.Random(seed), []
    while len(stream) < n:
        parent, data = len(stream), generate(rng)
        stream.append(Case(data))
        stream += [Case(changed, parent, change) for change, changed in changes(data, rng)]
    return stream[:n]


def by_reference(check):
    return lambda stream, outputs, i: check(stream[i].data, outputs[i])


def by_properties(properties):
    def judge(stream, outputs, i):
        case = stream[i]
        try:
            reason = properties.check(case.data, outputs[i])
            if not reason and case.parent is not None:
                parent = stream[case.parent]
                reason = properties.compare(case.change, parent.data, outputs[case.parent], case.data, outputs[i])
        except Exception as error:  # an output of the wrong shape
            reason = f"the property failed on this output: {type(error).__name__}: {error}"
        return reason or None

    return judge


def first_failures(path, streams, judge, command=None, sizes=SIZES):
    """For each stream (place, reason) of the first case whose answer is rejected, or None."""
    found, outputs = [None] * len(streams), [[] for _ in streams]

    def take(s, i, result):
        outputs[s].append(result.value)
        reason = result.error or judge(streams[s], outputs[s], i)
        if reason:
            found[s] = (i, reason)

    for low, high in pairwise((0, *sizes)):
        block = [(s, i) for s in range(len(streams)) if not found[s] for i in range(low, min(high, len(streams[s])))]
        results = runner.run(path, [streams[s][i].data for s, i in block], command)
        for (s, i), result in zip(block, results):
            if found[s]:
                continue
            if result.error == runner.NOT_RUN:  # given up on because of other streams, so this one gets its own run
                rest = range(len(outputs[s]), min(high, len(streams[s])))
                for j, again in zip(rest, runner.run(path, [streams[s][j].data for j in rest], command)):
                    if not found[s]:
                        take(s, j, again)
            elif i == len(outputs[s]):
                take(s, i, result)
    return found


def passes(found, size):
    """On how many streams the solution gets past the grader's first `size` inputs."""
    return sum(first is None or first[0] >= size for first in found)
