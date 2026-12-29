# Rules of the study

Status: approved by the user, 2026-12-24, after an audit of the build plan. Where it differs from `build-plan.md`, this
page wins. Any later change is dated and listed at the bottom.

## 1. Graders

| Grader | Extra inputs | Checked by |
|---|---|---|
| Naive | none | reference |
| Random | plain random, from the spec alone | reference |
| Edge (new, the control) | boundary inputs, from the spec alone | reference |
| Targeted | written after seeing set A | reference |
| Hardened | the same inputs as targeted, seed for seed | properties |

- The edge generator is written by an agent that never sees A, and is committed before A exists.
  *Why: without it, a win for targeted could just mean someone read "[a, b)" and tried the edges.*
- A property may not work out the full expected answer. Allowed: facts about the output alone (sorted, right length, no
  repeats), totals that must be conserved, and how the output must change when the input is changed in a known way. An
  extra call made by a property counts as an input, and targeted gets that input too.
- So hardened can at best tie targeted. That comparison shows the cost of having no reference. It replaces the test in
  `plan.md` ("if the middle one does as well, properties aren't worth the effort").
- Every grader with extra inputs is a seeded generator, scored at 5, 20, 50 and 200 inputs on top of the naive examples.
- Hardening uses seeds 1 to 40. It stops when nothing in A escapes at 200 inputs and no tuning solution is rejected, or
  after 3 rounds; what still escapes is reported. Scoring uses seeds 1001 to 1040.

## 2. Who sees what

- Before A and B are written, the kinds of mistake possible in each task are listed, and whole kinds go to A or B at
  random. We report how many of each the naive grader already catches.
- Authors of A, B and the graders, and the briefs they get, never see a pilot attempt or a description of one.
- The hardener works in a folder holding only the spec, the examples, the tuning solutions and A. No `docs/briefs/`, no
  `data/`. This is separation by instruction, not a lock, and the write-up says so.
- Order, shown by commits: spec and truth, edge and random generators, A and B, graders frozen, then set C.

## 3. Set C

- Fixed in writing before the first call: exact model IDs, the prompt, settings, whether examples are shown, and attempts
  per task and model. One attempt is one call. No retries because an answer was wrong, and no topping up.
- Refusals and replies without usable code are counted apart, not as mistakes.
- Pilot attempts are never scored. Pilot tasks get fresh attempts and are also reported apart.
- Every prompt, raw reply, model ID, date and label is committed, so one command rebuilds all tables without an API.

**After the pilot, only spec difficulty, models and the number of tasks may change, by this rule:**
- At least one distinct convention mistake per task on average: go on, with about 24 tasks.
- Fewer: make the specs harder once and pilot again. Still fewer: pilot the same harder tasks with an older model. Still
  fewer: decide with the user. (Changed 2026-12-24, see the bottom.)

## 4. Labels

Made from the code, the spec and the failing inputs, with grader verdicts hidden, before scoring.

- **Convention mistake:** changing only how one stated convention is handled fixes at least one failure. Otherwise it is
  another logic mistake, or a crash. A solution can carry several labels.
- **Same bug:** the same convention misread the same way, in the same task.
- Claude labels. The user checks a random sample and every unclear case, and changes are logged.
- **If the truth check missed something,** its generator is extended and rerun on every solution, not only the one that
  exposed it. Results before and after are both reported.

## 5. What is reported

- **Escape rate** of a bug: the share of the 40 seeds on which it passes. Seeds are not extra evidence. We average over
  seeds, then a bug's copies, then a task's bugs, then tasks, each task counting equally.
- **Main question** (do graders hardened on made-up bugs catch real ones?): hardened's escape rate on B and on C, side
  by side, on tasks that have both, at 20 inputs.
- **Main comparison:** targeted against edge, on distinct convention mistakes in C, at 20 inputs. It shows what seeing
  made-up bugs adds.
- Everything else is descriptive and labelled so.
- Intervals resample whole tasks. If fewer than 6 tasks have a convention mistake in C, we list the cases and give no
  interval. For zero counts we give the count and an exact bound over tasks, never "0 to 0".
- No difference found means "not detected", not "equal".

## 6. Limits the write-up must state

- Claude writes the specs, the made-up bugs, the graders and set C, so shared blind spots favour the graders.
- Tasks are chosen to provoke mistakes. The results don't say how often models err in general.
- The author of `window_top`'s random generator had already read the list of smoke mistakes.
- Prior work on whether made-up bugs stand in for real ones, and on strengthening tests for model-written code, is looked
  up and cited properly. Nothing is claimed as new before that.

## Changes since approval

