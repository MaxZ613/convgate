# Your job: harden the graders

A task here is a spec and a function `solve(data)` to write. A grader decides whether a solution is right by trying inputs. You
write two files per task that make a grader strong, using a set of made-up wrong solutions to learn from.

**Work only in the folder that holds this file.** It has everything you may see. Open, list or search nothing outside it: not
the rest of the repository, its history, other agents' folders or the shared scratchpad. Throwaway scripts go in a `scratch`
subfolder here. If you see something from outside by accident, say so in your report. No network, downloads, paid calls or
new dependencies. Never commit. Start no further agents. Budget: 2 hours.

Per task, in `tasks/<task>/`: `spec.md`, `examples.json`, two right solutions in `correct/tuning/`, the wrong ones in
`wrong/a/` (the first line of each says what is wrong), `valid.py` (is an input allowed?) and `check.py` (used by the tool; it
holds a reference answer). `convgate/` is the tool; don't change it.

The graders will later be tried on **other** wrong solutions that you don't see, and on other right solutions. So aim at
the rules of the spec and the ways to misread them, with set A as your examples. A grader fitted to these few bugs alone
will do badly.

**Set A is the only set of wrong solutions you may use.** Don't write, generate or run wrong solutions of your own. Thinking
through ways to misread the spec is fine, running them is not: the study asks what set A teaches. (Added 2026-12-24, after one
hardener had tuned on about 100 bugs of its own.)

## The two files

**`targeted_inputs.py`** with `generate(rng)`: one allowed input, every choice made through `rng`. Both graders use it, at 5, 20,
50 and 200 inputs. So one input should be able to expose many mistakes, and small numbers of inputs matter as much as 200.

**`properties.py`**, for the hardened grader, which has no reference answer:

- `check(data, output)`: why this output can't be right, or None.
- `changes(data, rng)`: a list of `(name, changed input)`. A new input made from `data` in a way whose effect on the answer is
  known from the spec. May be empty. The changed input must be allowed, and `data` itself must stay as it is.
- `compare(name, data, output, changed, changed_output)`: why the two outputs can't both be right, or None.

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
break it, so put the kind (1, 2 or 3) and the rule of the spec in a comment on each. Right solutions must always pass,
also where the spec leaves a choice open.

## The tool

Run it from this folder:

    "<project folder>/.venv/Scripts/python.exe" -m convgate.harden <task> --right
    "<project folder>/.venv/Scripts/python.exe" -m convgate.harden <task>

The first tries only the right solutions, and says if an input is not allowed. Run it as often as you like. The second
adds set A and is **one round**: it shows on how many of 40 seeds each solution gets past each grader. A task gets 3 rounds, and the
tool counts them. Before a round, think through every bug of set A yourself; don't run set A in any other way.

**A task is done** when at 200 inputs every bug of set A passes on 0 of 40 seeds for both graders and both right solutions pass on
all 40, or after 3 rounds. If a bug can't be caught by any property that is allowed, say so and leave it: that is a result.
After the last round, change nothing. If your last change isn't covered by a round, undo it.

Run at most 2 commands at a time. A full round should take about a minute; make slow generators faster.

## Report

`REPORT.md` in this folder. First a box "For the user" in plain words: at most 8 lines. Then per task: rounds used, bugs that
still get past each grader at 20 and at 200 inputs, the properties with their kind, and what no allowed property could
catch. Then deviations and open questions.
