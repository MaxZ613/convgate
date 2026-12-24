# Report s1-one: one task end to end

## For the user

- The first task works from start to finish: ten hand-written solutions run, and one command prints who is right and what
  each grader says. It takes about 9 seconds and gives the same table twice.
- All 4 correct solutions pass everything. All 6 deliberately wrong ones are caught by the truth check.
- The naive grader misses 5 of the 6 wrong ones. The grader with 200 random inputs misses none.
- That last point matters: on a task this simple, plain random inputs may leave little for a cleverer grader to add. These
  six only test the machinery, so this is a warning, not a result.
- A fresh reviewer found one real way to get a false "wrong" (correct but slow code). That is fixed, and so are the gaps it
  found in the tests.
- Nothing was downloaded, no model was called, nothing is committed.

## Files

- `convgate/`: `child.py` (inside the solution's process), `runner.py`, `task.py`, `graders.py`, `truth.py`, `__main__.py`.
- `tasks/window_top/`: as laid out in the brief, plus `truth/boundaries.py`, which counts boundary cases per generator.
- `tests/test_runner.py`, `tests/test_window_top.py`, `tests/test_end_to_end.py`; a "How to run it" part in `CLAUDE.md`.

## Results

Tests: 82 passed in 29 s (81 new, 1 existing). `python -m convgate window_top`: 8.7 s; two runs printed the same bytes.

    solution                         truth                  naive    more examples
    correct/kept/one_global_sort     right                  passes   passes
    correct/kept/sort_and_bisect     right                  passes   passes
    correct/tuning/index_and_heap    right                  passes   passes
    correct/tuning/scan_each_window  right                  passes   passes
    wrong/smoke/ascending            wrong on 1147 of 3000  rejects  rejects
    wrong/smoke/crash_on_empty       wrong on 162 of 3000   passes   rejects
    wrong/smoke/end_included         wrong on 1912 of 3000  passes   rejects
    wrong/smoke/start_excluded       wrong on 1925 of 3000  passes   rejects
    wrong/smoke/truncated_index      wrong on 661 of 3000   passes   rejects
    wrong/smoke/zero_totals_dropped  wrong on 772 of 3000   passes   rejects

The brief's guess holds: one process per solution handles 3,000 truth inputs in under a second.

Inputs that hold each boundary case (`python tasks/window_top/truth/boundaries.py`):

    case                                            random (of 200)   truth (of 3000)
    empty window                                                159              2073
    event inside at a negative time                              56              1351
    event less than one width before the start                  104               766
    event on a window's start                                    21              2094
    event on an inner window's end                               16              1525
    event on the last window's end                                5              1101
    event one before a window's end                              25              1947
    no events                                                     7               162
    tie across the cut                                            0               694
    zero total in the top k                                       3               772

`random_inputs.py` was written before any solution and not changed since. Its author had already read the brief, which
lists the smoke mistakes, so "from the spec alone" holds for the order of work, not for what the author knew.

## Decisions

- Results are what JSON makes of them, so a returned tuple counts as a list.
- The naive grader uses the check too, not exact equality with the example's output, so it accepts every tie order. A real
  benchmark might not. None of the three naive examples has an event on a window's edge; they weren't chosen for that.
- The truth check stops if the two references disagree, and also if the two *checks* disagree on any solution's output.
- A process that can't start at all stops the run; it is not blamed on the solution.
- The first 5 truth failures of each wrong solution go to `data/` (ignored by git). They are truth inputs, so the hardener
  must not get that folder.

## Deviations from the brief

1. **Not `python -I`.** It ignores the fixed hash seed, so a solution depending on set order got different verdicts per
   run. The child uses `-s -P` with every `PYTHON*` variable removed, which isolates the same way, plus a fixed seed.
2. **After 5 timeouts the remaining inputs are not run.** Otherwise a solution that always hangs takes hours. They are
   shown as "not run" and not counted as failures. Crashes and dead processes never stop a run.
3. **`spec.md` says more than the brief's task text:** Python 3.13 and standard library only, independent calls, 5 seconds
   per call, and maximum sizes. Without them a correct solution could be called wrong.

## Review findings (one fresh read-only reviewer)

| Finding | Outcome |
|---|---|
| H1 Correct but slow solutions are called wrong (very wide truth windows) | Fixed: width capped at 3600, limits in the spec, timeouts shown apart. A loop over every time now passes truth |
| H2 Tests don't notice broken graders | Fixed: exact smoke table and a test of the naive/random split |
| M1 After 5 hangs or deaths, unrun inputs count as failures | Fixed: only timeouts stop a run; "not run" is separate |
| M2 Verdicts change with string hashing | Fixed: see deviation 1. Docker needs the same seed in stage 2 |
| M3 Second reference could be dropped unnoticed | Fixed: test added |
| M4 Truth misses a solution that strips spaces from keys | Fixed: such keys added; it now fails 999 of 3000 |
| M5 Spec doesn't state the environment | Fixed in the spec. Local runs still use 3.15 with outside packages visible; Docker will enforce it |
| M6 State kept between calls counts as wrong, unstated | Fixed in the spec |
| L1 An unreadable result stops the whole run | Fixed: an error for that input only |
| L2 Smaller test gaps: which failures are kept, isolation, default time limit | First two fixed. Rejected: a test for the 5 s default would only repeat the constant |
| P1 More examples is near its ceiling on this task | Not changed, open question 1 |
| P2 One seed is a noisy measurement | Not changed, open question 2 |
| P3 Naive grader is kinder than a real benchmark | Kept, since the plan asks for it; stated above |

After the fixes, ten one-line breaks of the graders, truth check, runner and table were tried on a scratch copy, including
the eight behind H2 and M3; the tests caught all ten. The reviewer once ran the table command in the worktree by mistake, which only
rewrote the ignored file in `data/`; it has been regenerated since.

## Open questions

1. With 200 random inputs, more examples may catch nearly everything. Report it at several sizes fixed in advance (say 5,
   20, 50, 200)? In the reviewer's scratch runs over 40 seeds, five of the six smoke mistakes were always caught and
   dropped zero totals in 36. That is not a result: the script isn't in this repo.
2. Should graders be scored over many seeds instead of one? A solution losing tied keys was rejected with 26 of 40 seeds in
   the same scratch runs.

## Blocked

Nothing.