- 2026-12-24, after pilot round 1 (0 of 60 wrong), by the user: if the harder specs also give too few mistakes, an older
  model comes next, not a write-up. Before, the rule was to stop there. The write-up reports every round, this change and
  why it was made. If set C comes from an older model, the claims are limited to that model.
- 2026-12-24, after pilot round 3 (Haiku 4.5, 52 of 60 wrong), by the user: 24 tasks, the 9 of the pilot and 15 new ones.
  Set C comes from `claude-haiku-4-5-20251001` only, for now, with the settings of round 3. The newer models made no
  convention mistake in 180 attempts. All claims are limited to this model.
- 2026-12-24, by Claude, before any grader was hardened: the hardener's folder also holds each task's `valid.py` (which inputs
  the spec allows) and `check.py` (the reference), because the tool that counts escapes needs them. Both follow from the spec
  alone, and the tuning solutions already give the right answers. Properties may not use them.
- 2026-12-24, by Claude: a hardening round is one run on set A over all 40 seeds. The tool logs rounds and stops at 3.
- 2026-12-24, by Claude, before any grader was scored on B or C: hardeners may use no wrong solutions but set A. One had also
  tuned on about 100 bugs of its own (daily_z, irrigation_plan, rating_update, sensor_rollup, trailing_stats, window_top). Those
  six tasks are hardened again from scratch by a fresh agent, and the first version is not used.
- 2026-12-24, by Claude: the same redo for cohort_retention, invoice_run, port_rules, season_table, survey_scale and version_pick,
  whose first hardener had run 158 bugs of its own before it was told not to.
- 2026-12-24, by Claude: the same redo for click_sessions, grade_book, loan_schedule, rota_handover, stock_expiry and utc_days,
  whose first hardener had run 134 bugs of its own before it was told not to.
- 2026-12-24, by Claude: the same redo for bus_timetable, field_parser, library_loans, room_bookings, shift_pay and uptime_report.
  Their first hardener had written 145 bugs of its own and run about 125, for all of these but uptime_report. By its report
  they changed the graders of the first four only. All six are redone, so that every task is hardened under the same brief.
- 2026-12-24, by Claude, before the review and before any score on B or C: one fresh reviewer judges the properties of all 24
  tasks by `docs/briefs/s4-review.md`. What it strikes is removed and not replaced, and there is no further round. The graders are
  then run once more on A, and what escapes is reported. An added case may have its answer stated if one or two sentences of
  the spec give it directly; the write-up must say that such cases are close to worked examples.
- 2026-12-24, deviation: for daily_z, irrigation_plan, rating_update, sensor_rollup, trailing_stats and window_top the hardener went on for
  one or two rounds after round 1 had met the stopping rule, to do better at small numbers of inputs. Its last version is
  used, since the first was not kept. The write-up gives the rounds of every task.
- 2026-12-24, deviation: the same for cohort_retention, invoice_run, port_rules, season_table and survey_scale, done after round 1 and
  tuned for one or two more. In cohort_retention one line was changed after the last round, because 3 of 20,000 inputs on
  other seeds were not allowed. The fix is kept; the run on A after the review covers it.
- 2026-12-24, deviation: the same for click_sessions, rota_handover and stock_expiry (done after round 1) and loan_schedule (done
  after round 2), tuned for one more round. So 15 of 24 tasks had extra tuning; `docs/hardening/rounds.jsonl` has every round.
- 2026-12-24: graders frozen, before any score on B or C (`docs/hardening/frozen.json`). After the review, on seeds 1 to 40 at 200
  inputs, hardened lets through `half_tenth` and `late_base` of grade_book (40 of 40 seeds each; the examples already reject the second)
  and `swap_in_a_row` of rota_handover (28 of 40). Targeted lets none through, and no tuning solution is rejected.
- 2026-12-24, by Claude, before any label of set C and any score on it: how labels are made (`docs/briefs/s5-label.md`).
  - Labellers work in folders without graders, scores, sets A and B, or pilot attempts. One labeller does a whole task.
  - Each mistake is shown by a repair. Where one mistake hides another, it also counts if the solution, with all its other
    mistakes repaired, still fails because of this one.
  - A solution with several mistakes is caught as soon as one of them shows, so an easy mistake can hide that a grader misses a
    hard one. Besides the escape rate of `section 5`, we therefore also report each convention mistake **on its own**: the
    model's solution with all its other mistakes repaired. This is descriptive, and only possible where the repairs make the
    solution right.
  - `room_bookings`: some solutions take a second per input. All ten were wrong on the 3,000 truth inputs; the labels use the first 300.
