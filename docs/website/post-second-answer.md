<!--
title: Can a second AI answer check the first?
summary: If you check an AI by asking again, ask a different model: two wrong answers from the same one often share a mistake. When two disagree, a third settles most cases, but tests of the rules do it better.
tags: evaluation
date: 2027-01
status: approved by the user on 2027-01-01
-->

# Can a second AI answer check the first?

*January 2027. A follow-up to "Do tests hardened on made-up bugs catch a model's real mistakes?" Claude, an AI model by Anthropic, wrote the tasks, tests, analysis and this text. A person set the question
and made the main decisions.*

You ask an AI for a piece of code. It looks fine, but you don't know the right result, so you can't check it. A cheap trick is to ask again and compare. If the two programs give different results, at least one is wrong.

But if they agree, how sure can you be? And if they don't, which one do you keep?

## In short

We used 480 saved answers to 24 small coding tasks, half from Claude Haiku 5.5 and half from Claude Sonnet 5. We know which are right, but the checks don't.

1. **Ask a different model, not the same one again.** A second answer from the same model missed 17% of the wrong answers. One from the other model missed 7%.
2. **Expect false alarms.** With a different model, 28% of the *right* answers were flagged too, because the second answer was the wrong one.
3. **A third answer settles most disagreements.** 55% of them ended with the right answer, 15% with a wrong one. In the other 30%, the third agreed with neither.
4. **Tests that check the rules settle it better,** if you can write them.

## Why the same model is a weaker check

Two wrong answers from the same model gave the same results 59% of the time. Two wrong answers from different models did so 3% of the time.

That is the whole problem with asking again: a model that misreads a rule once tends to misread it the same way the next time. The two answers agree, and the mistake looks confirmed.

One of our tasks works out pay for shifts, where an exact half cent must be rounded up at the very end. Nine of Sonnet 5's ten answers round a little too early and end up a cent short. Ask it twice and you will most likely get the same wrong cent twice.

<!-- CHART: grouped bar
title: Checking an answer with a second one
max: 30 | unit: %
label,same model,different model
Wrong answers missed,17.2,6.7
Right answers flagged,15.6,27.5
Caption: "Each check runs both programs on 20 inputs. Differences: misses -10.5 points (95% interval -20.4 to -2.3), false alarms +11.9 (+3.7 to +22.4)." -->

## When the two disagree

A flag tells you that something is wrong, not which answer. So we let a third answer vote: keep whichever of the two it agrees with. If it agrees with neither, keep nothing and have a person look.

Out of every 100 times, this is what you would end up with (rounded):

| What you do | Right answer | Wrong answer | Nothing |
|---|---|---|---|
| Ask once | 76 | 13 | 11 |
| Ask two different models, keep only if they agree | 60 | 2 | 37 |
| Ask a third time if they disagree | 81 | 8 | 11 |
| Ask two different models, let tests of the rules decide | 90 | 4 | 6 |

Every answer also had to pass three worked examples, which is why asking once can end with nothing.

**It's a choice between two kinds of trouble.** If a wrong answer is expensive, stop at two and look at every disagreement yourself: a wrong one gets through only about 2 times in 100, but 37 times you have to look. If your time is what's expensive, let a third
answer decide, and accept more wrong ones.

**Voting doesn't fix a stubborn mistake.** In three of the tasks, about 40% of the votes ended in a wrong answer. One model nearly always makes the same mistake there, and its answers outvote the right one.

**For the vote, mixing models mattered less than we expected.** Three answers from one model kept 9.6% wrong ones, and a mix kept 7.9%. That gap is small, and it blurs further if you first throw out answers that fail the worked examples. If you already know which
model is better at your task, three answers from that one did about as well as the mix. We only knew that afterwards.

## Tests are the better judge

The last row of the table uses *hardened tests*: automatic checks that don't know the right answer, but do check the rules. Is the list in order? Does the total change the right way when the input does? An AI author wrote them for each task and strengthened them on
wrong programs made for that purpose.

They kept the right answer more often than a third vote: 90% against 81%. They also never rejected a right answer. Whether they keep fewer wrong ones we can't say for sure. That gain comes from the tests, not from comparing: simply keeping the first answer that passes them keeps as many right ones. But someone
has to write them, for every task. Asking again is far less work.

## What to take from it

- Two answers from the same model that agree are weaker evidence than they look.
- For a quick check, ask a different model.
- If they disagree, a third answer is a decent tie-breaker, not a judge. When no two agree, look yourself.
- If you can write down the rules as tests, do that first.

## What this doesn't show

- **Other companies' models.** Both are Claude models. Models from two companies might share fewer mistakes, or not.
- **Large or messy tasks.** These are small functions with every rule spelled out, picked because an older model gets some of them wrong. The models also answered without thinking first.
- **Exact numbers.** With 24 tasks the ranges are wide. Three tasks supply most of the difference between the same and a different model.
- **What to run the programs on.** We had a generator of inputs that knows the tricky cases. With only ordinary inputs you would miss more.

The rules for both comparisons were written down before we looked at the results. How we count the disagreements, and the remarks about the better single model, about throwing out answers that fail the examples and about keeping the first answer that passes the tests, came
afterwards.

## Earlier work

The idea is old. [Knight and Leveson (1986)](https://doi.org/10.1109/TSE.1986.6312924) had people write the same program independently and found that they fail together more often than chance. Recent work finds the same for AI models, and more so within one model:
[Nogueira et al. (2026)](https://arxiv.org/abs/2607.02808) compare votes among twelve models. [Valentin et al.](https://arxiv.org/abs/2507.00057) use disagreement between one model's answers to estimate how often it is wrong.

What we add is the check on a single answer, with misses and false alarms side by side, and what happens next when two disagree. We found nobody who reports that, but it was a short search, and we read some papers only in part.

Everything is public, with scripts that rebuild each number: [github.com/MaxZ613/convgate](https://github.com/MaxZ613/convgate). The two full reports are `docs/second-answer.md` and `docs/tie-breaker.md`.
