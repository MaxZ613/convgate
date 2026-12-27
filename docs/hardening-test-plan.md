# Plan: does hardening itself help?

Status: approved by the user on 2026-12-25, part 1 first and then part 2, each before any of its scores. Later changes are dated at the
bottom.

## The question

The first study can't say whether seeing made-up bugs made the property checks better, because no property checks were written without seeing
them. This test adds them. It also redoes the unfair comparison of inputs (targeted against edge) with equal numbers of new inputs.

## Part 1: equal numbers of new inputs (small, no new graders)

Score the frozen targeted generators again without the changed copies, so that 20 inputs means 20 new ones, as for edge. Both are judged by the
right answer.

**Reported:** targeted minus edge at 20 new inputs, on B and on each of the model's mistakes on its own.

## Part 2: property checks with and without made-up bugs

**Two new graders per task,** each a set of input generator and properties:

| | Sees | Feedback while writing |
|---|---|---|
| With bugs | spec, examples, two right solutions, set A | up to 3 rounds on set A, plus the check that right solutions pass |
| Without bugs | the same, but not set A | only the check that right solutions pass, plus up to 3 rereadings of its own work against the spec |

- **Both are new.** The old hardened graders had extra rounds and were written in batches of tasks, so comparing them with new ones would mix
  causes. They are reported beside the new ones, but aren't part of the comparison.
- **One fresh author per task and grader:** 48 Claude authors, all the same model. No author does two, so nothing learned from set A can leak
  into the other kind. Chance differences between authors average out over the 24 tasks.
- **The same brief for both,** the one used before (`briefs/s4-harden.md`), minus what concerns set A. The tool enforces the stopping rule this
  time, as 15 of 24 tasks went past it last time.
- **One reviewer strikes properties that work out the answer,** by the old rules (`briefs/s4-review.md`), without being told which kind it is reading.
- **Properties must hold for any input the spec allows,** not only for those of their own generator, because the main result runs them on others.
- **Then everything is frozen,** before any score on B or on the model's mistakes.

"Hardening" here means seeing the bugs and getting feedback from them, together. The test can't separate the two.

## What is measured

The same bugs as before: B (164) and the model's convention mistakes on their own (192, in 22 tasks). The same 40 seeds and sizes.

- **Main result, fixed now:** properties with bugs minus properties without, on the model's mistakes on their own, at 20 inputs. Both run on the
  inputs of the frozen edge generator plus their own changed copies, so mainly the properties differ.
- **Second:** the same on B.
- **Also reported:** the two new graders with their own inputs, other sizes, right solutions rejected, and the number of properties struck in
  each kind. All descriptive.
- **How it is read:** a difference counts as detected only if its 95% interval, resampling tasks, excludes 0. If it doesn't, we say "not detected" and give
  the interval. We publish whichever way it comes out.

## Limits known in advance

- The planner has seen the scores on B and on the model's mistakes. To keep that out, the briefs stay close to the old ones and name no
  mistake that got through. Authors are told not to open the rest of the repository, but it isn't locked.
- With one author per task and grader, a difference of a few points may stay hidden. The comparison between properties and the right answer had an
  interval of about plus or minus 5 points.
- One model still writes everything, and the mistakes still come from one older model.

## Steps

1. A new scoring script, as the old one is frozen. It must first give the old numbers for the old graders exactly.
2. Part 1, and its result.
3. The 48 authors, in batches. The first task of each kind is checked for following the brief before the rest start.
4. Review, freeze, score. The model's code runs only in Docker.
5. A fresh reviewer checks the numbers and wording, then a short follow-up to the write-up.

**Cost:** no paid API calls, downloads or new packages. The authors use the Claude plan this session runs on, and 48 of them will use a lot of
it. Scoring the model's mistakes took hours last time and would run overnight.

## Changes and progress

- 2026-12-25: the user chose part 1 first. Script: `convgate/equal_inputs.py`. Before scoring, it must give the old edge and targeted places again, on
  all of B and on a tenth of the model's single mistakes.
- 2026-12-25: part 1 is done, see `hardening-test-part-1.md`. For part 2, both kinds of author now get the same brief, so input size and feedback
  are to be kept alike as far as possible, and input length is reported.
- 2026-12-25: the user approved part 2 in full (48 authors). Fixed before any author started:
  - The brief is `hardening-2/brief.md`, the same for both kinds but for the marked passages. `tools/make_author_folders.py` makes the closed
    folders, numbered in a random order. `convgate.harden` now keeps the files of every round and refuses a round after one that caught all of set A.
    The files of an author's last round count.
  - Both kinds also see the task's plain random inputs, as their properties must hold on inputs from other generators.
  - **A property that fails on the edge inputs.** After the review, all properties are run with the two tuning solutions on the edge inputs, seeds
    1 to 40. If one rejects a right solution or crashes, its author gets that input and may make one repair. If it still fails, that property is
    removed. Both are counted for each kind. Changed inputs that the spec doesn't allow are left out of the stream.
  - An author whose run breaks off or breaks the brief is replaced by a fresh one, which is reported. How strong a grader is, is never a reason.
  - The first pair of authors counts too, unless the brief has to change after it. Then both are done again.