- 2026-12-24, by the user: set C may be scored before its labels are checked, if the results stay sealed. The script writes them to
  `results/sealed/` and prints none. Nobody opens the file, Claude included, until the user has checked the labels. Its hash is
  committed when it is written. The user also approved merging `stage-2` into `main` on this PC if the full test suite passes.
- 2026-12-24, by Claude, after a fresh review of the scoring code and before any score on C. No grader file changed.
  - **Inputs the spec doesn't allow.** On the scoring seeds the frozen edge generators of daily_z and loan_schedule made 21 and 16 of
    them. Scoring now draws again in place of such an input, for every grader. None had been the first to reject a bug of B.
  - **Repeatable inputs.** Some generators go through sets, so their inputs also depended on Python's hash seed, which wasn't fixed
    when A, B and the right solutions were first scored. It is now 0, and all of those are scored again. Both versions stay in
    the history of `results/`, and the second one is reported, whatever it shows.
  - **Trouble is no wrong answer.** A rejection for time, a dead process or too much output is tried again on its own, and what
    remains is listed in the results.
  - **Label evidence** no longer counts inputs that weren't run or that fail for another reason.
  - `frozen_too.json` also locks the container, task and scoring code.
- 2026-12-25, by Claude, before any label and any score on C: a time limit or a dead process counts as a failure of the truth check
  only if it happens again with that input alone. Under load, port_rules 08 had hit the limit once in 3,000 inputs; it is right.
- 2026-12-25, by Claude, with no score on C seen by anyone: how section 4 is read, as six labellers had read it differently. Two
  reviewers sort every bug again without seeing the labeller's kind. What all three agree on stands; the rest goes to the user.
  - **Convention:** the wrong behaviour can be told as another rule for something the spec states ("a half goes to the even number",
    "the first minute counts too", "amounts are kept in hundredths of a cent"), whether it was meant or a slip.
  - **Logic:** it can't be told so, as nobody would state such a rule ("only the last user keeps an end date").
  - **Crash:** the failure is an exception, a hang, or an answer of the wrong type, such as text in place of a list.
  - **Same bug:** the wrong rule can be told in the same sentence. Two stated conventions broken by one habit are two bugs.
  - **What came of it:** the two reviewers agreed on 252 of 259 bugs, all three sortings on 212. A bug's kind is what most of the
    three say; none was a three-way tie. The main results are also given for the bugs on which all three agree. Where both
    reviewers asked for a split, a merge or another description, it was made (`tools/settle_labels.py`). All of this
    is open to the user's changes.
- 2026-12-25, by the user, with the scores still sealed: the labels are checked (`labels/checked-by-user.md`). One change: rating_update
  `first_absence_counted_from_second_period` is a convention, not logic. That makes 192 convention mistakes, and two more versions
  with a single mistake (02 and 08), which were scored before anything was opened.
- 2026-12-25, by Claude, after the scores were opened: a table of the wrong solutions by number of mistakes was added. It is descriptive
  and was thought of after seeing the results.
