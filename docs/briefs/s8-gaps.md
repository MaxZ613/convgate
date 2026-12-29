# Brief: truth inputs for the gaps

Why: some plausible mistakes pass our 3,000 truth inputs (`docs/truth-gaps.md`). **Seen:** the counts there, measured. **Guess:** that the slips are written the way the notes say; think of 2 or 3 natural
ways to write each one.

Work in the folder you start in (a git worktree shared with others; own only your tasks' files). Python: the one in `.venv` of the main checkout.

For each of your tasks:
1. Read `tasks/<task>/spec.md`, `valid.py`, `check.py`, `truth/inputs.py`, `truth/second_reference.py`, and `data/gaps/<task>.md` (hand-made inputs with the right and the wrong answer).
2. Add to `truth/inputs.py`, without changing anything `generate` uses: one function per gap, and at the end `GAPS = [("short_name", 150, function), ...]`. `convgate/truth.py` shows how it is used. A gap about time
   or memory gets 20 and comes last.
   - Aim at the slip, but vary everything else, so that the inputs are not all one shape. Some should be small (easy to read when an answer fails), some larger.
   - Aim at the *place* where it matters (an exact half, a result exactly at a limit, 25 or more readings), not at one way of writing the slip. Retrying until an input is at such a place by exact arithmetic
     is fine. You may also retry until one of several common float formulas goes wrong, for up to about half of a gap's inputs.
   - Don't test anything the spec leaves open or that is out of its ranges.
3. Write `tests/gap_slips/<task>.py`: `SLIPS = {gap: [functions]}`, each a full `solve(data)` with only that slip, best made from the reference in `check.py` with small changes. At least two ways of writing the slip where that
   is natural. `REACHES` for time or memory. See `tests/test_truth_gaps.py`.
4. Run `python -m pytest tests/test_truth_gaps.py -q -k "<task>"` and `tests/test_<task>.py` once at the end. Then check that the first 3,000 inputs are the same as in git HEAD (compare a hash).

`field_parser` only: first make `second_reference.py` fast on long lines with an error (0.3 s for 12 empty items, 27 s for 16 now), without borrowing the method of `check.py`, and show that it gives the same answers as the HEAD version
on the old 3,000 inputs and on 20,000 more from `generate` with other seeds.

Rules
- NEVER open, list or run anything in `tasks/*/attempts/`, `results/`, `labels/`, `docs/labelling/`, `docs/counting/`, `docs/second-answer*`, `docs/stronger*`, or other solutions (`correct/`, `wrong/`, `again/`, `two/`). The inputs must come from the spec
  alone. `test_<task>.py` runs some hand-written solutions; if one fails, don't change the inputs for it: report it.
- Change only `truth/inputs.py` (and `field_parser`'s second reference) of your tasks and your files in `tests/gap_slips/`. No commits, no agents, no git commands that change anything, no downloads.
- One core at a time, commands under 3 minutes. Budget 60 minutes. Style: short plain code, docstrings that say what an input is for, lines up to 150 characters.

Report back, at most 25 lines: per gap how many of the inputs each slip fails, test results as real numbers, anything odd (the references disagree, the spec is unclear, a hand-written solution fails), what isn't done.
