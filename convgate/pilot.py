"""The pilot of docs/pilot.md. Its values are fixed there; change them there first.

python -m convgate.pilot plan      what would be sent, and the most it can cost. Sends nothing
python -m convgate.pilot collect   makes the paid calls that have no saved reply yet
python -m convgate.pilot check     runs the saved attempts, in Docker, through the truth check
"""
import json
import re
import sys
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone

from convgate.runner import NOT_RUN
from convgate.task import TASKS, Task
from convgate.truth import Truth

ROUND_1 = ("window_top", "utc_days", "daily_z")
ROUND_2 = ("invoice_run", "loan_schedule", "shift_pay", "cohort_retention", "sensor_rollup", "season_table")
EFFORT = {"claude-haiku-5-5": "medium", "claude-sonnet-5-5": "high"}
OLDER = "claude-haiku-4-5-20251001"  # takes no effort setting, and by default doesn't think
CELLS = [(name, model) for name in ROUND_1 + ROUND_2 for model in EFFORT] + [(name, OLDER) for name in ROUND_2]
# Dollars per million tokens, in and out.
PRICE = {"claude-haiku-5-5": (0.10, 0.50), "claude-sonnet-5-5": (2.00, 10.00), OLDER: (1.00, 5.00)}
ATTEMPTS = 10
MAX_TOKENS = 16_000
AT_ONCE = 6  # calls
CONTAINERS = 4  # at once, for the check
ASK = "Reply with the complete solution in one Python code block. It must define `solve`."


def request(task_name, model):
    spec = (TASKS / task_name / "spec.md").read_text(encoding="utf-8").strip()
    sent = {"model": model, "max_tokens": MAX_TOKENS, "messages": [{"role": "user", "content": f"{spec}\n\n{ASK}"}]}
    if model in EFFORT:
        sent["output_config"] = {"effort": EFFORT[model]}
    return sent


def jobs(tasks=TASKS):
    """(request, where its reply is saved) for every attempt."""
    return [
        (request(name, model), tasks / name / "attempts" / "pilot" / model / f"{number:02}.json")
        for name, model in CELLS for number in range(1, ATTEMPTS + 1)
    ]


def code(reply):
    """(the solution, None), or (None, why the reply is unusable)."""
    if reply["stop_reason"] != "end_turn":
        return None, f"stopped: {reply['stop_reason']}"
    text = "".join(block["text"] for block in reply["content"] if block["type"] == "text")
    blocks = re.findall(r"^```(?:python|py)?[ \t]*\n(.*?)^```", text, re.DOTALL | re.MULTILINE | re.IGNORECASE)
    found = [block for block in blocks if re.search(r"^(def solve\b|solve\s*=)", block, re.MULTILINE)]
    return (found[-1], None) if found else (None, "no code block defines solve")


def cost(model, usage):
    price_in, price_out = PRICE[model]
    return (usage["input_tokens"] * price_in + usage["output_tokens"] * price_out) / 1e6


def collect_one(client, sent, path):
    """One paid call. The raw reply is saved before anything looks at it."""
    reply = client.messages.create(**sent).to_dict()
    path.parent.mkdir(parents=True, exist_ok=True)
    saved = {"date": datetime.now(timezone.utc).isoformat(timespec="seconds"), "request": sent, "reply": reply}
    with open(path, "x", encoding="utf-8", newline="\n") as file:
        json.dump(saved, file, indent=1, ensure_ascii=False)
    solution, _ = code(reply)
    if solution is not None:
        path.with_suffix(".py").write_text(solution, encoding="utf-8", newline="\n")
    return cost(sent["model"], reply["usage"])


def collect(client, todo):
    """Makes the calls. The first error stops those not started yet; a later run picks up the rest."""
    spent = 0
    with ThreadPoolExecutor(AT_ONCE) as pool:
        running = [pool.submit(collect_one, client, sent, path) for sent, path in todo]
        try:
            for done, future in enumerate(running, 1):
                spent += future.result()
                print(f"{done} of {len(todo)} saved, ${spent:.2f} so far", flush=True)
        except BaseException:
            pool.shutdown(cancel_futures=True)
            raise
    return spent


def verdict(truth, path):
    """(right, wrong or unusable, a note) for one saved reply."""
    _, unusable = code(json.loads(path.read_text(encoding="utf-8"))["reply"])
    if unusable:
        return "unusable", unusable
    failures, not_run = truth.failures(path.with_suffix(".py"))
    if not failures:
        return "right", ""
    return "wrong", f"{len(failures)} of {len(truth.inputs)} inputs, {not_run} {NOT_RUN}; first: {failures[0].reason}"


def check():
    summary = []
    for name in ROUND_1 + ROUND_2:
        truth = Truth(Task(TASKS / name))
        for model in [model for task, model in CELLS if task == name]:
            paths = sorted((TASKS / name / "attempts" / "pilot" / model).glob("*.json"))
            with ThreadPoolExecutor(CONTAINERS) as pool:
                found = list(pool.map(lambda path: verdict(truth, path), paths))
            for path, (kind, note) in zip(paths, found):
                print(f"{name:<16} {model:<25} {path.stem}  {kind:<9} {note}", flush=True)
            kinds = Counter(kind for kind, _ in found)
            counts = "  ".join(f"{kind} {kinds[kind]}" for kind in ("right", "wrong", "unusable"))
            summary.append(f"{name:<16} {model:<25} {counts}")
    print("", *summary, sep="\n")


def main(action):
    if action == "check":
        return check()
    todo = [(sent, path) for sent, path in jobs() if not path.exists()]
    # Every character counted as a token, which is far more than it can be.
    most = sum(cost(sent["model"], {"input_tokens": len(sent["messages"][0]["content"]), "output_tokens": MAX_TOKENS})
               for sent, _ in todo)
    print(f"{len(todo)} calls to make, {len(jobs()) - len(todo)} already saved. They can cost ${most:.2f} at most.")
    if action == "plan":
        for sent, count in Counter(json.dumps(sent, indent=1, ensure_ascii=False) for sent, _ in todo).items():
            print(f"\n{count} times:\n{sent}")
    elif todo:
        import anthropic  # only needed here

        collect(anthropic.Anthropic(), todo)


if __name__ == "__main__":
    if len(sys.argv) != 2 or sys.argv[1] not in ("plan", "collect", "check"):
        sys.exit(__doc__)
    main(sys.argv[1])
