"""The paid calls of docs/stronger-models-plan.md: attempts of newer models, without thinking, and which of them are wrong.

Step 1 (attempts 1 to 5, three models) is done. `plan` and `collect` are now about step 2: attempts 6 to 10 of the models that qualified.

python -m convgate.stronger plan      what would be sent, and what it can cost. Sends nothing
python -m convgate.stronger collect   makes the paid calls that have no saved reply yet; never spends more than CAP on step 2
python -m convgate.stronger check [task ...]   runs the saved attempts, in Docker, through the truth check, and applies the plan's rule to step 1
"""
import json
import sys
from collections import Counter, defaultdict
from concurrent.futures import FIRST_COMPLETED, ThreadPoolExecutor, wait

from convgate import pilot
from convgate.score import RESULTS, require_frozen
from convgate.set_c import FEWER_INPUTS, checked, names
from convgate.task import TASKS, Task
from convgate.truth import N, Truth

# Dollars per million tokens, in and out (platform.claude.com, 2026-12-26).
PRICE = {"claude-haiku-5-5": (0.10, 0.50), "claude-sonnet-4-6": (3.00, 15.00), "claude-sonnet-5": (2.00, 10.00)}
GO_ON = ("claude-haiku-5-5", "claude-sonnet-5")  # by step 1's rule
STEPS = {1: (range(1, 6), tuple(PRICE)), 2: (range(6, 11), GO_ON)}  # attempts, models
CAP, AT_ONCE, CONTAINERS = 5.00, 6, 6  # step 1 had its own cap, $15
ENOUGH_WRONG, ENOUGH_TASKS = 20, 6
OUT = RESULTS / "stronger_truth"


def request(task, model):
    """As for set C, with thinking off. Haiku 4.5 has no effort setting; `high` is what leaving it out means for most models."""
    return pilot.request(task, pilot.OLDER) | {"model": model, "thinking": {"type": "disabled"}, "output_config": {"effort": "high"}}


def jobs(step, tasks=TASKS):
    """(request, where its reply is saved). The first ones are one of each model, so that a refused setting shows at once."""
    attempts, models = STEPS[step]
    return [(request(task, model), tasks / task / "attempts" / "stronger" / model / f"{number:02}.json")
            for number in attempts for task in names() for model in models]


def cost(model, tokens_in, tokens_out):
    return (tokens_in * PRICE[model][0] + tokens_out * PRICE[model][1]) / 1e6


def most(sent):
    """More than this call can cost: every byte a token, and the longest reply."""
    return cost(sent["model"], len(sent["messages"][0]["content"].encode()), sent["max_tokens"])


def spent(path):
    saved = json.loads(path.read_text(encoding="utf-8"))
    usage = saved["reply"]["usage"]
    return cost(saved["request"]["model"], usage["input_tokens"], usage["output_tokens"])


def collect(client, everything, cap=CAP):
    """Makes the missing calls. A call starts only if the cap holds even when it and all running ones cost the most they can.
    The first error stops the rest; a later run picks them up."""
    total = sum(spent(path) for _, path in everything if path.exists())
    todo = [(sent, path) for sent, path in everything if not path.exists()]
    print(f"{len(todo)} calls to make; ${total:.2f} spent before", flush=True)
    running, done, count = {}, 0, len(todo)
    with ThreadPoolExecutor(AT_ONCE) as pool:
        while todo or running:
            while todo and len(running) < AT_ONCE and total + sum(map(most, running.values())) + most(todo[0][0]) <= cap:
                sent, path = todo.pop(0)
                running[pool.submit(save, client, sent, path)] = sent
            if not running:
                print(f"Stopped: another call could go over ${cap:.2f}. {len(todo)} calls not made.")
                break
            for future in wait(running, return_when=FIRST_COMPLETED).done:
                total += future.result()  # an error ends the loop; the calls already running still finish and are saved
                del running[future]
                done += 1
                if done % 10 == 0 or done == count or done <= 3:
                    print(f"{done} of {count} saved, ${total:.2f} so far", flush=True)
    return total


def save(client, sent, path):
    """One paid call. The raw reply is saved by the pilot's code before anything looks at it."""
    pilot.PRICE.setdefault(sent["model"], PRICE[sent["model"]])
    pilot.collect_one(client, sent, path)
    return spent(path)


def enough(wrong):
    """The plan's rule. `wrong` is {task: number of wrong solutions} of one model."""
    return sum(wrong.values()) >= ENOUGH_WRONG and sum(count > 0 for count in wrong.values()) >= ENOUGH_TASKS


def check(only=()):
    OUT.mkdir(parents=True, exist_ok=True)
    kinds, wrong, first = defaultdict(Counter), defaultdict(Counter), defaultdict(Counter)
    with ThreadPoolExecutor(CONTAINERS) as pool:
        for name in only or names():
            truth = Truth(Task(TASKS / name), n=FEWER_INPUTS.get(name, N))
            paths = sorted((TASKS / name / "attempts" / "stronger").glob("*/*.json"))
            found = {f"{path.parent.name}/{path.stem}": one for path, one in zip(paths, pool.map(lambda path: checked(name, truth, path), paths))}
            for key, one in found.items():
                model, number = key.split("/")
                kinds[model][one["verdict"]] += 1
                wrong[model][name] += one["verdict"] == "wrong"
                first[model][name] += one["verdict"] == "wrong" and int(number) in STEPS[1][0]
            (OUT / f"{name}.json").write_text(json.dumps(found, indent=0) + "\n", encoding="utf-8", newline="\n")
            print(f"{name:<16} wrong: " + ", ".join(f"{model} {wrong[model][name]}" for model in PRICE), flush=True)
    for model in PRICE:
        if only:  # the rule needs all tasks
            break
        tasks = sum(count > 0 for count in wrong[model].values())
        print(f"{model}: {dict(kinds[model])}, wrong in {tasks} tasks; step 1 alone: {'go on' if enough(first[model]) else 'too few'}")


def main(action, only=()):
    if action == "check":
        return check(only)
    everything = jobs(2)
    if action == "plan":
        todo = [sent for sent, path in everything if not path.exists()]
        for model in GO_ON:
            mine = [sent for sent in todo if sent["model"] == model]
            before = [spent(path) for sent, path in jobs(1) if sent["model"] == model]
            likely = len(mine) * sum(before) / len(before)
            print(f"{model}: {len(mine)} calls, likely about ${likely:.2f}")
        print(f"At most ${CAP:.2f} on these calls, whatever happens. Settings of every call: thinking off, effort high, {pilot.MAX_TOKENS} tokens at most.")
        return None
    require_frozen()
    import anthropic  # only needed here

    return collect(anthropic.Anthropic(), everything)


if __name__ == "__main__":
    if sys.argv[1:] not in (["plan"], ["collect"]) and not (sys.argv[1:2] == ["check"] and set(sys.argv[2:]) <= set(names())):
        sys.exit(__doc__)
    main(sys.argv[1], sys.argv[2:])