- 2026-12-25, after the authors finished and before any scoring: all 48 finished in their first run, none was replaced. The properties come to
  1.1 MB, too much for one reviewer to judge evenly. So eight fresh reviewers take three tasks each, always both graders of a task, numbered
  and without being told that there are two kinds (`hardening-2/review-brief.md`). They write the cut files themselves, so whoever knows the kinds
  decides nothing. The authors' files are committed as they were before the review.
- 2026-12-25, before any scoring: the review struck 25 of 805 properties written with set A and 25 of 822 written without
  (`hardening-2/reviews/`). The cut files are in place. On the edge inputs, seeds 1 to 40, no grader rejects a tuning solution, so no author repaired
  anything. The same holds on their own inputs (seeds 1 to 15). `convgate.two` gives the stored places of the old hardened grader for all 86
  bugs of set B (10 seeds each). Then frozen in `hardening-2/frozen.json`.
- 2026-12-25, during the scoring, before anyone looked at a score: the own generator of uptime_report, written with set A, crashes on 1 of its
  40 scoring seeds (1013). All 96 streams were tried; no other crashes. `convgate.two` now draws again after a crash, as it does for an input
  that isn't allowed. The author's file is unchanged, and so is every stream that didn't crash, so the rows already scored stay. The main result
  uses the edge inputs and isn't touched. `hardening-2/frozen.json` has the script's new hash; every grader's hash is the same as before.
- 2026-12-25: part 2 is scored, see `hardening-test-part-2.md`.
- 2026-12-25, after the scores of part 2 were seen: the reviewer of the report found that the strikes, equal in number, may have cost the graders written with
  bugs more, as nobody got feedback after them. `convgate.before_review` scores the 25 graders that the review changed (13 with bugs, 12 without)
  with their properties as written, on the same edge inputs, and all 48 on set A. It is descriptive. The main result stays the one fixed in advance,
  after the review, and both are reported whichever way this comes out.
- 2026-12-26: the check on the review is done, see `hardening-test-part-2.md`. The review doesn't explain the result.
- 2026-12-26: the user approved a second set of 48 authors, to start at 3 AM. It was decided after the scores of the first set were seen, and written down
  here before the scores of the check on the review were looked at, and before any new author starts:
  - **Everything as in the first set:** the same brief, folders, tool, tuning solutions, set A, stopping rule, blind review by eight fresh reviewers, check on the edge
    inputs and freeze. New authors, in a new random order. Nobody sees the first set's graders, reviews or results.
  - **Main result of the second round:** with minus without, edge inputs, 20 inputs, the model's mistakes on their own, with each task's rate averaged over its
    two authors. The second set alone stands beside it. The same on set B comes second.
  - **How it is read:** adding authors after a result that wasn't clear makes a chance finding more likely. So a difference counts as detected only if the
    interval of the average excludes 0 and the second set alone points the same way. The first set's result stays reported as it is.
  - **It ends here:** no third set, whichever way it comes out.
  - **Scored:** the graders after review, and as written where the review changed them, on the edge inputs only (the model's mistakes, B, set A and the
    right solutions). Their own inputs are left out to save hours.
- 2026-12-26, before any new author starts: the session stood still from 3 AM to 11 AM, probably on a command waiting for approval, so the second set didn't run overnight. Its folders are made
  (`tools/make_author_folders.py again`, numbers in `hardening-3/authors.json`), with the same brief and the same files as the first set. The scoring
  script is `convgate.again`; with the first set's rows in place of the second's, it gives the numbers of part 2 again. Where the review changes a
  grader, the author's version stays beside it as `properties_as_written.py`.
- 2026-12-26: the user gave the go-ahead to start the second set in the daytime, staggered. Six authors work at a time (ten in the first set).
- 2026-12-26, before any scoring of the second set: all 48 authors finished in their first run, none was replaced. The files given to them are unchanged and
  their final files are those of their last round. The 24 with bugs used 24 rounds, the 24 without used 27. The blind review struck 12 of 817 properties written
  with set A and 23 of 825 written without (`hardening-3/reviews/`), which changed 7 and 11 graders. On the edge inputs, seeds 1 to 40, no grader rejects a tuning
  solution, before or after the review, so nothing was repaired. Then frozen in `hardening-3/frozen.json`.
- 2026-12-26: the second set is scored, see `hardening-test-second-set.md`. Nobody looked at a score before all five sets were complete.
- 2026-12-26, correction: the 23 of 825 above counts strikes. The properties struck, some only in part, are 28 of 825 without bugs and 12 of 817 with.
