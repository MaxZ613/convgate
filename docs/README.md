# Guide to the documents

Start with [write-up.md](write-up.md). The rest is the record behind it, kept as it was written at the time.

## The findings

| File | What it is |
|---|---|
| [write-up.md](write-up.md) | the study, its results and its limits |
| [hardening-test-part-1.md](hardening-test-part-1.md) | follow-up: all graders on the same number of inputs |
| [hardening-test-part-2.md](hardening-test-part-2.md) | follow-up: 48 new AI authors, half of whom saw made-up bugs |
| [hardening-test-second-set.md](hardening-test-second-set.md) | the same test with 48 more authors, and both sets together |
| [gauge.md](gauge.md) | exploratory: can made-up bugs measure a grader, and how much easier are several mistakes to catch than one? |
| [stronger-models.md](stronger-models.md) | do the same tests miss more of a newer model's wrong solutions? |
| [how-many-tasks.md](how-many-tasks.md) | how many new tasks would settle that? A planning estimate |
| [mistakes-per-solution.md](mistakes-per-solution.md) | how many mistakes a newer model's wrong solutions hold, and whether that is why more of them pass |
| [second-answer.md](second-answer.md) | can a second AI answer check the first, and is a different model a better checker? |
| [tie-breaker.md](tie-breaker.md) | when two AI answers disagree, can a third one settle it, or do tests do it better? |
| [answer-key.md](answer-key.md) | how often our own answer key called a wrong answer right |
| [related-work.md](related-work.md) | earlier papers, and how closely each was read |
| [next-steps.md](next-steps.md) | questions this study leaves open, and what an answer would show |

## The rules, fixed before scoring

| File | What it is |
|---|---|
| [plan.md](plan.md) | the one-page idea it all started from |
| [build-plan.md](build-plan.md) | how it was built |
| [rules.md](rules.md) | the study's rules, with every later change and deviation |
| [pilot.md](pilot.md), [pilot-result.md](pilot-result.md) | the pilot that picked the model and the difficulty of the tasks |
| [set-c.md](set-c.md) | how the model's solutions were collected |
| [hardening-test-plan.md](hardening-test-plan.md) | the plan of the follow-up tests |
| [gauge-plan.md](gauge-plan.md) | the method of that exploration |
| [stronger-models-plan.md](stronger-models-plan.md) | the plan of the comparison with newer models |
| [count-plan.md](count-plan.md) | the plan for counting the newer models' mistakes |
| [second-answer-plan.md](second-answer-plan.md) | the plan for checking one AI answer with another |
| [tie-breaker-plan.md](tie-breaker-plan.md) | the plan for settling disagreements with a third answer |
| [answer-key-plan.md](answer-key-plan.md) | the plan for asking how often our own answer key was wrong |
| [sealed.md](sealed.md) | fingerprints of scores that stayed unopened until a person had checked the labels |

## The working record

| Folder or file | What it holds |
|---|---|
| `briefs/` | what each AI author and reviewer was told, and their reports |
| `counting/` | the mistakes in the newer models' wrong solutions, found by five AI labellers, and those added later |
| `kinds/` | the kinds of mistake each task invites, and which went to set A or set B |
| `labelling/` | the proposed labels for the model's mistakes, and their reviews |
| `hardening/`, `hardening-2/`, `hardening-3/` | first graders and the two follow-up sets: rounds, reviews, and fingerprints of the frozen files |
| `truth-gaps.md` | which tasks' truth inputs miss something the spec allows, found from the specs alone; closed on 2026-12-29 |
| `website/` | the first version of the web post, and an earlier draft of it (`write-up.md` is newer); the follow-up post and a correction to it; the post about second answers |
| `progress.md` | the current stage, read by a dashboard |
