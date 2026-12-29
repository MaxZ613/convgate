# Plan: how often is the answer key itself wrong?

*2026-12-28. Written at the user's request before any answer was run on the new inputs. Later changes are dated at the end.*

Tests of AI coding often call an answer right if it gives the right outputs on a pile of inputs. So do we: 3,000 inputs per task. But `room_bookings` had a gap, and
[truth-gaps.md](truth-gaps.md) lists 19 more in 14 other tasks, found from the specs without looking at any answer. Closing them lets us ask:

1. **How many answers did we wrongly call right,** and does that change any conclusion?
2. **Do models really make the slips that were predicted from the specs?** This is the project's own question, asked about the answer key.
3. **Would comparing the answers with each other have been a cheaper warning?**

## What we use

The 14 tasks with a gap, and all 30 saved answers to each: 10 each from Haiku 5.5, Sonnet 5 and Haiku 4.5. No paid calls. The steps for the new inputs are in the section "If we extend the inputs" of
`truth-gaps.md`; their exact form goes into `rules.md` before any answer is run. The inputs come from the specs and the listed gaps, never from what an answer does.

## What is reported

**Question 1: wrongly called right**
- Main number: of the answers called right in these 14 tasks, how many fail a new input. By model, by task, and with a 95% interval that resamples tasks.
- The same over all 24 tasks. This is a lower bound: the 9 tasks without a listed gap are not run again and count as unchanged.
- `room_bookings` is shown apart. Its gap was found by looking at answers, and we already know that 2 changed.
- The wrong answers of each model, and each main result of the reports, before and after. A conclusion "changes" if "detected" becomes "not detected" or the other way round, or if two models swap places.

**Question 2: predicted and really made**
- For each of the 19 gaps: how many answers make that slip, among those called right and those already wrong. An answer makes it if it fails that gap's inputs and a repair of that slip alone
  removes those failures.
- Main number: how many of the 19 gaps at least one answer falls into. Then the same for the 5 called "high" and the 14 called "medium", as counts only.
- Failures on the new inputs that fit none of the 19 are listed: slips nobody predicted.

**Question 3: comparing answers**
- Half of this is known. On the inputs of the second-answer study, no two answers called right disagreed outside `room_bookings`. So that comparison missed every answer that changes in these 14 tasks.
- Still open: on the *new* inputs, how many of the answers that change disagree with another answer called right? If most do, the inputs were the problem, and comparing works once they are good. If they agree,
  the models share the slip, and only a reference shows it.

## What each result would mean

| Result | Meaning |
|---|---|
| Many answers change | Thousands of random inputs are not enough; go through the spec for gaps before trusting a score |
| Few or none change, but answers already wrong make the slips | The gaps are real, but hid little here |
| Hardly any answer makes a predicted slip | Reading the spec finds gaps that don't matter in practice; the answer key was good enough |

We report whichever way it comes out. If fewer than 5 answers change, it is a short note, not a study.

## Limits known in advance

- **Only a lower bound.** We find what somebody thought of. An answer that passes the new inputs too may still be wrong.
- The gaps were predicted by Claude and the answers come from Claude models. They may think of the same slips, so question 2 may look better than it would elsewhere.
- Two of the 19 gaps are about time or memory. They are reported apart from wrong outputs, since "too slow" depends on the limit chosen.
- Whether a repair touches "that slip alone" is a judgement. The repairs are saved, and a fresh reviewer checks them.
- 24 tasks, written by us, many with exact rounding. The share of wrongly judged answers doesn't carry over to other benchmarks.

## Changes