- 2026-12-25, open deviation: section 4 says that the truth inputs are extended and rerun if they missed something. The labellers named
  mistakes the inputs can't show (tax classes in invoice_run 05 and 08, 28-digit decimals in grade_book, build 999 in version_pick 03, and a
  few more in `docs/labelling/`). All are in solutions that already count as wrong, so no verdict changes, but these mistakes are in
  no table. The extension has not been made. *(2026-12-29: it has since been made in part, see the last entries. The decimals in grade_book now show; the tax classes and build 999 still don't.)*
- 2026-12-28, open deviation, found while comparing answers with each other: the truth inputs miss a mistake in `room_bookings`. They never move a booking
  into the period from more than about 5 days after it, so `claude-haiku-5-5/09` and `claude-sonnet-5/09` count as right though they lose such bookings.
  `second-answer.md` gives its main result with both labels. The truth inputs have not been extended, and the results on the newer models not recomputed.
- 2026-12-28, approved by the user, written before any new verdict was seen: the `room_bookings` deviation above is closed as section 4 asks.
  - **Inputs.** `truth/inputs.py` gets `generate_more`: 300 inputs whose moves go from and to anywhere within 450 days of the period, with steps of up to 12.
    They come after the old inputs, which stay as they were. Only the truth check, the labels and their evidence use them; no grader changes.
  - **Fewer inputs.** This task used only the first 300 of its 3,000 inputs, as some solutions are slow. A solution that passes those now has to pass all 3,000 as well.
  - **Rerun on every solution of the task:** the correct ones, sets A and B, set C, and all three newer models. A solution once called wrong stays wrong, as the old inputs are still there.
  - **Mistakes.** Every labelled solution of the task, repaired, is run on the new inputs. What still fails has a mistake the old inputs couldn't show, and it is labelled. This holds for
    Haiku 4.5's solutions too, so that no model is counted more strictly than another. New labels are made by Claude, who knows which model wrote what this time.
  - **Results.** The comparison of what passes, the count of mistakes, the simulation and the second-answer results are recomputed with the same scripts, and each report gives the numbers before
    and after. The live posts are not touched without the user.
  - **What came of it.** Two verdicts changed, `claude-haiku-5-5/09` and `claude-sonnet-5/09`, both from right to wrong; none in the other direction and none among the correct solutions, sets A, B and C.
    Repaired solutions that still failed: `claude-haiku-5-5/03`, `claude-sonnet-5/03`, and Haiku 4.5's 07 and 08. No conclusion changed.
  - **Haiku 4.5's ten repaired solutions on the new inputs:** eight came out right, 07 and 08 still failed on 123 and 110. That evidence is in the commit "Extend the room_bookings truth inputs"; `labels/` holds the first study's.
  - **Left as it was:** the first study's labels, evidence and tables (665 mistakes, 668 with these). Four of its versions with a single mistake, made from 07 and 08, hold a hidden one as well.
  - **How far the new inputs reach.** Moves go up to 450 days, the spec allows 1,000. The answers that still count as right were read: each works out dates for at least 1,000 days past the end of the period, or for 2,000 steps.
- 2026-12-28, before any answer was run on new inputs: the user approved closing the 19 gaps in `truth-gaps.md`. What will be asked of the results, and how it is counted, is fixed in `answer-key-plan.md`.
  The run on the 14 tasks must record what that page needs: each gap's inputs marked by gap, every answer's failures per gap, and a repair for each slip.
- 2026-12-29, approved by the user, written before any new input existed and before any answer was run: how the 19 gaps are closed.
  - **Inputs.** `truth/inputs.py` of each of the 14 tasks gets a list `GAPS`: for each gap its name, how many inputs, and what makes them. 150 inputs per gap; 20 for the two gaps about time
    or memory (`field_parser`'s long lines with an error, `uptime_report`'s reports decades apart), which come last. They follow the old 3,000, which stay as they were, with their numbers.
  - **Who makes them.** Builders who see the specs and the gap notes, and no answer, result or label. Each gap gets at least one made-up program with the slip; each must fail at least 10 of its 150
    inputs. Both references must agree on every input. Once an answer has been run, an input changes only if it breaks the spec or the references are wrong, and that is listed here.
  - **`field_parser`'s second reference** is rewritten where it is slow; it must give the same answers as before on the old inputs.
  - **Rerun:** the hand-written solutions of the 14 tasks, then all 30 answers per task. A right hand-written solution that fails is looked at first: it may be the input, the references, or the solution.
  - **Verdicts.** An answer that fails any input is wrong, whichever model wrote it. A solution once called wrong stays wrong.
  - **Mistakes.** Every labelled wrong answer, with its known mistakes repaired, is run on the new inputs; what still fails is labelled, with a repair as proof, for all three models alike. The first study's
    labels, evidence and tables in `labels/` stay as they are; what is found in Haiku 4.5's answers goes to `docs/counting/found_later/`. New labels are made by Claude, which knows the models.
  - **Scores.** Answers that turn wrong are scored with the frozen graders on the same seeds as the others. No grader changes.
  - **Reports** that rest on these verdicts or counts are recomputed with the same scripts and give the numbers before and after. The first study's results are not rewritten; what would change is stated beside them.
  - **What came of it.** One verdict changed, `loan_schedule` claude-sonnet-4-6/01, from right to wrong; none of Haiku 4.5, Haiku 5.5 or Sonnet 5, so no wrong solution had to be scored. All 56 right hand-written solutions stay right.
    Eight labelled solutions, repaired, still failed and got one more label each: Haiku 4.5's `grade_book` 01, 03, 04, 06, 07 and 08 and `uptime_report` 01, and Sonnet 5's `uptime_report` 02. All come out right with it repaired. Two of them had been
    counted twice, and got it in both counts. No conclusion changed; the numbers are in `answer-key.md`.
  - **Only the new inputs were run on the answers,** as the old ones and their results are the same. Each gap was a run of its own, so the limits on time and dead processes apply per gap.
  - **Slip by two builders:** listing folders printed file or folder names below `attempts/`. They report that they opened none of the files. No input was changed after an answer had run on it.
  - **Left as it was:** the labels and tables of the first study. Ten mistakes found since then are in `docs/counting/found_later/`.
