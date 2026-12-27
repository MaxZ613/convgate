# convgate

Do tests that were hardened on made-up bugs also catch the mistakes a model really makes?

A coding task often states a convention: a window includes its start but not its end, days are in UTC, an exact half is rounded up. A
solution can get this wrong and still look right. This repo holds a small study of whether automatic graders notice: 24 tasks, five
graders for each, 328 made-up bugs, and 240 solutions by Claude Haiku 4.5.

**In short:** nearly all of the model's wrong solutions were caught, by simple graders too, probably because each had several mistakes.
Taken one at a time, its mistakes got past the hardened grader about as often as made-up ones (16.9% and 15.7% at 20 inputs). In a
later test, seeing made-up bugs gave no measurable benefit over careful work from the spec. The full story, with its limits, is in [docs/write-up.md](docs/write-up.md).

Claude, Anthropic's AI model, wrote the tasks, bugs, graders, labels and code. A person set the question, made the main decisions and
checked a sample of the labels.

## See the numbers

You need Python 3.15, and nothing else for the tables. They come from saved scores and call no model:

    python -m convgate.tables b                      # made-up bugs kept aside
    python -m convgate.tables c                      # the model's solutions, and most of the write-up's numbers
    python -m convgate.tables a_hardening_seeds      # made-up bugs the graders were hardened on
    python -m convgate.tables fresh                  # how many of the targeted inputs are truly new
    python -m convgate.equal_inputs table            # follow-up, part 1: every grader on the same number of inputs
    python -m convgate.two table                     # follow-up, part 2: did authors who saw bugs write better graders?
    python -m convgate.again table                   # follow-up, both sets of authors together
    python -m convgate.before_review table           # the same graders before the blind review
    python -m convgate.gauge                         # can made-up bugs measure a grader? (docs/gauge.md)
    python -m convgate.stronger_score table          # do tests miss more of a newer model's mistakes? (docs/stronger-models.md)
    python -m convgate.counting                      # how many mistakes are in them? (docs/mistakes-per-solution.md)

## Run more of it

Run the tests with `pytest` installed. The ones that need Docker are skipped if it isn't running or lacks the image named in
`convgate/container.py`.

    python -m pytest tests -q

Score the made-up bugs again, or one task's trusted solutions against every grader:

    python -m convgate.score b
    python -m convgate window_top

`python -m convgate.score c` and `c_own` score the model's solutions again. They need Docker and take hours. Scoring writes over the
files in `results/`, so `git diff` shows whether anything came out differently.

**Safety.** Everything in an `attempts` folder was written by a model. Don't run or import those files directly. The code here only runs
them in a locked-down Docker container.

## Where things are

| Path | What it holds |
|---|---|
| `tasks/<task>/spec.md` | the task, as the model saw it |
| `tasks/<task>/examples.json`, `*_inputs.py`, `properties.py`, `check.py` | the five graders |
| `tasks/<task>/truth/` | the check that decides what is really wrong; no grader sees it |
| `tasks/<task>/correct/`, `wrong/a/`, `wrong/b/` | right solutions, and the made-up bugs shown and kept aside |
| `tasks/<task>/two/`, `again/` | the follow-up's graders, by authors who saw bugs (`with`) or didn't (`without`) |
| `tasks/<task>/attempts/` | the model's solutions, with the raw replies |
| `labels/` | every mistake found in the model's solutions, with the repair that proves it |
| `results/` | the saved scores |
| `convgate/` | the code that runs, scores and tabulates |
| `tools/` | one-off scripts that prepared folders for the AI authors and collected their work |
| `docs/README.md` | a guide to all the documents |
| `docs/rules.md` | the study's rules, approved before any grader was scored on kept-aside bugs, with every later change and deviation |
| `docs/briefs/` | what each AI author and reviewer was told, and their reports |
| `docs/related-work.md` | earlier papers, and how closely each was read |

The graders were frozen before they met the kept-aside bugs or the model's solutions. The commit history and
`docs/hardening/frozen.json` show it.

The history was rewritten once, on 2026-12-26 just before publishing, to take the path of a home folder out of three old briefs.
Dates, order and every other file are unchanged. Commits have new ids, so the two that this repo refers to, `32341e7` and `dd8a91f`,
are kept as tags. `python -m convgate.before_review run` needs the first, so clone with tags (the default).

## Licence

[MIT](LICENSE).
