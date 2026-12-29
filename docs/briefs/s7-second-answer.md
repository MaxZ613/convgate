# Brief: compare each saved answer with a second one

**Goal.** Build `convgate/second_answer.py`, which carries out [second-answer-plan.md](../second-answer-plan.md) (read it first; it wins over this brief), and its tests.
**Don't run it on a model's saved answers.** The planner does that after a review. Try it on hand-written solutions only.

**Base.** The commit that added this file must be an ancestor of your worktree's HEAD. If a clean worktree isn't, `git reset --hard second-answer`; if it isn't clean, stop.
**Yours:** `convgate/second_answer.py`, `tests/test_second_answer.py`, `docs/briefs/s7-second-answer-report.md`. Change nothing else, and above all no file that
`docs/hardening/*.json` lists as frozen. Never commit. No downloads, paid calls or new dependencies. Standard library only, except that nothing stops you from reusing the repo's modules.
**Python:** the main folder's `.venv/Scripts/python.exe`, run from your worktree. **Budget:** 90 minutes.

## Seen (checked in the code)
- Answers: `tasks/<task>/attempts/stronger/<model>/NN.py` for `claude-haiku-5-5` and `claude-sonnet-5`, `tasks/<task>/attempts/c/NN.py` for Haiku 4.5; ten each. Verdicts right or wrong:
  `results/stronger_truth/*.json`, `results/c_truth/*.json`. (`claude-sonnet-4-6` has five and is left out.)
- They are untrusted. `runner.run` puts them in Docker by itself. Never import, run or copy one any other way.
- `stronger_score.places` shows how the hardened grader builds its inputs (`targeted_stream`, `allowed_only`, seeds 1001 to 1040) and judges (`by_properties`). The scripts restart themselves with
  `PYTHONHASHSEED=0`; keep that.
- `runner.run` gives up on a file after 5 timeouts or 20 deaths and says "not run". `measure.first_failures` deals with it, and `score.first_hits` tries trouble once more. Some
  `room_bookings` answers time out a lot.
- Hardened results for the wrong answers are saved in `results/stronger/wrong.jsonl` and `results/sealed/c.jsonl`.

## `collect [--jobs N] [--size 200]`
Per answer one saved line in `results/second_answer/`: whether the three examples reject it, the hardened grader's first rejecting place per seed, and per seed a short digest of its output at every place, up to and
including its first error (after that place it is flagged with any partner, so nothing more is needed). It must resume, print "N of M done", run in small blocks (up to 5, 20, 50, 200) and write whole
lines only. An answer rejected by the examples is still needed as a checker. "Not run" is never treated as an error of the answer.

Digests: outputs that count as the same get the same digest (`1` and `1.0` are the same, `true` and `1` are not). `window_top` allows ties: build a normal form from the input and the output if that is exact; otherwise keep what is
needed to compare. `daily_z` has a tolerance, which digests can't express: keep its values, and call two the same if one exact value could make both acceptable.

## `table`
From the saved lines alone, everything in the plan's "What is reported", numbers 1 to 5. Candidate flagged = examples reject it, or it errs, or the two differ, among the first `size` inputs. Averages: checkers, then candidates, then
tasks; intervals and `contrast` from `convgate.tables`; `sign_flip` from `stronger_score`. State each number of tasks, candidates and pairs. For the main result, each wrong candidate needs both kinds of checker (9 of the
same model, 10 of the other). It must stop, not guess, if a line is missing, and if the hardened places of a wrong answer differ from the saved ones (list them; allow a difference only where the
saved `trouble` says time limit).

## Tests
Small invented tasks and lines, checked by hand: digests and both special comparisons (also with real `correct/` solutions, which must all agree with each other), an error on either side or both, never its own checker, averaging
order, an always-wrong checker giving 0 misses and 100% false alarms, resuming, a missing line, a changed hardened result. Run your own test file as needed, not the full suite.

## Guess (confirm or reject)
- Eight thousand inputs per answer are affordable. Measure with `correct/` solutions through the normal local route, estimate the time for all 720 answers with 6 containers, and say so.

## Done when
Your tests pass, a run on hand-written solutions (`correct/` and `wrong/` in place of a model's answers) gives a full table, one fresh reviewer has read it, and the report has: a "For the user" box, decisions, test numbers,
the time estimate, and what you doubt.
