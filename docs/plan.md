# convgate: a one-page plan (2026-12-24)

Status: idea, nothing built. Meant for its own repo; copy this file there as docs/plan.md. The name is fine as a working
title (not checked whether it's taken).

## The question

A task states a convention ([a, b) windows, days in UTC, ddof=1). A solution gets it wrong but looks right. Does the
grader notice? And: does a grader hardened against made-up bugs also catch the mistakes models really make? Mutation
testing and strengthening weak benchmark tests are known ideas; the second question is the interesting part.

## The pieces

* Task: a short spec that states every convention, one function to write (JSON in, JSON out), and a few naive example
  tests. Where the spec leaves a choice open (order of ties, rounding), the grader must accept every choice.
* Correct solutions: at least 4 per task, written differently. Half are for tuning, half are kept aside.
* Wrong solutions, three sets: A made-up bugs the hardener may see; B made-up bugs of other kinds, kept aside; C real
  wrong solutions from a model, kept aside.
* Truth: a solution is wrong if it breaks the spec on a large input set that no grader sees. Every disagreement is read
  by hand. A mutant that never breaks the spec is thrown out.
* Three graders per task: naive; more examples (naive plus random inputs with the reference's answers); hardened (naive
  plus property checks added for the escapes in A). The middle one matters: if it does as well, properties aren't worth
  the effort.

## What is reported

Per grader, with counts and intervals: wrong solutions that pass (B and C apart), and correct kept-aside solutions that
are rejected. The result on A is not a finding: it goes to zero by design.
