# Brief s1-one: one task end to end

Model: Opus. Budget: 90 minutes wall clock. Read first: `CLAUDE.md`, `docs/plan.md`, `docs/build-plan.md`.

## Goal

One task, `window_top`, goes all the way through: solutions run in their own process, the truth check says which are
wrong, and the naive and more-examples graders pass or reject them. Later tasks should only need a new folder.

**Seen:** Python 3.15 with pytest works through the main checkout's `.venv`; the recorder test passes (1 passed).
**Guess:** one child process per solution (not per input) is fast enough for thousands of truth inputs. Measure it.

## The task

Input: `{"events": [{"t": int, "key": str, "value": int}], "start": int, "width": int, "count": int, "k": int}`, with
`width`, `count`, `k` at least 1; events unsorted, possibly empty; `t`, `start` and `value` may be negative.
Output: a list of `count` lists. List `i` covers the window `[start + i*width, start + (i+1)*width)`: start included,
end excluded. It holds up to `k` pairs `[key, total]`, the keys with the largest sums of `value` in that window, largest
first. A key with no event in the window is left out; a key whose total is 0 or negative counts like any other. An
empty window gives `[]`. Events outside every window are ignored.
Open choice: keys with equal totals may come in any order, and when a tie crosses the cut at `k`, any of the tied keys
may be kept. The check must accept every such answer and nothing else (types included: `true` or `1.0` is not `1`).

## Layout (owned files: all new, plus a "how to run it" part in CLAUDE.md)

- `convgate/`: the runner, the graders, the truth check, and `python -m convgate <task>`, which prints a small table:
  each solution, truth verdict, each grader's verdict.
- `tasks/window_top/`: `spec.md` (all a solver gets, with the signature `solve(data)`), `examples.json` (3 or 4 naive
  examples, plausible for a benchmark author; don't pick them to dodge or hit boundaries on purpose), `check.py`
  (reference plus a check returning why an output is wrong, or nothing), `random_inputs.py` (the graders' generator),
  `correct/tuning/` and `correct/kept/` (2 each, really different approaches), `wrong/smoke/`.
- `tasks/window_top/truth/`: its own input generators and a second reference written from the spec alone, sharing no
  code with `check.py` or `random_inputs.py`.

## Contracts

- **Runner:** one child process per solution, isolated mode, a time limit; a crash or timeout on one input is recorded
  for that input and doesn't hide the others' results; printing by the solution doesn't corrupt results; results must
  be JSON values (NaN and infinity are errors). How the child is started is replaceable, since stage 2 runs model code
  in Docker. It runs trusted, hand-written files only; say so in its docstring.
- **Graders** see the solution's outputs and never the truth inputs. More examples = naive plus N seeded random inputs
  (default 200) checked with `check.py`. Same seed, same inputs.
- **Random generator:** written from the spec alone and BEFORE any wrong solution. Plain, natural ranges; no aiming at
  boundaries. Record its boundary hit rate in the report but don't tune it.
- **Truth:** seeded, a few thousand inputs, heavy on boundaries (event at a window's start, its end, one either side,
  the last window's end), ties at the cut, negative times, empties. The two references must agree on all of them, or the
  truth check stops with an error. Verdict is right or wrong, with the first few failing inputs kept for reading.
- **Smoke wrongs** (at least 6): end included; start excluded; truncation instead of floor for negative times; zero
  totals dropped; ties across the cut handled fine but sorted ascending; one that crashes on empty events. They only
  test the machinery. They are not set A or B and are never counted in results.
- Standard library only. No downloads, no network, no model calls.

## Tests

Behaviour tests for: the runner (crash, timeout, print, NaN, input mutated by the solution), the check (every legal tie
answer accepted, each illegal one rejected, types), generators (seeded, valid by the spec), the truth check stopping when
references disagree, and the end-to-end table. Run from the worktree with
`"<project folder>/.venv/Scripts/python.exe" -m pytest tests -q`.

## Done when

- All 4 correct solutions pass truth and both graders; every smoke wrong fails truth.
- `python -m convgate window_top` prints the table in under 60 seconds, and twice gives the same table.
- All tests pass. One fresh read-only reviewer has checked it, with each finding fixed or rejected with a reason.
- `docs/briefs/s1-one-report.md` exists: "For the user" box (plain words, at most 12 lines), files, decisions, real
  test numbers, the table, review findings, open questions.

Out of scope: targeted and hardened graders, sets A, B and C, Docker, statistics. Don't commit, push or switch branches;
don't edit `docs/plan.md`, `docs/build-plan.md` or `docs/progress.md`. Stay inside your worktree.
