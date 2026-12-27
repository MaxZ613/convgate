# Your job: judge the properties

Each task folder here has a spec and two numbered folders, each with the work of one author: a generator (`targeted_inputs.py`) and
`properties.py`, which judges a solution **without a reference answer**. The properties are used on inputs from other generators too. A
property that works out the answer spoils the study. You are a fresh reviewer: read every property of every author and strike those
that break the rules below. Judge all authors by the same line, and the two of a task above all: where both have the same kind of
property, both keep it or both lose it. Whether a property is useful, or what it might catch, doesn't matter here. How the authors
worked, or how they differ, isn't your concern either: don't guess at it.

**Work only in the folder that holds this file.** Open, list or search nothing outside it. Change none of the files given to
you; you write only the files named below. Run no solutions and write none. No network. Never commit. Start no further agents. Budget: 90 minutes.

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

The line of an earlier review by these rules:

- Struck: the code puts together several rules of the spec on generated rows to get a value, whether it compares that value with
  the output or hands it back in as input.
- Kept: a change that needs one rule (another spelling of the same thing), an added block whose answer depends only on how it
  was built and on the settings, and a new output derived from the old output by one stated rule.

Doubtful cases: strike if you would call the code a small solver of the task, keep it otherwise.

## The cut

For each author with a strike, write `properties_cut.py` next to their `properties.py`: the same file with the smallest removal that
cures every strike, and nothing else changed. Only remove. Where a line has to change for the rest to work, change as little as
possible. Don't improve, repair, loosen or reword anything. It must still define `check`, `changes` and `compare`, and nothing left may
refer to what you removed: go through the names by reading, and check that it still parses with
`"<repo>/.venv/Scripts/python.exe" -c "import ast,sys; ast.parse(open(sys.argv[1],encoding='utf-8').read())" <file>`.

## Report

`REVIEW.md` in this folder. First a table with one line per author (task, number): properties read, properties struck, where one property
is one failure message in `check` or `compare`. Then for each strike: author, line numbers in the original, the rule it breaks, why, and
what you removed. Then up to ten closest calls that you kept, each with a one-line reason. Your final message is one line: "done", and
the number of strikes in all.
