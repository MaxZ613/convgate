# convgate

Measures whether graders notice solutions that break a stated convention ([a, b) windows, UTC days, ddof=1), and whether
a grader hardened against made-up bugs also catches the mistakes models really make.

- `docs/plan.md`: the user's one-page plan. Don't edit it without asking.
- `docs/build-plan.md`: how it gets built. Its status line says whether the user has approved it.
- `docs/rules.md`: the study's rules, in force. They win over the build plan. Any change is dated and listed there.
- `docs/progress.md`: where the work stands. When a step starts, moves to review, finishes or is blocked, update the
  block in docs/progress.md.

## Run and test

Create the environment once (Python 3.15; it borrows the pytest already installed there, so nothing is downloaded):

    py -3.15 -m venv --system-site-packages .venv

Then:

    .venv/Scripts/python.exe -m pytest tests -q

`tools/record_test_runs.py` records each run's counts in `.mc/test-runs.jsonl` (ignored by git). Leave it on.

## How to run it

    .venv/Scripts/python.exe -m convgate window_top                      # each solution: truth, then each grader
    .venv/Scripts/python.exe tasks/window_top/truth/boundaries.py        # how often each generator hits a boundary

Add `correct` or `wrong/a` to score only that folder. The first also writes the first truth failures of each wrong solution to `data/` (ignored by git). They are truth inputs:
don't show them to whoever hardens a grader. A new task is a new folder in `tasks/` with the same files as `window_top`.
It runs solutions directly on this PC, so only trusted, hand-written files belong in `correct/` and `wrong/`.

    .venv/Scripts/python.exe -m convgate.pilot plan                      # docs/pilot.md: what would be sent, and its cost

`collect` in place of `plan` makes the paid calls (only with the user's yes); `check` runs the saved attempts.

Model attempts go in `tasks/<task>/attempts/`. `runner.command_for` sends them to Docker and refuses to run them locally;
never copy one out of that folder. Docker Desktop must be running for them and for `tests/test_docker.py`, which skips
otherwise. If a runner was killed, `docker ps -a --filter label=convgate` lists leftovers. Every solution runs with
`TZ=EST5EDT` and hash seed 0.

## Rules of the experiment

- Whoever hardens a grader sees only the spec, the tuning half of the correct solutions, and set A. Never set B, set C,
  the kept-aside correct solutions or the truth inputs.
- Graders are committed and frozen before sets B and C are scored. A grader changed after that is a new version, and its
  results are reported as such.
- Every count in a report comes from a script in this repo, with its denominator.
- Solutions written by a model are untrusted code: never import or run them directly on this PC.
- No paid model calls, downloads or new dependencies without the user's yes.
