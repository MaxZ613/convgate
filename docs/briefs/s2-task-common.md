# Brief s2, for both task builders

Model: Opus. Budget: 60 minutes wall clock. Read `CLAUDE.md`, `docs/plan.md`, `docs/rules.md`, then
`docs/briefs/s1-one-task.md` and `tasks/window_top/`, the pattern to follow. Your own brief gives the task.

**Build** `tasks/<task>/` with the same files as `window_top`: `spec.md`, `examples.json`, `check.py`,
`random_inputs.py`, `correct/tuning/` and `correct/kept/` (2 each, really different approaches), `wrong/smoke/`, and
`truth/` (`inputs.py`, `second_reference.py`, `boundaries.py`). Plus `tests/test_<task>.py`. The contracts for checks,
truth inputs, second references and generators are those of the stage 1 brief. Build on `convgate/` as it is.

**Order matters:** spec, then `random_inputs.py`, then everything else. The random generator uses plain, natural ranges
and must not aim at boundaries; don't tune it. Then examples a benchmark author would plausibly write. Only after that,
invent 4 to 6 smoke mistakes yourself, each breaking one stated convention or its handling. They test the machinery and
are never counted.

**Spec:** states every convention once, in plain sentences, without warnings, hints or examples of what goes wrong. Give
size limits and the 5 second limit as `window_top` does. Everything a correct solution could differ on must be either
stated or accepted by the check.

**Done when:** `python -m convgate <task>` shows all 4 correct solutions right and passed by both graders, and every smoke
mistake wrong; the table takes under 60 seconds and repeats exactly; the two references agree on all 3,000 truth inputs;
tests pass (your own file plus `tests/test_end_to_end.py`). One fresh read-only reviewer has read the spec first, on its
own, and listed every way to read it differently, then checked the rest; each finding is fixed or rejected with a reason.
`docs/briefs/<your brief's name>-report.md` exists, in the shape of the stage 1 report.

**Not yours:** `convgate/`, other tasks, `CLAUDE.md`, the other docs, sets A, B and C, the edge, targeted and hardened
graders. A change needed there goes in your report as a request. No downloads, network, model calls or new dependencies.
Don't commit, push or switch branches. Stay inside your worktree.
