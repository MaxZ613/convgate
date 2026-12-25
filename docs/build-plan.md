# Build plan

Status: approved by the user, 2026-12-24. `rules.md` (approved later that day) fixes the graders, sets, labels and
scoring, and wins where the two differ: five graders, not four, and about 24 tasks if the pilot supports it. It builds `plan.md`; where the two differ, it says so.

## Three points about the design

**1. The middle grader wins by design unless we separate two things.** Take one input. If the reference is right and the
comparison accepts every allowed choice, comparing with the reference catches every wrong answer on that input. A
property check on the same input can't catch more. So the hardened grader can only win through *which inputs* it tries,
not through its properties.

Decided: add a fourth grader, **targeted examples**: naive, plus the hardened grader's own inputs, checked against the
reference's answers.

| Grader | Extra inputs | How they are checked |
|---|---|---|
| Naive | none | none |
| More examples | random | reference's answers |
| Targeted examples (new) | chosen from the escapes in A | reference's answers |
| Hardened | the same chosen inputs | properties, no reference |

More examples against targeted shows what choosing inputs buys. Targeted against hardened shows what is lost by having
properties only. All three use the same number of inputs per task. The random generator is written from the spec alone,
before A exists.

**2. Set C may come out nearly empty.** The spec states every convention, so a strong model may rarely get one wrong. We
measure that first, on three tasks, before writing the rest. If C is too small, the choices are harder specs (several
conventions at once, stated once in passing) or weaker models. Making the spec vague is not one: then the solution
isn't wrong. The user also expects the stronger model to slip rarely on easy tasks, so the three pilot tasks
differ in difficulty: one convention, two, and several that interact.

**3. Copies of one mistake aren't separate evidence.** Twenty samples from one model may hold the same bug twenty times.
So we report distinct bugs (grouped by which truth inputs they fail, then read) beside raw counts, and compute intervals
by resampling whole tasks.

## Smaller choices

- **Truth inputs** come from their own generators, different from any grader's, with many values on and next to
  boundaries. Two references written separately must agree on them first.
- **More correct solutions for free:** model attempts that pass the truth check join the kept-aside correct ones for
  counting false rejections. Two per task is too few: 0 rejected out of 24 still allows a rate of about 14%.
- **C keeps every wrong attempt,** labelled as a convention mistake, another logic mistake, or a crash. The headline is
  convention mistakes; the others are shown beside it.
- **Separation:** different agents write A, B and the hardened grader. The hardener gets a folder with only what it may
  see. Graders are committed before B and C are scored.
- **One shared blind spot stays:** if Claude writes A and B and hardens the grader, and Claude also produces C, the
  result may flatter the grader. A second model family in C would test that.
- **Code:** plain Python, standard library only. Each solution runs in its own process with a time limit; model code
  runs only inside a Docker container with no network and no access to this PC's files.

- **Sizes and seeds (added after stage 1, before any real scoring):** the three graders with extra inputs are scored at
  5, 20, 50 and 200 inputs, each over 40 seeds, and we report how often a wrong solution passes. One seed at one size is
  partly luck: in stage 1, 200 random inputs caught the "zero totals dropped" smoke mistake with 36 of 40 seeds, and 20
  inputs with 9 of 40.

## Stages

| Stage | What gets built | Done when |
|---|---|---|
| 1. One task end to end | Runner, comparison that accepts open choices, truth check, naive and more-examples graders, for one [a, b) window task | 4 correct solutions pass truth, and hand-made wrong ones fail it |
| 2. Pilot | Two more tasks (UTC days, ddof=1), the Docker runner, and a small batch of model attempts on all three | We know how often models get a convention wrong. **Stop and decide with the user** |
| 3. All tasks | About 24 tasks (see the pilot rule in `rules.md`), each with correct solutions, A and B | Every mutant breaks the spec on truth or is thrown out; disagreements read |
| 4. Harden and freeze | Edge generators before A exists, then targeted and hardened graders from A only | The stopping rule in `rules.md` is met, graders committed |
| 5. Score | Full batch of model attempts, all graders on B, C and the kept-aside correct solutions | Tables and intervals come from one script; the user has seen the disagreements |

Stage 1 needs no downloads, no model calls through an API and no new dependencies.

## Decisions by the user (2026-12-24)

1. **Fourth grader:** yes, add targeted examples.
2. **Models for set C:** Claude only for now, one small and one stronger (Haiku 5.5 and a Sonnet, for instance). A second
   model family can come later. Still open: how the calls are paid for. Ask before the first one.
3. **Disagreements:** the user asked what they are; who reads them is settled in the pilot.
4. **Docker:** the official `python:3.13-slim` image may be downloaded in stage 2. State its size first.
5. **Purpose:** a short write-up backed by a small, reproducible repo. Not a public product, not just private notes. It
   may grow if the results are interesting.
