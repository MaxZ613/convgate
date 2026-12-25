# Your job: write a strong grader

A task here is a spec and a function `solve(data)` to write. A grader decides whether a solution is right by trying inputs. You
write two files that make a grader strong[[BUGS|, using a set of made-up wrong solutions to learn from]].

**Work only in the folder that holds this file.** It has everything you may see. Open, list or search nothing outside it: not
the rest of the repository, its history, other agents' folders or the shared scratchpad. Throwaway scripts go in a `scratch`
subfolder here. If you see something from outside by accident, say so in your report. No network, downloads, paid calls or
new dependencies. Never commit. Start no further agents. Budget: 1 hour.

You have one task. In `tasks/<task>/`: `spec.md`, `examples.json`, two right solutions in `correct/tuning/`, [[BUGS|wrong ones, set A, in `wrong/a/`
(the first line of each says what is wrong), ]]`random_inputs.py` (plain random inputs), `valid.py` (is an input allowed?) and `check.py`
(used by the tool; it holds a reference answer). `convgate/` is the tool; don't change it.

The grader will later be tried on wrong solutions that you don't see, and on other right solutions. So aim at the rules of the spec and
the ways to misread them[[BUGS|, with set A as your examples. A grader fitted to these few bugs alone will do badly]].

**Don't write, generate or run wrong solutions of your own.** Thinking through ways to misread the spec is fine, running them is not.

## The two files

**`targeted_inputs.py`** with `generate(rng)`: one allowed input, every choice made through `rng`. Both graders use it, at 5, 20,
50 and 200 inputs. So one input should be able to expose many mistakes, and small numbers of inputs matter as much as 200. Keep inputs small
enough to read, with a few larger ones.

**`properties.py`**, for the hardened grader, which has no reference answer:

- `check(data, output)`: why this output can't be right, or None.
- `changes(data, rng)`: a list of `(name, changed input)`. A new input made from `data` in a way whose effect on the answer is
  known from the spec. May be empty. The changed input must be allowed, and `data` itself must stay as it is.
- `compare(name, data, output, changed, changed_output)`: why the two outputs can't both be right, or None.

**The properties are also used on inputs from other generators.** So they must hold, and `changes` must give allowed inputs, for every input the
spec allows, not only for yours. Leave out a change that doesn't fit an input.

Every changed input counts as an input: with 3 changes each, 20 inputs are 5 generated ones and their changes. The targeted
grader gets the very same inputs, changed ones too.

**What a property may be.** It may not work out the full expected answer, or the expected value of an output field by
following the spec's steps for it. Allowed are only:

1. facts about the output, alone or against the input, that need no working out: shape, order, length, no repeats, names that
   occur in the input, bounds;
2. totals that must be conserved, inside the output or between input and output;
3. how the output must change when the input is changed in a known way: a shift, a scale, a new order, an item added that
   must have no effect, or one whose whole effect the spec states directly.

A property that pins an output field to one value counts as working it out, also when it is written as two bounds, or as a
condition that holds exactly when the spec's rule does. The exception is kind 3, where the spec directly states the whole
effect of a change. A changed input whose answer is obvious by itself is kind 3 only if the property speaks of the change. Never
import or copy `check.py` or a solution. A fresh reviewer will read every property against this list and strike those that
break it, so put the kind (1, 2 or 3) and the rule of the spec in a comment on each. Comments in the two files say only that, not how you
came to a property or what it is meant to catch. Right solutions must always pass,
also where the spec leaves a choice open.

## The tool

Run it from this folder:

    "<repo>/.venv/Scripts/python.exe" -m convgate.harden <task> --right
    "<repo>/.venv/Scripts/python.exe" -m convgate.harden <task>

The first tries the right solutions, on your inputs and on plain random ones, and says if an input is not allowed. Run it as often as you
like. The second is **one round**. The tool counts rounds, allows 3, and keeps a copy of your two files at each.

[[BUGS|A round adds set A: it shows on how many of 40 seeds each solution gets past each grader. Before a round, think through every bug of set A
yourself; don't run set A in any other way. **You are done** when at 200 inputs every bug of set A passes on 0 of 40 seeds for both graders and both
right solutions pass on all 40, or after 3 rounds. The tool says so and refuses more. If a bug can't be caught by any property that is allowed, say
so and leave it: that is a result.]][[NOBUGS|Before each round, reread the spec line by line against your two files, and improve what you find missing. A round then runs the right
solutions again. **You are done** when a rereading finds nothing to change, or after 3 rounds. If a way to misread the spec can't be caught by any
property that is allowed, say so and leave it: that is a result.]]
**The files of the last round count.** After it, change nothing.

Run at most 2 commands at a time. A full round should take about a minute; make slow generators faster.

## Report

`REPORT.md` in this folder, at most 60 lines: rounds used, [[BUGS|bugs that still get past each grader at 20 and at 200 inputs, ]]the properties with their
kind, what no allowed property could catch, deviations, and whether you saw anything outside this folder. Your final message is one line:
the task, the rounds used, and "done" or what went wrong.
