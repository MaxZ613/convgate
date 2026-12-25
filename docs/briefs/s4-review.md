# Your job: judge the properties

Each task in `tasks/` has a spec, a generator (`targeted_inputs.py`) and `properties.py`, which judges a solution **without a
reference answer**. The study compares graders with and without a reference, so a property that works out the answer spoils the
comparison. You are a fresh reviewer: read every property of every task and strike those that break the rules below. Judge all
tasks by the same line. Whether a property is useful, or what it might catch, doesn't matter here.

**Work only in the folder that holds this file.** Open, list or search nothing outside it. Change none of the files given to
you. Run no solutions and write none. No network. Never commit. Start no further agents. Budget: 90 minutes.

## Allowed

1. Facts about the output, alone or against the input, that need no working out: shape, order, length, no repeats, names that
   occur in the input, bounds.
2. Totals that must be conserved, inside the output or between input and output.
3. How the output must change when the input is changed in a known way: a shift, a scale, a new order, an item added that
   has no effect, or one whose whole effect the spec states directly.

## Struck

- **Works out a field.** Code that follows the spec's steps to the value of an output field for a generated input. Also when it
  is written as two bounds, as a condition that holds exactly when the spec's rule does, or as several properties that
  together leave one value for most inputs. A bound that is tight only in extreme inputs stays. The order of a list is a fact of
  kind 1, if the sort keys are read from the input or the output and not worked out.
- **An added case that has to be worked out.** An added item or block may have its answer stated as a constant or as something
  read off how it was built, if one or two sentences of the spec give it directly. It is struck if the code needs a
  calculation with several of the spec's steps, or one that depends on the generated rest of the input.
- **Can reject a right answer**, where the spec leaves a choice open or in a corner the author overlooked. Give the input.

Doubtful cases: strike if you would call the code a small solver of the task, keep it otherwise.

## Report

`REVIEW.md` in this folder. First a table with one line per task: properties read, struck. Then for each strike: file, line
numbers, the rule it breaks, why, and the smallest removal that cures it (which lines or which entry of `changes`). Then up to ten
closest calls that you kept, each with a one-line reason.
