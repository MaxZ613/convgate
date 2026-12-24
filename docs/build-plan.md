# Build plan

Status: draft, 2026-12-24, waiting for the user's approval. It builds `plan.md`; where the two differ, it says so.

## Three things to settle in the design

**1. The middle grader wins by design unless we separate two things.** Take one input. If the reference is right and the
comparison accepts every allowed choice, comparing with the reference catches every wrong answer on that input. A
property check on the same input can't catch more. So the hardened grader can only win through *which inputs* it tries,
not through its properties.

Proposal: add a fourth grader, **targeted examples**: naive, plus the hardened grader's own inputs, checked against the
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
isn't wrong.

**3. Copies of one mistake aren't separate evidence.** Twenty samples from one model may hold the same bug twenty times.
So we report distinct bugs (grouped by which truth inputs they fail, then read) beside raw counts, and compute intervals
by resampling whole tasks.

## Smaller choices, made unless you object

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

## Stages

| Stage | What gets built | Done when |
|---|---|---|
| 1. One task end to end | Runner, comparison that accepts open choices, truth check, naive and more-examples graders, for one [a, b) window task | 4 correct solutions pass truth, and hand-made wrong ones fail it |
| 2. Pilot | Two more tasks (UTC days, ddof=1), the Docker runner, and a small batch of model attempts on all three | We know how often models get a convention wrong. **Stop and decide with the user** |
| 3. All tasks | About 12 tasks, each with correct solutions, A and B | Every mutant breaks the spec on truth or is thrown out; disagreements read |
| 4. Harden and freeze | Targeted and hardened graders, from A only | Nothing in A escapes, no tuning solution is rejected, graders committed |
| 5. Score | Full batch of model attempts, all graders on B, C and the kept-aside correct solutions | Tables and intervals come from one script; the user has seen the disagreements |

Stage 1 needs no downloads, no model calls through an API and no new dependencies.

## Questions for the user

1. **Fourth grader:** add targeted examples? Recommended: yes.
2. **Which models write set C, and how are they paid for?** Recommended: one small and one stronger Claude model through
   the API, with a fixed prompt and no tools, 10 attempts each per pilot task (60 calls). A local Ollama model could be
   the second family at no cost per call.
3. **Who reads the disagreements?** Recommended: Claude sorts and explains each, the user reads all of them in the pilot
   and only the doubtful ones after that.
4. **Docker image:** may stage 2 download the official `python:3.13-slim` image from Docker Hub? The exact size gets
   stated before the download.
5. **What is this for** (a write-up, a tool others use, or learning)? It decides how much polish stage 5 needs.
